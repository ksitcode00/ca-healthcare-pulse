# California Healthcare Pulse

**Healthcare Utilization, Quality & Equity Analytics Warehouse (v2)** · `DuckDB SQL` · `dbt-duckdb` · `Python` · `Biostatistics` · `Interactive Dashboard` · `Policy Brief`

<p align="right"><a href="./README.zh.md">中文</a> · <strong>English</strong></p>

[← Back to my analytics portfolio](https://github.com/ksitcode00/portfolio-project)

**[Open Live Bilingual Dashboard](https://ksitcode00.github.io/ca-healthcare-pulse/)** · **[Tableau Public](https://public.tableau.com/app/profile/ka.wai.sit/viz/CaliforniaHealthcarePulse/CaliforniaHealthcarePulse)** · **[Live dbt Lineage & Docs](https://ksitcode00.github.io/ca-healthcare-pulse/dbt-docs/)** · **[Download 2-Page Policy Brief (PDF)](docs/CA_Healthcare_Policy_Brief.pdf)** · **[Methodology](docs_meta/methodology.md)** · **[Data Dictionary](docs_meta/data_dictionary.md)** · **[Tableau Bundle](exports/tableau/README.md)**

![California Healthcare Pulse live interactive bilingual dashboard](figures/dashboard_preview.png)

---

## The 30-Second Story

- **The Problem:** Healthcare systems and public-health agencies often rank counties or hospitals using raw hospitalization or readmission rates. That approach conflates **community vulnerability** (older residents, poverty, chronic disease, Medi-Cal share) with **actual care-delivery performance**.
- **What I Built (v2):** A reproducible **DuckDB SQL + `dbt-duckdb` star-schema warehouse** integrating **14 official, de-identified California and federal datasets (`117,265` records)** from **CA HCAI**, **CMS**, and **CDC PLACES** — linking **2024 hospital financials directly to FY 2026 CMS HRRP via California's official crosswalk (`100.0%` match rate)**. Validated by **18/18 SQL QA checks** and **16/16 `dbt` data tests** (which caught 6 mid-year 2024 M&A split-period hospital filings!). Delivered with an **Empirical Bayes funnel plot**, **2016–2024 longitudinal Mixed-Effects / DiD models**, a **Net-ROI policy simulator**, an **interactive business SQL query explorer**, a **live [Tableau Public dashboard](https://public.tableau.com/app/profile/ka.wai.sit/viz/CaliforniaHealthcarePulse/CaliforniaHealthcarePulse)** (+ 11 CSV extracts), a **2-page LaTeX Policy Brief PDF**, and a **100% bilingual (`EN | 中文`) web dashboard**.
- **Four Headline Findings:**
  1. **Raw rankings mislead (and small counties add noise):** Age/sex adjustment drops older Butte County (`1,580 → 1,311`/100k) while raising younger, high-Medi-Cal San Bernardino (`1,128 → 1,230`). Applying **Empirical Bayes shrinkage** across 56 unsuppressed counties (adjusting for Medi-Cal share, SDOH index, and physician density; `max VIF = 3.63`) isolates **14 counties truly elevated (`EB O/E ≥ 1.15`)** and **17 outperforming (`EB O/E ≤ 0.85`)**.
  2. **2024 financial squeeze hits high-Medi-Cal hospitals:** Across **362 comparable CA acute hospitals (HCAI 2024)**, **public payers drove `75.0%` of discharges but only `59.2%` of total net patient revenue** (commercial averaged **`2.04×`** Medi-Cal per discharge in combined inpatient + outpatient reporting). Median operating margin drops from **`+2.5%` (Q1 lowest Medi-Cal; 41% negative)** to **`−0.1%` (Q4 highest; 50% operating at a loss)**.
  3. **Hospital-level HRRP equity gap (plus SF dual-hospital proof):** Across **997 measures / 233 matched hospitals** (`89.6%` of all HRRP hospitals have ≥1 penalized measure), each **+10 pp in a *hospital's own* 2024 Medi-Cal share** raises penalty odds by **`1.22×` (`95% CI [1.09, 1.35]`, `p = 0.0004`)**. For-profit hospitals carry **`1.95×` penalty odds (`p = 0.0003`)** vs. non-profits; government/public differences are not significant once Medi-Cal share is adjusted (`OR = 1.16`, `p = 0.544`). Inside **San Francisco alone**: **UCSF Medical Center** (`29.7%` Medi-Cal, **`+4.4%` / `+$272.9M`**, avg. ERR `0.976`) vs. **Zuckerberg SF General** (`52.4%` Medi-Cal, **`−38.6%` / `−$394.3M`**, avg. ERR `1.108`, `5/5` penalized).
  4. **Longitudinal panel, ED acuity & Net-ROI planning:** Across **519 county-years (2016–2024 ICD-10)**, preventable rates stayed **`−213.8/100k` lower** in 2023–24 vs. 2016–19 (`p < 0.001`), while the DiD unwinding interaction was **null (`−35.3`, `p = 0.403`)**. Statewide ED visits surpassed 2019 (**`14.85M → 15.45M`, `+4.0%`**) with elevated admission conversion (**`13.51% → 14.39%`**). Across 28 counties above median PQI-90 (`862.9/100k`), a **15% excess reduction (`5,601` stays)** maps to **`$134.6M` gross Medicare benchmark** — explore net savings after outpatient program costs in the live Net-ROI Simulator.

---

## Analytical Figures (Generated Directly from DuckDB)

| Empirical Bayes Funnel Plot & Shrinkage | 2024 Volume vs. Revenue & Operating Margin |
| :---: | :---: |
| ![EB Funnel Plot and Raw vs EB-shrunk O/E](figures/fig1_observed_vs_expected_pqi.png) | ![2024 CA Hospital Payer Gap and Operating Margin](figures/fig2_payer_revenue_gap.png) |

| Hospital-Level HRRP Equity (2024 Medi-Cal %) | ED Recovery (2012–2025) & Medicare DRG Markups |
| :---: | :---: |
| ![CMS HRRP readmission penalties by hospital 2024 Medi-Cal quartile](figures/fig3_hrrp_safety_net_equity.png) | ![California ED recovery and top Medicare DRG charges vs payments](figures/fig4_ed_trajectory_and_drg.png) |

---

## Architecture & Data Lineage

```mermaid
flowchart LR
    subgraph SRC["14 Official Public Sources (117,265 rows)"]
        A1["CA HCAI PQI, ED, Payer & HADR 2024"]
        A2["CA Official OSHPD-CCN Crosswalk"]
        A3["CMS HRRP, Hospital Info & MS-DRG"]
        A4["CDC PLACES SDOH & CA GeoJSON"]
    end

    subgraph DUCK["DuckDB Star-Schema Warehouse"]
        B1["01_staging.sql (norm_county macro, ICD-9/10 & suppression flags)"]
        B2["02_star_schema.sql (5 dims, 8 facts, M&A split rollup)"]
        B3["03_analytics_marts.sql (CTEs, window fns, 100% HRRP match)"]
        B4["04_data_quality_checks.sql (18/18 QA PASS)"]
    end

    subgraph DBT["dbt-duckdb Layer"]
        C1["3 staging views"]
        C2["fct_county_scorecard_2024 (58 rows)"]
        C3["fct_hospital_equity_2024 (1,644 rows)"]
        C4["16/16 dbt tests PASS + Static Lineage Docs"]
    end

    subgraph OUT["Executive & BI Delivery"]
        D1["Models: EB Funnel, MixedLM/DiD & Hospital HRRP"]
        D2["Bilingual Dashboard + Net-ROI Simulator (GitHub Pages)"]
        D3["2-Page LaTeX Policy Brief PDF"]
        D4["Live Tableau Public Dashboard + .xlsx / 11 CSVs"]
    end

    A1 & A2 & A3 & A4 --> B1 --> B2 --> B3 --> B4
    B2 & B3 --> C1 --> C2 & C3 --> C4
    B3 & B4 --> D1 --> D2 & D3
    B3 --> D4
```

**[Explore the interactive dbt docs & full column-level lineage DAG →](https://ksitcode00.github.io/ca-healthcare-pulse/dbt-docs/)**

### Repository Layout

```text
ca-healthcare-pulse/
├── scripts/
│   ├── 01_ingest_public_data.py      # Downloads 14 official datasets + SHA-256 manifest + XLSX->CSV conversion
│   ├── 02_build_warehouse.py         # Builds DuckDB star schema, runs 18 QA checks, exports 11 Tableau CSVs
│   ├── 03_statistical_models.py      # EB O/E + funnel plot, 2016-24 MixedLM/DiD, hospital-level HRRP, 7-scope ROI
│   ├── 04_build_charts_and_brief.py  # Generates 4 figures + compiles exact 2-page LaTeX Policy Brief PDF
│   ├── 05_export_dashboard_data.py   # Exports NaN-free JSON, story presets & 5 pre-executed SQL playground queries
│   └── run_all.py                    # Single-command end-to-end reproduction
├── sql/                              # Modular DuckDB SQL (macro, star schema, marts, 18 QA checks)
├── dbt_project/                      # Runnable dbt-duckdb project (5 models, 16/16 passing tests)
├── docs/                             # Bilingual GitHub Pages dashboard + 2-page Policy Brief PDF
├── brief/                            # LaTeX source & compiled CA_Healthcare_Policy_Brief.pdf
├── exports/tableau/                  # 11 clean Tableau-ready CSV extracts + upload guide
├── figures/                          # High-resolution charts + live dashboard screenshot
├── docs_meta/                        # Methodology & data dictionary
└── tests/                            # pytest (warehouse/dbt/PDF) + node --test (frontend/i18n/zero-hardcode)
```

---

## Quick Start (Reproduce Locally)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py

# Run dbt-duckdb models & tests
cd dbt_project && ../.venv/bin/dbt run --profiles-dir . && ../.venv/bin/dbt test --profiles-dir . && cd ..

# Run automated verification suite
.venv/bin/pytest -v tests/
node --test tests/test_frontend.mjs
```

---

## Honest Limitations

- **Observational design:** Regressions document associations, not causal treatment effects. The 2023–24 Medi-Cal unwinding DiD interaction is null (`p = 0.403`).
- **Automated monthly refresh (quality-gated):** `.github/workflows/refresh-data.yml` runs on the 1st of each month (and on manual dispatch), rebuilding DuckDB, `dbt run`/`dbt test`, models, and JSON exports. It only commits and redeploys GitHub Pages when **all 18 SQL QA checks, 16 `dbt` tests, `pytest`, and `node --test` pass** and substantive data changed; annual files whose agency URLs rotate (e.g., `hadr-2024.xlsx`) require a yearly URL bump.
- **Revenue accounting boundary:** HCAI HADR 2024 `NETRV_*` combines inpatient + outpatient net patient revenue per payer (so per-discharge ratios are higher than 2015 inpatient-only benchmarks). Both are labeled clearly and never mixed.
- **Privacy suppression:** Small-cell suppression in HCAI PQI (`258` rows), county payer (`39` rows), and CMS HRRP (`963` rows) is strictly preserved as `NULL` + boolean flags and never coerced to zero.
