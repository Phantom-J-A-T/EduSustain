"""Edustain — Educational Intelligence & Resource Prioritisation dashboard.

Run: python dashboard/app.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dash import Dash, Input, Output, State, dash_table, dcc, html
from dash.dash_table.Format import Format, Scheme
import pandas as pd
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "dashboard"))

import components as ui  # noqa: E402
from optimization import allocate  # noqa: E402
from preprocessing import build_country_table, build_timeseries  # noqa: E402
from recommendations import recommend  # noqa: E402
from scoring import (  # noqa: E402
    COMPONENTS,
    DEFAULT_WEIGHTS,
    MIN_COMPONENTS,
    TIER_COLORS,
    compute_scores,
    top_driver,
)

TREND_INDICATORS = {
    "oos_rate_pct": "Out-of-school rate, primary + secondary age (%)",
    "oos_count": "Out-of-school children & youth (number)",
    "ner_secondary": "Secondary net enrolment (%)",
    "ner_primary": "Primary net enrolment (%)",
    "gap_ner_secondary_pp": "Gender gap, secondary net enrolment (F − M, pp)",
    "lays": "Learning-adjusted years of school",
    "adult_no_formal_edu_pct": "Adults with no formal education (%)",
    "edu_spend_gdp_pct": "Education spending (% of GDP) [World Bank]",
    "pupil_teacher_ratio_primary": "Pupil-teacher ratio, primary [World Bank]",
}

pathname_prefix = "/dashboard/" if os.environ.get("VERCEL") == "1" else "/"

app = Dash(
    __name__,
    title="Edustain",
    update_title="Updating Edustain…",
    assets_folder=str(ROOT / "dashboard" / "assets"),
    requests_pathname_prefix=pathname_prefix,
    routes_pathname_prefix=pathname_prefix,
)
server = app.server


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    return build_country_table(), build_timeseries()


base, timeseries = load_data()
initial_scored = compute_scores(base)
country_options = initial_scored.sort_values("country")["country"].tolist()
initial_country = (
    initial_scored.sort_values(["score", "country"], ascending=[False, True], na_position="last")
    .iloc[0]["country"]
)
regions = sorted(base["region"].dropna().unique())
incomes = [
    group
    for group in ["Low income", "Lower middle income", "Upper middle income", "High income"]
    if group in base["income_group"].unique()
]


def scored_data(e: int, l: int, g: int, a: int) -> pd.DataFrame:
    raw = {"E": e, "L": l, "G": g, "A": a}
    total = sum(raw.values())
    weights = {key: value / total for key, value in raw.items()} if total else DEFAULT_WEIGHTS
    return compute_scores(base, weights)


def filtered_data(
    scored: pd.DataFrame, selected_regions: list[str] | None, selected_incomes: list[str] | None
) -> pd.DataFrame:
    result = scored
    if selected_regions:
        result = result[result["region"].isin(selected_regions)]
    if selected_incomes:
        result = result[result["income_group"].isin(selected_incomes)]
    return result


def table_records(frame: pd.DataFrame) -> list[dict]:
    return frame.astype(object).where(pd.notna(frame), None).to_dict("records")


def data_table(table_id: str, page_size: int = 12) -> dash_table.DataTable:
    return dash_table.DataTable(
        id=table_id,
        data=[],
        columns=[],
        page_size=page_size,
        sort_action="native",
        filter_action="native",
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#f3f4f2",
            "fontWeight": "650",
            "border": "0",
            "color": "#52514e",
            "textAlign": "left",
        },
        style_cell={
            "fontFamily": "Inter, Segoe UI, sans-serif",
            "fontSize": "13px",
            "padding": "10px 12px",
            "textAlign": "left",
            "border": "0",
            "borderBottom": "1px solid #e6e5e1",
            "maxWidth": "260px",
            "whiteSpace": "normal",
            "height": "auto",
        },
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#fcfcfb"},
        ],
    )


def graph(graph_id: str, height: int = 380) -> dcc.Graph:
    return dcc.Graph(
        id=graph_id,
        figure=go.Figure(),
        config={"displaylogo": False, "responsive": True},
        style={"height": f"{height}px"},
    )


def panel(children, class_name: str = "panel"):
    return html.Div(children, className=class_name)


def metric(label: str, component_id: str, value: str = "—", hint: str | None = None):
    return html.Div(
        [
            html.Div(label, className="metric-label"),
            html.Div(value, id=component_id, className="metric-value"),
            html.Div(hint or "", className="metric-hint"),
        ],
        className="metric-card",
    )


def select(label: str, component_id: str, options, value=None, multi=False, clearable=False):
    return html.Div(
        [
            html.Label(label, htmlFor=component_id, className="control-label"),
            dcc.Dropdown(
                id=component_id,
                options=[{"label": item, "value": item} for item in options],
                value=value,
                multi=multi,
                clearable=clearable,
                placeholder="Select…",
            ),
        ],
        className="control-group",
    )


def control_slider(label, component_id, minimum, maximum, value, step, marks):
    return html.Div(
        [
            html.Label(label, htmlFor=component_id, className="control-label"),
            dcc.Slider(
                id=component_id,
                min=minimum,
                max=maximum,
                value=value,
                step=step,
                marks=marks,
                tooltip={"placement": "bottom", "always_visible": False},
            ),
        ],
        className="control-group slider-group",
    )


def fmt(value, unit="%", digits=1):
    return "—" if pd.isna(value) else f"{value:.{digits}f}{unit}"


def year(row: pd.Series, column: str) -> str:
    value = row.get(f"{column}_year")
    return str(int(value)) if pd.notna(value) else "no data"


def as_columns(frame: pd.DataFrame, labels: dict[str, str]) -> list[dict]:
    definitions = []
    for key, label in labels.items():
        column = {"name": label, "id": label}
        if pd.api.types.is_numeric_dtype(frame[key]):
            column["type"] = "numeric"
            column["format"] = Format(precision=1, scheme=Scheme.fixed)
        definitions.append(column)
    return definitions


def empty_figure(message: str) -> go.Figure:
    figure = go.Figure()
    figure.add_annotation(text=message, showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper")
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    return ui.style(figure, height=320, legend=False)


app.layout = html.Div(
    [
        html.Aside(
            [
                html.Div(
                    [
                        html.Div("E", className="brand-mark"),
                        html.Div(
                            [
                                html.Div("Edustain", className="brand-name"),
                                html.Div("EDUCATION INTELLIGENCE", className="brand-caption"),
                            ]
                        ),
                    ],
                    className="brand",
                ),
                html.P(
                    "Which countries need educational intervention most, why, and what should decision-makers do?",
                    className="sidebar-intro",
                ),
                html.Div("SCORE WEIGHTS", className="section-eyebrow"),
                html.P(
                    "Adjust the balance of the four evidence-based components.",
                    className="control-help",
                ),
                *[
                    control_slider(
                        label,
                        f"weight-{key.lower()}",
                        0,
                        100,
                        int(DEFAULT_WEIGHTS[key] * 100),
                        5,
                        {0: "0", 50: "50", 100: "100"},
                    )
                    for key, label in [
                        ("E", "Exclusion"),
                        ("L", "Learning deficit"),
                        ("G", "Gender disparity"),
                        ("A", "Access & retention"),
                    ]
                ],
                html.Div(id="normalised-weights", className="weight-summary"),
                html.Hr(className="sidebar-rule"),
                html.Div("FILTERS", className="section-eyebrow"),
                select("Region", "region-filter", regions, multi=True),
                select("Income group", "income-filter", incomes, multi=True),
                html.Div(
                    [
                        html.Span(className="status-dot"),
                        "Latest available values since 2012",
                    ],
                    className="sidebar-footnote",
                ),
            ],
            className="sidebar",
        ),
        html.Main(
            [
                html.Header(
                    [
                        html.Div(
                            [
                                html.Div("EDUCATION · COUNTRY INTELLIGENCE", className="eyebrow"),
                                html.H1("A clearer picture of education need."),
                                html.P(
                                    "Explore vulnerability, evidence, and resource priorities across countries.",
                                    className="page-subtitle",
                                ),
                            ]
                        ),
                        html.Div("DECISION SUPPORT · NOT A FORECAST", className="header-chip"),
                    ],
                    className="page-header",
                ),
                dcc.Tabs(
                    id="dashboard-tabs",
                    value="overview",
                    className="dashboard-tabs",
                    children=[
                        dcc.Tab(
                            label="Overview",
                            value="overview",
                            children=html.Div(
                                [
                                    html.Div(
                                        [
                                            metric("COUNTRIES SCORED", "kpi-scored"),
                                            metric("CRITICAL PRIORITY", "kpi-critical"),
                                            metric("CHILDREN OUT OF SCHOOL", "kpi-oos", hint="Critical + High tiers"),
                                            metric("MEDIAN LEARNING YEARS", "kpi-lays"),
                                        ],
                                        className="metric-grid",
                                    ),
                                    html.Div(
                                        [
                                            panel(
                                                [
                                                    html.Div(
                                                        [
                                                            html.H2("Global vulnerability", className="panel-title"),
                                                            html.Span("LATEST COUNTRY SCORES", className="panel-tag"),
                                                        ],
                                                        className="panel-heading",
                                                    ),
                                                    graph("score-map", 440),
                                                    html.P(
                                                        "Darker blue indicates higher vulnerability. Grey countries have insufficient data or are outside the current filters.",
                                                        className="chart-caption",
                                                    ),
                                                ]
                                            ),
                                            html.Div(
                                                [
                                                    panel(
                                                        [
                                                            html.H2("Scores by region", className="panel-title"),
                                                            graph("region-bars", 320),
                                                        ]
                                                    ),
                                                    panel(
                                                        [
                                                            html.H2("Priority tiers", className="panel-title"),
                                                            graph("tier-counts", 320),
                                                        ]
                                                    ),
                                                ],
                                                className="overview-side",
                                            ),
                                        ],
                                        className="overview-grid",
                                    ),
                                    panel(
                                        [
                                            html.H2("How to read this score", className="panel-title"),
                                            html.P(
                                                "The Educational Vulnerability Score combines exclusion, learning deficit, "
                                                "gender disparity, and access. A country needs at least three observed "
                                                "components; missing components are not imputed.",
                                                className="panel-copy",
                                            ),
                                        ],
                                        "panel callout-panel",
                                    ),
                                ],
                                className="tab-content",
                            ),
                        ),
                        dcc.Tab(
                            label="Priority ranking",
                            value="ranking",
                            children=html.Div(
                                [
                                    panel(
                                        [
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.H2("What drives vulnerability?", className="panel-title"),
                                                            html.P(
                                                                "Highest-priority countries with component contributions.",
                                                                className="panel-copy",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Label("Countries shown", htmlFor="ranking-count"),
                                                            dcc.Slider(
                                                                id="ranking-count",
                                                                min=10,
                                                                max=40,
                                                                step=5,
                                                                value=20,
                                                                marks={10: "10", 20: "20", 30: "30", 40: "40"},
                                                            ),
                                                        ],
                                                        className="ranking-slider",
                                                    ),
                                                ],
                                                className="panel-heading",
                                            ),
                                            graph("ranking-chart", 620),
                                        ]
                                    ),
                                    panel(
                                        [
                                            html.Div(
                                                [
                                                    html.H2("Country ranking", className="panel-title"),
                                                    html.Button(
                                                        "Download CSV",
                                                        id="download-ranking-button",
                                                        className="button-secondary",
                                                    ),
                                                ],
                                                className="panel-heading",
                                            ),
                                            data_table("ranking-table", 15),
                                            dcc.Download(id="download-ranking"),
                                        ]
                                    ),
                                ],
                                className="tab-content stacked-content",
                            ),
                        ),
                        dcc.Tab(
                            label="Country profile",
                            value="profile",
                            children=html.Div(
                                [
                                    panel(
                                        [
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.Div("COUNTRY PROFILE", className="section-eyebrow"),
                                                            html.H2(id="profile-country", className="profile-title"),
                                                            html.Div(id="profile-context", className="profile-context"),
                                                        ]
                                                    ),
                                                    select(
                                                        "Select a country",
                                                        "profile-country-select",
                                                        country_options,
                                                        initial_country,
                                                    ),
                                                ],
                                                className="profile-heading",
                                            ),
                                            html.Div(
                                                [
                                                    html.Div(id="profile-score", className="profile-score"),
                                                    html.Div(id="profile-tier", className="profile-tier"),
                                                ],
                                                className="profile-score-row",
                                            ),
                                            html.Div(id="profile-note", className="profile-note"),
                                            html.Div(id="profile-indicators", className="profile-indicators"),
                                        ]
                                    ),
                                    html.Div(
                                        [
                                            panel(
                                                [
                                                    html.H2("Score breakdown", className="panel-title"),
                                                    graph("contribution-chart", 320),
                                                ]
                                            ),
                                            panel(
                                                [
                                                    html.Div(
                                                        [
                                                            html.H2("Gender enrolment", className="panel-title"),
                                                            html.P(
                                                                "Underlying female and male rates.",
                                                                className="panel-copy",
                                                            ),
                                                        ]
                                                    ),
                                                    graph("gender-chart", 320),
                                                ]
                                            ),
                                        ],
                                        className="two-column-grid",
                                    ),
                                    panel(
                                        [
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.H2("Indicator trend", className="panel-title"),
                                                            html.P(
                                                                "Historical values where available; no imputation.",
                                                                className="panel-copy",
                                                            ),
                                                        ]
                                                    ),
                                                    select(
                                                        "Indicator",
                                                        "profile-trend",
                                                        list(TREND_INDICATORS),
                                                        "oos_rate_pct",
                                                    ),
                                                ],
                                                className="panel-heading",
                                            ),
                                            graph("profile-trend-chart", 340),
                                        ]
                                    ),
                                    panel(
                                        [
                                            html.H2("Recommended interventions", className="panel-title"),
                                            html.P(
                                                "Rule-based and explainable. Each recommendation cites the observed value that triggered it.",
                                                className="panel-copy",
                                            ),
                                            html.Div(id="recommendations", className="recommendation-grid"),
                                        ]
                                    ),
                                ],
                                className="tab-content stacked-content",
                            ),
                        ),
                        dcc.Tab(
                            label="Compare",
                            value="compare",
                            children=html.Div(
                                [
                                    panel(
                                        [
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.H2("Compare countries", className="panel-title"),
                                                            html.P(
                                                                "Compare scores, components, and indicator trends side by side.",
                                                                className="panel-copy",
                                                            ),
                                                        ]
                                                    ),
                                                    select(
                                                        "Countries (up to 4)",
                                                        "compare-countries",
                                                        country_options,
                                                        initial_scored.dropna(subset=["score"])
                                                        .nlargest(3, "score")["country"]
                                                        .tolist(),
                                                        multi=True,
                                                    ),
                                                    html.Div(id="compare-note", className="control-help"),
                                                ],
                                                className="panel-heading",
                                            ),
                                            graph("compare-chart", 390),
                                            html.H3("Observed indicators", className="subsection-title"),
                                            data_table("compare-table"),
                                        ]
                                    ),
                                    panel(
                                        [
                                            html.Div(
                                                [
                                                    html.H2("Compare trends", className="panel-title"),
                                                    select(
                                                        "Indicator",
                                                        "compare-trend",
                                                        list(TREND_INDICATORS),
                                                        "lays",
                                                    ),
                                                ],
                                                className="panel-heading",
                                            ),
                                            graph("compare-trend-chart", 340),
                                        ]
                                    ),
                                ],
                                className="tab-content stacked-content",
                            ),
                        ),
                        dcc.Tab(
                            label="Spending vs outcomes",
                            value="spending",
                            children=html.Div(
                                [
                                    panel(
                                        [
                                            html.H2("Does spending translate into learning?", className="panel-title"),
                                            html.P(
                                                "Each dot is a country with both indicators observed. Spending is World Bank context data; "
                                                "learning-adjusted years come from the provided dataset.",
                                                className="panel-copy",
                                            ),
                                            select(
                                                "Highlight countries",
                                                "spending-highlight",
                                                country_options,
                                                [name for name in ["Nigeria", "Ghana", "Chad"] if name in country_options],
                                                multi=True,
                                            ),
                                            graph("spending-chart", 470),
                                            html.Div(id="spending-correlation", className="insight-note"),
                                            html.H3("Low spending and low learning", className="subsection-title"),
                                            html.Div(id="low-outcomes-summary", className="panel-copy"),
                                            data_table("low-outcomes-table"),
                                        ]
                                    ),
                                ],
                                className="tab-content",
                            ),
                        ),
                        dcc.Tab(
                            label="Resource allocation",
                            value="allocation",
                            children=html.Div(
                                [
                                    panel(
                                        [
                                            html.H2("Illustrative budget allocation", className="panel-title"),
                                            html.P(
                                                "A hypothetical distribution among high-priority countries, with a cap to prevent "
                                                "one country absorbing the entire budget. This is a decision-support sketch, not a costed plan.",
                                                className="panel-copy",
                                            ),
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.Label("Budget (USD millions)", htmlFor="budget"),
                                                            dcc.Input(
                                                                id="budget",
                                                                type="number",
                                                                min=1,
                                                                max=100000,
                                                                step=10,
                                                                value=100,
                                                            ),
                                                        ],
                                                        className="control-group",
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Label("Countries funded", htmlFor="allocation-count"),
                                                            dcc.Slider(
                                                                id="allocation-count",
                                                                min=3,
                                                                max=30,
                                                                step=1,
                                                                value=10,
                                                                marks={3: "3", 10: "10", 20: "20", 30: "30"},
                                                            ),
                                                        ],
                                                        className="control-group",
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Label("Allocate by", htmlFor="allocation-method"),
                                                            dcc.RadioItems(
                                                                id="allocation-method",
                                                                options=[
                                                                    {
                                                                        "label": "Score × out-of-school children",
                                                                        "value": "need_x_scale",
                                                                    },
                                                                    {"label": "Score only", "value": "score"},
                                                                ],
                                                                value="need_x_scale",
                                                                className="radio-options",
                                                            ),
                                                        ],
                                                        className="control-group",
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Label("Maximum share per country", htmlFor="allocation-cap"),
                                                            dcc.Slider(
                                                                id="allocation-cap",
                                                                min=10,
                                                                max=100,
                                                                step=5,
                                                                value=25,
                                                                marks={10: "10%", 50: "50%", 100: "100%"},
                                                            ),
                                                        ],
                                                        className="control-group",
                                                    ),
                                                ],
                                                className="allocation-controls",
                                            ),
                                            html.Div(id="allocation-note", className="insight-note"),
                                            graph("allocation-chart", 420),
                                            data_table("allocation-table"),
                                        ]
                                    ),
                                ],
                                className="tab-content",
                            ),
                        ),
                        dcc.Tab(
                            label="Methodology",
                            value="methodology",
                            children=html.Div(
                                [
                                    panel(
                                        [
                                            html.Div(id="methodology-copy", className="methodology-copy"),
                                        ]
                                    )
                                ],
                                className="tab-content",
                            ),
                        ),
                    ],
                ),
                html.Footer(
                    [
                        html.Span("EDUSTAIN · EDUCATIONAL INTELLIGENCE"),
                        html.Span("Data is decision support, not a guaranteed outcome."),
                    ],
                    className="page-footer",
                ),
            ],
            className="main-content",
        ),
    ],
    className="app-shell",
)


@app.callback(
    Output("normalised-weights", "children"),
    Input("weight-e", "value"),
    Input("weight-l", "value"),
    Input("weight-g", "value"),
    Input("weight-a", "value"),
)
def show_weights(e, l, g, a):
    values = {"E": e, "L": l, "G": g, "A": a}
    total = sum(values.values())
    if not total:
        return "All weights are zero; defaults are used."
    return "NORMALISED  ·  " + "  /  ".join(f"{key} {value / total:.0%}" for key, value in values.items())


@app.callback(
    Output("score-map", "figure"),
    Output("region-bars", "figure"),
    Output("tier-counts", "figure"),
    Output("ranking-chart", "figure"),
    Output("ranking-table", "data"),
    Output("ranking-table", "columns"),
    Output("kpi-scored", "children"),
    Output("kpi-critical", "children"),
    Output("kpi-oos", "children"),
    Output("kpi-lays", "children"),
    Output("methodology-copy", "children"),
    Input("weight-e", "value"),
    Input("weight-l", "value"),
    Input("weight-g", "value"),
    Input("weight-a", "value"),
    Input("region-filter", "value"),
    Input("income-filter", "value"),
    Input("ranking-count", "value"),
)
def update_overview(e, l, g, a, selected_regions, selected_incomes, count):
    scored = scored_data(e, l, g, a)
    view = filtered_data(scored, selected_regions, selected_incomes)
    valid = view.dropna(subset=["score"])
    critical = valid[valid["tier"] == "Critical"]
    high = valid[valid["tier"].isin(["Critical", "High"])]
    map_figure = ui.score_map(view) if not view.empty else empty_figure("No countries match these filters.")
    ranking = view.dropna(subset=["score"]).sort_values("score", ascending=False).copy()
    ranking["Main driver"] = ranking.apply(top_driver, axis=1)
    ranking["Data coverage"] = (
        ranking["coverage"].astype(int).astype(str)
        + "/4"
        + ranking["quality_note"].notna().map({True: " ⚠", False: ""})
    )
    labels = {
        "rank": "Rank",
        "country": "Country",
        "region": "Region",
        "income_group": "Income",
        "score": "Score",
        "tier": "Tier",
        "Main driver": "Main driver",
        "oos_rate_pct": "Out of school %",
        "lays": "LAYS (yrs)",
        "gender_gap_pp": "Gender gap (F−M, pp)",
        "ner_secondary": "Secondary NER %",
        "Data coverage": "Data coverage",
    }
    ranking_table = ranking[list(labels)].rename(columns=labels)
    table_cols = as_columns(ranking_table, {col: col for col in ranking_table.columns})
    ranking_chart = (
        ui.ranking_bars(view, int(count or 20))
        if not ranking.empty
        else empty_figure("No scored countries match these filters.")
    )
    median_lays = valid["lays"].median() if not valid.empty else float("nan")
    weight_total = e + l + g + a
    if weight_total:
        weights = {"E": e / weight_total, "L": l / weight_total, "G": g / weight_total, "A": a / weight_total}
    else:
        weights = DEFAULT_WEIGHTS
    methodology = f"""### Educational Vulnerability Score

