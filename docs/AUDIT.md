# Edustain audit

## Final rubric audit: product and pitch deck (29 Nov 2026)

This audit covers the working tree on `edustain-shell` after the SDG 12 lens and the deck redesign. It is scored against the 10alytics rubric. The scores are our own honest estimate, not a guarantee.

### Scores against the rubric

| Criterion (weight) | Score | Evidence | Remaining gap |
|---|---|---|---|
| Problem relevance (20%) | 8/10 | The case study asks about learning quality, retention, gender parity and SDG 12 resource waste, and each has its own measure in the product. The AI-era lens sets each country's need against the IMF AI Preparedness Index (46 countries in the double deficit). The users are named: ministry planners, development partners and NGOs. The deck states the workplace change: weeks of spreadsheet work become minutes, and an AI model drafts the brief from sourced figures only. | There is no quote or interview from a real planner. A single line from a ministry or NGO contact would strengthen "understanding of target users". |
| Innovation (20%) | 8/10 | Beyond a plain index, Edustain adds: a ranking tested under 2,000 alternative weightings, peers that improved faster, a live what-if, a waste measure (pupil-years lost = expected minus learning-adjusted years, times pupils), and the AI-era overlap. | The recommendations are rules, not learned from outcomes. Drop-out prediction is a next step, not built. |
| Technical implementation (20%) | 9/10 | The prototype works with real data: 217 countries, 158 scored and 168 on the SDG 12 lens. All 19 Python tests pass. The web engine matches the Python engine to within 0.1 points. Typecheck and lint are clean. Missing data shows as a gap and is never filled. The Groq summary may only use the figures it is given. | ND-GAIN climate data could not be downloaded (HTTP 403), so it is not used yet. |
| Impact and scalability (20%) | 7/10 | Impact is put in numbers: 47.4M children out of school in Critical countries, and 474M pupil-years a year without learning. One command refreshes every source, and the method works at district level once the data exists. | No public deployment link yet. There is no cost-per-learner figure, and no named pilot partner. |
| UX and product design (10%) | 8/10 | The app has its own design system (sage, forest and coral, pill rail), deep links, search, a what-if tool, and a brief you can download. It has been checked at 390, 768 and 1440px. | Overview and landing pages don't link to the SDG 12 lens yet. |
| Presentation (10%) | 8/10 | 10 slides. Each one has a claim as its headline and one piece of evidence: a chart from the data or a real product screenshot. Every slide has a source line and speaker notes with timings, about 4.5 minutes in total. | Team names and the public link are still placeholders. |

Weighted estimate: **about 8.0 / 10**, up from about 5.3 before the redesign.

### Deck audit: AI tells and design practice

**Benchmarks**
- YC's advice on pitch decks (Kevin Hale): slides should be legible, simple and obvious, with one idea per slide, the takeaway stated outright, and no diagram mazes or animation.
- The assertion-evidence model: a full-sentence claim as the headline, with visual evidence under it instead of bullets.

**Detector.** `ai_tell_check.py` scores signals that readers and AI-text classifiers link to machine-made decks:
- lexical and rhetorical: buzzwords, not-just-but framing, dashes, slogan titles, rhetorical questions;
- structural: card grids, pastel big-number tiles, pill rows, numbered step cards with arrows, motion on every slide, over 110 words on a slide, label headlines, headlines all the same length.

| | Before | After |
|---|---|---|
| Total risk (pass is under 25, with no slide over 8) | 42, **FAIL** | 0, **PASS** |
| Worst slide | 6 | 0 |
| Slides | 11 | 10 |
| Card grids, tiles and pills | 9 slides | none |
| Arrival animations | every slide | none |
| Product screenshots | 0 | 2 (cover, country page) |
| Charts drawn from the data | 4 bar sets | dumbbell, dot plot, rank bands, bars, scatter of 134 countries |

**Self-review.** The detector was written by the same agent that redesigned the deck, so passing it is necessary but not enough. Each slide was also rendered and checked by eye. Nothing sits below the footer line at y 920. Chart labels that were clipped have been fixed. The deck uses three layouts that a template would not produce: a full-bleed screenshot on the cover, an annotated screenshot, and a scatter with a shaded quadrant.

### Before submitting
1. Deploy the web app (for example on Vercel, with `GROQ_API_KEY` set as an environment variable) and put the link on the closing slide.
2. Fill in the team names and roles on the closing slide.
3. Link the SDG 12 lens from Overview and the landing page.
4. Get one line from a planner or NGO contact, if possible, for the users slide.
5. Commit and push the SDG 12 work, which is not committed yet.

