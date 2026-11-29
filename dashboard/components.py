"""Plotly chart builders for Edustain.

Chart rules (dataviz skill, validated reference palette, light surface):
- Chart titles live in the page as statements; figures carry no title of their own.
- Thin marks, 4 px rounded data ends, 2 px lines, >= 8 px markers, recessive grid.
- Component colours are categorical slots 1-4 in fixed order; tiers use the reserved status palette
  and always come with a text label. One brand blue for emphasis.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from scoring import COMPONENTS, TIER_COLORS

SURFACE = "#FDFDFE"
INK = "#0F1B2D"
MUTED = "#4A5565"
GRID = "#E6E9EE"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]        # validated categorical slots 1-4
COMPONENT_COLORS = dict(zip(COMPONENTS, SERIES))
SEQ_BLUE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
BLUE = "#2A78D6"
QUIET = "#B8BEC8"
FONT = "Public Sans, Segoe UI, sans-serif"
MONO = "IBM Plex Mono, Consolas, monospace"
CONFIG = {"displayModeBar": False, "scrollZoom": False, "responsive": True}


def style(fig: go.Figure, height: int = 360, legend: bool = True, top: int = 16) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=4, r=12, t=top, b=4),
        paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
        font=dict(family=FONT, size=13, color=MUTED),
        hoverlabel=dict(bgcolor="white", font=dict(family=FONT, size=13, color=INK), bordercolor=GRID),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title_text="",
                    traceorder="normal", font=dict(color=INK)),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, ticks="", tickfont=dict(family=MONO, size=12))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, ticks="")
    return fig


# --------------------------------------------------------------------------- overview
def score_map(df: pd.DataFrame) -> go.Figure:
    fig = px.choropleth(df, locations="iso3", color="score", hover_name="country",
                        color_continuous_scale=SEQ_BLUE, range_color=(0, 100),
                        custom_data=["tier", "rank", "coverage"])
    fig.update_traces(marker_line_color="white", marker_line_width=0.5,
                      hovertemplate="<b>%{hovertext}</b><br>Vulnerability %{z:.1f} of 100<br>%{customdata[0]} tier, "
                                    "rank %{customdata[1]:.0f}<extra></extra>")
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth",
                    landcolor="#E4E7EC", showland=True, bgcolor=SURFACE, showcountries=False,
                    projection_rotation=dict(lon=10), lataxis_range=[-56, 84], fitbounds=False)
    fig.update_layout(coloraxis_colorbar=dict(title=dict(text="Score", font=dict(size=12)), thickness=10, len=0.6,
                                              tickfont=dict(family=MONO, size=11)), dragmode=False)
    return style(fig, height=430, legend=False, top=0)


def region_bars(df: pd.DataFrame) -> go.Figure:
    g = (df.dropna(subset=["score"]).groupby("region")
         .agg(mean_score=("score", "mean"), n=("score", "size")).reset_index().sort_values("mean_score"))
    fig = go.Figure(go.Bar(
        x=g["mean_score"], y=g["region"], orientation="h", marker_color=BLUE, marker_cornerradius=4,
        text=g["mean_score"].round(1), textposition="outside", textfont=dict(family=MONO, color=INK),
        customdata=g["n"], hovertemplate="<b>%{y}</b><br>Average score %{x:.1f}<br>%{customdata} countries<extra></extra>"))
    fig.update_layout(xaxis_range=[0, 100], bargap=0.4)
    return style(fig, height=300, legend=False)


# --------------------------------------------------------------------------- ranking
def ranking_bars(df: pd.DataFrame, n: int = 20) -> go.Figure:
    top = df.dropna(subset=["score"]).nlargest(n, "score").iloc[::-1]
    fig = go.Figure()
    for k, meta in COMPONENTS.items():
        fig.add_bar(y=top["country"], x=top[f"contrib_{k}"], name=meta["label"], orientation="h",
                    marker_color=COMPONENT_COLORS[k], marker_line_color=SURFACE, marker_line_width=1.5,
                    customdata=top[k],
                    hovertemplate="<b>%{y}</b><br>" + meta["label"] + ": %{x:.1f} points "
                                  "(component %{customdata:.0f} of 100)<extra></extra>")
    fig.update_layout(barmode="stack", xaxis_title="Vulnerability score, split by component",
                      xaxis_range=[0, 100], bargap=0.32)
    return style(fig, height=max(380, 24 * n + 90), top=40)


def rank_range(df: pd.DataFrame, n: int = 20) -> go.Figure:
    """Median rank with the 10th-90th percentile band across alternative weightings."""
    d = df.dropna(subset=["rank_median"]).nsmallest(n, "rank_median").iloc[::-1]
    fig = go.Figure()
    for row in d.itertuples():
        fig.add_shape(type="line", x0=row.rank_p10, x1=row.rank_p90, y0=row.country, y1=row.country,
                      line=dict(color=QUIET, width=6), layer="below")
    fig.add_scatter(x=d["rank_median"], y=d["country"], mode="markers",
                    marker=dict(size=11, color=BLUE, line=dict(width=2, color=SURFACE)),
                    customdata=np.c_[d["rank_p10"], d["rank_p90"], d["top_share"] * 100],
                    hovertemplate="<b>%{y}</b><br>Median rank %{x:.0f}<br>Range %{customdata[0]:.0f} to "
                                  "%{customdata[1]:.0f}<br>Top 10 in %{customdata[2]:.0f}% of weightings<extra></extra>")
    fig.update_xaxes(title="Rank across 2,000 weightings (bar: 10th to 90th percentile)", autorange="reversed",
                     rangemode="tozero")
    return style(fig, height=max(380, 24 * n + 90), legend=False)


# --------------------------------------------------------------------------- country
def contribution_bar(row: pd.Series) -> go.Figure:
    labels, vals, comps, colors = [], [], [], []
    for k, meta in COMPONENTS.items():
        labels.append(meta["label"])
        vals.append(row.get(f"contrib_{k}"))
        comps.append(row.get(k))
        colors.append(COMPONENT_COLORS[k] if pd.notna(row.get(k)) else QUIET)
    text = [f"{v:.1f} pts" if pd.notna(c) else "no data" for v, c in zip(vals, comps)]
    fig = go.Figure(go.Bar(
        x=[v if pd.notna(v) else 0 for v in vals], y=labels, orientation="h", marker_color=colors,
        marker_cornerradius=4, text=text, textposition="outside", textfont=dict(family=MONO, color=INK),
        customdata=[c if pd.notna(c) else -1 for c in comps],
        hovertemplate="<b>%{y}</b><br>Adds %{x:.1f} points<br>Component %{customdata:.0f} of 100<extra></extra>"))
    fig.update_layout(xaxis_range=[0, 45], bargap=0.45)
    fig.update_yaxes(autorange="reversed", tickfont=dict(color=INK))
    return style(fig, height=230, legend=False)


def gender_bars(row: pd.Series) -> go.Figure | None:
    pairs = [("Primary net enrolment", "ner_primary_female", "ner_primary_male"),
             ("Secondary net enrolment", "ner_secondary_female", "ner_secondary_male"),
             ("Lower-secondary completion", "lowsec_completion_female_pct", "lowsec_completion_male_pct"),
             ("Tertiary gross enrolment", "ger_tertiary_female", "ger_tertiary_male")]
    rows = [(lbl, row.get(f), row.get(m)) for lbl, f, m in pairs if pd.notna(row.get(f)) and pd.notna(row.get(m))]
    if not rows:
        return None
    lbls = [r[0] for r in rows][::-1]
    fem, mal = [r[1] for r in rows][::-1], [r[2] for r in rows][::-1]
    fig = go.Figure()
    fig.add_bar(y=lbls, x=fem, name="Girls and women", orientation="h", marker_color=SERIES[1], marker_cornerradius=4,
                text=[f"{v:.1f}%" for v in fem], textposition="outside", textfont=dict(family=MONO, color=INK),
                hovertemplate="<b>%{y}</b><br>Female %{x:.1f}%<extra></extra>")
    fig.add_bar(y=lbls, x=mal, name="Boys and men", orientation="h", marker_color=SERIES[0], marker_cornerradius=4,
                text=[f"{v:.1f}%" for v in mal], textposition="outside", textfont=dict(family=MONO, color=INK),
                hovertemplate="<b>%{y}</b><br>Male %{x:.1f}%<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.1,
                      xaxis_range=[0, max(110, max(fem + mal) * 1.15)], xaxis_title="%")
    fig.update_yaxes(tickfont=dict(color=INK))
    return style(fig, height=110 + 62 * len(rows), top=40)


def trend_lines(ts: pd.DataFrame, iso3_list: list[str], indicator: str, names: dict) -> go.Figure | None:
    d = ts[(ts["iso3"].isin(iso3_list)) & (ts["indicator"] == indicator)].sort_values("year")
    if d.empty:
        return None
    fig = go.Figure()
    for i, iso in enumerate(iso3_list):
        s = d[d["iso3"] == iso]
        if s.empty:
            continue
        c = SERIES[i % len(SERIES)]
        fig.add_scatter(x=s["year"], y=s["value"], mode="lines+markers", name=names.get(iso, iso),
                        line=dict(width=2, color=c), marker=dict(size=8, color=c, line=dict(width=2, color=SURFACE)),
                        hovertemplate=f"<b>{names.get(iso, iso)}</b><br>%{{x}}: %{{y:.1f}}<extra></extra>")
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(dtick=5)
    return style(fig, height=300, legend=len(iso3_list) > 1, top=40 if len(iso3_list) > 1 else 16)


def compare_bars(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for i, (_, r) in enumerate(df.iterrows()):
        fig.add_bar(x=[COMPONENTS[k]["label"] for k in COMPONENTS], y=[r[k] for k in COMPONENTS], name=r["country"],
                    marker_color=SERIES[i % len(SERIES)], marker_cornerradius=4,
                    hovertemplate=f"<b>{r['country']}</b><br>%{{x}}: %{{y:.0f}} of 100<extra></extra>")
    fig.update_layout(barmode="group", yaxis_range=[0, 105], bargap=0.28, bargroupgap=0.08,
                      yaxis_title="Component score (100 = most vulnerable)")
    fig.update_xaxes(tickfont=dict(family=FONT, color=INK, size=13))
    return style(fig, height=360, top=40)


# --------------------------------------------------------------------------- AI-era lens
def quadrant_scatter(d: pd.DataFrame, cut: float, vulnerable_at: float, highlight: str | None = None) -> go.Figure:
    fig = go.Figure()
    dd = d["quadrant"] == "Double deficit"
    for mask, name, color, size in [(~dd, "Other countries", QUIET, 9), (dd, "Double deficit", BLUE, 11)]:
        s = d[mask]
        fig.add_scatter(x=s["score"], y=s["aipi"], mode="markers", name=name,
                        marker=dict(size=size, color=color, line=dict(width=1.5, color=SURFACE)),
                        text=s["country"], customdata=s[["quadrant"]],
                        hovertemplate="<b>%{text}</b><br>Vulnerability %{x:.1f}<br>AI preparedness %{y:.2f}"
                                      "<br>%{customdata[0]}<extra></extra>")
    label = d[dd].nlargest(4, "score")
    if highlight and highlight in d["iso3"].values:
        label = pd.concat([label, d[d["iso3"] == highlight]]).drop_duplicates("iso3")
    fig.add_scatter(x=label["score"], y=label["aipi"], mode="text", text=label["country"], textposition="top center",
                    textfont=dict(color=INK, size=12), hoverinfo="skip", showlegend=False)
    fig.add_vline(x=vulnerable_at, line_dash="dot", line_color=MUTED, line_width=1)
    fig.add_hline(y=cut, line_dash="dot", line_color=MUTED, line_width=1)
    fig.update_xaxes(title="Education vulnerability score (Edustain)", range=[-2, 104])
    fig.update_yaxes(title="AI Preparedness Index (IMF, 0 to 1)", range=[0.1, 0.85])
    return style(fig, height=470, top=40)


# --------------------------------------------------------------------------- resources
def spend_vs_learning(df: pd.DataFrame, highlight: list[str]) -> go.Figure:
    d = df.dropna(subset=["edu_spend_gdp_pct", "lays"]).copy()
    d["hl"] = d["iso3"].isin(highlight)
    fig = go.Figure()
    base = d[~d["hl"]]
    fig.add_scatter(x=base["edu_spend_gdp_pct"], y=base["lays"], mode="markers", name="Countries",
                    marker=dict(size=9, color=BLUE, opacity=0.5, line=dict(width=1.5, color=SURFACE)),
                    text=base["country"], customdata=base[["region", "income_group"]],
                    hovertemplate="<b>%{text}</b><br>Spending %{x:.1f}% of GDP<br>Learning-adjusted years %{y:.1f}"
                                  "<br>%{customdata[0]}, %{customdata[1]}<extra></extra>")
    hl = d[d["hl"]]
    if not hl.empty:
        fig.add_scatter(x=hl["edu_spend_gdp_pct"], y=hl["lays"], mode="markers+text", name="Selected",
                        marker=dict(size=12, color=SERIES[1], line=dict(width=2, color=SURFACE)),
                        text=hl["country"], textposition="top center", textfont=dict(color=INK),
                        hovertemplate="<b>%{text}</b><br>Spending %{x:.1f}% of GDP<br>"
                                      "Learning-adjusted years %{y:.1f}<extra></extra>")
    fig.add_vline(x=4, line_dash="dot", line_color=MUTED, line_width=1, annotation_text="4% of GDP benchmark",
                  annotation_position="top right", annotation_font_color=MUTED)
    fig.update_xaxes(title="Public education spending (% of GDP)")
    fig.update_yaxes(title="Learning-adjusted years of school", range=[0, 14])
    return style(fig, height=440, legend=False)


def allocation_bars(alloc: pd.DataFrame) -> go.Figure:
    a = alloc.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=a["allocation_musd"], y=a["country"], orientation="h", marker_color=BLUE, marker_cornerradius=4,
        text=a["allocation_musd"].map(lambda v: f"${v:,.1f}M"), textposition="outside",
        textfont=dict(family=MONO, color=INK), customdata=a[["score", "share_pct"]],
        hovertemplate="<b>%{y}</b><br>$%{x:,.1f}M, %{customdata[1]:.1f}% of budget<br>"
                      "Score %{customdata[0]:.1f}<extra></extra>"))
    fig.update_xaxes(title="USD millions")
    fig.update_layout(bargap=0.32)
    return style(fig, height=max(300, 28 * len(a) + 70), legend=False)