**V = {weights['E']:.2f}·E + {weights['L']:.2f}·L + {weights['G']:.2f}·G + {weights['A']:.2f}·A**
(normalised weights; defaults are used if all sliders are zero)

| Component | Indicator | Direction |
|---|---|---|
| **E** Educational exclusion | Out-of-school children & youth ÷ school-age population | Higher = worse |
| **L** Learning deficit | Learning-Adjusted Years of School (inverted) | Fewer years = worse |
| **G** Gender disparity | Absolute female − male net enrolment gap | Larger gap = worse |
| **A** Access deficit | 100 − secondary net enrolment rate | Higher = worse |

- Each component is clipped to its 5th–95th percentile and scaled 0–100 across all countries.
- Values are the latest observed since 2012; no values are imputed.
- A country needs at least {MIN_COMPONENTS} of 4 components. Missing weights are re-scaled.
- Tiers: Critical ≥ 60 · High 40–60 · Moderate 20–40 · Low < 20.
- Sustainability / climate education is reported as a data gap, not assumed.

### Limitations

Weights are design assumptions, not estimated coefficients. The provided data ends in 2019–2020, country averages
hide sub-national inequality, and the allocation tab is illustrative only. Edustain is decision support, not a
guaranteed outcome.
"""
    return (
        map_figure,
        ui.region_bars(view),
        ui.tier_counts(view),
        ranking_chart,
        table_records(ranking_table),
        table_cols,
        f"{len(valid)} / {len(view)}",
        str(len(critical)),
        f"{high['oos_count'].sum() / 1e6:.1f}M",
        fmt(median_lays, " yrs"),
        dcc.Markdown(methodology),
    )


@app.callback(
    Output("profile-country", "children"),
    Output("profile-context", "children"),
    Output("profile-score", "children"),
    Output("profile-tier", "children"),
    Output("profile-note", "children"),
    Output("profile-indicators", "children"),
    Output("contribution-chart", "figure"),
    Output("gender-chart", "figure"),
    Output("profile-trend-chart", "figure"),
    Output("recommendations", "children"),
    Input("profile-country-select", "value"),
    Input("profile-trend", "value"),
    Input("weight-e", "value"),
    Input("weight-l", "value"),
    Input("weight-g", "value"),
    Input("weight-a", "value"),
)
def update_profile(country, indicator, e, l, g, a):
    scored = scored_data(e, l, g, a)
    row = scored[scored["country"] == country].iloc[0]
    score = row["score"]
    tier = row["tier"]
    if pd.notna(score):
        score_text = f"{score:.1f} / 100"
        tier_text = f"{tier}  ·  Rank #{int(row['rank'])} of {int(scored['score'].notna().sum())}  ·  {int(row['coverage'])}/4 components"
        tier_style = {"color": TIER_COLORS[tier]}
        missing = [COMPONENTS[key]["label"] for key in COMPONENTS if pd.isna(row[key])]
        profile_note = (
            f"Partial evidence: no recent data for {', '.join(missing)}. Remaining weights were re-scaled; treat this score with extra caution."
            if missing
            else ""
        )
        contribution = ui.contribution_bar(row)
    else:
        score_text = "Not scored"
        tier_text = f"Insufficient data · {int(row['coverage'])}/4 components observed"
        tier_style = {"color": TIER_COLORS["Insufficient data"]}
        profile_note = "At least three observed components since 2012 are required to calculate a score."
        contribution = empty_figure("Insufficient data to calculate component contributions.")

    indicators = [
        ("Out of school", fmt(row["oos_rate_pct"]), f"Primary + secondary age · {year(row, 'oos_rate_pct')}"),
        ("Learning-adjusted years", fmt(row["lays"], " yrs"), year(row, "lays")),
        ("Secondary net enrolment", fmt(row["ner_secondary"]), year(row, "ner_secondary")),
        ("Adults, no formal education", fmt(row["adult_no_formal_edu_pct"], "%", 0), year(row, "adult_no_formal_edu_pct")),
        ("Education spending", fmt(row["edu_spend_gdp_pct"], "% GDP"), f"World Bank · {year(row, 'edu_spend_gdp_pct')}"),
        ("Pupils per teacher", fmt(row["pupil_teacher_ratio_primary"], "", 0), f"Primary · {year(row, 'pupil_teacher_ratio_primary')}"),
    ]
    indicator_cards = [
        html.Div(
            [
                html.Div(label, className="indicator-label"),
                html.Div(value, className="indicator-value"),
                html.Div(note, className="indicator-note"),
            ],
            className="indicator-card",
        )
        for label, value, note in indicators
    ]
    gender = ui.gender_bars(row) or empty_figure("No sex-disaggregated data available.")
    trend = ui.trend_lines(
        timeseries,
        [row["iso3"]],
        indicator,
        TREND_INDICATORS[indicator],
        dict(zip(scored["iso3"], scored["country"])),
    )
    recs = recommend(row)
    rec_cards = [
        html.Div(
            [
                html.Div(f"{item.category} · {item.sdg}", className="rec-category"),
                html.H3(item.title, className="rec-title"),
                html.P(item.action, className="rec-action"),
                html.P(f"Evidence: {item.evidence}", className="rec-evidence"),
            ],
            className="recommendation-card",
        )
        for item in recs
        if item.category != "Data gap"
    ]
    gaps = [item.title.replace("No recent data: ", "") for item in recs if item.category == "Data gap"]
    if gaps:
        rec_cards.append(
            html.Div(
                [
                    html.Div("DATA GAP", className="rec-category"),
                    html.H3("Evidence is incomplete", className="rec-title"),
                    html.P(
                        "No recent data for " + ", ".join(gaps) + ". Edustain reports these gaps rather than assuming a problem.",
                        className="rec-action",
                    ),
                ],
                className="recommendation-card data-gap-card",
            )
        )

    return (
        country,
        f"{row['region']} · {row['income_group']}",
        score_text,
        html.Span(tier_text, style=tier_style),
        profile_note,
        indicator_cards,
        contribution,
        gender,
        trend,
        rec_cards,
    )


@app.callback(
    Output("compare-chart", "figure"),
    Output("compare-table", "data"),
    Output("compare-table", "columns"),
    Output("compare-trend-chart", "figure"),
    Output("compare-note", "children"),
    Input("compare-countries", "value"),
    Input("compare-trend", "value"),
    Input("weight-e", "value"),
    Input("weight-l", "value"),
    Input("weight-g", "value"),
    Input("weight-a", "value"),
)
def update_compare(picks, indicator, e, l, g, a):
    scored = scored_data(e, l, g, a)
    if not picks:
        return (
            empty_figure("Choose at least one country to compare."),
            [],
            [],
            empty_figure("Choose countries to compare trends."),
            "",
        )
    note = "Showing the first four selected countries." if len(picks) > 4 else ""
    picks = picks[:4]
    comparison = scored[scored["country"].isin(picks)].set_index("country").loc[picks].reset_index()
    indicators = {
        "score": "Score",
        "tier": "Tier",
        "oos_rate_pct": "Out of school %",
        "lays": "Learning-adjusted yrs",
        "ner_secondary_female": "Secondary NER F %",
        "ner_secondary_male": "Secondary NER M %",
        "ner_secondary": "Secondary NER %",
        "adult_no_formal_edu_pct": "Adults no formal edu %",
        "edu_spend_gdp_pct": "Spending % GDP",
        "pupil_teacher_ratio_primary": "Pupils per teacher",
    }
    comparison_table = comparison.set_index("country")[list(indicators)].T.reset_index()
    comparison_table = comparison_table.rename(
        columns={"index": "Indicator", **{key: value for key, value in zip(comparison_table.columns[1:], picks)}}
    )
    comparison_table["Indicator"] = comparison_table["Indicator"].map(indicators)
    columns = [{"name": name, "id": name} for name in comparison_table.columns]
    return (
        ui.compare_bars(comparison),
        table_records(comparison_table),
        columns,
        ui.trend_lines(
            timeseries,
            comparison["iso3"].tolist(),
            indicator,
            TREND_INDICATORS[indicator],
            dict(zip(scored["iso3"], scored["country"])),
        ),
        note,
    )


@app.callback(
    Output("spending-chart", "figure"),
    Output("spending-correlation", "children"),
    Output("low-outcomes-summary", "children"),
    Output("low-outcomes-table", "data"),
    Output("low-outcomes-table", "columns"),
    Input("spending-highlight", "value"),
    Input("region-filter", "value"),
    Input("income-filter", "value"),
    Input("weight-e", "value"),
    Input("weight-l", "value"),
    Input("weight-g", "value"),
    Input("weight-a", "value"),
)
def update_spending(highlights, selected_regions, selected_incomes, e, l, g, a):
    scored = filtered_data(scored_data(e, l, g, a), selected_regions, selected_incomes)
    data = scored.dropna(subset=["edu_spend_gdp_pct", "lays"])
    highlight_iso = data[data["country"].isin(highlights or [])]["iso3"].tolist()
    figure = ui.spend_vs_learning(data, highlight_iso)
    if len(data) > 5:
        correlation = data["edu_spend_gdp_pct"].corr(data["lays"])
        correlation_text = (
            f"Correlation across {len(data)} countries: r = {correlation:.2f}. Spending as a share of GDP explains "
            "only part of the variation in learning. How money is spent matters too; correlation is not causation."
        )
    else:
        correlation_text = "Not enough countries with both observations to calculate a meaningful correlation."
    low = data[(data["edu_spend_gdp_pct"] < 4) & (data["lays"] < 6)]
    labels = {
        "country": "Country",
        "region": "Region",
        "edu_spend_gdp_pct": "Spending % GDP",
        "lays": "Learning-adjusted yrs",
        "score": "Score",
    }
    low_table = low[list(labels)].rename(columns=labels).sort_values("Learning-adjusted yrs")
    return (
        figure,
        correlation_text,
        f"{len(low)} countries spend under 4% of GDP and deliver under 6 learning-adjusted years.",
        table_records(low_table),
        as_columns(low_table, {column: column for column in low_table.columns}),
    )


@app.callback(
    Output("allocation-chart", "figure"),
    Output("allocation-table", "data"),
    Output("allocation-table", "columns"),
    Output("allocation-note", "children"),
    Input("budget", "value"),
    Input("allocation-count", "value"),
    Input("allocation-method", "value"),
    Input("allocation-cap", "value"),
    Input("region-filter", "value"),
    Input("income-filter", "value"),
    Input("weight-e", "value"),
    Input("weight-l", "value"),
    Input("weight-g", "value"),
    Input("weight-a", "value"),
)
def update_allocation(budget, count, method, cap, selected_regions, selected_incomes, e, l, g, a):
    view = filtered_data(scored_data(e, l, g, a), selected_regions, selected_incomes)
    if not budget or budget <= 0:
        return empty_figure("Enter a budget greater than zero."), [], [], "Enter a valid budget to see an allocation."
    allocation = allocate(view, float(budget), int(count), method, cap / 100)
    if allocation.empty:
        return empty_figure("No eligible countries in the current filters."), [], [], "No eligible countries in the current filters."
    if method == "need_x_scale":
        note = "Weight = vulnerability score × number of out-of-school children and youth; countries without counts are excluded."
    else:
        note = "Weight = vulnerability score. Allocation is an illustration and does not model costs or absorption capacity."
    labels = {
        "country": "Country",
        "score": "Score",
        "tier": "Tier",
        "oos_count": "Out-of-school children",
        "allocation_musd": "USD M",
        "share_pct": "Share %",
        "capped": "Hit cap",
    }
    data = allocation[list(labels)].rename(columns=labels)
    return (
        ui.allocation_bars(allocation),
        table_records(data),
        as_columns(data, {column: column for column in data.columns}),
        note,
    )


@app.callback(
    Output("download-ranking", "data"),
    Input("download-ranking-button", "n_clicks"),
    State("weight-e", "value"),
    State("weight-l", "value"),
    State("weight-g", "value"),
    State("weight-a", "value"),
    State("region-filter", "value"),
    State("income-filter", "value"),
    prevent_initial_call=True,
)
def download_ranking(_, e, l, g, a, selected_regions, selected_incomes):
    scored = filtered_data(scored_data(e, l, g, a), selected_regions, selected_incomes)
    table = scored.dropna(subset=["score"]).sort_values("score", ascending=False).copy()
    table["Main driver"] = table.apply(top_driver, axis=1)
    table["Data coverage"] = table["coverage"].astype(int).astype(str) + "/4"
    columns = [
        "rank",
        "country",
        "region",
        "income_group",
        "score",
        "tier",
        "Main driver",
        "oos_rate_pct",
        "lays",
        "gender_gap_pp",
        "ner_secondary",
        "Data coverage",
    ]
    table = table[columns].rename(
        columns={
            "rank": "Rank",
            "country": "Country",
            "region": "Region",
            "income_group": "Income",
            "score": "Score",
            "tier": "Tier",
            "oos_rate_pct": "Out of school %",
            "lays": "LAYS (yrs)",
            "gender_gap_pp": "Gender gap (F−M, pp)",
            "ner_secondary": "Secondary NER %",
        }
    )
    return dcc.send_data_frame(table.to_csv, "edustain_ranking.csv", index=False)


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
