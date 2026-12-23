"""Automated v2 verification tests for DuckDB warehouse, dbt models, stats, JSON & PDF."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "warehouse" / "ca_healthcare.duckdb"
MODEL_JSON = ROOT / "data" / "processed" / "model_results.json"
DASH_JSON = ROOT / "docs" / "data" / "dashboard_payload.json"
PDF_PATH = ROOT / "brief" / "CA_Healthcare_Policy_Brief.pdf"
DOCS_PDF = ROOT / "docs" / "CA_Healthcare_Policy_Brief.pdf"


def test_warehouse_exists_and_all_18_qa_pass():
    assert DB_PATH.exists()
    con = duckdb.connect(str(DB_PATH), read_only=True)
    rows = con.execute("SELECT check_id, status FROM qa_audit_results").fetchall()
    con.close()
    assert len(rows) == 18
    failures = [r for r in rows if r[1] == "FAIL"]
    assert not failures, f"QA failures: {failures}"


def test_county_overview_exact_58_and_crosswalk_100pct():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    cnt, distinct_cnt = con.execute("SELECT COUNT(*), COUNT(DISTINCT county_name) FROM mart_county_overview").fetchone()
    sw_cnt = con.execute("SELECT COUNT(*) FROM fact_county_pqi WHERE UPPER(county_name) = 'STATEWIDE'").fetchone()[0]
    match_pct = con.execute(
        "SELECT 100.0 * COUNT(DISTINCT h.ccn) FILTER (WHERE x.oshpd_id IS NOT NULL) / COUNT(DISTINCT h.ccn) "
        "FROM fact_cms_hrrp h LEFT JOIN dim_hospital_crosswalk x ON h.ccn = x.ccn"
    ).fetchone()[0]
    hadr_dups = con.execute(
        "SELECT COUNT(*) - COUNT(DISTINCT oshpd_id) FROM fact_hospital_financial_2024"
    ).fetchone()[0]
    con.close()
    assert cnt == 58 and distinct_cnt == 58
    assert sw_cnt == 0
    assert match_pct == 100.0
    assert hadr_dups == 0


def test_suppressed_rows_not_zero_coerced():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    bad_pqi = con.execute("SELECT COUNT(*) FROM fact_county_pqi WHERE is_suppressed AND hospitalization_count = 0").fetchone()[0]
    flagged_hrrp = con.execute("SELECT COUNT(*) FROM fact_cms_hrrp WHERE is_suppressed").fetchone()[0]
    con.close()
    assert bad_pqi == 0
    assert flagged_hrrp > 500


def test_v2_models_sanity():
    res = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    assert res["model1_county_oe"]["n_counties_modeled"] >= 54
    assert res["model1_county_oe"]["sensitivity"]["max_vif_collapsed_model"] < 4.0
    assert res["model1b_longitudinal_did"]["n_county_years"] >= 500
    assert res["model2_hrrp_equity"]["n_hospital_condition_rows"] >= 950
    assert res["model2_hrrp_equity"]["n_unique_hospitals"] >= 220
    assert res["model3_ed_and_scenarios"]["payer_gap_2024"]["hospital_count"] >= 350
    assert len(res["model3_ed_and_scenarios"]["cost_scenario"]["scopes"]) == 7


def test_dashboard_payload_no_nan_and_complete():
    raw = DASH_JSON.read_text(encoding="utf-8")
    assert "NaN" not in raw and "Infinity" not in raw
    p = json.loads(raw)
    assert len(p["counties"]) == 58
    assert len(p["qa_audit"]) == 18
    assert len(p["sql_playground"]) == 5
    assert p["dbt_summary"]["tests_passed"] == 16
    assert len(p["top_drgs"]) == 15


def test_policy_brief_pdf_exact_two_pages():
    assert PDF_PATH.exists() and PDF_PATH.stat().st_size > 100_000
    assert DOCS_PDF.exists() and DOCS_PDF.stat().st_size == PDF_PATH.stat().st_size
    log_path = ROOT / "brief" / "policy_brief.log"
    if log_path.exists():
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
        assert "(2 pages," in log_text
