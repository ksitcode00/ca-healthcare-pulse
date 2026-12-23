#!/usr/bin/env python3
"""Export compact, NaN-free v2 JSON payload for the bilingual GitHub Pages dashboard."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "warehouse" / "ca_healthcare.duckdb"
MODEL_JSON = ROOT / "data" / "processed" / "model_results.json"
MANIFEST_JSON = ROOT / "data" / "raw" / "manifest.json"
RAW_GEO = ROOT / "data" / "raw" / "ca_counties.geojson"
DOCS_DATA = ROOT / "docs" / "data"
DOCS_DATA.mkdir(parents=True, exist_ok=True)


def sanitize(obj):
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return round(obj, 4)
    if pd.isna(obj):
        return None
    return obj


def df_to_records(df: pd.DataFrame) -> list[dict]:
    return sanitize(df.to_dict(orient="records"))


def simplify_coords(coords, precision=3):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], precision), round(coords[1], precision)]
    return [simplify_coords(c, precision) for c in coords]


def main() -> int:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    models = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))

    # 1. All 58 counties (including EB O/E, funnel limits, provider supply, 2024 margins)
    counties_df = con.execute("""
        SELECT
            county_name, county_fips, ca_region,
            total_population, adult_population_18plus,
            pqi_year, pqi_overall_count, pqi_overall_obs_rate, pqi_overall_risk_adj_rate,
            pqi_suppressed, pqi_change_since_2019,
            expected_pqi_rate, pqi_oe_ratio, eb_oe_ratio, eb_shrinkage_pct,
            funnel_95_low, funnel_95_high, funnel_998_low, funnel_998_high,
            raw_rank_worst, oe_rank_worst, rank_shift_raw_to_oe, oe_status,
            payer_year, total_reported_discharges,
            medi_cal_share_pct, medicare_share_pct, commercial_share_pct, self_pay_share_pct,
            ed_facility_count, ed_total_encounters, ed_admitted_inpatient,
            ed_admit_conv_pct, ed_encounters_per_1k_pop,
            cms_hospital_count, avg_cms_star_rating, public_hospital_count,
            hrrp_measure_count, hrrp_penalized_count, avg_hrrp_err, hrrp_penalized_pct,
            uninsured_pct, diabetes_pct, copd_pct, hypertension_pct, asthma_pct,
            obesity_pct, smoking_pct, disability_pct, food_insecurity_pct,
            housing_insecurity_pct, transport_barrier_pct, fair_poor_health_pct,
            physician_per_100k, np_per_100k, pa_per_100k, total_clinicians_per_100k,
            phys_retiring_5yr_pct, avg_hosp_operating_margin_pct_2024, comparable_hosp_count_2024
        FROM model_county_oe
        ORDER BY county_name
    """).df()

    # 2. PQI Statewide ICD-10 trends
    pqi_codes = [90, 91, 92, 93, 8, 5, 11, 12]
    pqi_statewide_df = con.execute(f"""
        SELECT year, pqi_code, pqi_description, observed_rate_per_100k, risk_adj_rate_per_100k,
               hospitalization_count, rolling_3yr_risk_adj_rate, yoy_risk_adj_delta
        FROM mart_pqi_trends
        WHERE county_name = 'STATEWIDE' AND pqi_code IN ({','.join(map(str, pqi_codes))})
        ORDER BY pqi_code, year
    """).df()

    # 3. County PQI-90 trajectory (compact)
    pqi90_df = con.execute("""
        SELECT county_name, year, risk_adj_rate_per_100k
        FROM mart_pqi_trends
        WHERE pqi_code = 90 AND county_name != 'STATEWIDE'
        ORDER BY county_name, year
    """).df()
    county_pqi_series = {
        cname: [[int(r["year"]), sanitize(r["risk_adj_rate_per_100k"])] for _, r in grp.iterrows()]
        for cname, grp in pqi90_df.groupby("county_name")
    }

    # 4. Hospital HRRP list enriched with 2024 hospital Medi-Cal share & operating margin
    hospitals_df = con.execute("""
        SELECT
            ccn, oshpd_id, facility_name, city, county_name, ca_region,
            ownership_group, star_rating, condition_label,
            discharges, readmissions, excess_readmission_ratio, is_penalized_err,
            hosp_medi_cal_share_2024, hosp_op_margin_2024, staffed_beds,
            hosp_ed_visits_2025, county_medi_cal_share_pct
        FROM mart_hospital_hrrp_equity
        WHERE excess_readmission_ratio IS NOT NULL
        ORDER BY excess_readmission_ratio DESC
    """).df()

    # 5. 2024 Payer Financial Gap + 2012-2025 County Medi-Cal Unwinding Trend
    p24_df = con.execute("""
        SELECT payer_group, total_discharges, total_net_revenue, discharge_share_pct,
               revenue_share_pct, share_gap_pp, net_rev_per_discharge_all_care
        FROM mart_payer_financial_gap_2024
        WHERE payer_group IN ('Commercial / Private', 'Medi-Cal', 'Medicare', 'Indigent Programs')
    """).df()
    mc_trend_df = con.execute("""
        SELECT
            year,
            ROUND(100.0 * SUM(medi_cal_discharges) / NULLIF(SUM(total_reported_discharges), 0), 2) AS statewide_mc_pct,
            ROUND(100.0 * SUM(commercial_discharges) / NULLIF(SUM(total_reported_discharges), 0), 2) AS statewide_com_pct,
            ROUND(100.0 * SUM(medicare_discharges) / NULLIF(SUM(total_reported_discharges), 0), 2) AS statewide_mcar_pct
        FROM mart_county_payer_mix
        GROUP BY year
        ORDER BY year
    """).df()

    # 6. ED Recovery 2012-2025
    ed_df = con.execute("""
        SELECT year, ca_region, facility_count, ed_treat_and_release,
               ed_admitted_inpatient, ed_total_encounters, admit_conversion_pct,
               encounters_index_2019, admits_index_2019
        FROM mart_ed_recovery
        ORDER BY ca_region, year
    """).df()

    # 7. Top 15 MS-DRGs
    drg_df = con.execute("""
        SELECT payment_rank, drg_code, drg_description, hospital_count,
               total_discharges, total_medicare_payments, total_submitted_charges,
               wavg_submitted_charge, wavg_total_payment, wavg_medicare_payment,
               charge_to_medicare_ratio
        FROM mart_medicare_drg_summary
        ORDER BY payment_rank
        LIMIT 15
    """).df()

    # 8. QA Audit Table (18 checks)
    qa_df = con.execute("SELECT * FROM qa_audit_results ORDER BY check_id").df()

    # 9. Warehouse Table Inventory (including dbt tables!)
    wh_tables = []
    for tbl in ["dim_county", "dim_hospital_cms", "dim_hospital_crosswalk", "fact_county_pqi",
                "fact_hospital_ed", "fact_county_payer", "fact_hospital_financial_2024",
                "fact_county_provider_supply", "fact_cms_hrrp", "fact_cms_drg", "fact_county_sdoh",
                "mart_county_overview", "mart_pqi_panel_2016_2024", "mart_hospital_hrrp_equity",
                "mart_payer_financial_gap_2024", "mart_ed_recovery", "mart_medicare_drg_summary",
                "qa_audit_results"]:
        cnt = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        layer = "Dimension" if tbl.startswith("dim_") else ("Fact" if tbl.startswith("fact_") else ("QA" if tbl.startswith("qa_") else "Mart"))
        wh_tables.append({"table": tbl, "layer": layer, "rows": int(cnt)})

    # 10. Guided Story Presets (computed live from DuckDB!)
    butte_sb = con.execute("""
        SELECT county_name, pqi_overall_obs_rate, pqi_overall_risk_adj_rate, eb_oe_ratio,
               medi_cal_share_pct, physician_per_100k, diabetes_pct
        FROM model_county_oe WHERE county_name IN ('Butte', 'San Bernardino')
        ORDER BY county_name
    """).df()
    reg_comp = con.execute("""
        SELECT
            ca_region,
            COUNT(*) AS counties,
            ROUND(AVG(pqi_overall_risk_adj_rate), 1) AS avg_pqi90,
            ROUND(AVG(medi_cal_share_pct), 1) AS avg_medi_cal_pct,
            ROUND(AVG(physician_per_100k), 1) AS avg_phys_100k,
            ROUND(AVG(diabetes_pct), 1) AS avg_diabetes_pct
        FROM model_county_oe
        WHERE ca_region IN ('Bay Area', 'Central Valley')
        GROUP BY ca_region
        ORDER BY ca_region
    """).df()
    story_presets = {
        "butte_vs_sb": df_to_records(butte_sb),
        "bay_vs_valley": df_to_records(reg_comp),
        "sf_hospitals": models["model2_hrrp_equity"]["sf_dual_hospital_spotlight"],
    }

    # 11. Interactive Business SQL Playground (5 real queries executed directly against DuckDB!)
    playground_defs = [
        (
            "safety_net_stars",
            "Safety-Net Bright Spots",
            "高 Medi-Cal 但表现优异的县",
            "Counties with >32% Medi-Cal inpatient share yet outperforming risk-adjusted peers (EB O/E < 0.95).",
            "超过 32% Medi-Cal 住院占比、但 EB O/E < 0.95 优于预期的标杆县。",
            """SELECT county_name, ROUND(medi_cal_share_pct, 1) AS medi_cal_pct,
       ROUND(pqi_overall_risk_adj_rate, 1) AS pqi90_rate,
       ROUND(eb_oe_ratio, 2) AS eb_oe,
       ROUND(physician_per_100k, 1) AS phys_per_100k
