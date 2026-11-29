# Edustain

**Educational intelligence for the AI era.** Edustain shows education planners where to act first, explains why,
and checks that the answer holds up when the assumptions change. Built for the 10alytics Hackathon (Education Track).

![Edustain mark](docs/brand/logo.svg)

## The problem

Ministries, development partners and NGOs have to decide where scarce education money goes first, often from
spreadsheets that take weeks to assemble. Composite rankings exist, but they rarely explain themselves, rarely say how
sure they are, and say nothing about whether school leavers will be ready for a workplace that AI is changing.

## What Edustain does

| Page | What a planner gets |
|---|---|
| **Overview** | A thesis headline built from live data, the top-priority countries, a world map and a regional breakdown |
| **Rankings** | Every country's score split by driver, its **rank range across 2,000 alternative weightings**, editable weights, CSV export |
| **Country** | Score, tier, rank range, evidence with years and sources, gender split, trends, recommended actions, **similar countries that improved faster**, compare, and a **downloadable country brief** with an optional AI-written summary |
| **AI era** | Education vulnerability against the **IMF AI Preparedness Index**, showing which countries face a double deficit |
| **Resources** | Spending against learning, low-spend and low-learning countries, and an illustrative need-weighted budget split (SDG 12) |
| **Method** | Formula, sources with codes, limitations |

Each country has its own shareable URL, for example `/app/country/TCD`.

## Two front ends, one engine

| | What it is | Run |
|---|---|---|
| **Web app** (`web/`) | Public landing page and the atlas, with a floating pill rail, hand-built SVG charts and an AI country brief. This is the one to demo and deploy. | `cd web; npm install; npm run dev` (http://localhost:3000) |
| **Analyst workbench** (`dashboard/`) | The original Streamlit app, kept for Python-only analysis. | `streamlit run dashboard/app.py` |

The **Python engine** (`src/`) produces every number. `python src/export_web.py` hands its output to the web app,
and `npm run parity` (in `web/`) confirms the browser reproduces the Python scores to within 0.1 points.

## Quick start (web app)

```powershell
cd web
npm install
npm run dev
```

**AI summary:** put `GROQ_API_KEY=...` in the repository root `.env`. The file is git-ignored, and
`.env.example` shows the format. The Country page's "Write AI summary" button then asks `openai/gpt-oss-120b` on Groq
for a short summary that uses only the figures on that page. Without a key, the brief still downloads, written from
a template. When deploying (Vercel, for example), set `GROQ_API_KEY` in the host's environment settings.

## Quick start (Python engine and workbench)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run dashboard/app.py
```

**Refresh the outside data** (needs internet, about 1 minute), then hand it to the web app:

```powershell
python src/fetch_worldbank.py
python src/fetch_imf.py
python src/preprocessing.py
python src/export_web.py
```

**Tests** (31: data integrity, scoring maths, analytics, brief safety, and every page rendering headlessly):

```powershell
pip install -r requirements-dev.txt
python -m pytest -q
```

## The score

`Score = 0.30 x Exclusion + 0.30 x Learning + 0.20 x Gender gap + 0.20 x Access` (adjustable in the app)

| Component | Measure | Source |
|---|---|---|
| Exclusion | Out-of-school children and youth ÷ school-age population | Challenge dataset + World Bank `SP.PRM.TOTL.IN`, `SP.SEC.TOTL.IN` |
| Learning | Learning-adjusted years of school, reversed | Challenge dataset |
| Gender gap | Absolute gap between girls' and boys' secondary net enrolment | Challenge dataset |
| Access | 100 − secondary net enrolment | Challenge dataset |

- Every component is a rate, clipped to the 5th to 95th percentile and scaled 0 to 100.
- Values are the latest reported since 2012, always shown with their year. Nothing is imputed.
- A country needs at least 3 of the 4 components to be scored. Missing components are dropped and the remaining
  weights re-scaled.
- Tiers: Critical ≥ 60, High 40 to 60, Moderate 20 to 40, Low < 20.
- **Rank stability:** 2,000 Dirichlet-sampled weightings around the current weights give each country a rank range,
  and the share of weightings that put it in the top 10.
- **Similar countries:** nearest neighbours on the four components, with each neighbour's progress in secondary
  enrolment since 2010.
- **AI-era lens:** vulnerability ≥ 40 against the median IMF AI Preparedness Index gives four groups (double deficit,
  education first, digital first, positioned).

## Data

The vulnerability score uses only the **10alytics challenge dataset**, so each component has one consistent
definition. Verified outside data, with publisher and indicator code in `metadata/dataset_inventory.csv`, is used in
three ways:
- as the denominator that turns out-of-school counts into rates;
- as **latest signals**, shown beside the 2019 to 2020 challenge data and never mixed into the score;
- for the AI-era lens: IMF AI Preparedness Index, youth NEET, internet use.

## Structure

```
data/raw/provided/     10alytics challenge files
data/raw/worldbank/    World Bank indicators (fetch_worldbank.py)
data/raw/imf/          IMF AI Preparedness Index (fetch_imf.py)
src/                   preprocessing, scoring, recommendations, analysis, optimization, brief, brand
web/                   Next.js landing page + atlas (the demo), /api/brief (Groq)
dashboard/             Streamlit analyst workbench: app.py (navigation), views.py (pages), components.py (charts), ui.py (design system), data.py (cache + state)
dashboard/static/      logo, mark, icons
tests/                 pytest suite + headless page harness
docs/AUDIT.md          functional, criteria, data and design audit
docs/brand/            logo sheet (open index.html)
notebooks/             exploration notebook
```

## Limitations

- The weights are design assumptions. The rank-stability view shows how much they matter.
- The challenge data ends in 2019 to 2020.
- National averages hide differences between regions, income groups and schools.
- Sustainability education isn't measured in any comparable way, so it is reported as a data gap.
- Edustain is decision support, not a guaranteed outcome.
