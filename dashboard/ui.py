"""Edustain design system for Streamlit: one stylesheet plus small HTML helpers.

Tokens (docs/AUDIT.md section 6):
  ink #0F1B2D, paper #F7F8FA, surface #FDFDFE, rule #DCE0E6, muted #4A5565, brand blue #2A78D6
  Schibsted Grotesk (display), Public Sans (body), IBM Plex Mono (figures)
  Radius: 6 px surfaces and inputs, 4 px data marks. Light theme only (print and projector friendly).
"""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from scoring import COMPONENTS, TIER_COLORS

COMPONENT_COLORS = {"E": "#2a78d6", "L": "#eb6834", "G": "#1baf7a", "A": "#eda100"}
# Text-safe versions of the component colours (>= 4.5:1 on white) for inline highlighted words
COMPONENT_TEXT = {"E": "#1c5cab", "L": "#b4441b", "G": "#0f7a54", "A": "#8a5e00"}

CSS = """
<style>
:root { --ink:#0F1B2D; --paper:#F7F8FA; --surface:#FDFDFE; --rule:#DCE0E6; --muted:#4A5565; --blue:#2A78D6; }
.block-container { max-width: 1240px; padding-top: 4.75rem; padding-bottom: 3rem; }
header[data-testid="stHeader"] { background: rgba(247,248,250,0.96); border-bottom: 1px solid var(--rule); }
h1, h2, h3 { letter-spacing: -0.015em; }
h1 { font-size: 2.35rem !important; line-height: 1.12 !important; }
h2 { font-size: 1.45rem !important; margin-top: 0.4rem !important; }
h3 { font-size: 1.12rem !important; }
.eds-num, .eds-mono { font-family: "IBM Plex Mono", Consolas, monospace; font-variant-numeric: tabular-nums; }

/* brand header */
.eds-brand { display:flex; align-items:center; gap:10px; margin: 0 0 0.25rem; }
.eds-brand img { height: 30px; }

/* hero */
.eds-lede { font-size: 1.05rem; color: var(--muted); max-width: 60ch; margin: 0.25rem 0 1rem; line-height: 1.55; }
.eds-figures { display:grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 0; margin: 0.5rem 0 0.25rem;
               border-top: 1px solid var(--rule); }
.eds-figure { padding: 14px 16px 6px 0; }
.eds-figure + .eds-figure { padding-left: 16px; border-left: 1px solid var(--rule); }
.eds-figure .v { font: 600 1.55rem/1.15 "IBM Plex Mono", monospace; color: var(--ink); font-variant-numeric: tabular-nums; }
.eds-figure .l { font-size: 0.86rem; color: var(--muted); margin-top: 4px; line-height: 1.4; }

/* priority ladder: the signature, mirrors the logo */
.eds-ladder { background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 18px 20px 12px; }
.eds-ladder .cap { font-size: 0.85rem; color: var(--muted); margin-bottom: 10px; }
.eds-rung { display:grid; grid-template-columns: 26px minmax(110px, 0.9fr) 2fr 44px; align-items:center; gap: 10px;
            padding: 6px 0; }
.eds-rung .r { font: 500 0.85rem "IBM Plex Mono", monospace; color: var(--muted); }
.eds-rung .n { font-weight: 600; color: var(--ink); font-size: 0.95rem; overflow-wrap:anywhere; }
.eds-rung .b { height: 14px; border-radius: 4px; background: var(--ink); }
.eds-rung.top .b { background: var(--blue); }
.eds-rung .s { font: 500 0.9rem "IBM Plex Mono", monospace; color: var(--ink); text-align: right; }

/* tier pill: colour + text label, never colour alone */
.eds-pill { display:inline-block; padding: 1px 10px; border-radius: 999px; font-size: 0.82rem; font-weight: 600;
            border: 1.5px solid; background: var(--surface); }

/* score headline on country page */
.eds-score { font: 600 3.2rem/1 "IBM Plex Mono", monospace; color: var(--ink); font-variant-numeric: tabular-nums; }
.eds-score small { font-size: 1.1rem; color: var(--muted); font-weight: 400; }
.eds-sub { color: var(--muted); font-size: 0.95rem; }
.eds-hl { font-weight: 600; }

/* evidence lists */
.eds-dl { background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 14px 16px 6px; height: 100%; }
.eds-dl h4 { font: 650 0.95rem "Schibsted Grotesk", sans-serif; margin: 0 0 8px; color: var(--ink); }
.eds-dl .row { display:grid; grid-template-columns: 1fr auto; gap: 8px; padding: 7px 0; border-top: 1px solid #EEF0F3; }
.eds-dl .row:first-of-type { border-top: none; }
.eds-dl .k { font-size: 0.86rem; color: var(--ink); line-height: 1.35; }
.eds-dl .k span { display:block; font-size: 0.75rem; color: var(--muted); }
.eds-dl .val { font: 500 0.92rem "IBM Plex Mono", monospace; color: var(--ink); text-align: right; white-space: nowrap; }
.eds-dl .val.na { color: #8A93A2; }

/* recommendation */
.eds-rec { background: var(--surface); border: 1px solid var(--rule); border-left: 3px solid var(--blue);
           border-radius: 6px; padding: 12px 16px; margin-bottom: 12px; }
.eds-rec .t { font-weight: 650; color: var(--ink); margin-bottom: 4px; }
.eds-rec .a { font-size: 0.92rem; color: #2A3445; line-height: 1.5; }
.eds-rec .e { font-size: 0.84rem; color: var(--muted); margin-top: 8px; }
.eds-rec .meta { font-size: 0.76rem; color: var(--muted); margin-bottom: 2px; }

/* quadrant explainer grid mirrors the chart layout */
.eds-quad { display:grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.eds-quad div { background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 12px 14px; font-size: 0.88rem; color: #2A3445; line-height: 1.45; }
.eds-quad div b { display:block; color: var(--ink); margin-bottom: 2px; }
.eds-quad div.on { border-color: var(--blue); box-shadow: inset 0 0 0 1px var(--blue); }

.eds-source { font-size: 0.78rem; color: var(--muted); margin: -6px 0 18px; }
.eds-footer { margin-top: 48px; padding-top: 14px; border-top: 1px solid var(--rule); font-size: 0.8rem; color: var(--muted); }

@media (max-width: 760px) {
  .eds-figures { grid-template-columns: 1fr; }
  .eds-figure + .eds-figure { border-left: none; padding-left: 0; border-top: 1px solid var(--rule); }
  .eds-rung { grid-template-columns: 22px 1fr 1fr 40px; }
  .eds-quad { grid-template-columns: 1fr; }
  h1 { font-size: 1.8rem !important; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
"""


