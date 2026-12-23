# Data Dictionary — California Healthcare Pulse

## Core Analytics Marts (`warehouse/ca_healthcare.duckdb` & `exports/tableau/`)

### `mart_county_overview` / `model_county_oe` (58 rows, 1 row per CA county)
| Column | Type | Description |
| :--- | :--- | :--- |
| `county_name` | VARCHAR | Canonical California county name (58 counties, matches GeoJSON) |
| `county_fips` | VARCHAR | 5-digit FIPS code (e.g., `06075` San Francisco) |
| `ca_region` | VARCHAR | Bay Area, Southern California, Central Valley, Sacramento Metro, Central Coast, Northern & Sierra |
| `total_population` / `adult_population_18plus` | BIGINT | County population from CDC PLACES |
| `pqi_overall_count` | DOUBLE | 2024 PQI-90 preventable hospitalizations (`NULL` if suppressed) |
| `pqi_overall_obs_rate` | DOUBLE | Observed PQI-90 hospitalizations per 100k adults |
| `pqi_overall_risk_adj_rate` | DOUBLE | HCAI age/sex risk-adjusted PQI-90 rate per 100k adults |
| `expected_pqi_rate` | DOUBLE | Model 1 expected PQI-90 rate given Medi-Cal share & SDOH index |
| `pqi_oe_ratio` | DOUBLE | Observed ÷ Expected ratio (`>1.15` Elevated, `<=0.85` Outperforming) |
| `medi_cal_share_pct` | DOUBLE | 2025 county inpatient discharges with Medi-Cal expected payer (%) |
| `ed_encounters_per_1k_pop` | DOUBLE | 2025 total ED encounters per 1,000 county residents |
| `hrrp_penalized_pct` | DOUBLE | % of hospital-condition HRRP measures with `ERR > 1.0` |
| `uninsured_pct`, `diabetes_pct`, `copd_pct`, `food_insecurity_pct`, `housing_insecurity_pct` | DOUBLE | CDC PLACES adult prevalence (%) |

### `mart_hospital_hrrp_equity` (1,644 rows, 1 row per CA hospital × HRRP measure)
- `ccn`: Zero-padded 6-digit CMS Certification Number.
- `excess_readmission_ratio` (`ERR`): Predicted ÷ Expected 30-day readmissions (`>1.0` = penalized).
- `is_penalized_err`: Boolean flag (`ERR > 1.0`).
- `is_suppressed`: Boolean flag for `"Too Few to Report"` / `"N/A"`.
- `ownership_group`: Harmonized to `Non-Profit`, `For-Profit`, `Government / Public`, or `Other`.

### `mart_payer_financial_gap` (30 rows, 2010–2015 × payer group)
- `discharge_share_pct`, `revenue_share_pct`: % share of comparable-hospital discharges and net patient revenue.
- `share_gap_pp`: `revenue_share_pct - discharge_share_pct` (positive for Commercial, negative for Medi-Cal/Medicare).
- `net_rev_per_discharge`: Average net patient revenue per inpatient stay (USD).

### `mart_ed_recovery` (98 rows, 2012–2025 × region + `STATEWIDE`)
- `ed_total_encounters`: `ed_treat_and_release + ed_admitted_inpatient`.
- `admit_conversion_pct`: `100 × ed_admitted_inpatient / ed_total_encounters`.
- `encounters_index_2019`: Indexed to 2019 baseline (`2019 = 100.0`).

### `mart_medicare_drg_summary` (410 rows, 1 row per MS-DRG)
- `total_medicare_payments`, `wavg_submitted_charge`, `wavg_medicare_payment`, `charge_to_medicare_ratio`.