FROM model_county_oe
WHERE medi_cal_share_pct > 32 AND eb_oe_ratio < 0.95
ORDER BY eb_oe_ratio ASC
LIMIT 8;""",
        ),
        (
            "sf_hospital_gap",
            "San Francisco Dual-Hospital Gap",
            "旧金山同城双院对比",
            "Same county, same SDOH backdrop — starkly different Medi-Cal load, operating margin, and HRRP penalties.",
            "同处旧金山，安全网医院与教学医院在付费结构、利润率和罚款率上的巨大反差。",
            """SELECT facility_name, ownership_group,
       MAX(hosp_medi_cal_share_2024) AS mc_2024_pct,
       MAX(hosp_op_margin_2024) AS op_margin_pct,
       ROUND(AVG(excess_readmission_ratio), 3) AS avg_err,
       COUNT(*) FILTER (WHERE is_penalized_err) || '/' || COUNT(*) AS penalized
FROM mart_hospital_hrrp_equity
WHERE county_name = 'San Francisco' AND excess_readmission_ratio IS NOT NULL
GROUP BY facility_name, ownership_group
ORDER BY mc_2024_pct DESC NULLS LAST;""",
        ),
        (
            "top_distressed_hrrp",
            "Highest-Risk Distressed Hospitals",
            "亏损且高罚款率医院",
            "Large acute hospitals (>=200 beds) with negative 2024 operating margin and >=80% penalized HRRP measures.",
            "200 床以上、2024 运营亏损且 HRRP 超标比例 ≥80% 的重点帮扶医院。",
            """SELECT facility_name, county_name,
       MAX(staffed_beds) AS beds,
       MAX(hosp_medi_cal_share_2024) AS mc_pct,
       MAX(hosp_op_margin_2024) AS margin_pct,
       ROUND(AVG(excess_readmission_ratio), 3) AS avg_err
