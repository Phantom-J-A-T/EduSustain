"""Headless UI tests: every page renders without an exception, including edge cases."""
from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

HARNESS = str(Path(__file__).with_name("page_harness.py"))
PAGES = ["overview", "rankings", "country", "ai_era", "resources", "method"]


def run(page: str, country: str | None = None, weights: dict | None = None) -> AppTest:
    at = AppTest.from_file(HARNESS, default_timeout=120)
    at.query_params["page"] = page
    if country:
        at.query_params["country"] = country
    if weights is not None:
        at.session_state["weights"] = weights
    at.run()
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page):
    at = run(page)
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("iso", ["TCD", "NGA", "ZMB", "USA", "MCO"])
def test_country_page_handles_scored_partial_and_unscored(iso):
    at = run("country", country=iso)
    assert not at.exception, [e.value for e in at.exception]


def test_zero_weights_explain_themselves():
    at = run("overview", weights={"E": 0, "L": 0, "G": 0, "A": 0})
    assert not at.exception
    assert any("set to 0" in e.value for e in at.error)


def test_rankings_region_filter_with_few_countries():
    at = run("rankings")
    region = next(m for m in at.multiselect if m.label == "Region")
    region.set_value(["North America"]).run()
    assert not at.exception, [e.value for e in at.exception]