---

## Pre-redesign audit

This audit was done on 29 Nov 2026, before any design changes, against the build on `edustain-shell` at commit `9f130f9`.

**Method**
- Headless functional tests with Streamlit `AppTest` (10 edge cases).
- A design-system review using three skills:
  - frontend-design (studio-level distinctiveness)
  - design-taste-frontend (anti-slop, AI tells)
  - ui-ux-pro-max (99 UX rules, WCAG)
- A data audit.
- A comparison with 4 reference products.
- Scoring against the 10alytics judging criteria.

## 1. Judging criteria: where we stand

| Criterion (weight) | Before | Main gap | Action |
|---|---|---|---|
| Problem relevance (20%) | 6/10 | Nothing links us to **AI-driven workplace transformation**. Target users are never named in the product. | Add an "AI-era readiness" lens: IMF AI Preparedness Index, youth NEET and internet use against education vulnerability. Name the users (ministry planners, development partners, NGOs) and the job they need done. |
| Innovation (20%) | 5/10 | A weighted index alone is standard practice, like the HCI and SDG 4 scorecards. | Add 3 things a scorecard doesn't have: (1) rank robustness over 2,000 random weightings, (2) "countries like you that improved" peer learning (nearest neighbours plus trend), (3) a generated country brief, AI-written when a key is set and template-based otherwise. |
| Technical implementation (20%) | 6/10 | The app works, but has no tests or uncertainty, and gives no visible sign of where AI or ML is used. | Add pytest coverage of scoring and preprocessing, Monte Carlo robustness, kNN peers, and validation flags. All outside data is listed by source and code. |
| Impact & scalability (20%) | 5/10 | Impact is never quantified, and scaling isn't explained. | Put the real count in the headline: children and youth out of school in priority countries. Pipeline: one command refreshes all sources, and the same method works at sub-national level. |
| UX & product design (10%) | 4/10 | Generic Streamlit look, emoji navigation, 7 tabs of equal weight with no journey, jargon (NER, LAYS) unexplained. | Top navigation with 6 destinations, a clear Overview → Country → Brief journey, deep links, plain-language labels. |
| Presentation (10%) | 5/10 | No brand mark or thesis headline, and the demo path isn't obvious. | Logo, a thesis headline built from live numbers, and a one-click country brief for the pitch. |

## 2. Functional and operability audit

All 10 headless scenarios ran without an exception: default load, all weights 0, a single weight, a region with 2 scored countries, high-income filter, unscored country (Nigeria), partly-scored country (Zambia), empty compare, 30-country allocation with a 10% cap, and score-only allocation.

Issues found:

| # | Severity | Issue | Fix |
|---|---|---|---|
| F1 | High | With all weights at 0, every country shows "Insufficient data… only 3/4 components", which is false. | Detect zero total weight and say "Set at least one weight above 0". |
| F2 | High | No deep links: a country view or weighting can't be shared by URL, which hurts the pitch and public engagement. | `st.navigation` pages plus `?country=ISO3` query parameter. |
| F3 | Medium | The weights sidebar shows on every tab but only matters to scoring. Filters live in the sidebar, away from the charts they affect. | Move weights into the ranking view (with robustness shown next to them). Put filters directly above the charts. |
| F4 | Medium | The selected country is lost when switching tabs. | Keep it in session state and the URL. |
| F5 | Medium | The world map loads its shapes from the Plotly CDN, so it fails offline. | Note it in the README, and keep the ranking usable without the map. |
| F6 | Low | Plotly's mouse-wheel zoom hijacks scrolling on every chart except the map. | Turn off scroll zoom everywhere. Hide the mode bar. |
| F7 | Low | No country brief or export apart from the ranking CSV. | Country brief download (Markdown) plus CSV. |
| F8 | Low | Running the whole pipeline takes about 1.5 s per rerun. | Cache the scored table per weight vector. |

## 3. Data audit

- **Core** (provided, 4 files): the data is solid, but **the most recent year is 2019 for out-of-school and 2020 for LAYS.** Nigeria and Kenya are missing from the out-of-school and enrolment files, so neither can be scored.
- Phantom's bugs (wrong World Bank code, female-only count, filling gaps with 50) were already fixed in `9f130f9`.
- **Outside data is now allowed.** It's used where it adds something we can measure (recency, coverage, or the AI-workforce lens), always with a source code and a link:

