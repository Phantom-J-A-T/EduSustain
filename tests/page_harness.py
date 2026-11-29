"""Runs one dashboard page by name so AppTest can exercise each page headlessly."""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "dashboard"))

import views  # noqa: E402

page = st.query_params.get("page", "overview")
views.PAGES.update({name: None for name in ["rankings", "country"]})
getattr(views, page)()
