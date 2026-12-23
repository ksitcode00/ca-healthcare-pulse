# Tableau Public Bundle — California Healthcare Pulse

**[Open the live Tableau Public Dashboard →](https://public.tableau.com/app/profile/ka.wai.sit/viz/CaliforniaHealthcarePulse/CaliforniaHealthcarePulse)**

All files are generated directly from the validated DuckDB star-schema warehouse (`18/18` SQL QA checks + `16/16` `dbt-duckdb` tests passing).

## Fastest Way: Single-File Upload (`ca_healthcare_pulse_tableau_master.xlsx`)
Upload **`ca_healthcare_pulse_tableau_master.xlsx`** directly to **Tableau Public Web Authoring** (or Tableau Public Desktop). It contains 4 pre-joined, geocoder-ready sheets (with explicit `Country = 'United States'` and `State = 'California'` fields for instant county map rendering):

1. **`Counties_58_OE`** (58 rows): California counties, EB-shrunk O/E ratio, PQI-90 observed/adjusted rates, Medi-Cal share, physician density, uninsured %, diabetes %, 2024 avg margin, HRRP penalty %.
2. **`Hospitals_HRRP_2024`** (1,030 rows): Non-suppressed FY 2026 HRRP hospital-condition scores paired with 2024 hospital-level Medi-Cal %, operating margin %, staffed beds, and ownership.
3. **`Payer_Gap_2024`** (4 rows): Statewide 2024 comparable-hospital discharge share vs. net patient revenue share by payer.
4. **`ED_Recovery_2012_2025`** (98 rows): Statewide + 6-region ED encounters, inpatient conversion %, and 2019 index.

### Recommended 2-Sheet Workbook Layout
- **Sheet 1 (`CA County EB O/E Map`):** Double-click `County` (make sure `Country` / `State` geographic roles are set) → Color by `EB_OE_Ratio` (diverging Teal–Gray–Crimson centered at `1.0`) → Tooltip: `PQI90_RiskAdj_Rate`, `MediCal_Share_Pct`, `Physician_Per_100k`.
- **Sheet 2 (`Hospital Margin vs. Readmissions`):** Scatter plot of `Hosp_MediCal_2024_Pct` (X) vs. `Excess_Readmission_Ratio` (Y), colored by `Ownership_Group`, sized by `Staffed_Beds`, filtered by `Condition`.
- Add both to a Dashboard (`Automatic`), published publicly to Tableau Public as **[California Healthcare Pulse](https://public.tableau.com/app/profile/ka.wai.sit/viz/CaliforniaHealthcarePulse/CaliforniaHealthcarePulse)**.

*(Individual raw-table CSV extracts are also retained in this directory for granular analysis.)*
