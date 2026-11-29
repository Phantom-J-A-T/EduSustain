"""Edustain: educational intelligence and resource prioritisation.

Run from the repository root:
    streamlit run dashboard/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "dashboard" / "static"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "dashboard"))

import data  # noqa: E402
import ui  # noqa: E402
import views  # noqa: E402

st.set_page_config(page_title="Edustain", page_icon=str(STATIC / "icon-64.png"), layout="wide",
                   initial_sidebar_state="collapsed")
st.logo(str(STATIC / "logo.svg"), size="large")
ui.inject_css()

pages = {
    "overview": st.Page(views.overview, title="Overview", icon=":material/public:", url_path="overview", default=True),
    "rankings": st.Page(views.rankings, title="Rankings", icon=":material/format_list_numbered:", url_path="rankings"),
    "country": st.Page(views.country, title="Country", icon=":material/flag:", url_path="country"),
    "ai": st.Page(views.ai_era, title="AI era", icon=":material/memory:", url_path="ai-era"),
    "resources": st.Page(views.resources, title="Resources", icon=":material/payments:", url_path="resources"),
    "method": st.Page(views.method, title="Method", icon=":material/menu_book:", url_path="method"),
}
views.PAGES.update(pages)

nav = st.navigation(list(pages.values()), position="top")
nav.run()

ui.footer(f"Edustain. Data: 10alytics Education Track, World Bank, IMF. Data last refreshed {data.data_refreshed()}. "
          "Decision support, not a guaranteed outcome.")
