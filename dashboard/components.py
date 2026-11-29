"""Chart builders for the Edustain dashboard (Plotly)."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from scoring import COMPONENTS, TIER_COLORS

# Palette (validated reference palette, light mode)
SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e6e5e1"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]          # categorical slots 1-4 (adjacent-safe)
COMPONENT_COLORS = dict(zip(COMPONENTS, SERIES))
SEQ_BLUE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
PRIMARY = SERIES[0]
MUTED_MARK = "#b9b8b2"


def style(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=56, b=8),
        paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
        font=dict(family="Inter, Segoe UI, sans-serif", size=13, color=TEXT_2),
        title_font=dict(size=15, color=TEXT),
        hoverlabel=dict(bgcolor="white", font_size=13, font_color=TEXT, bordercolor=GRID),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, title_text="", traceorder="normal"),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, ticks="")
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, ticks="")
    return fig


def score_map(df: pd.DataFrame) -> go.Figure:
    fig = px.choropleth(
        df, locations="iso3", color="score", hover_name="country",
        color_continuous_scale=SEQ_BLUE, range_color=(0, 100),
        custom_data=["tier", "rank", "coverage"],
    )
    fig.update_traces(
        marker_line_color="white", marker_line_width=0.5,
        hovertemplate="<b>%{hovertext}</b><br>Vulnerability score %{z:.1f}<br>Tier %{customdata[0]}"
                      "<br>Rank #%{customdata[1]:.0f} · %{customdata[2]}/4 components observed<extra></extra>",
    )
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth",
                    landcolor="#ecebe7", showland=True, bgcolor=SURFACE, showcountries=False,
                    projection_rotation=dict(lon=10), lataxis_range=[-58, 85], fitbounds=False)
    fig.update_layout(coloraxis_colorbar=dict(title="Score", thickness=10, len=0.7))
    return style(fig, height=440, legend=False)


def region_bars(df: pd.DataFrame) -> go.Figure:
    g = (df.dropna(subset=["score"]).groupby("region")
         .agg(mean_score=("score", "mean"), n=("score", "size")).reset_index()
         .sort_values("mean_score"))
    fig = go.Figure(go.Bar(
        x=g["mean_score"], y=g["region"], orientation="h", marker_color=PRIMARY,
        marker_cornerradius=4, text=g["mean_score"].round(1), textposition="outside",
        customdata=g["n"], hovertemplate="<b>%{y}</b><br>Mean score %{x:.1f}<br>%{customdata} countries<extra></extra>",
    ))
    fig.update_layout(title="Average vulnerability score by region", xaxis_range=[0, 100], bargap=0.35)
    return style(fig, height=340, legend=False)


def tier_counts(df: pd.DataFrame) -> go.Figure:
    order = ["Critical", "High", "Moderate", "Low", "Insufficient data"]
    c = df["tier"].value_counts().reindex(order).fillna(0)
    fig = go.Figure(go.Bar(
        x=c.index, y=c.values, marker_color=[TIER_COLORS[t] for t in c.index], marker_cornerradius=4,
        text=c.values.astype(int), textposition="outside",
        hovertemplate="<b>%{x}</b><br>%{y} countries<extra></extra>",
    ))
    fig.update_layout(title="Countries by priority tier", bargap=0.35, yaxis_title=None)
    return style(fig, height=340, legend=False)


def ranking_bars(df: pd.DataFrame, n: int = 20) -> go.Figure:
    top = df.dropna(subset=["score"]).nlargest(n, "score").iloc[::-1]
    fig = go.Figure()
    for k, meta in COMPONENTS.items():
        fig.add_bar(
            y=top["country"], x=top[f"contrib_{k}"], name=meta["label"], orientation="h",
            marker_color=COMPONENT_COLORS[k], marker_line_color=SURFACE, marker_line_width=1,
            customdata=top[k],
            hovertemplate="<b>%{y}</b><br>" + meta["label"] + ": %{x:.1f} pts (component %{customdata:.0f}/100)<extra></extra>",
        )
    fig.update_layout(barmode="stack", title=f"Top {n} priority countries — what drives each score",
                      xaxis_title="Vulnerability score (stacked contributions)", xaxis_range=[0, 100], bargap=0.3)
    return style(fig, height=max(380, 26 * n + 80))


def contribution_bar(row: pd.Series) -> go.Figure:
    labels, vals, comp_vals, colors = [], [], [], []
    for k, meta in COMPONENTS.items():
        labels.append(meta["label"])
        vals.append(row.get(f"contrib_{k}"))
        comp_vals.append(row.get(k))
        colors.append(COMPONENT_COLORS[k] if pd.notna(row.get(k)) else MUTED_MARK)
    text = [f"{v:.1f} pts" if pd.notna(c) else "no data" for v, c in zip(vals, comp_vals)]
    fig = go.Figure(go.Bar(
        x=[v if pd.notna(v) else 0 for v in vals], y=labels, orientation="h", marker_color=colors,
        marker_cornerradius=4, text=text, textposition="outside",
        customdata=[c if pd.notna(c) else -1 for c in comp_vals],
        hovertemplate="<b>%{y}</b><br>Contributes %{x:.1f} points<br>Component score %{customdata:.0f}/100<extra></extra>",
    ))
    fig.update_layout(title="Score breakdown (points contributed)", xaxis_range=[0, 45], bargap=0.4)
    fig.update_yaxes(autorange="reversed")
    return style(fig, height=280, legend=False)


def gender_bars(row: pd.Series) -> go.Figure | None:
    pairs = [
        ("Primary net enrolment", "ner_primary_female", "ner_primary_male"),
        ("Secondary net enrolment", "ner_secondary_female", "ner_secondary_male"),
        ("Tertiary gross enrolment", "ger_tertiary_female", "ger_tertiary_male"),
    ]
    rows = [(lbl, row.get(f), row.get(m)) for lbl, f, m in pairs if pd.notna(row.get(f)) and pd.notna(row.get(m))]
    if not rows:
        return None
    lbls = [r[0] for r in rows]
    fig = go.Figure()
    fig.add_bar(x=lbls, y=[r[1] for r in rows], name="Female", marker_color=SERIES[1], marker_cornerradius=4,
                text=[f"{r[1]:.1f}%" for r in rows], textposition="outside",
                hovertemplate="<b>%{x}</b><br>Female %{y:.1f}%<extra></extra>")
    fig.add_bar(x=lbls, y=[r[2] for r in rows], name="Male", marker_color=SERIES[0], marker_cornerradius=4,
                text=[f"{r[2]:.1f}%" for r in rows], textposition="outside",
                hovertemplate="<b>%{x}</b><br>Male %{y:.1f}%<extra></extra>")
    fig.update_layout(barmode="group", title="Female vs male rates (underlying data)", bargap=0.3, bargroupgap=0.08,
                      yaxis_rangemode="tozero", yaxis_title="%")
    return style(fig, height=320)


def trend_lines(ts: pd.DataFrame, iso3_list: list[str], indicator: str, label: str, names: dict) -> go.Figure:
    d = ts[(ts["iso3"].isin(iso3_list)) & (ts["indicator"] == indicator)].sort_values("year")
    fig = go.Figure()
    for i, iso in enumerate(iso3_list):
        s = d[d["iso3"] == iso]
        if s.empty:
            continue
        color = SERIES[i % len(SERIES)]
        fig.add_scatter(x=s["year"], y=s["value"], mode="lines+markers", name=names.get(iso, iso),
                        line=dict(width=2, color=color), marker=dict(size=7, color=color, line=dict(width=2, color=SURFACE)),
                        hovertemplate=f"<b>{names.get(iso, iso)}</b><br>%{{x}}: %{{y:.1f}}<extra></extra>")
    fig.update_layout(title=f"{label} over time", hovermode="x unified", xaxis_title=None)
    return style(fig, height=340, legend=len(iso3_list) > 1)


def compare_bars(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for i, (_, r) in enumerate(df.iterrows()):
        fig.add_bar(x=[COMPONENTS[k]["label"] for k in COMPONENTS], y=[r[k] for k in COMPONENTS],
                    name=r["country"], marker_color=SERIES[i % len(SERIES)], marker_cornerradius=4,
                    hovertemplate=f"<b>{r['country']}</b><br>%{{x}}: %{{y:.0f}}/100<extra></extra>")
    fig.update_layout(barmode="group", title="Component scores (0 = least vulnerable, 100 = most)",
                      yaxis_range=[0, 105], bargap=0.25, bargroupgap=0.06)
    return style(fig, height=380)


def spend_vs_learning(df: pd.DataFrame, highlight: list[str]) -> go.Figure:
    d = df.dropna(subset=["edu_spend_gdp_pct", "lays"]).copy()
    d["hl"] = d["iso3"].isin(highlight)
    fig = go.Figure()
    base = d[~d["hl"]]
    fig.add_scatter(x=base["edu_spend_gdp_pct"], y=base["lays"], mode="markers", name="Countries",
                    marker=dict(size=9, color=PRIMARY, opacity=0.55, line=dict(width=1.5, color=SURFACE)),
                    text=base["country"], customdata=base[["region", "income_group"]],
                    hovertemplate="<b>%{text}</b><br>Spending %{x:.1f}% of GDP<br>Learning-adjusted years %{y:.1f}"
                                  "<br>%{customdata[0]} · %{customdata[1]}<extra></extra>")
    hl = d[d["hl"]]
    if not hl.empty:
        fig.add_scatter(x=hl["edu_spend_gdp_pct"], y=hl["lays"], mode="markers+text", name="Selected",
                        marker=dict(size=12, color=SERIES[1], line=dict(width=2, color=SURFACE)),
                        text=hl["country"], textposition="top center", textfont=dict(color=TEXT),
                        hovertemplate="<b>%{text}</b><br>Spending %{x:.1f}% of GDP<br>Learning-adjusted years %{y:.1f}<extra></extra>")
    fig.add_vline(x=4, line_dash="dot", line_color=TEXT_2, line_width=1,
                  annotation_text="4% of GDP benchmark", annotation_position="top right",
                  annotation_font_color=TEXT_2)
    fig.update_layout(title="Education spending vs learning-adjusted years of school", xaxis_title="Public education spending (% of GDP)",
                      yaxis_title="Learning-adjusted years", yaxis_range=[0, 14])
    return style(fig, height=460, legend=False)


def allocation_bars(alloc: pd.DataFrame) -> go.Figure:
    a = alloc.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=a["allocation_musd"], y=a["country"], orientation="h", marker_color=PRIMARY, marker_cornerradius=4,
        text=a["allocation_musd"].map(lambda v: f"${v:,.1f}M"), textposition="outside",
        customdata=a[["score", "share_pct"]],
        hovertemplate="<b>%{y}</b><br>$%{x:,.1f}M (%{customdata[1]:.1f}% of budget)<br>Score %{customdata[0]:.1f}<extra></extra>",
    ))
    fig.update_layout(title="Illustrative allocation", xaxis_title="USD millions", bargap=0.3)
    return style(fig, height=max(320, 28 * len(a) + 80), legend=False)
