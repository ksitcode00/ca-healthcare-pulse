#!/usr/bin/env python3
"""Build the DuckDB star-schema warehouse, run automated SQL QA checks, and export Tableau CSVs."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
DB_PATH = ROOT / "warehouse" / "ca_healthcare.duckdb"
TABLEAU_DIR = ROOT / "exports" / "tableau"

SQL_FILES = [
    "01_staging.sql",
    "02_star_schema.sql",
    "03_analytics_marts.sql",
    "04_data_quality_checks.sql",
]

TABLEAU_EXPORTS = [
    ("mart_county_overview", "county_overview.csv"),
    ("mart_pqi_trends", "pqi_trends_icd10.csv"),
    ("mart_pqi_panel_2016_2024", "pqi_panel_2016_2024.csv"),
    ("mart_county_payer_mix", "county_payer_mix.csv"),
    ("mart_payer_financial_gap_2024", "payer_financial_gap_2024.csv"),
    ("mart_payer_financial_gap", "payer_financial_gap_2010_2015.csv"),
    ("mart_ed_recovery", "ed_recovery_2012_2025.csv"),
    ("mart_hospital_hrrp_equity", "hospital_hrrp_equity.csv"),
    ("fact_county_provider_supply", "county_provider_supply.csv"),
    ("mart_medicare_drg_summary", "medicare_drg_summary.csv"),
    ("qa_audit_results", "qa_audit_results.csv"),
]


def main() -> int:
    os.chdir(ROOT)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLEAU_DIR.mkdir(parents=True, exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    con = duckdb.connect(str(DB_PATH))
    for fname in SQL_FILES:
        sql_path = SQL_DIR / fname
        print(f"[sql] Executing {fname} ...", flush=True)
        sql_text = sql_path.read_text(encoding="utf-8")
        con.execute(sql_text)

    # Print table row counts
    print("\n=== Warehouse Row Counts ===")
    tables = [
        r[0]
        for r in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE' ORDER BY table_name"
        ).fetchall()
    ]
    for tbl in tables:
        cnt = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        print(f"  {tbl:34s} {cnt:>8,}")

    # Print QA Audit Results and fail build on any FAIL
    print("\n=== Automated SQL Data Quality Audit ===")
    qa = con.execute("SELECT check_id, category, check_name, observed_value, expected_value, status FROM qa_audit_results ORDER BY check_id").fetchall()
    failed = 0
    for row in qa:
        cid, cat, name, obs, exp, status = row
        flag = "FAIL" if status == "FAIL" else ("WARN" if status == "WARN" else "PASS")
        if flag == "FAIL":
            failed += 1
        print(f"  [{flag:4s}] {cid} | {name} | obs={obs} (exp={exp})")

    # Export Tableau-ready CSVs
    print("\n=== Exporting Tableau-Ready CSVs ===")
    for tbl, out_name in TABLEAU_EXPORTS:
        out_path = TABLEAU_DIR / out_name
        con.execute(f"COPY {tbl} TO '{out_path}' (HEADER, DELIMITER ',')")
        print(f"  -> exports/tableau/{out_name} ({out_path.stat().st_size:,} bytes)")

    # Print quick sanity metrics
    print("\n=== Key Mart Preview ===")
    for label, q in [
        ("PQI ICD-10 max year", "SELECT MAX(year) FROM mart_pqi_trends"),
        ("County payer max year", "SELECT MAX(year) FROM mart_county_payer_mix"),
        ("ED recovery max year", "SELECT MAX(year) FROM mart_ed_recovery"),
        ("CMS HRRP hospitals", "SELECT COUNT(DISTINCT ccn) FROM mart_hospital_hrrp_equity"),
        ("CMS Medicare DRG total payments ($B)", "SELECT ROUND(SUM(total_medicare_payments)/1e9, 2) FROM mart_medicare_drg_summary"),
        ("Statewide 2024 PQI-90 risk-adj rate", "SELECT risk_adj_rate_per_100k FROM mart_pqi_trends WHERE county_name='STATEWIDE' AND pqi_code=90 AND year=(SELECT MAX(year) FROM mart_pqi_trends WHERE pqi_code=90)"),
    ]:
        val = con.execute(q).fetchone()[0]
        print(f"  {label}: {val}")

    con.close()
    print(f"\nDuckDB warehouse size: {DB_PATH.stat().st_size / 1e6:.2f} MB")
    if failed:
        print(f"ERROR: {failed} data quality check(s) FAILED!", file=sys.stderr)
        return 1
    print("All required SQL QA checks PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