| Indicator | Source and code | Coverage checked |
|---|---|---|
| AI Preparedness Index + 4 sub-indices | IMF DataMapper `AI_PI`, `DI`, `HCLMP`, `IEI`, `RE` (Cazzaniga et al., 2024) | 178 countries, 2023 |
| Youth not in education, employment or training (NEET) | World Bank `SL.UEM.NEET.ZS` (ILO) | 2015 to 2024 |
| Individuals using the internet | World Bank `IT.NET.USER.ZS` (ITU) | 2015 to 2024 |
| Learning poverty | World Bank `SE.LPV.PRIM` (UIS / World Bank) | about 110 countries |
| Lower-secondary completion, total and by sex | World Bank `SE.SEC.CMPT.LO.ZS` / `.FE.ZS` / `.MA.ZS` (UIS) | 185 countries, to 2024 |
| School-age population, primary and secondary | World Bank `SP.PRM.TOTL.IN`, `SP.SEC.TOTL.IN` (UIS) | already in use |

**Decision:** the vulnerability score stays on the provided challenge dataset, so each component has one consistent definition. Outside data is used in two ways. It powers the new AI-era lens. It also appears as a **"latest signal"** next to each provided value, so planners can see the 2019 picture beside the most recent official figure.

## 4. Design-system audit (current state)

Extracted tokens:
- Light theme only.
- Default Streamlit font (Source Sans).
- Primary `#2a78d6`.
- Status palette for tiers.
- Categorical slots 1 to 4 for components.
- 4 px radius on bars and 10 px on cards: two radius values with no rule tying them together.

| AI tell or standards breach | Where | Count | Verdict |
|---|---|---|---|
| Emoji used as icons | Tab labels, page icon, sidebar title | 9 | Remove. Use Material Symbols via `:material/…:`. |
| Em and en dashes in UI copy | app.py, components.py, recommendations.py | 30 | Remove all of them. |
| Middle-dot (`·`) separators | Metadata strips | 6 | Ration to at most 1 per line. |
| Five equal "big number, small label" KPI tiles | Overview | 1 row | Replace with a thesis headline built from live numbers, plus 3 supporting figures. |
| Default Streamlit chrome | Deploy button, hamburger menu, sidebar | Always visible | Set `toolbarMode=minimal`, use top navigation, hide the sidebar. |
| Default font | Everywhere | n/a | Custom type: Schibsted Grotesk for display, Public Sans for body, IBM Plex Mono for figures. |
| No brand mark | Header | n/a | Logo (section 6). |
| Jargon without explanation | "NER", "LAYS", "pp" | 12+ | Spell terms out on first use, and use tooltips. |
| Seven tabs of equal weight | Navigation | 7 | 6 destinations in a logical order. |
| Rotated axis labels | Female vs male chart | 1 | Use horizontal grouped bars. |
| Chart titles that are labels, not statements | Most charts | 9 | Make titles statements, OWID-style, with the source under each chart. |
| Decorative dot in the tier pill | Country profile | 1 | Keep: it shows real state and comes with a text label. |

Accessibility:
- Focus states use Streamlit defaults (fine).
- Colour is never the only signal: tiers always carry text.
- Contrast: body `#52514e` on `#fcfcfb` is 7.6:1, which passes.
- Small metric labels get truncated at 1440 px, which fails `truncation-strategy`.

## 5. Product research: what similar products do well

| Product | Lesson | How we apply it |
|---|---|---|
| **UNESCO GEM SCOPE** (education-progress.org) | Each dimension (access, quality, learning, equity, finance) has its own colour, and that colour also highlights the word inside narrative sentences. | Colour-code our 4 components the same way across charts and narrative text. |
| **Our World in Data Grapher** | Chart titles are statements. Each chart has a definition line, a source and licence footer, a "No data" swatch in the legend, and "What you should know about this indicator" notes. | Statement titles, a source line under every chart, "No data" in the map legend, plain-language indicator notes in Method. |
| **UNICEF Data** | Real people and a "Last update" stamp, so the data feels accountable. | A data-vintage stamp on every value, and a "Data last refreshed" line in the footer. |
| **IMF AI Preparedness Index** | Links digital infrastructure, human capital and regulation to AI exposure. | Our AI-era lens: education vulnerability against AI preparedness, to find countries facing both problems at once. |
| HCI / SDG 4 scorecards | A single composite score with ranks, which invites the question "how sure are you?" | We answer that with rank ranges across 2,000 weightings. |

## 6. Design direction (decided after this audit)

**Design read:** a decision-support data product for ministry planners and development partners, with a trust-first, editorial-data style that leans toward a publication-grade chart system (OWID / SCOPE) rather than a BI dashboard.

**Dials:** variance 4, motion 2, density 6.

