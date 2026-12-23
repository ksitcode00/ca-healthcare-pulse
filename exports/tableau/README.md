# Tableau-Ready Extracts — California Healthcare Pulse

All CSVs in this folder are exported directly from the validated DuckDB star-schema warehouse (`18/18` SQL QA checks + `16/16` dbt tests passing).

| File | Grain | Recommended Tableau Visual |
| :--- | :--- | :--- |
| `county_overview_with_oe.csv` | 58 CA counties | Filled California county map colored by `eb_oe_ratio`, `medi_cal_share_pct`, or `physician_per_100k` |
| `pqi_trends_icd10.csv` | County × PQI × Year (2016–2024) | Multi-condition trend lines with 3-year rolling average |
| `pqi_panel_2016_2024.csv` | 58 counties × 9 years | Pre-COVID vs. Continuous Enrollment vs. Unwinding comparison |
| `payer_financial_gap_2024.csv` | 2024 comparable hospitals by payer | Side-by-side discharge share vs. net patient revenue share bar chart |
| `county_payer_mix.csv` | 58 counties × 14 years (2012–2025) | Medi-Cal expansion & unwinding area/line trend |
| `ed_recovery_2012_2025.csv` | Region × Year (2012–2025) | Dual-axis ED volume & inpatient admission conversion chart |
| `hospital_hrrp_equity.csv` | CA hospital × HRRP measure | Filterable hospital equity scorecard (2024 Medi-Cal %, margin, ERR) |
| `county_provider_supply.csv` | 58 CA counties | Physician / NP / PA density & 5-year retirement risk |
| `medicare_drg_summary.csv` | 410 CA MS-DRGs | Top Medicare spend vs. billed chargemaster markup ratio |
| `qa_audit_results.csv` | 18 audit checks | Data governance status sheet |

## Quick Upload to Tableau Public
1. Open **Tableau Public Desktop** → **Connect → Text file** and load `county_overview_with_oe.csv`, `hospital_hrrp_equity.csv`, and `ed_recovery_2012_2025.csv`.
2. Join on `county_name` (all 58 county names are pre-normalized to California canonical spellings).
3. Publish to your Tableau Public profile and paste the URL into `README.md`.
