# California Healthcare Pulse

**Healthcare Utilization, Quality & Equity Analytics Warehouse** · `DuckDB SQL` · `Python` · `Statistical Modeling` · `Interactive Dashboard` · `Executive Policy Brief`

<p align="right"><a href="./README.zh.md">中文</a> · <strong>English</strong></p>

[← Back to my analytics portfolio](https://github.com/ksitcode00/portfolio-project)

**[Open Live Bilingual Dashboard](https://ksitcode00.github.io/ca-healthcare-pulse/)** · **[Download 2-Page Policy Brief (PDF)](docs/CA_Healthcare_Policy_Brief.pdf)** · **[Methodology](docs_meta/methodology.md)** · **[Data Dictionary](docs_meta/data_dictionary.md)**

---

## The 30-Second Story

- **The Problem:** Healthcare systems and public-health agencies often rank counties or hospitals using raw hospitalization or readmission rates. That approach conflates **community vulnerability** (older residents, poverty, chronic disease, Medi-Cal share) with **actual care-delivery performance**.
- **What I Built:** A reproducible, end-to-end **DuckDB SQL star-schema warehouse** integrating **10 official, de-identified California and federal datasets (`98,502` records)** from **CA HCAI**, **CMS**, and **CDC PLACES** — paired with **15/15 passing automated SQL QA & privacy-suppression checks**, **risk-adjusted statistical models**, a **2-page LaTeX Executive Policy Brief PDF**, **9 Tableau-ready CSV exports**, and an **interactive bilingual (`EN | 中文`) web dashboard**.
- **Three Headline Findings:**
  1. **Raw rankings mislead:** Age/sex adjustment flips county severity narratives (e.g., Butte drops `1,580 → 1,311` per 100k while younger, high-Medi-Cal San Bernardino rises `1,128 → 1,230`). Even after adjusting for Medi-Cal share and a composite SDOH/chronic burden index (`n = 56` unsuppressed counties), **16 counties exceed peer expectations by ≥15% (`O/E ≥ 1.15`)** and **18 outperform by ≥15% (`O/E ≤ 0.85`)**.
  2. **Safety-net readmission penalty gap:** Across **1,030 non-suppressed hospital-condition measures (250 CA hospitals, FY 2026 CMS HRRP)**, **89.6%** of evaluated hospitals had at least one penalized measure (`ERR > 1.0`). Each **+10 percentage points** in county Medi-Cal share is associated with **+0.0153 higher ERR (`p = 0.0010`)** and **1.69× higher penalty odds (`95% CI [1.33, 2.16]`, `p < 0.0001`)**. For-profit hospitals also carry **1.97× higher penalty odds (`p = 0.0001`)** than non-profits.
  3. **Post-pandemic ED acuity & reimbursement gap:** Statewide ED encounters surpassed 2019 (**`14.85M → 15.45M`, `+4.0%`**) while ED-to-inpatient admission conversion stayed elevated (**`13.51% → 14.39%`**). In California's latest historical comparable-hospital revenue-by-payer summary (`2015`), **commercial insurers paid `$48,745`/discharge vs. `$25,823` for Medi-Cal (`1.89×`)**. Across 28 counties above the median PQI-90 rate (`862.9 / 100k`), a **15% reduction** in excess preventable stays (`5,601` admissions) maps to an illustrative **`$134.6M` (Medicare proxy) – `$171.9M` (HCAI 2015 revenue benchmark)**.

![Observed vs. Expected Preventable Hospitalizations across California counties](figures/fig1_observed_vs_expected_pqi.png)

---

## Visual Highlights

| Safety-Net Payer Financial Gap | Readmission Penalties & Equity |
| :---: | :---: |
| ![Discharge volume vs net revenue share by payer](figures/fig2_payer_revenue_gap.png) | ![CMS HRRP readmission penalties by Medi-Cal quartile and ownership](figures/fig3_hrrp_safety_net_equity.png) |

![California ED recovery trajectory and top Medicare MS-DRG charges vs payments](figures/fig4_ed_trajectory_and_drg.png)

---

## Data Sources (100% Official, Public & De-Identified)

| Source | Coverage | Records | Key Warehouse Controls |
| :--- | :--- | ---: | :--- |
| **CA HCAI Preventable Hospitalizations (PQI)** | 2005–2024 (ICD-9/10) | 17,818 | Unified coding flag; `STATEWIDE` separated; 258 small-cell rows flagged |
| **CA HCAI Hospital ED Encounters by Facility** | 2012–2025 (377 facilities) | 9,114 | Pivoted to hospital-year grain; treat-and-release vs. inpatient admission |
| **CA HCAI Inpatient Expected Payer by County** | 2012–2025 (58 counties) | 7,210 | 39 small-cell & complementary suppression rows preserved |
| **CA HCAI Hospital Discharges & Net Rev. by Payer** | 2010–2015 (historical) | 22,595 | Harmonized casing (`112 → 56` counties), whitespace & double-space header |
| **CMS FY 2026 HRRP** | Jul 2021–Jun 2024 (CA) | 1,662 | Zero-padded 6-digit CCN; 98.9% join match; 963 suppressed rows flagged |
| **CMS Hospital General Information** | Oct 2026 (CA) | 378 | Star ratings, ownership groups, emergency services |
| **CMS Medicare Inpatient MS-DRG (CA)** | Latest API release | 13,302 | `$9.62B` in California Medicare payments across 410 MS-DRGs |
| **CDC PLACES County Health & SDOH** | 2022–2023 (58 counties) | 4,640 | 40 chronic-disease, access, disability, and SDOH indicators |
| **California Counties GeoJSON** | 58 counties | 58 | Simplified boundary polygons for pure-SVG interactive map |

---

## Architecture & Repository Layout

```text
ca-healthcare-pulse/
├── scripts/
│   ├── 01_ingest_public_data.py      # Downloads all 10 official datasets + SHA-256 manifest
│   ├── 02_build_warehouse.py         # Builds DuckDB star schema, runs 15 QA checks, exports Tableau CSVs
│   ├── 03_statistical_models.py      # HC3 OLS/WLS O/E model, clustered HRRP equity models, cost scenarios
│   ├── 04_build_charts_and_brief.py  # Generates 4 figures + compiles exact 2-page LaTeX Policy Brief PDF
│   ├── 05_export_dashboard_data.py   # Exports NaN-free JSON + simplified GeoJSON for GitHub Pages
│   └── run_all.py                    # Single-command full reproduction
├── sql/
│   ├── 01_staging.sql                # Reusable DuckDB norm_county() macro, ICD-9/10 harmonization, suppression
│   ├── 02_star_schema.sql            # 5 dimension tables + 7 grain-pure fact tables
│   ├── 03_analytics_marts.sql        # CTEs, LAG, rolling 3-yr avg, PERCENT_RANK, cross-source joins
│   └── 04_data_quality_checks.sql    # 15 automated QA, referential & privacy-suppression checks
├── docs/                             # Static bilingual GitHub Pages dashboard + 2-page PDF
├── brief/                            # LaTeX source & compiled CA_Healthcare_Policy_Brief.pdf
├── exports/tableau/                  # 9 clean, Tableau-ready CSV extracts
├── figures/                          # High-resolution Matplotlib charts (Civic-Clinical palette)
├── docs_meta/                        # Methodology & data dictionary
└── tests/                            # pytest (warehouse & PDF) + node --test (frontend & i18n parity)
```

---

## Quick Start (Reproduce Locally)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py

# Run verification suite
.venv/bin/pytest -v tests/
node --test tests/test_frontend.mjs
```

---

## Honest Limitations

- **Observational ecological design:** County- and hospital-level regressions capture associations, not causal treatment effects. Individual patient risk factors (frailty, primary language, discharge destination) are unavailable in public aggregate releases.
- **Coding & temporal boundaries:** CA HCAI PQI transitions from ICD-9 (2005–2015) to ICD-10 (2016–2024); multi-year trend charts intentionally start in 2016. Facility-level net revenue-by-payer ends in 2015 on CHHS Open Data; current payer mix uses 2025 county inpatient discharges.
- **Multicollinearity transparency:** County diabetes, food insecurity, and Medi-Cal share correlate at `r = 0.92–0.96`. The primary county O/E model collapses SDOH/chronic variables into a standardized index (`max VIF = 2.83` vs. `8.71` uncollapsed), and the primary HRRP equity model excludes redundant collinear controls and CMS Star Rating (to avoid circularity).
- **Small-cell privacy governance:** Government-suppressed rows are preserved as `NULL` plus boolean flags and never imputed or coerced to zero. Tiny counties (`Alpine`, `Sierra`) are excluded from county O/E regressions.