**Palette** (cool neutrals, one brand blue; the validated data palette stays as it is):
- Ink `#0F1B2D`
- Paper `#F7F8FA`
- Surface `#FDFDFE`
- Rule `#E3E6EB`
- Brand and interactive blue `#2A78D6`
- Muted text `#4A5565`

**Type:**
- Schibsted Grotesk for display (a news-publisher grotesk, with restraint).
- Public Sans for body (USWDS, trust-first).
- IBM Plex Mono for tabular figures.

**Signature element:** the *priority ladder*. The logo is a capital E drawn as sorted horizontal bars, and the Overview hero shows the live top-5 priority bars in the same form. The brand mark is the product's main output.

**Shape rule:** 6 px on surfaces and inputs, 4 px on data marks. Nothing else.

**Theme:** light only, deliberately. It's a print and projector-friendly policy tool, and the charts are validated for the light surface.

## 7. After the redesign: re-check

These figures were measured on the redesigned build.

| Check | Result |
|---|---|
| Automated tests | 31 pass: data integrity, scoring maths, recommendations, analytics, brief safety, and all 6 pages plus edge cases rendered headlessly |
| F1 (all weights at 0) | Fixed. Every page now says "set at least one weight above 0" |
| F2 / F4 (deep links, state) | Fixed. `/country?country=ISO3` deep links work, and weights carry across pages |
| F3 (weights far from charts) | Fixed. Weights sit on the Rankings page, next to the rank-stability view |
| F6 (scroll hijack) | Fixed. Scroll zoom and the mode bar are off on every chart |
| F7 (no brief) | Fixed. Markdown country brief, with an optional summary from Claude grounded in the page's figures |
| Emoji in UI | 9 before, 0 now. Icons are Material Symbols |
| Em and en dashes in UI copy | 30 before, 0 now |
| Middle-dot separators | 6 before, 0 now |
| Brand | Priority-ladder mark, 4 variants, legible at 16 px (`docs/brand/index.html`) |
| Type | Schibsted Grotesk, Public Sans and IBM Plex Mono through the Streamlit theme |
| Chart titles | Statements built from live data, with a source line under every chart |
| Outside data | 13 indicators from the World Bank and IMF, each with a code and URL (`metadata/dataset_inventory.csv`) |

### Criteria after the redesign (team's own estimate)

| Criterion | Before | After | Why |
|---|---|---|---|
| Problem relevance | 6 | 8 | Named users, plus an AI-era lens tied to the IMF AI Preparedness Index and youth NEET |
| Innovation | 5 | 8 | Rank ranges across 2,000 weightings, "learn from" peers, AI-era quadrant, evidence-grounded AI brief |
| Technical | 6 | 8 | Tests, Monte Carlo sensitivity, kNN peers, validation flags, sourced outside data |
| Impact & scalability | 5 | 7 | Headline impact count (47.4M children and youth out of school in Critical countries), one-command refresh |
| UX & product design | 4 | 8 | Six-page journey, deep links, plain-language labels, consistent design system |
| Presentation | 5 | 8 | Logo, thesis headline, one-click brief for the demo |

### Still open

- A public deployment for the public-engagement vote, for example Streamlit Community Cloud. It needs the team's account.
- A pitch deck and a rehearsed 2-minute demo.
- Sub-national data, which would be the strongest next step for impact.

## 8. Second redesign: web app and landing page

