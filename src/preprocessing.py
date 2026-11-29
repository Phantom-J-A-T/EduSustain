"""Load the hackathon-provided datasets, standardise them, and build analysis tables.

Core data (data/raw/provided/, from the 10alytics "Education Track" Drive folder, Our World in Data format):
    out_of_school_children.csv    out-of-school children, adolescents & youth (primary + secondary age), by sex, counts
    learning_adjusted_years.csv   Learning-Adjusted Years of School (LAYS), World Bank Human Capital Index
    gender_edu_gap.csv            net enrolment rates (primary, secondary) and tertiary gross enrolment, by sex
    basic_edu_share.csv           share of the adult population with no / some formal education (Wittgenstein / OECD)

Supplementary, verified outside sources:
    data/raw/worldbank/  (src/fetch_worldbank.py) school-age populations (to turn counts into rates); context
                         (spending, pupil-teacher ratio, GDP); latest-signal cross-checks (learning poverty,
                         lower-secondary completion); AI-era lens (youth NEET, internet use)
    data/raw/imf/        (src/fetch_imf.py) IMF AI Preparedness Index and its four sub-indices
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROVIDED = ROOT / "data" / "raw" / "provided"
WB = ROOT / "data" / "raw" / "worldbank"
IMF = ROOT / "data" / "raw" / "imf"
PROCESSED = ROOT / "data" / "processed"

# The World Bank API returns a few endonyms or awkward forms; use the common English names in the UI.
NAME_FIXES = {"Naoero": "Nauru", "Turkiye": "Türkiye", "Viet Nam": "Vietnam"}

# Only values reported in this window count as "current". Older values are ignored, not carried forward.
MIN_YEAR = 2012

# provided file -> {source column: standard indicator name}
PROVIDED_COLUMNS = {
    "out_of_school_children.csv": {
        "Out-of-school children, adolescents and youth of primary and secondary school age, male (number)": "oos_count_male",
        "Out-of-school children, adolescents and youth of primary and secondary school age, female (number)": "oos_count_female",
    },
    "learning_adjusted_years.csv": {
        "Learning-Adjusted Years of School": "lays",
    },
    "gender_edu_gap.csv": {
        "Combined total net enrolment rate, primary, female": "ner_primary_female",
        "Combined total net enrolment rate, primary, male": "ner_primary_male",
        "Combined total net enrolment rate, secondary, female": "ner_secondary_female",
        "Combined total net enrolment rate, secondary, male": "ner_secondary_male",
        "Combined gross enrolment ratio for tertiary education, female": "ger_tertiary_female",
        "Combined gross enrolment ratio for tertiary education, male": "ger_tertiary_male",
    },
    "basic_edu_share.csv": {
        "Share of population with no formal education, 1820-2020": "adult_no_formal_edu_pct",
    },
}


def load_countries() -> pd.DataFrame:
    c = pd.read_csv(WB / "countries.csv")
    c["iso3"] = c["iso3"].str.upper().str.strip()
    c["country"] = c["country"].replace(NAME_FIXES)
    return c


def load_provided_long() -> pd.DataFrame:
    """All provided files as one long table: iso3, indicator, year, value. Aggregates (OWID_*, no code) dropped."""
    frames = []
    for fname, cols in PROVIDED_COLUMNS.items():
        df = pd.read_csv(PROVIDED / fname)
        df = df[df["Code"].notna() & ~df["Code"].str.startswith("OWID", na=False)]
        long = df.melt(id_vars=["Code", "Year"], value_vars=list(cols), var_name="indicator", value_name="value")
        long["indicator"] = long["indicator"].map(cols)
        frames.append(long.rename(columns={"Code": "iso3", "Year": "year"}))
    out = pd.concat(frames, ignore_index=True).dropna(subset=["value"])
    out["iso3"] = out["iso3"].str.upper().str.strip()
    out["source"] = "provided"
    return out


def load_worldbank_long() -> pd.DataFrame:
    wb = pd.read_csv(WB / "indicators_long.csv")
    wb["iso3"] = wb["iso3"].str.upper().str.strip()
    wb["source"] = "worldbank"
    return wb


def add_derived(long: pd.DataFrame) -> pd.DataFrame:
    """Year-by-year derived indicators, computed only where every input exists for that same year."""
    wide = long.pivot_table(index=["iso3", "year"], columns="indicator", values="value")
    d = pd.DataFrame(index=wide.index)
    g = lambda c: wide[c] if c in wide else pd.Series(index=wide.index, dtype=float)  # noqa: E731

    d["oos_count"] = g("oos_count_male") + g("oos_count_female")
    # Out-of-school RATE: count / official primary + secondary school-age population, same year
    d["oos_rate_pct"] = d["oos_count"] / (g("pop_primary_age") + g("pop_secondary_age")) * 100
    # Net enrolment, both sexes (unweighted mean of female and male rates; the provided file has no total)
    d["ner_secondary"] = (g("ner_secondary_female") + g("ner_secondary_male")) / 2
    d["ner_primary"] = (g("ner_primary_female") + g("ner_primary_male")) / 2
    # Gender gaps, female minus male (negative = girls behind)
    d["gap_ner_secondary_pp"] = g("ner_secondary_female") - g("ner_secondary_male")
    d["gap_ner_primary_pp"] = g("ner_primary_female") - g("ner_primary_male")
    d["oos_female_share_pct"] = g("oos_count_female") / d["oos_count"] * 100

    derived = d.reset_index().melt(id_vars=["iso3", "year"], var_name="indicator", value_name="value").dropna()
    derived["source"] = "derived"
    return pd.concat([long, derived], ignore_index=True)


def load_imf_long() -> pd.DataFrame:
    path = IMF / "aipi_long.csv"
    if not path.exists():
        return pd.DataFrame(columns=["iso3", "indicator", "year", "value", "source"])
    imf = pd.read_csv(path)
    imf["iso3"] = imf["iso3"].str.upper().str.strip()
    imf["source"] = "imf"
    return imf


def build_timeseries() -> pd.DataFrame:
    countries = load_countries()
    long = pd.concat([load_provided_long(), load_worldbank_long(), load_imf_long()], ignore_index=True)
    long = long[long["iso3"].isin(countries["iso3"])].drop_duplicates(["iso3", "indicator", "year"])
    long = add_derived(long)
    return long.merge(countries[["iso3", "country", "region"]], on="iso3", how="inner")


def latest_values(long: pd.DataFrame, min_year: int = MIN_YEAR) -> pd.DataFrame:
    """Wide table: for each indicator, the most recent value since min_year, plus `<indicator>_year`."""
    recent = long[long["year"] >= min_year]
    idx = recent.groupby(["iso3", "indicator"])["year"].idxmax()
    latest = recent.loc[idx]
    values = latest.pivot(index="iso3", columns="indicator", values="value")
    years = latest.pivot(index="iso3", columns="indicator", values="year").add_suffix("_year")
    return values.join(years).reset_index()


def _pick(df: pd.DataFrame, primary: str, fallback: str, out: str) -> None:
    """Use `primary`, else `fallback`; record which one was used."""
    df[out] = df[primary].combine_first(df[fallback])
    df[f"{out}_year"] = df[f"{primary}_year"].combine_first(df[f"{fallback}_year"])
    df[f"{out}_basis"] = df[primary].notna().map({True: "secondary", False: "primary"}).where(df[out].notna())


def build_country_table(ts: pd.DataFrame | None = None) -> pd.DataFrame:
    ts = build_timeseries() if ts is None else ts
    wide = latest_values(ts.drop(columns=["country", "region"]))
    df = load_countries().merge(wide, on="iso3", how="left")

    # Gender gap: secondary preferred, primary as a documented fallback (basis shown in the UI).
    # Access uses secondary net enrolment ONLY: primary rates run much higher, so mixing levels would hide need.
    _pick(df, "gap_ner_secondary_pp", "gap_ner_primary_pp", "gender_gap_pp")

    # Validation: flag reports that are internally inconsistent instead of silently trusting them
    df["quality_note"] = None
    df.loc[df["oos_rate_pct"] > 100, "quality_note"] = "Out-of-school count exceeds the school-age population estimate."
    df.loc[(df["oos_rate_pct"] >= 30) & (df["ner_secondary"] >= 90), "quality_note"] = (
        "High out-of-school rate alongside near-universal net enrolment; likely a population-estimate "
        "mismatch between sources. Verify before acting.")
    return df


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    ts = build_timeseries()
    df = build_country_table(ts)
    df.to_csv(PROCESSED / "country_latest.csv", index=False)
    print(f"{len(df)} countries -> {PROCESSED / 'country_latest.csv'}")


if __name__ == "__main__":
    main()
