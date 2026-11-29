# Edustain

**Educational Intelligence & Resource Prioritisation**, built for the 10alytics Hackathon (Education Track).

> Which countries need educational intervention most, why, and what should decision-makers do?

Edustain turns the Education Track datasets into a transparent **Educational Vulnerability Score**. It ranks
countries, explains what drives each score, and checks how stable each rank is across 2,000 alternative weightings.
It links education need to AI-era workforce readiness and generates intervention recommendations backed by evidence,
including resource-efficiency actions (SDG 12).

## Two front ends, one engine

| | What it is | Run |
|---|---|---|
| **Web app** (`web/`) | Public landing page and the atlas: a floating pill rail, hand-built SVG charts, AI country briefs. The one to demo and deploy. | `cd web`, `npm install`, `npm run dev`, then open http://localhost:3000 |
| **Analyst workbench** (`dashboard/`) | Plotly Dash app with 7 tabs, for Python-side analysis. | `python dashboard/app.py`, then open http://127.0.0.1:8050 |

The **Python engine** (`src/`) produces every number. `python src/export_web.py` hands its output to the web app.
`npm run parity` (in `web/`) confirms the browser reproduces the Python scores to within 0.1 points.

### Deploying on Vercel

The root `vercel.json` configures two services: the Next.js web app is public at `/`, and the Dash analyst
workbench is public at `/dashboard/`. The dashboard keeps its normal `/` path when run locally and uses the
`/dashboard/` prefix on Vercel. The services currently do not call each other, so no service bindings are needed.
Set `GROQ_API_KEY` in the Vercel project environment to enable AI summaries.

## Quick start: web app

```bash
cd web
npm install
npm run dev
```

**AI summary:** put `GROQ_API_KEY=...` in the repository root `.env` (the file is git-ignored; `.env.example` shows
the format). The Country page's "Write AI summary" button asks `openai/gpt-oss-120b` on Groq for a short summary that
uses only the figures on that page. Without a key the brief still downloads, built from a template. When deploying
(for example on Vercel), set `GROQ_API_KEY` in the host's environment settings.

## Quick start: Python engine and Dash workbench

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

To refresh the outside data, rebuild the processed table and update the web app:

```bash
python src/fetch_worldbank.py
python src/fetch_imf.py
python src/preprocessing.py
python src/export_web.py
```

**Tests:** 18 pytest cases cover data integrity, scoring maths, recommendations, analytics and brief safety.

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## Data

**Core: provided by 10alytics** (`data/raw/provided/`, Education Track Drive folder, Our World in Data format)

| File | Used for |
|---|---|
| `out_of_school_children.csv` | Score **E**: out-of-school count ÷ school-age population, giving a rate |
| `learning_adjusted_years.csv` | Score **L**: Learning-Adjusted Years of School (inverted) |
| `gender_edu_gap.csv` | Score **G** (female − male net enrolment gap) and **A** (secondary net enrolment) |
| `basic_edu_share.csv` | Context: adults with no formal education, which feeds recommendations |

**Verified outside data**, each with its publisher and indicator code in `metadata/dataset_inventory.csv`:

- **World Bank** (`data/raw/worldbank/`, from `src/fetch_worldbank.py`):
  - School-age population, used as the denominator for out-of-school rates.
  - Context: education spending, pupil-teacher ratio, GDP per capita.
  - Latest signals: lower-secondary completion, learning poverty.
  - AI-era lens: youth NEET, internet use.
  - Country names, regions and income groups, which are also used to drop aggregates.
- **IMF AI Preparedness Index** and its four sub-indices (`data/raw/imf/`, from `src/fetch_imf.py`).

The score uses only the challenge dataset, so each component has one consistent definition. Outside data adds recency
and the AI lens and is never mixed into the score.

## The intelligence engine

`V = 0.30·E + 0.30·L + 0.20·G + 0.20·A`, with adjustable weights.

- Every component is a **rate**, so countries of different sizes compare fairly.
- Each component is clipped to its 5th to 95th percentile and scaled 0 to 100.
- Values are the **latest observed since 2012**, and the year is shown everywhere. **Nothing is imputed.**
- A country needs at least 3 of the 4 components to be scored. Missing weights are re-scaled, and coverage is displayed.
- Tiers: Critical 60 and above, High 40 to 60, Moderate 20 to 40, Low below 20.
- The gender gap counts in either direction (girls or boys behind), and the female and male rates are always shown.
- **Rank stability** (`src/analysis.py`): 2,000 Dirichlet-sampled weightings give each country a rank range, plus the
  share of weightings that keep it in the top 10.
- **Similar countries:** nearest neighbours on the four components, with each one's progress in secondary enrolment.
- **AI-era lens:** vulnerability against the IMF AI Preparedness Index, which finds countries facing a double deficit.
- Recommendations are rule-based, and each one cites its value and year. Sustainability education isn't measured in
  any comparable way, so it is shown as a **data gap** and never assumed.

## Structure

```
data/raw/provided/      10alytics Education Track files (core)
data/raw/worldbank/     World Bank downloads (fetch_worldbank.py)
data/raw/imf/           IMF AI Preparedness Index (fetch_imf.py)
data/processed/         country_latest.csv (one row per country)
src/
  fetch_worldbank.py    World Bank download
  fetch_imf.py          IMF AI Preparedness Index download
  preprocessing.py      standardise, drop aggregates, derive rates, latest-value table, quality flags
  scoring.py            vulnerability score, tiers, per-component contributions
  recommendations.py    rule-based, evidence-linked interventions
  analysis.py           rank robustness, similar countries, AI-era lens
  optimization.py       capped proportional budget allocation (illustrative)
  brief.py              country brief (facts, Markdown)
  export_web.py         hands engine output to the web app
  brand.py              logo and icon assets
dashboard/
  app.py                Plotly Dash workbench (7 tabs)
  components.py         Plotly charts
  assets/style.css      workbench styling
web/                    Next.js landing page and atlas; /api/brief (Groq)
tests/                  pytest suite
docs/AUDIT.md           functional, criteria, data and design audits
docs/brand/             logo sheet (open index.html)
notebooks/              exploration notebook
metadata/               dataset inventory with sources and codes
```

## Limitations

The weights are design assumptions; the rank-stability view shows how much they matter. The provided data ends in
2019 to 2020. Country averages hide sub-national inequality. The allocation tab is illustrative only. Edustain is
decision support, not a guaranteed outcome.

## Next iteration

- A drop-out risk prediction model, once there is a defined target and enough comparable history.
- Sub-national data.
- SDG 4.7.1 curriculum data.
- Costed scenarios for reusable learning materials.
