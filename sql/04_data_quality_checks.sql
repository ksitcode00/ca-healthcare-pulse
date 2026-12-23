-- =============================================================================
-- 04_data_quality_checks.sql
-- Purpose: Automated data governance, integrity, privacy suppression, and
--          referential audit suite stored inside qa_audit_results.
-- =============================================================================

CREATE OR REPLACE TABLE qa_audit_results AS
-- Check 1: Canonical county count
SELECT
    'CHK-01' AS check_id,
    'Completeness' AS category,
    'dim_county has exactly 58 California counties' AS check_name,
    CAST(COUNT(*) AS VARCHAR) AS observed_value,
    '58' AS expected_value,
    CASE WHEN COUNT(*) = 58 THEN 'PASS' ELSE 'FAIL' END AS status
FROM dim_county

UNION ALL
-- Check 2: Overview mart completeness
SELECT
    'CHK-02', 'Completeness',
    'mart_county_overview covers all 58 counties without duplicates',
    COUNT(*) || ' rows / ' || COUNT(DISTINCT county_name) || ' distinct',
    '58 / 58',
    CASE WHEN COUNT(*) = 58 AND COUNT(DISTINCT county_name) = 58 THEN 'PASS' ELSE 'FAIL' END
FROM mart_county_overview

UNION ALL
-- Check 3: Statewide double-counting guard
SELECT
    'CHK-03', 'Integrity',
    'STATEWIDE aggregate excluded from fact_county_pqi',
    CAST(COUNT(*) AS VARCHAR),
    '0',
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_county_pqi
WHERE UPPER(county_name) = 'STATEWIDE'

UNION ALL
-- Check 4: Zero duplicate primary keys on fact_county_pqi
SELECT
    'CHK-04', 'Uniqueness',
    'No duplicate (year, county, pqi_code, coding_system) in fact_county_pqi',
    CAST(COUNT(*) - COUNT(DISTINCT year || '|' || county_name || '|' || pqi_code || '|' || coding_system) AS VARCHAR),
    '0',
    CASE WHEN COUNT(*) = COUNT(DISTINCT year || '|' || county_name || '|' || pqi_code || '|' || coding_system) THEN 'PASS' ELSE 'FAIL' END
FROM fact_county_pqi

UNION ALL
-- Check 5: Zero duplicate primary keys on fact_hospital_ed
SELECT
    'CHK-05', 'Uniqueness',
    'No duplicate (year, oshpd_id) in fact_hospital_ed',
    CAST(COUNT(*) - COUNT(DISTINCT year || '|' || oshpd_id) AS VARCHAR),
    '0',
    CASE WHEN COUNT(*) = COUNT(DISTINCT year || '|' || oshpd_id) THEN 'PASS' ELSE 'FAIL' END
FROM fact_hospital_ed

UNION ALL
-- Check 6: Zero negative counts or rates in PQI fact table
SELECT
    'CHK-06', 'Validity',
    'No negative hospitalization counts or rates in fact_county_pqi',
    CAST(COUNT(*) AS VARCHAR),
    '0',
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_county_pqi
WHERE hospitalization_count < 0 OR observed_rate_per_100k < 0 OR risk_adj_rate_per_100k < 0

UNION ALL
-- Check 7: Zero negative ED encounters
SELECT
    'CHK-07', 'Validity',
    'No negative ED encounters in fact_hospital_ed',
    CAST(COUNT(*) AS VARCHAR),
    '0',
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_hospital_ed
WHERE ed_total_encounters < 0 OR ed_admitted_inpatient < 0 OR ed_treat_and_release < 0

UNION ALL
-- Check 8: Zero-padded 6-digit CMS CCN format check
SELECT
    'CHK-08', 'Formatting',
    'All CMS CCN Facility IDs preserved as 6-character strings',
    CAST(COUNT(*) FILTER (WHERE LENGTH(ccn) != 6) AS VARCHAR),
    '0',
    CASE WHEN COUNT(*) FILTER (WHERE LENGTH(ccn) != 6) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM dim_hospital_cms

UNION ALL
-- Check 9: Government small-cell privacy suppression preserved in HCAI PQI
SELECT
    'CHK-09', 'Privacy Governance',
    'Suppressed HCAI PQI small-cell rows flagged (never coerced to zero)',
    COUNT(*) FILTER (WHERE is_suppressed) || ' flagged (' || COUNT(*) FILTER (WHERE is_suppressed AND hospitalization_count = 0) || ' zero-coerced)',
    '>= 0 flagged, 0 coerced',
    CASE WHEN COUNT(*) FILTER (WHERE is_suppressed AND hospitalization_count = 0) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_county_pqi

UNION ALL
-- Check 10: Complementary suppression preserved in HCAI county payer mix
SELECT
    'CHK-10', 'Privacy Governance',
    'HCAI county payer small-cell & complementary suppression flags retained',
    CAST(COUNT(*) FILTER (WHERE is_suppressed) AS VARCHAR) || ' suppressed rows',
    '> 0 preserved',
    CASE WHEN COUNT(*) FILTER (WHERE is_suppressed) > 0 THEN 'PASS' ELSE 'WARN' END
