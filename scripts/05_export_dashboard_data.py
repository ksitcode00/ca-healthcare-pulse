#!/usr/bin/env python3
"""Export compact, NaN-free JSON payloads and county GeoJSON for the static GitHub Pages dashboard."""

from __future__ import annotations

import json
import math
import shutil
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
    records = df.to_dict(orient="records")
    return sanitize(records)


def simplify_coords(coords, precision=3):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], precision), round(coords[1], precision)]
    return [simplify_coords(c, precision) for c in coords]


def main() -> int:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    models = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))

    # 1. All 58 counties with O/E metrics
    counties_df = con.execute("""
        SELECT
            county_name, county_fips, ca_region,
            total_population, adult_population_18plus,
            pqi_year, pqi_overall_count, pqi_overall_obs_rate, pqi_overall_risk_adj_rate,
            pqi_suppressed, pqi_change_since_2019,
            expected_pqi_rate, pqi_oe_ratio, pqi_residual, pqi_residual_z,
            raw_rank_worst, oe_rank_worst, rank_shift_raw_to_oe, oe_status,
            payer_year, total_reported_discharges,
            medi_cal_share_pct, medicare_share_pct, commercial_share_pct, self_pay_share_pct,
            ed_facility_count, ed_total_encounters, ed_admitted_inpatient,
            ed_admit_conv_pct, ed_encounters_per_1k_pop,
            cms_hospital_count, avg_cms_star_rating, public_hospital_count,
            hrrp_measure_count, hrrp_penalized_count, avg_hrrp_err, hrrp_penalized_pct,
            uninsured_pct, diabetes_pct, copd_pct, hypertension_pct, asthma_pct,
            obesity_pct, smoking_pct, disability_pct, food_insecurity_pct,
            housing_insecurity_pct, transport_barrier_pct, fair_poor_health_pct
        FROM model_county_oe
        ORDER BY county_name
    """).df()

    # 2. Statewide & Regional ICD-10 PQI Trends (2016-2024) for key conditions
    pqi_codes = [90, 91, 92, 93, 8, 5, 11, 12]
    pqi_statewide_df = con.execute(f"""
        SELECT year, pqi_code, pqi_description, observed_rate_per_100k, risk_adj_rate_per_100k,
               hospitalization_count, rolling_3yr_risk_adj_rate, yoy_risk_adj_delta
        FROM mart_pqi_trends
        WHERE county_name = 'STATEWIDE' AND pqi_code IN ({','.join(map(str, pqi_codes))})
        ORDER BY pqi_code, year
    """).df()

    # 3. County PQI-90 trajectory (compact map: county_name -> [[yr, rate], ...])
    pqi90_county_df = con.execute("""
        SELECT county_name, year, risk_adj_rate_per_100k
        FROM mart_pqi_trends
        WHERE pqi_code = 90 AND county_name != 'STATEWIDE'
        ORDER BY county_name, year
    """).df()
    county_pqi_series = {}
    for cname, grp in pqi90_county_df.groupby("county_name"):
        county_pqi_series[cname] = [
            [int(r["year"]), sanitize(r["risk_adj_rate_per_100k"])]
            for _, r in grp.iterrows()
        ]

    # 4. California Hospital HRRP list (non-suppressed + summary fields)
    hospitals_df = con.execute("""
        SELECT
            ccn, facility_name, city, county_name, ca_region,
            ownership_group, star_rating, condition_label,
            discharges, readmissions, excess_readmission_ratio,
            predicted_readm_rate, expected_readm_rate, is_penalized_err,
            county_medi_cal_share_pct
        FROM mart_hospital_hrrp_equity
        WHERE excess_readmission_ratio IS NOT NULL
        ORDER BY excess_readmission_ratio DESC
    """).df()

    # 5. Historical Payer Gap (2010-2015)
    payer_gap_df = con.execute("""
        SELECT year, payer_group, total_discharges, total_net_revenue,
               discharge_share_pct, revenue_share_pct, net_rev_per_discharge, share_gap_pp
        FROM mart_payer_financial_gap
        WHERE payer_group IN ('Medi-Cal', 'Medicare', 'Commercial / Private', 'Indigent Programs')
        ORDER BY year, payer_group
    """).df()

    # 6. ED Recovery 2012-2025 (Statewide + 6 regions)
    ed_df = con.execute("""
        SELECT year, ca_region, facility_count, ed_treat_and_release,
               ed_admitted_inpatient, ed_total_encounters, admit_conversion_pct,
               encounters_index_2019, admits_index_2019
        FROM mart_ed_recovery
        ORDER BY ca_region, year
    """).df()

    # 7. Top 15 California Medicare MS-DRGs
    drg_df = con.execute("""
        SELECT payment_rank, drg_code, drg_description, hospital_count,
               total_discharges, total_medicare_payments, total_submitted_charges,
               wavg_submitted_charge, wavg_total_payment, wavg_medicare_payment,
               charge_to_medicare_ratio
        FROM mart_medicare_drg_summary
        ORDER BY payment_rank
        LIMIT 15
    """).df()

    # 8. QA Audit Table
    qa_df = con.execute("SELECT * FROM qa_audit_results ORDER BY check_id").df()

    # 9. Warehouse Table Row Counts
    wh_tables = []
    for tbl in ["dim_county", "dim_hospital_cms", "dim_hospital_hcai", "fact_county_pqi",
                "fact_hospital_ed", "fact_county_payer", "fact_hospital_payer_financial",
                "fact_cms_hrrp", "fact_cms_drg", "fact_county_sdoh",
                "mart_county_overview", "mart_hospital_hrrp_equity", "mart_ed_recovery",
                "mart_medicare_drg_summary", "qa_audit_results"]:
        cnt = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        layer = "Dimension" if tbl.startswith("dim_") else ("Fact" if tbl.startswith("fact_") else ("QA" if tbl.startswith("qa_") else "Mart"))
        wh_tables.append({"table": tbl, "layer": layer, "rows": int(cnt)})

    # 10. Curated SQL showcase queries (read directly from repo sql files)
    sql_showcase = [
        {
            "id": "macro",
            "title": "County Normalization Macro & ICD-9/10 Harmonization",
            "file": "sql/01_staging.sql",
            "note": "Reusable DuckDB macro fixes casing/whitespace across 10 sources and isolates STATEWIDE aggregates.",
            "code": (ROOT / "sql" / "01_staging.sql").read_text(encoding="utf-8")[:1400].strip(),
        },
        {
            "id": "window",
            "title": "Window Functions: YoY Delta, 3-Year Rolling Avg & Percentile Rank",
            "file": "sql/03_analytics_marts.sql",
            "note": "Computes within-state peer percentiles and rolling trends strictly inside ICD-10 (2016–2024).",
            "code": (ROOT / "sql" / "03_analytics_marts.sql").read_text(encoding="utf-8").split("-- Mart 2:")[0].strip(),
        },
        {
            "id": "qa",
            "title": "Automated Privacy Suppression & Integrity Audit Suite",
            "file": "sql/04_data_quality_checks.sql",
            "note": "Verifies 58-county completeness, zero duplicate PKs, 98.9% CCN join rate, and non-coerced suppression flags.",
            "code": (ROOT / "sql" / "04_data_quality_checks.sql").read_text(encoding="utf-8")[:1700].strip(),
        },
    ]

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
            "hist_financial_year": models["model3_ed_and_scenarios"]["payer_gap_summary"]["hist_year"],
            "statewide_pqi90_2024": round(sw_pqi_2024, 1),
            "total_medicare_drg_payments_b": round(total_drg_pmt_b, 2),
            "qa_passed": int((qa_df["status"] == "PASS").sum()),
            "qa_total": int(len(qa_df)),
        },
        "models": sanitize(models),
        "counties": df_to_records(counties_df),
        "pqi_statewide_trends": df_to_records(pqi_statewide_df),
        "pqi_county_series": county_pqi_series,
        "hospitals_hrrp": df_to_records(hospitals_df),
        "payer_financial_gap": df_to_records(payer_gap_df),
        "ed_recovery": df_to_records(ed_df),
        "top_drgs": df_to_records(drg_df),
        "qa_audit": df_to_records(qa_df),
        "warehouse_tables": wh_tables,
        "sql_showcase": sql_showcase,
        "sources": [
            {"id": d["id"], "source": d["source"], "records": d["records"], "url": d["url"]}
            for d in manifest["datasets"]
        ],
    }

    out_json = DOCS_DATA / "dashboard_payload.json"
    out_json.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")

    # Save lightly rounded GeoJSON for fast GitHub Pages load
    gj = json.loads(RAW_GEO.read_text(encoding="utf-8"))
    for feat in gj["features"]:
        feat["geometry"]["coordinates"] = simplify_coords(feat["geometry"]["coordinates"], precision=3)
        feat["properties"] = {"name": feat["properties"]["name"]}
    out_gj = DOCS_DATA / "ca_counties.geojson"
    out_gj.write_text(json.dumps(gj, separators=(",", ":")), encoding="utf-8")

    con.close()
    print(f"Exported dashboard_payload.json ({out_json.stat().st_size:,} bytes)")
    print(f"Exported ca_counties.geojson ({out_gj.stat().st_size:,} bytes)")
    print(f"Counties: {len(payload['counties'])} | HRRP hospital rows: {len(payload['hospitals_hrrp'])} | QA checks: {len(payload['qa_audit'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
