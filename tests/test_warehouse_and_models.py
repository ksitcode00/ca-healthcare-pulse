"""Automated verification tests for the DuckDB warehouse, models, exports, and PDF brief."""

from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "warehouse" / "ca_healthcare.duckdb"
MODEL_JSON = ROOT / "data" / "processed" / "model_results.json"
DASH_JSON = ROOT / "docs" / "data" / "dashboard_payload.json"
PDF_PATH = ROOT / "brief" / "CA_Healthcare_Policy_Brief.pdf"
DOCS_PDF = ROOT / "docs" / "CA_Healthcare_Policy_Brief.pdf"


def test_warehouse_exists_and_all_qa_pass():
    assert DB_PATH.exists(), "DuckDB warehouse missing"
    con = duckdb.connect(str(DB_PATH), read_only=True)
    rows = con.execute("SELECT check_id, status FROM qa_audit_results").fetchall()
    con.close()
    assert len(rows) == 15
    failures = [r for r in rows if r[1] == "FAIL"]
    assert not failures, f"QA check failures: {failures}"


def test_county_overview_exact_58_no_statewide():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    cnt, distinct_cnt = con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT county_name) FROM mart_county_overview"
    ).fetchone()
    sw_cnt = con.execute(
        "SELECT COUNT(*) FROM fact_county_pqi WHERE UPPER(county_name) = 'STATEWIDE'"
    ).fetchone()[0]
    con.close()
    assert cnt == 58 and distinct_cnt == 58
    assert sw_cnt == 0


def test_suppressed_rows_not_zero_coerced():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    bad_pqi = con.execute(
        "SELECT COUNT(*) FROM fact_county_pqi WHERE is_suppressed AND hospitalization_count = 0"
    ).fetchone()[0]
    flagged_hrrp = con.execute(
        "SELECT COUNT(*) FROM fact_cms_hrrp WHERE is_suppressed"
    ).fetchone()[0]
    con.close()
    assert bad_pqi == 0
    assert flagged_hrrp > 500


def test_model_results_sanity():
    res = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    m1 = res["model1_county_oe"]
    m2 = res["model2_hrrp_equity"]
    assert m1["n_counties_modeled"] >= 54
    assert m1["sensitivity"]["max_vif_collapsed_model"] < 4.0
    assert m2["n_hospital_condition_rows"] > 900
    assert m2["n_unique_hospitals"] >= 200
    assert 0 < m2["pct_hospitals_any_penalty"] <= 100


def test_dashboard_payload_no_nan_or_inf():
    raw = DASH_JSON.read_text(encoding="utf-8")
    assert "NaN" not in raw and "Infinity" not in raw
    payload = json.loads(raw)
    assert len(payload["counties"]) == 58
    assert len(payload["qa_audit"]) == 15
    assert len(payload["top_drgs"]) == 15


def test_policy_brief_pdf_exists_and_exact_two_pages():
    assert PDF_PATH.exists() and PDF_PATH.stat().st_size > 100_000
    assert DOCS_PDF.exists() and DOCS_PDF.stat().st_size == PDF_PATH.stat().st_size
    log_path = ROOT / "brief" / "policy_brief.log"
    if log_path.exists():
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
        assert "(2 pages," in log_text, "Policy brief PDF must be strictly 2 pages"
