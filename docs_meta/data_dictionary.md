# Data Dictionary (v2) — California Healthcare Pulse

Key additions in v2 on top of the core `mart_county_overview`, `mart_ed_recovery`, and `mart_medicare_drg_summary` tables:

- **`dim_hospital_crosswalk` (411 rows):** Canonical 6-digit zero-padded CMS `ccn` ↔ 9-digit HCAI `oshpd_id` link (`link_source`: `HADR_2024` or `ELMS_ASPEN_OSHPD`). Achieves **100.0%** match on CA HRRP hospitals.
- **`fact_hospital_financial_2024` (362 rows):** 1 row per comparable acute hospital (`oshpd_id`) after rolling up 6 mid-year M&A split filings. Contains `dis_*`, `netrv_*` (combined inpatient + outpatient net patient revenue by payer), `medi_cal_disch_share_pct`, `operating_margin_pct`, `net_from_operations`, `staffed_beds`, and `er_visits_2024`.
- **`fact_county_provider_supply` (58 rows):** `physician_per_100k`, `np_per_100k`, `pa_per_100k`, `total_clinicians_per_100k`, and `phys_retiring_5yr_pct` (0–5 year retirement projection).
- **`mart_payer_financial_gap_2024` (5 rows):** Statewide 2024 comparable-hospital discharge share vs. net patient revenue share and `net_rev_per_discharge_all_care`.
- **`mart_pqi_panel_2016_2024` (522 rows):** 58 counties × 9 ICD-10 years joined with yearly county Medi-Cal share, physician density, and `policy_period` (`Pre-COVID`, `Continuous Enrollment`, `Unwinding`).
- **`model_county_oe` (58 rows):** Enriched county scorecard with `expected_pqi_rate`, `pqi_oe_ratio`, `eb_oe_ratio`, `eb_shrinkage_pct`, `funnel_95_low/high`, `funnel_998_low/high`, and `oe_status`.
- **`dbt_analytics.fct_county_scorecard_2024` (58 rows) & `dbt_analytics.fct_hospital_equity_2024` (1,644 rows):** dbt-managed mart tables passing `16/16` dbt data tests.