FROM stg_payer_county

UNION ALL
-- Check 11: HRRP suppression governance
SELECT
    'CHK-11', 'Privacy Governance',
    'CMS HRRP "Too Few to Report" rows flagged as suppressed',
    CAST(COUNT(*) FILTER (WHERE is_suppressed) AS VARCHAR) || ' suppressed rows',
    '> 0 preserved',
    CASE WHEN COUNT(*) FILTER (WHERE is_suppressed) > 0 THEN 'PASS' ELSE 'WARN' END
FROM fact_cms_hrrp

UNION ALL
-- Check 12: Cross-source join rate (CMS HRRP -> Hospital General Info)
SELECT
    'CHK-12', 'Referential Integrity',
    'CMS HRRP hospitals matched to CMS Hospital General Info (>= 98%)',
    ROUND(100.0 * COUNT(*) FILTER (WHERE d.ccn IS NOT NULL) / NULLIF(COUNT(*), 0), 1) || '%',
    '>= 98.0%',
    CASE WHEN 100.0 * COUNT(*) FILTER (WHERE d.ccn IS NOT NULL) / NULLIF(COUNT(*), 0) >= 98.0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_cms_hrrp h
LEFT JOIN dim_hospital_cms d ON h.ccn = d.ccn

UNION ALL
-- Check 13: Cross-source join rate (CMS MS-DRG -> Hospital General Info)
SELECT
    'CHK-13', 'Referential Integrity',
    'CMS Medicare DRG hospitals matched to CMS Hospital Info (>= 95%)',
    ROUND(100.0 * COUNT(DISTINCT g.ccn) FILTER (WHERE d.ccn IS NOT NULL) / NULLIF(COUNT(DISTINCT g.ccn), 0), 1) || '%',
    '>= 95.0%',
    CASE WHEN 100.0 * COUNT(DISTINCT g.ccn) FILTER (WHERE d.ccn IS NOT NULL) / NULLIF(COUNT(DISTINCT g.ccn), 0) >= 95.0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_cms_drg g
LEFT JOIN dim_hospital_cms d ON g.ccn = d.ccn

UNION ALL
-- Check 14: CDC PLACES SDOH coverage
SELECT
    'CHK-14', 'Completeness',
    'CDC PLACES SDOH & chronic burden covers all 58 counties',
    CAST(COUNT(*) AS VARCHAR),
    '58',
    CASE WHEN COUNT(*) = 58 AND COUNT(*) FILTER (WHERE diabetes_pct IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_county_sdoh

UNION ALL
-- Check 15: Raw county name harmonization proof (historical HCAI payer files)
SELECT
    'CHK-15', 'Data Cleaning',
    'Historical HCAI payer files normalized to canonical 58 counties',
    CAST(COUNT(DISTINCT county_name) AS VARCHAR) || ' counties',
    '<= 58',
    CASE WHEN COUNT(DISTINCT county_name) <= 58 THEN 'PASS' ELSE 'FAIL' END
FROM fact_hospital_payer_financial

UNION ALL
-- Check 16: 2024 HCAI Comparable Hospital Financials coverage
SELECT
    'CHK-16', 'Completeness',
    '2024 HCAI comparable acute hospitals loaded with valid payer revenue',
    CAST(COUNT(*) FILTER (WHERE dis_total > 0 AND net_patient_revenue > 0) AS VARCHAR) || ' hospitals',
    '>= 250',
    CASE WHEN COUNT(*) FILTER (WHERE dis_total > 0 AND net_patient_revenue > 0) >= 250 THEN 'PASS' ELSE 'FAIL' END
FROM fact_hospital_financial_2024

UNION ALL
-- Check 17: Hospital-level OSHPD_ID <-> CMS CCN crosswalk match rate on HRRP
SELECT
    'CHK-17', 'Referential Integrity',
    'CMS HRRP hospitals matched to HCAI OSHPD_ID via official crosswalk (>= 95%)',
    ROUND(100.0 * COUNT(DISTINCT h.ccn) FILTER (WHERE x.oshpd_id IS NOT NULL) / NULLIF(COUNT(DISTINCT h.ccn), 0), 1) || '%',
    '>= 95.0%',
    CASE WHEN 100.0 * COUNT(DISTINCT h.ccn) FILTER (WHERE x.oshpd_id IS NOT NULL) / NULLIF(COUNT(DISTINCT h.ccn), 0) >= 95.0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_cms_hrrp h
LEFT JOIN dim_hospital_crosswalk x ON h.ccn = x.ccn

UNION ALL
-- Check 18: 58-county provider supply completeness
SELECT
    'CHK-18', 'Completeness',
    'County provider supply covers all 58 counties with physician density',
    COUNT(*) || ' / ' || COUNT(*) FILTER (WHERE physician_per_100k IS NOT NULL) || ' non-null',
    '58 / 58',
    CASE WHEN COUNT(*) = 58 AND COUNT(*) FILTER (WHERE physician_per_100k IS NOT NULL) = 58 THEN 'PASS' ELSE 'FAIL' END
FROM fact_county_provider_supply;
