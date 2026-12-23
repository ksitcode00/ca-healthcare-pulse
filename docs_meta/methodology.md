# Methodology — California Healthcare Pulse

## 1. Analytical Philosophy & Grain Discipline
Each source dataset enters the DuckDB warehouse at a distinct native grain. Joining raw tables directly before harmonizing keys or separating aggregate rows silently multiplies denominators. To prevent that:

1. **County name normalization (`norm_county()` macro):** Standardizes casing, collapses repeated spaces, and removes trailing `"County"` suffixes across all 10 sources (e.g., harmonizing 112 casing variants in historical HCAI payer files down to the canonical 56 reporting counties).
2. **Aggregate isolation:** `STATEWIDE`, `UNKNOWN`, and `OUT OF STATE/HOMELESS` rows are separated from the 58-county tables before aggregation so statewide sums are never double-counted.
3. **Identifier preservation:** CMS Certification Numbers (`CCN` / `Facility ID`) are zero-padded to 6-character strings (`LPAD(..., 6, '0')`), preserving leading zeros for California facilities (`05xxxx`).
4. **ICD-9 vs. ICD-10 coding boundary:** CA HCAI PQI switches coding systems between 2015 (ICD-9) and 2016 (ICD-10). Both eras are preserved in `fact_county_pqi` with an explicit `coding_system` flag, and multi-year trend marts begin in 2016 to avoid artificial step changes.
5. **Privacy suppression governance:** Small-cell and complementary suppressed records (`AnnotationCode` 1/2 in HCAI; `"Too Few to Report"` / `"N/A"` in CMS HRRP) are stored as `NULL` with boolean flags (`is_suppressed = TRUE`), never coerced to zero or imputed.

## 2. Statistical Models

### Model 1: County Risk-Adjusted Preventable Hospitalizations (O/E Ratio)
- **Unit of analysis:** `n = 56` unsuppressed California counties (`Alpine` and `Sierra` excluded due to small-cell suppression) for 2024 ICD-10 **PQI-90** (Overall Composite, already age/sex risk-adjusted by CA HCAI).
- **Collinearity handling:** Uncollapsed predictors (`diabetes_pct`, `uninsured_pct`, `food_insecurity_pct`, `medi_cal_share_pct`) exhibited `max VIF = 8.71`. We collapse the four CDC PLACES chronic/SDOH measures into a single standardized z-score index (`sdoh_chronic_index`), reducing `max VIF` to **2.83**.
- **Estimation:** OLS with heteroskedasticity-robust HC3 standard errors (`statsmodels`), verified with population-weighted WLS (`sqrt(adult_population_18plus)`), log-rate OLS, and large-county (`adult_pop >= 50,000`) sensitivity checks.
- **Output metric:** `O/E Ratio = Observed / Expected`. Counties are grouped as *Elevated Above Expected* (`O/E >= 1.15`), *In Line with Peers* (`0.85 < O/E < 1.15`), or *Outperforming Expectations* (`O/E <= 0.85`).

### Model 2: CMS HRRP Readmissions & Safety-Net Equity
- **Unit of analysis:** `n = 1,030` non-suppressed hospital-condition records across `250` California acute care hospitals (FY 2026 HRRP, measurement window Jul 2021–Jun 2024).
- **Avoiding circularity & collinearity:** CMS Hospital Star Ratings incorporate readmission performance directly; therefore, Star Ratings are shown *descriptively only* and excluded from the regression. County diabetes, food insecurity, and Medi-Cal share correlate at `r = 0.92–0.96`; therefore, the primary model uses **county Medi-Cal discharge share (+10 pp)** alongside **ownership group** and **condition fixed effects** to avoid collinear sign reversal.
- **Estimation:** OLS (outcome: `excess_readmission_ratio`) and logistic regression (outcome: `ERR > 1.0`) with **hospital-clustered robust standard errors** (`ccn` clusters).

### Model 3: Cost-Savings Benchmark Scenarios
- Computes each county's estimated excess preventable hospitalizations above the statewide county median PQI-90 risk-adjusted rate (`862.9 / 100k` across 28 counties = `37,340` admissions).
- Multiplies targeted reductions (`5%–50%`) by two transparent unit-cost benchmarks:
  - **Medicare total payment proxy:** weighted average total inpatient payment per discharge across California MS-DRG records.
  - **HCAI 2015 all-payer net revenue benchmark:** weighted average net patient revenue per discharge across comparable hospitals (historical reference only, not inflation-adjusted).
- Explicitly framed as *illustrative planning benchmarks*, not causal ROI forecasts.

## 3. Limitations
- Ecological, observational design: county and hospital aggregates do not permit individual-level causal inference.
- Facility-level net revenue-by-payer is only published through 2015 on CHHS Open Data; current payer mix reflects 2025 county inpatient discharges.
- CMS Medicare MS-DRG utilization covers Original Medicare Part A FFS beneficiaries and excludes Medicare Advantage.
