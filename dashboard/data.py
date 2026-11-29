"""Cached data access and shared state for every page."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from analysis import ai_lens, robustness
from preprocessing import PROVIDED, WB, IMF, build_country_table, build_timeseries
from scoring import COMPONENTS, DEFAULT_WEIGHTS, compute_scores

KEYS = list(COMPONENTS)


@st.cache_data(show_spinner="Loading education data")
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    ts = build_timeseries()
    return build_country_table(ts), ts


@st.cache_data(show_spinner=False)
def scored(weights: tuple) -> pd.DataFrame:
    base, _ = load()
    return compute_scores(base, dict(zip(KEYS, weights)))


@st.cache_data(show_spinner="Testing 2,000 alternative weightings")
def robust(weights: tuple) -> pd.DataFrame:
    return robustness(scored(weights), dict(zip(KEYS, weights)))


@st.cache_data(show_spinner=False)
def lens(weights: tuple) -> tuple[pd.DataFrame, float]:
    return ai_lens(scored(weights))


def data_refreshed() -> str:
    files = [p for folder in (PROVIDED, WB, IMF) for p in Path(folder).glob("*.csv")]
    if not files:
        return "unknown"
    return datetime.fromtimestamp(max(os.path.getmtime(p) for p in files)).strftime("%d %B %Y")


# ------------------------------------------------------------------ weights (survive page switches)
def weights() -> dict:
    if "weights" not in st.session_state:
        st.session_state.weights = dict(DEFAULT_WEIGHTS)
    return st.session_state.weights


def weights_key() -> tuple:
    w = weights()
    total = sum(w.values())
    if total <= 0:
        return tuple(0.0 for _ in KEYS)
    return tuple(round(w[k] / total, 4) for k in KEYS)


def weights_valid() -> bool:
    return sum(weights().values()) > 0


def is_default_weights() -> bool:
    return weights_key() == tuple(DEFAULT_WEIGHTS[k] for k in KEYS)


# ------------------------------------------------------------------ selected country (URL + session)
def selected_iso(options: list[str], default: str) -> str:
    qp = st.query_params.get("country")
    if qp and qp.upper() in options:
        return qp.upper()
    return st.session_state.get("country", default) if st.session_state.get("country") in options else default


def set_country(iso3: str) -> None:
    st.session_state.country = iso3
    st.query_params["country"] = iso3
