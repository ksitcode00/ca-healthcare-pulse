-- =============================================================================
-- 03_analytics_marts.sql
-- Purpose: Business-ready analytics marts showcasing advanced SQL patterns:
--          CTEs, window functions (LAG, AVG OVER, PERCENT_RANK, NTILE),
--          conditional aggregation, safe denominator guards, and multi-source joins.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Mart 1: County Preventable Hospitalization Trends (ICD-10, 2016-2024)
--         Includes YoY delta, 3-year rolling average, and statewide percentile rank.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_pqi_trends AS
WITH combined AS (
    SELECT
        year, county_name, pqi_code, hospitalization_count, adult_population,
        observed_rate_per_100k, risk_adj_rate_per_100k, is_suppressed
    FROM fact_county_pqi
    WHERE coding_system = 'ICD-10' AND year >= 2016
    UNION ALL
    SELECT
        year, 'STATEWIDE' AS county_name, pqi_code, hospitalization_count, adult_population,
        observed_rate_per_100k, risk_adj_rate_per_100k, is_suppressed
    FROM stg_pqi_statewide
    WHERE coding_system = 'ICD-10' AND year >= 2016
)
SELECT
    c.year,
    c.county_name,
    c.pqi_code,
    m.pqi_description,
    m.pqi_domain,
    c.hospitalization_count,
    c.adult_population,
    c.observed_rate_per_100k,
    c.risk_adj_rate_per_100k,
    c.is_suppressed,
    ROUND(
        c.risk_adj_rate_per_100k - LAG(c.risk_adj_rate_per_100k) OVER (
            PARTITION BY c.county_name, c.pqi_code ORDER BY c.year
        ), 1
    ) AS yoy_risk_adj_delta,
    ROUND(
        AVG(c.risk_adj_rate_per_100k) OVER (
            PARTITION BY c.county_name, c.pqi_code
            ORDER BY c.year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 1
    ) AS rolling_3yr_risk_adj_rate,
    CASE
        WHEN c.county_name != 'STATEWIDE' AND c.risk_adj_rate_per_100k IS NOT NULL
        THEN ROUND(100.0 * PERCENT_RANK() OVER (
            PARTITION BY c.year, c.pqi_code, (c.county_name = 'STATEWIDE')
            ORDER BY c.risk_adj_rate_per_100k
        ), 1)
        ELSE NULL
    END AS state_percentile_rank
FROM combined c
LEFT JOIN dim_pqi_measure m ON c.pqi_code = m.pqi_code
ORDER BY c.pqi_code, c.county_name, c.year;

-- -----------------------------------------------------------------------------
-- Mart 2: County Payer Mix Latest Year & Historical Trend (2012-2025)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_county_payer_mix AS
WITH totals AS (
    SELECT
        year,
        county_name,
        SUM(discharges) AS total_reported_discharges,
        SUM(CASE WHEN payer_group = 'Medi-Cal' THEN discharges ELSE 0 END) AS medi_cal_discharges,
        SUM(CASE WHEN payer_group = 'Medicare' THEN discharges ELSE 0 END) AS medicare_discharges,
        SUM(CASE WHEN payer_group = 'Commercial / Private' THEN discharges ELSE 0 END) AS commercial_discharges,
        SUM(CASE WHEN payer_group = 'Self-Pay / Uninsured' THEN discharges ELSE 0 END) AS self_pay_discharges,
        BOOL_OR(has_suppressed_cells) AS any_cell_suppressed
    FROM fact_county_payer
    GROUP BY year, county_name
)
SELECT
    year,
    county_name,
    total_reported_discharges,
    medi_cal_discharges,
    medicare_discharges,
    commercial_discharges,
    self_pay_discharges,
    any_cell_suppressed,
    CASE WHEN total_reported_discharges > 0
         THEN ROUND(100.0 * medi_cal_discharges / total_reported_discharges, 2) END AS medi_cal_share_pct,
    CASE WHEN total_reported_discharges > 0
         THEN ROUND(100.0 * medicare_discharges / total_reported_discharges, 2) END AS medicare_share_pct,
    CASE WHEN total_reported_discharges > 0
         THEN ROUND(100.0 * commercial_discharges / total_reported_discharges, 2) END AS commercial_share_pct,
    CASE WHEN total_reported_discharges > 0
         THEN ROUND(100.0 * self_pay_discharges / total_reported_discharges, 2) END AS self_pay_share_pct
FROM totals
ORDER BY year, county_name;

-- -----------------------------------------------------------------------------
-- Mart 3: Payer Financial Gap (2010-2015 HCAI Comparable Hospitals)
--         Quantifies Medi-Cal discharge share vs. net patient revenue share
--         and average net revenue per inpatient discharge.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_payer_financial_gap AS
WITH yearly AS (
    SELECT
        year,
        payer_group,
        COUNT(DISTINCT oshpd_id) AS hospital_count,
        SUM(COALESCE(discharges, 0)) AS total_discharges,
        SUM(COALESCE(net_patient_revenue, 0)) AS total_net_revenue
    FROM fact_hospital_payer_financial
    GROUP BY year, payer_group
),
with_shares AS (
    SELECT
        year,
        payer_group,
        hospital_count,
        total_discharges,
        total_net_revenue,
        ROUND(100.0 * total_discharges / NULLIF(SUM(total_discharges) OVER (PARTITION BY year), 0), 2) AS discharge_share_pct,
        ROUND(100.0 * total_net_revenue / NULLIF(SUM(total_net_revenue) OVER (PARTITION BY year), 0), 2) AS revenue_share_pct,
        ROUND(total_net_revenue / NULLIF(total_discharges, 0), 0) AS net_rev_per_discharge
    FROM yearly
)
SELECT
    w.*,
    ROUND(w.revenue_share_pct - w.discharge_share_pct, 2) AS share_gap_pp
FROM with_shares w
LEFT JOIN dim_payer p ON w.payer_group = p.payer_group
ORDER BY w.year, COALESCE(p.sort_order, 99);

-- -----------------------------------------------------------------------------
-- Mart 4: Post-Pandemic ED Recovery (2012-2025, indexed to 2019 = 100)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_ed_recovery AS
WITH agg AS (
    SELECT
        e.year,
        c.ca_region,
        COUNT(DISTINCT e.oshpd_id) AS facility_count,
        SUM(e.ed_treat_and_release) AS ed_treat_and_release,
        SUM(e.ed_admitted_inpatient) AS ed_admitted_inpatient,
        SUM(e.ed_total_encounters) AS ed_total_encounters,
        ROUND(100.0 * SUM(e.ed_admitted_inpatient) / NULLIF(SUM(e.ed_total_encounters), 0), 2) AS admit_conversion_pct
    FROM fact_hospital_ed e
    JOIN dim_county c ON e.county_name = c.county_name
    GROUP BY e.year, c.ca_region
),
statewide AS (
    SELECT
        year,
        'STATEWIDE' AS ca_region,
        COUNT(DISTINCT oshpd_id) AS facility_count,
        SUM(ed_treat_and_release) AS ed_treat_and_release,
        SUM(ed_admitted_inpatient) AS ed_admitted_inpatient,
        SUM(ed_total_encounters) AS ed_total_encounters,
        ROUND(100.0 * SUM(ed_admitted_inpatient) / NULLIF(SUM(ed_total_encounters), 0), 2) AS admit_conversion_pct
    FROM fact_hospital_ed
    GROUP BY year
),
combined AS (
    SELECT * FROM agg
    UNION ALL
    SELECT * FROM statewide
),
base_2019 AS (
    SELECT ca_region, ed_total_encounters AS base_encounters_2019, ed_admitted_inpatient AS base_admits_2019
    FROM combined
    WHERE year = 2019
)
SELECT
    c.year,
    c.ca_region,
    c.facility_count,
    c.ed_treat_and_release,
    c.ed_admitted_inpatient,
    c.ed_total_encounters,
    c.admit_conversion_pct,
    ROUND(100.0 * c.ed_total_encounters / NULLIF(b.base_encounters_2019, 0), 1) AS encounters_index_2019,
    ROUND(100.0 * c.ed_admitted_inpatient / NULLIF(b.base_admits_2019, 0), 1) AS admits_index_2019
FROM combined c
LEFT JOIN base_2019 b ON c.ca_region = b.ca_region
ORDER BY c.ca_region, c.year;

-- -----------------------------------------------------------------------------
-- Mart 5: California Hospital HRRP Readmission & Safety-Net Equity Table
--         Enriched with hospital-level 2024 Medi-Cal share, operating margin,
--         staffed beds, and 2025 ED encounters via official OSHPD_ID <-> CCN crosswalk.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_hospital_hrrp_equity AS
WITH latest_payer AS (
    SELECT MAX(year) AS yr FROM mart_county_payer_mix
),
latest_ed AS (
    SELECT MAX(year) AS yr FROM fact_hospital_ed
),
hadr_by_ccn AS (
    SELECT *
    FROM fact_hospital_financial_2024
    WHERE ccn IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (PARTITION BY ccn ORDER BY dis_total DESC) = 1
),
ed_latest_by_oshpd AS (
    SELECT oshpd_id, ed_total_encounters, ed_admit_conversion_pct
    FROM fact_hospital_ed
    WHERE year = (SELECT yr FROM latest_ed)
)
SELECT
    h.ccn,
    xw.oshpd_id,
    d.facility_name,
    d.city,
    d.county_name,
    c.ca_region,
    d.hospital_ownership,
    d.ownership_group,
    d.star_rating,
    h.measure_code,
    h.condition_label,
    h.discharges,
    h.readmissions,
    h.excess_readmission_ratio,
    h.predicted_readm_rate,
    h.expected_readm_rate,
    h.is_penalized_err,
    h.is_suppressed,
    fin.staffed_beds,
    fin.dis_total AS hosp_discharges_2024,
    fin.medi_cal_disch_share_pct AS hosp_medi_cal_share_2024,
    fin.commercial_disch_share_pct AS hosp_commercial_share_2024,
    fin.operating_margin_pct AS hosp_op_margin_2024,
    fin.net_from_operations AS hosp_net_ops_2024,
    fin.net_patient_revenue AS hosp_net_pt_rev_2024,
    ed.ed_total_encounters AS hosp_ed_visits_2025,
    ed.ed_admit_conversion_pct AS hosp_ed_admit_conv_2025,
    pm.medi_cal_share_pct AS county_medi_cal_share_pct,
    pm.commercial_share_pct AS county_commercial_share_pct,
    s.uninsured_pct AS county_uninsured_pct,
    s.diabetes_pct AS county_diabetes_pct,
    s.copd_pct AS county_copd_pct,
    s.food_insecurity_pct AS county_food_insecurity_pct,
    s.disability_pct AS county_disability_pct
FROM fact_cms_hrrp h
JOIN dim_hospital_cms d ON h.ccn = d.ccn
LEFT JOIN dim_hospital_crosswalk xw ON h.ccn = xw.ccn
LEFT JOIN hadr_by_ccn fin ON h.ccn = fin.ccn
LEFT JOIN ed_latest_by_oshpd ed ON xw.oshpd_id = ed.oshpd_id
LEFT JOIN dim_county c ON d.county_name = c.county_name
LEFT JOIN mart_county_payer_mix pm
  ON d.county_name = pm.county_name
 AND pm.year = (SELECT yr FROM latest_payer)
LEFT JOIN fact_county_sdoh s ON d.county_name = s.county_name
ORDER BY h.excess_readmission_ratio DESC NULLS LAST, d.facility_name;

-- -----------------------------------------------------------------------------
-- Mart 5B: 2024 Comparable Hospital Payer Financial Gap (Inpatient + Outpatient Net Rev)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_payer_financial_gap_2024 AS
WITH valid AS (
    SELECT * FROM fact_hospital_financial_2024
    WHERE dis_total > 0 AND net_patient_revenue > 0
),
unpivoted AS (
    SELECT 'Commercial / Private' AS payer_group, COUNT(*) AS hospital_count, SUM(dis_commercial) AS total_discharges, SUM(netrv_commercial) AS total_net_revenue FROM valid
    UNION ALL
    SELECT 'Medi-Cal', COUNT(*), SUM(dis_medi_cal), SUM(netrv_medi_cal) FROM valid
    UNION ALL
    SELECT 'Medicare', COUNT(*), SUM(dis_medicare), SUM(netrv_medicare) FROM valid
    UNION ALL
    SELECT 'Indigent Programs', COUNT(*), SUM(dis_indigent), SUM(netrv_indigent) FROM valid
    UNION ALL
    SELECT 'Other Payers', COUNT(*), SUM(dis_other), SUM(netrv_other) FROM valid
),
tot AS (
    SELECT SUM(total_discharges) AS sum_dis, SUM(total_net_revenue) AS sum_rev FROM unpivoted
)
SELECT
    2024 AS year,
    u.payer_group,
    u.hospital_count,
    u.total_discharges,
    u.total_net_revenue,
    ROUND(100.0 * u.total_discharges / NULLIF(t.sum_dis, 0), 2) AS discharge_share_pct,
    ROUND(100.0 * u.total_net_revenue / NULLIF(t.sum_rev, 0), 2) AS revenue_share_pct,
    ROUND(100.0 * u.total_net_revenue / NULLIF(t.sum_rev, 0) - 100.0 * u.total_discharges / NULLIF(t.sum_dis, 0), 2) AS share_gap_pp,
    ROUND(u.total_net_revenue / NULLIF(u.total_discharges, 0), 0) AS net_rev_per_discharge_all_care
FROM unpivoted u
CROSS JOIN tot t
LEFT JOIN dim_payer p ON u.payer_group = p.payer_group
ORDER BY COALESCE(p.sort_order, 99);

-- -----------------------------------------------------------------------------
-- Mart 5C: Longitudinal County PQI-90 Panel (2016-2024 ICD-10 + yearly Medi-Cal share)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_pqi_panel_2016_2024 AS
SELECT
    p.year,
    p.county_name,
    c.ca_region,
    p.hospitalization_count,
    p.adult_population,
    p.observed_rate_per_100k,
    p.risk_adj_rate_per_100k,
    p.is_suppressed,
    pm.medi_cal_share_pct,
    pm.medicare_share_pct,
    pm.commercial_share_pct,
    pm.total_reported_discharges,
    ps.physician_per_100k,
    ps.np_per_100k,
    ps.pa_per_100k,
    CASE
        WHEN p.year BETWEEN 2016 AND 2019 THEN 'Pre-COVID (2016-2019)'
        WHEN p.year BETWEEN 2020 AND 2022 THEN 'Continuous Enrollment (2020-2022)'
        ELSE 'Unwinding (2023-2024)'
    END AS policy_period
FROM fact_county_pqi p
JOIN dim_county c ON p.county_name = c.county_name
LEFT JOIN mart_county_payer_mix pm ON p.county_name = pm.county_name AND p.year = pm.year
LEFT JOIN fact_county_provider_supply ps ON p.county_name = ps.county_name
WHERE p.coding_system = 'ICD-10' AND p.pqi_code = 90 AND p.year >= 2016
ORDER BY p.county_name, p.year;

-- -----------------------------------------------------------------------------
-- Mart 6: Medicare MS-DRG Cost & Charge Markup Summary (California)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_medicare_drg_summary AS
WITH agg AS (
    SELECT
        drg_code,
        MAX(drg_description) AS drg_description,
        COUNT(DISTINCT ccn) AS hospital_count,
        SUM(total_discharges) AS total_discharges,
        SUM(total_submitted_charges) AS total_submitted_charges,
        SUM(total_all_payments) AS total_all_payments,
        SUM(total_medicare_payments) AS total_medicare_payments,
        ROUND(SUM(total_submitted_charges) / NULLIF(SUM(total_discharges), 0), 0) AS wavg_submitted_charge,
        ROUND(SUM(total_all_payments) / NULLIF(SUM(total_discharges), 0), 0) AS wavg_total_payment,
        ROUND(SUM(total_medicare_payments) / NULLIF(SUM(total_discharges), 0), 0) AS wavg_medicare_payment,
        ROUND(MIN(avg_total_payment), 0) AS min_hosp_avg_payment,
        ROUND(MAX(avg_total_payment), 0) AS max_hosp_avg_payment
    FROM fact_cms_drg
    GROUP BY drg_code
)
SELECT
    *,
    ROUND(wavg_submitted_charge / NULLIF(wavg_medicare_payment, 0), 2) AS charge_to_medicare_ratio,
    ROW_NUMBER() OVER (ORDER BY total_medicare_payments DESC) AS payment_rank
FROM agg
ORDER BY total_medicare_payments DESC;

-- -----------------------------------------------------------------------------
-- Mart 7: Unified 58-County Executive Scorecard (latest complete year per source)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_county_overview AS
WITH latest_yr AS (
    SELECT
        (SELECT MAX(year) FROM fact_county_pqi WHERE coding_system = 'ICD-10' AND pqi_code = 90) AS pqi_yr,
        (SELECT MAX(year) FROM mart_county_payer_mix) AS payer_yr,
        (SELECT MAX(year) FROM fact_hospital_ed) AS ed_yr
),
pqi_latest AS (
    SELECT
        county_name,
        year AS pqi_year,
        hospitalization_count AS pqi_overall_count,
        adult_population AS pqi_adult_pop,
        observed_rate_per_100k AS pqi_overall_obs_rate,
        risk_adj_rate_per_100k AS pqi_overall_risk_adj_rate,
        is_suppressed AS pqi_suppressed
    FROM fact_county_pqi
    WHERE coding_system = 'ICD-10'
      AND pqi_code = 90
      AND year = (SELECT pqi_yr FROM latest_yr)
),
pqi_2019 AS (
    SELECT county_name, risk_adj_rate_per_100k AS pqi_risk_adj_2019
    FROM fact_county_pqi
    WHERE coding_system = 'ICD-10' AND pqi_code = 90 AND year = 2019
),
ed_latest AS (
    SELECT
        county_name,
        COUNT(DISTINCT oshpd_id) AS ed_facility_count,
        SUM(ed_total_encounters) AS ed_total_encounters,
        SUM(ed_admitted_inpatient) AS ed_admitted_inpatient,
        ROUND(100.0 * SUM(ed_admitted_inpatient) / NULLIF(SUM(ed_total_encounters), 0), 2) AS ed_admit_conv_pct
    FROM fact_hospital_ed
    WHERE year = (SELECT ed_yr FROM latest_yr)
    GROUP BY county_name
),
cms_hosp_county AS (
    SELECT
        county_name,
        COUNT(DISTINCT ccn) AS cms_hospital_count,
        ROUND(AVG(star_rating), 2) AS avg_cms_star_rating,
        COUNT(DISTINCT ccn) FILTER (WHERE ownership_group = 'Government / Public') AS public_hospital_count
    FROM dim_hospital_cms
    GROUP BY county_name
),
hrrp_county AS (
    SELECT
        county_name,
        COUNT(*) FILTER (WHERE excess_readmission_ratio IS NOT NULL) AS hrrp_measure_count,
        COUNT(*) FILTER (WHERE is_penalized_err) AS hrrp_penalized_count,
        ROUND(AVG(excess_readmission_ratio), 3) AS avg_hrrp_err,
        ROUND(100.0 * COUNT(*) FILTER (WHERE is_penalized_err)
              / NULLIF(COUNT(*) FILTER (WHERE excess_readmission_ratio IS NOT NULL), 0), 1) AS hrrp_penalized_pct
    FROM fact_cms_hrrp
    GROUP BY county_name
)
SELECT
    c.county_name,
    c.county_fips,
    c.ca_region,
    c.total_population,
    c.adult_population_18plus,
    p.pqi_year,
    p.pqi_overall_count,
    p.pqi_overall_obs_rate,
    p.pqi_overall_risk_adj_rate,
    p.pqi_suppressed,
    ROUND(p.pqi_overall_risk_adj_rate - p19.pqi_risk_adj_2019, 1) AS pqi_change_since_2019,
    pm.year AS payer_year,
    pm.total_reported_discharges,
    pm.medi_cal_share_pct,
    pm.medicare_share_pct,
    pm.commercial_share_pct,
    pm.self_pay_share_pct,
    COALESCE(ed.ed_facility_count, 0) AS ed_facility_count,
    ed.ed_total_encounters,
    ed.ed_admitted_inpatient,
    ed.ed_admit_conv_pct,
    ROUND(1000.0 * ed.ed_total_encounters / NULLIF(c.total_population, 0), 1) AS ed_encounters_per_1k_pop,
    COALESCE(ch.cms_hospital_count, 0) AS cms_hospital_count,
    ch.avg_cms_star_rating,
    COALESCE(ch.public_hospital_count, 0) AS public_hospital_count,
    COALESCE(hr.hrrp_measure_count, 0) AS hrrp_measure_count,
    COALESCE(hr.hrrp_penalized_count, 0) AS hrrp_penalized_count,
    hr.avg_hrrp_err,
    hr.hrrp_penalized_pct,
    s.uninsured_pct,
    s.diabetes_pct,
    s.copd_pct,
    s.hypertension_pct,
    s.asthma_pct,
    s.obesity_pct,
    s.smoking_pct,
    s.disability_pct,
    s.food_insecurity_pct,
    s.housing_insecurity_pct,
    s.transport_barrier_pct,
    s.snap_receipt_pct,
    s.fair_poor_health_pct,
    ps.physician_per_100k,
    ps.np_per_100k,
    ps.pa_per_100k,
    ps.total_clinicians_per_100k,
    ps.phys_retiring_5yr_pct,
    fin_c.avg_hosp_operating_margin_pct_2024,
    fin_c.comparable_hosp_count_2024
FROM dim_county c
LEFT JOIN pqi_latest p ON c.county_name = p.county_name
LEFT JOIN pqi_2019 p19 ON c.county_name = p19.county_name
LEFT JOIN mart_county_payer_mix pm
  ON c.county_name = pm.county_name
 AND pm.year = (SELECT payer_yr FROM latest_yr)
LEFT JOIN ed_latest ed ON c.county_name = ed.county_name
LEFT JOIN cms_hosp_county ch ON c.county_name = ch.county_name
LEFT JOIN hrrp_county hr ON c.county_name = hr.county_name
LEFT JOIN fact_county_sdoh s ON c.county_name = s.county_name
LEFT JOIN fact_county_provider_supply ps ON c.county_name = ps.county_name
LEFT JOIN (
    SELECT
        county_name,
        COUNT(*) AS comparable_hosp_count_2024,
        ROUND(AVG(operating_margin_pct), 2) AS avg_hosp_operating_margin_pct_2024
    FROM fact_hospital_financial_2024
    WHERE dis_total > 0 AND operating_margin_pct BETWEEN -100 AND 100
    GROUP BY county_name
) fin_c ON c.county_name = fin_c.county_name
ORDER BY c.county_name;