def inject_css() -> None:
    st.html(CSS)


def tier_pill(tier: str) -> str:
    c = TIER_COLORS.get(tier, "#9aa0a6")
    text = {"Moderate": "#8a5e00", "High": "#b4441b", "Low": "#087008"}.get(tier, c)   # AA-contrast text
    return f'<span class="eds-pill" style="color:{text};border-color:{c}">{escape(tier)}</span>'


def component_word(k: str, text: str | None = None) -> str:
    return f'<span class="eds-hl" style="color:{COMPONENT_TEXT[k]}">{escape(text or COMPONENTS[k]["label"].lower())}</span>'


def ladder(rows: pd.DataFrame, caption: str) -> str:
    rungs = []
    for i, r in enumerate(rows.itertuples(), 1):
        rungs.append(f'<div class="eds-rung{" top" if i == 1 else ""}"><div class="r">{i}</div><div class="n">{escape(r.country)}</div>'
                     f'<div><div class="b" style="width:{max(r.score, 2):.1f}%"></div></div>'
                     f'<div class="s">{r.score:.1f}</div></div>')
    return f'<div class="eds-ladder" role="list" aria-label="Top priority countries"><div class="cap">{escape(caption)}</div>{"".join(rungs)}</div>'


def figures(items: list[tuple[str, str]]) -> str:
    cells = "".join(f'<div class="eds-figure"><div class="v">{escape(v)}</div><div class="l">{escape(l)}</div></div>'
                    for v, l in items)
    return f'<div class="eds-figures">{cells}</div>'


def source(text: str) -> None:
    st.html(f'<div class="eds-source">{escape(text)}</div>')


def evidence_list(title: str, items: list[tuple[str, str, str]]) -> str:
    """items: (label, value-or-'' , detail line)."""
    rows = []
    for label, value, detail in items:
        na = " na" if value in ("", "No data") else ""
        rows.append(f'<div class="row"><div class="k">{escape(label)}<span>{escape(detail)}</span></div>'
                    f'<div class="val{na}">{escape(value or "No data")}</div></div>')
    return f'<div class="eds-dl"><h4>{escape(title)}</h4>{"".join(rows)}</div>'


def rec_card(category: str, sdg: str, title: str, action: str, evidence: str) -> str:
    return (f'<div class="eds-rec"><div class="meta">{escape(category)}, {escape(sdg)}</div>'
            f'<div class="t">{escape(title)}</div><div class="a">{escape(action)}</div>'
            f'<div class="e">Evidence: {escape(evidence)}</div></div>')


def footer(text: str) -> None:
    st.html(f'<div class="eds-footer">{escape(text)}</div>')