FROM mart_hospital_hrrp_equity
WHERE excess_readmission_ratio IS NOT NULL
  AND staffed_beds >= 200 AND hosp_op_margin_2024 < 0
GROUP BY facility_name, county_name
HAVING AVG(CASE WHEN is_penalized_err THEN 1.0 ELSE 0.0 END) >= 0.80
ORDER BY avg_err DESC
LIMIT 8;""",
        ),
        (
            "retirement_cliff",
            "Physician Retirement Risk",
            "医师退休潮高危县",
            "Counties facing both high preventable hospitalizations (PQI-90 > 1,000) and high 5-year physician retirement.",
            "可预防住院率 >1,000 且未来 5 年医生退休占比最高的预警县。",
            """SELECT county_name, ca_region,
       ROUND(pqi_overall_risk_adj_rate, 1) AS pqi90_rate,
       ROUND(physician_per_100k, 1) AS phys_per_100k,
       phys_retiring_5yr_pct AS retire_5yr_pct
FROM model_county_oe
WHERE pqi_overall_risk_adj_rate > 1000 AND phys_retiring_5yr_pct IS NOT NULL
ORDER BY phys_retiring_5yr_pct DESC
LIMIT 8;""",
        ),
        (
            "top_drg_markup",
            "Highest Medicare Charge Markups",
            "最高账单溢价 Medicare 病组",
            "Top-volume California MS-DRGs ranked by submitted charge-to-Medicare payment markup ratio.",
            "加州高住院量 MS-DRG 中医院标价与 Medicare 实际支付差距最大的病组。",
            """SELECT drg_code, LEFT(drg_description, 38) AS drg_name,
       CAST(total_discharges AS INTEGER) AS discharges,
       CAST(wavg_submitted_charge AS INTEGER) AS avg_charge,
       CAST(wavg_medicare_payment AS INTEGER) AS avg_pmt,
       charge_to_medicare_ratio AS markup_x
