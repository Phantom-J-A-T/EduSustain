# Edustain

**Educational Intelligence & Resource Prioritisation**, built for the 10alytics Hackathon (Education Track).

> Which countries need educational intervention most, why, and what should decision-makers do?

Edustain turns the Education Track datasets into a transparent **Educational Vulnerability Score**. It ranks
countries, explains what drives each score, and generates intervention recommendations linked to the evidence,
including resource-efficiency actions (SDG 12).

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python dashboard/app.py
```

On Windows, create and activate the environment with `python -m venv .venv` and
`.venv\Scripts\Activate.ps1` before installing requirements.

All data is committed, so the app runs offline. The world map needs internet to load its map shapes.
Open http://127.0.0.1:8050 after starting the app. After editing anything in `src/`, restart the dashboard.

To refresh the World Bank supplementary data and rebuild the processed table:

```powershell
python src/fetch_worldbank.py
python src/preprocessing.py
```

## Data

**Core: provided by 10alytics** (`data/raw/provided/`, Education Track Drive folder, Our World in Data format)

| File | Used for |
|---|---|
| `out_of_school_children.csv` | Score **E**: out-of-school count ÷ school-age population, giving a rate |
| `learning_adjusted_years.csv` | Score **L**: Learning-Adjusted Years of School (inverted) |
| `gender_edu_gap.csv` | Score **G** (female − male net enrolment gap) and **A** (secondary net enrolment) |
| `basic_edu_share.csv` | Context: adults with no formal education, which feeds recommendations |

**Supplementary: World Bank API** (`data/raw/worldbank/`, from `src/fetch_worldbank.py`)

- School-age population, primary and secondary (`SP.PRM.TOTL.IN`, `SP.SEC.TOTL.IN`). This is the denominator that turns
  out-of-school counts into comparable rates.
- Context only, not scored: education spending (% of GDP), primary pupil-teacher ratio, GDP per capita.
- Country names, regions and income groups, which are also used to drop aggregates such as "World" and "Sub-Saharan Africa".

See `metadata/dataset_inventory.csv`.

## The intelligence engine

`V = 0.30·E + 0.30·L + 0.20·G + 0.20·A`, adjustable in the sidebar.

- Every component is a **rate**, so countries of different sizes compare fairly.
- Each component is clipped to its 5th–95th percentile and scaled 0–100.
- Values are the **latest observed since 2012**, and the year is shown everywhere. **Nothing is imputed.**
- A country needs at least 3 of the 4 components to be scored. Missing weights are re-scaled, and coverage is displayed.
- Tiers: Critical ≥ 60, High 40–60, Moderate 20–40, Low < 20.
- The gender gap counts in either direction (girls or boys behind), and the female and male rates are always shown.
- Recommendations are rule-based, and each one cites its value and year. Sustainability education isn't measured in
  any comparable way, so it is shown as a **data gap** and never assumed.

## Structure

```
data/raw/provided/      10alytics Education Track files (core)
data/raw/worldbank/     World Bank supplementary downloads
data/processed/         country_latest.csv (one row per country)
src/
  fetch_worldbank.py    supplementary download
  preprocessing.py      standardise, drop aggregates, derive rates, latest-value table, quality flags
  scoring.py            vulnerability score, tiers, per-component contributions
  recommendations.py    rule-based, evidence-linked interventions
  optimization.py       capped proportional budget allocation (illustrative)
dashboard/
  app.py                Plotly Dash app (7 tabs)
  components.py         Plotly charts
notebooks/              exploration notebook (Phase 1–5 workspace setup)
metadata/               dataset inventory
```

## Dashboard tabs

Overview · Priority ranking · Country profile · Compare · Spending vs outcomes · Resource allocation · Methodology

## Limitations

The weights are design assumptions. The provided data ends in 2019–2020. Country averages hide sub-national
inequality. The allocation tab is illustrative only. Edustain is decision support, not a guaranteed outcome.

## Next iteration

- A drop-out risk prediction model, once there is a defined target and enough comparable history.
- Sub-national data.
- SDG 4.7.1 curriculum data.
- Costed scenarios for reusable learning materials.