The team judged the Streamlit look too dated. Research was done in the browser pane on Dribbble ("analytics dashboard
floating sidebar", "world map dashboard"), Awwwards (Data Visualization, including Gladeye SOTD) and Cosmos
("dashboard ui"). The common thread in the strongest work:
- a floating pill navigation rail;
- soft sage or grey canvases with white floating cards and 24 to 28 px radii;
- pastel-tinted stat tiles;
- one bold warm accent against a deep forest or ink base;
- product UI presented as the hero, not stock imagery.

| Decision | Choice and why |
|---|---|
| Stack | Next.js 16 + Tailwind 4 + Motion + hand-built SVG charts. Streamlit cannot do floating rails, custom type scales or a real landing page. The Python engine still produces every number, and a parity check holds the two to within 0.1 points. |
| Palette | Sage canvas `#EEF1EC`, forest ink `#12302A` (brand and actions), signal coral `#EE5D36` (priority only), pastel tints. The generic blue is gone. |
| Data colours | Teal `#008F8C`, coral `#EE5D36`, violet `#7059DD`, ochre `#C28A00`. They pass the dataviz validator (adjacent colour-blind ΔE ≥ 10). The one contrast warning, ochre, is covered by legends and labels. |
| Map | A sequential "ember" ramp for need, with hatching for not-scored countries (the OWID lesson) |
| Type | Geist for display (tight tracking) and Geist Mono for figures |
| Navigation | A floating pill rail modelled on the reference: icon buttons, tinted active state, tooltips, and separate circles for the brief and home. It becomes a bottom bar on phones. |
| Landing | Split hero with the live priority ladder and floating data tiles; an interactive map; a bento of four real components (rank stability, peers, brief, AI quadrant); sources; a closing call to action |
| Logo | Same geometry. Recoloured to forest ink, with the coral top bar marking the priority. |
| AI summary | Groq `openai/gpt-oss-120b` through a server route. The key stays in the git-ignored `.env`. The prompt bans invented figures and targets, and enforces a 120-word limit. |

**Checks:**
- `next build` passes, producing 229 static pages.
- ESLint and TypeScript are clean.
- The parity check passes (max difference 0.1).
- All 31 Python tests pass.
- A live Groq summary was tested on Chad: 3 paragraphs of about 140 words, figures with years, the correct out-of-school definition.

## 9. Merge with the Dash workbench

Phantom replaced the Streamlit dashboard with a Plotly Dash workbench on `main`. The team kept his version:
- `dashboard/` is his Dash app.
- The redesigned Streamlit files and their 13 headless page tests were removed.

The Dash app was checked against the updated engine: all 7 tabs render, with no server or browser errors. The Python
suite now has 18 tests. The web app's own checks are the production build, lint, type checks and the score parity check.

## 10. Functionality, UX-flow and layout audit (pre-submission)

Feedback from the team: the app "felt like it had zero functionality". The audit was a walk through every page in the
browser, an interactive-element inventory, and an automated overflow scan at 1024, 768 and 390 px.

### Why it felt static

| # | Finding | Fix |
|---|---|---|
| U1 | No way to find a specific country except a 217-item dropdown | Country search (combobox) in the app bar and the landing hero. Press `/` from anywhere; arrow keys and Enter work. |
| U2 | Controls hidden behind unlabelled rail icons; weights only reachable from an icon | Labelled **Weights** and **Compare** buttons in the app bar; "Change the weights" links on Overview and Rankings; custom-weights badge |
| U3 | Nothing visibly responded to input; numbers and bars jumped | Animated numbers, the ranked list reorders with a layout animation when weights change, bars rescale from the left, the rail indicator slides, page transitions, staggered entrances, press feedback |
| U4 | No compare view (the Streamlit and Dash versions had one) | `/app/compare?c=TCD,NER,GHA`: up to 4 countries, score cards, drivers, evidence table, trend overlay, shareable URL |
| U5 | No decision tool, only reading | **What-if simulator** on every scored country: 4 levers recompute the score, tier and rank with the Python normalisation (parity-checked), plus a ranking of which lever moves the score most |
| U6 | Overview offered no next step | Four action tiles: download the top brief, test a what-if, compare the top 3, change the weights |

### Accessibility and layout

| # | Finding | Fix |
|---|---|---|
| A1 | Priority-ladder buttons had no accessible name | `aria-label` with country, rank and score |
| A2 | Country page overflowed at 768 px (+31 px) and 390 px (+289 px) | Charts start at 320 px, cards are `min-w-0`, charts clip horizontally only |
| A3 | Resources overflowed at 1024 px (+47 px) | Same fix |
| A4 | Landing tile pushed past the edge at 1024 px | Positioned inside the grid below xl |
| A5 | Mobile bottom bar overflowed with 9 buttons | Weights moved to the app bar on phones |
| A6 | Weights panel covered content and only closed with its X | Closes on Escape or an outside click |
| A7 | What-if levers showed "0.0" for extreme countries | Explained in place: the country is beyond the 95th-percentile cap, so a larger push is needed |

The overflow scan was re-run after the fixes: no overflow at 1024, 768 or 390 px on any page.

### Motion system

Built to the animate skill:
- strong ease-out `cubic-bezier(0.23, 1, 0.32, 1)` for entrances and ease-in-out for on-screen moves;
- UI motion between 140 and 300 ms;
- transform and opacity only;
- hover motion gated to fine pointers;
- reduced motion keeps the fades and drops all movement.

The country search does not animate, because it is opened from the keyboard many times a session.

### Checks after the fixes

- The production build passes, generating 230 static pages.
- TypeScript and ESLint are clean.
- Both parity checks pass (scores and what-if).
- All 18 Python tests pass.
