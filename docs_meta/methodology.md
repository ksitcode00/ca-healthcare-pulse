# Methodology (v2) — California Healthcare Pulse

## 1. Data Integration, Crosswalk & Governance
- **14 official public sources (`117,265` records):** CA HCAI (`PQI`, `ED`, `County Expected Payer`, `HADR 2024`, `2010–2015 Payer Revenue`, `ELMS-ASPEN-OSHPD Crosswalk`, `Provider Supply`, `Physician Retirement`), CMS (`FY 2026 HRRP`, `Hospital General Info`, `Medicare MS-DRG`), CDC PLACES, and California 58-county GeoJSON.
- **Mid-year M&A split-filing rollup:** `dbt test` flagged 6 `oshpd_id` values with two CY 2024 filings (UCI Health's 4 acquisitions from Tenet, UCLA West Valley acquisition, and Kentfield split period). `fact_hospital_financial_2024` sums flow metrics (`dis_*`, `netrv_*`, `net_from_operations`, `er_visits_2024`) and retains latest-period attributes (`facility_name`, `ownership_type`, `staffed_beds`, `ccn`).
- **Official `OSHPD_ID ↔ CCN` crosswalk:** Prioritizes `HADR_2024` exact acute reporting links, backfilled by the Oct 2024 `ELMS-ASPEN-OSHPD` crosswalk, achieving **100.0% match (`277/277`)** on California CMS HRRP hospitals.
- **Privacy suppression & coding boundary:** Small-cell suppression in HCAI PQI (`258` rows), county payer (`39` rows), and CMS HRRP (`963` rows) is strictly preserved as `NULL` + boolean flags. ICD-10 trends start in 2016.

## 2. Statistical Models
- **Model 1A — 2024 County O/E + Empirical Bayes Shrinkage & Funnel Plot:** HC3 OLS/WLS on `n = 56` unsuppressed counties adjusting for `medi_cal_share_pct`, standardized 4-item `sdoh_chronic_index`, and `physician_per_100k` (`max VIF = 3.63`). Method-of-moments Empirical Bayes shrinkage operates on `log(O/E)` using overdispersion-scaled Poisson sampling variance so tiny rural counties shrink toward `1.0`.
- **Model 1B — 2016–2024 Longitudinal Panel (`n = 519` county-years):** Random-intercept linear mixed-effects (`MixedLM`) plus county-clustered full-rank Difference-in-Differences (`DiD`) comparing pre-COVID high vs. low Medi-Cal counties across `2016–2019`, `2020–2022`, and `2023–2024`.
- **Model 2 — Hospital-Level HRRP Equity:** Hospital-clustered OLS and logistic regression (`n = 997` measures / `233` matched acute hospitals) using each hospital's **own 2024 HCAI Medi-Cal discharge share**, ownership group, and condition FE (excluding CMS Star Rating to prevent circularity).
- **Model 3 — 7-Scope Net-ROI Simulator:** Estimates excess preventable stays above the CA county median (`862.9 / 100k`) for 7 selectable scopes, comparing gross Medicare payment proxy (`$24,038/stay`) against user-set outpatient intervention costs.

## 3. Accounting Note & Limitations
- HCAI `HADR 2024` `NETRV_*` combines inpatient and outpatient net patient revenue per payer (distinct from the 2015 inpatient-only historical table).
- Observational ecological/facility regressions establish associations, not causal treatment effects.