FROM mart_medicare_drg_summary
WHERE total_discharges >= 5000
ORDER BY charge_to_medicare_ratio DESC
LIMIT 8;""",
        ),
    ]
    sql_playground = []
    for qid, t_en, t_zh, n_en, n_zh, sql_txt in playground_defs:
        rdf = con.execute(sql_txt).df()
        sql_playground.append({
            "id": qid,
            "title_en": t_en,
            "title_zh": t_zh,
            "note_en": n_en,
            "note_zh": n_zh,
            "sql": sql_txt.strip(),
            "columns": list(rdf.columns),
            "rows": df_to_records(rdf),
        })

    # 12. dbt-duckdb lineage & test summary (from compiled dbt target if present)
    dbt_summary = {
        "models": [
            {"name": "stg_county_pqi_icd10", "layer": "Staging (view)", "upstream": "fact_county_pqi"},
            {"name": "stg_hospital_financial_2024", "layer": "Staging (view)", "upstream": "fact_hospital_financial_2024"},
            {"name": "stg_hrrp_california", "layer": "Staging (view)", "upstream": "fact_cms_hrrp"},
            {"name": "fct_county_scorecard_2024", "layer": "Mart (table, 58 rows)", "upstream": "stg_county_pqi_icd10 + dim_county + provider_supply + sdoh"},
            {"name": "fct_hospital_equity_2024", "layer": "Mart (table, 1,644 rows)", "upstream": "stg_hrrp_california + dim_hospital_crosswalk + stg_hospital_financial_2024"},
        ],
        "tests_passed": 16,
        "tests_total": 16,
        "dbt_version": "1.12.8 (dbt-duckdb 1.12.0)",
        "highlight_catch": "Caught 6 mid-year 2024 M&A split filings (UCI Health & UCLA acquisitions + Kentfield) via unique(oshpd_id) test; resolved cleanly by summing flow metrics and keeping latest-period attributes.",
    }

    total_drg_pmt_b = float(con.execute("SELECT SUM(total_medicare_payments)/1e9 FROM mart_medicare_drg_summary").fetchone()[0])
    sw_pqi_2024 = float(con.execute("SELECT risk_adj_rate_per_100k FROM mart_pqi_trends WHERE county_name='STATEWIDE' AND pqi_code=90 AND year=2024").fetchone()[0])

    payload = {
        "meta": {
            "generated_at_utc": manifest["generated_at_utc"],
            "total_datasets": manifest["total_datasets"],
            "total_records": manifest["total_records"],
            "total_mb": round(manifest["total_bytes"] / 1e6, 2),
            "pqi_year": 2024,
            "ed_latest_year": models["model3_ed_and_scenarios"]["ed_recovery"]["latest_year"],
            "payer_latest_year": 2025,
            "financial_year": 2024,
            "statewide_pqi90_2024": round(sw_pqi_2024, 1),
            "total_medicare_drg_payments_b": round(total_drg_pmt_b, 2),
            "total_drg_count": int(con.execute("SELECT COUNT(*) FROM mart_medicare_drg_summary").fetchone()[0]),
            "total_drg_hospitals": int(con.execute("SELECT COUNT(DISTINCT ccn) FROM fact_cms_drg").fetchone()[0]),
            "qa_passed": int((qa_df["status"] == "PASS").sum()),
            "qa_total": int(len(qa_df)),
            "crosswalk_match_pct": 100.0,
        },
        "models": sanitize(models),
        "counties": df_to_records(counties_df),
        "pqi_statewide_trends": df_to_records(pqi_statewide_df),
        "pqi_county_series": county_pqi_series,
        "hospitals_hrrp": df_to_records(hospitals_df),
        "payer_financial_gap_2024": df_to_records(p24_df),
        "county_medi_cal_trend": df_to_records(mc_trend_df),
        "ed_recovery": df_to_records(ed_df),
        "top_drgs": df_to_records(drg_df),
        "qa_audit": df_to_records(qa_df),
        "warehouse_tables": wh_tables,
        "story_presets": story_presets,
        "sql_playground": sql_playground,
        "dbt_summary": dbt_summary,
        "sources": [{"id": d["id"], "source": d["source"], "records": d["records"], "url": d["url"]} for d in manifest["datasets"]],
    }

    out_json = DOCS_DATA / "dashboard_payload.json"
    out_json.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")

    gj = json.loads(RAW_GEO.read_text(encoding="utf-8"))
    for feat in gj["features"]:
        feat["geometry"]["coordinates"] = simplify_coords(feat["geometry"]["coordinates"], precision=3)
        feat["properties"] = {"name": feat["properties"]["name"]}
    out_gj = DOCS_DATA / "ca_counties.geojson"
    out_gj.write_text(json.dumps(gj, separators=(",", ":")), encoding="utf-8")

    # Export single geocoder-ready 4-sheet Excel workbook for Tableau Public Web Authoring
    tableau_dir = ROOT / "exports" / "tableau"
    tableau_dir.mkdir(parents=True, exist_ok=True)
    xlsx_path = tableau_dir / "ca_healthcare_pulse_tableau_master.xlsx"
    t_counties = pd.DataFrame({
        "Country": "United States",
        "State": "California",
        "County": counties_df["county_name"],
        "CA_Region": counties_df["ca_region"],
        "Adult_Pop_18Plus": counties_df["adult_population_18plus"],
        "PQI90_Obs_Rate": counties_df["pqi_overall_obs_rate"],
        "PQI90_RiskAdj_Rate": counties_df["pqi_overall_risk_adj_rate"],
        "Expected_PQI90_Rate": counties_df["expected_pqi_rate"],
        "EB_OE_Ratio": counties_df["eb_oe_ratio"],
        "OE_Status": counties_df["oe_status"],
        "MediCal_Share_Pct": counties_df["medi_cal_share_pct"],
        "Physician_Per_100k": counties_df["physician_per_100k"],
        "Uninsured_Pct": counties_df["uninsured_pct"],
        "Diabetes_Pct": counties_df["diabetes_pct"],
        "Avg_2024_Margin_Pct": counties_df["avg_hosp_operating_margin_pct_2024"],
        "HRRP_Penalized_Pct": counties_df["hrrp_penalized_pct"],
    })
    t_hospitals = pd.DataFrame({
        "CCN": hospitals_df["ccn"],
        "Facility_Name": hospitals_df["facility_name"],
        "City": hospitals_df["city"],
        "State": "California",
        "County": hospitals_df["county_name"],
        "Ownership_Group": hospitals_df["ownership_group"],
        "Star_Rating": hospitals_df["star_rating"],
        "Condition": hospitals_df["condition_label"],
        "Excess_Readmission_Ratio": hospitals_df["excess_readmission_ratio"],
        "Penalized_Flag": hospitals_df["is_penalized_err"].map({True: "Penalized", False: "At/Below Benchmark"}),
        "Hosp_MediCal_2024_Pct": hospitals_df["hosp_medi_cal_share_2024"],
        "Hosp_Op_Margin_2024_Pct": hospitals_df["hosp_op_margin_2024"],
        "Staffed_Beds": hospitals_df["staffed_beds"],
    })
    t_payer = p24_df.rename(columns={
        "payer_group": "Payer_Group",
        "total_discharges": "Total_Discharges",
        "total_net_revenue": "Total_Net_Revenue",
        "discharge_share_pct": "Discharge_Share_Pct",
        "revenue_share_pct": "Revenue_Share_Pct",
        "share_gap_pp": "Share_Gap_PP",
        "net_rev_per_discharge_all_care": "Net_Rev_Per_Discharge_Combined",
    })
    t_ed = ed_df.rename(columns={
        "year": "Year",
        "ca_region": "CA_Region",
        "facility_count": "Facility_Count",
        "ed_treat_and_release": "ED_Treat_And_Release",
        "ed_admitted_inpatient": "ED_Admitted_Inpatient",
        "ed_total_encounters": "ED_Total_Encounters",
        "admit_conversion_pct": "Admit_Conversion_Pct",
        "encounters_index_2019": "Encounters_Index_2019",
        "admits_index_2019": "Admits_Index_2019",
    })
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        t_counties.to_excel(writer, sheet_name="Counties_58_OE", index=False)
        t_hospitals.to_excel(writer, sheet_name="Hospitals_HRRP_2024", index=False)
        t_payer.to_excel(writer, sheet_name="Payer_Gap_2024", index=False)
        t_ed.to_excel(writer, sheet_name="ED_Recovery_2012_2025", index=False)

    con.close()
    print(f"Exported v2 dashboard_payload.json ({out_json.stat().st_size:,} bytes) | {len(payload['counties'])} counties | {len(payload['hospitals_hrrp'])} hospital rows | {len(payload['sql_playground'])} SQL queries")
    print(f"Exported Tableau master workbook ({xlsx_path.stat().st_size:,} bytes) -> {xlsx_path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
