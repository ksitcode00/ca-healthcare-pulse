-- =============================================================================
-- 02_star_schema.sql
-- Purpose: Build dimensional star schema (5 dimensions + 6 fact tables)
--          separating clean entity attributes from grain-specific facts.
-- =============================================================================

-- Dimension 1: California's 58 canonical counties + region & population
CREATE OR REPLACE TABLE dim_county AS
WITH pop AS (
    SELECT
        county_name,
        MAX(county_fips) AS county_fips,
        MAX(total_population) AS total_population,
        MAX(adult_population_18plus) AS adult_population_18plus
    FROM stg_cdc_places
    GROUP BY county_name
)
SELECT
    county_name,
    county_fips,
    total_population,
    adult_population_18plus,
    CASE
        WHEN county_name IN ('Alameda','Contra Costa','Marin','Napa','San Francisco','San Mateo','Santa Clara','Solano','Sonoma')
            THEN 'Bay Area'
        WHEN county_name IN ('Imperial','Los Angeles','Orange','Riverside','San Bernardino','San Diego','Ventura')
            THEN 'Southern California'
        WHEN county_name IN ('Fresno','Kern','Kings','Madera','Merced','San Joaquin','Stanislaus','Tulare')
            THEN 'Central Valley'
        WHEN county_name IN ('El Dorado','Placer','Sacramento','Sutter','Yolo','Yuba')
            THEN 'Sacramento Metro'
        WHEN county_name IN ('Monterey','San Benito','San Luis Obispo','Santa Barbara','Santa Cruz')
            THEN 'Central Coast'
        ELSE 'Northern & Sierra'
    END AS ca_region
FROM pop
ORDER BY county_name;

-- Dimension 2: PQI Measure Catalog
CREATE OR REPLACE TABLE dim_pqi_measure AS
SELECT DISTINCT
    pqi_code,
    pqi_description,
    CASE
        WHEN pqi_code IN (90, 91, 92, 93) THEN 'Composite'
        WHEN pqi_code IN (1, 3, 14, 16) THEN 'Diabetes'
        WHEN pqi_code IN (2, 10, 11, 12) THEN 'Acute'
        ELSE 'Chronic'
    END AS pqi_domain,
    (pqi_code IN (90, 91, 92, 93)) AS is_composite
FROM stg_pqi_statewide
ORDER BY pqi_code;

-- Dimension 3: Payer Catalog
CREATE OR REPLACE TABLE dim_payer AS
SELECT * FROM (VALUES
    ('Medi-Cal', 'Public Safety-Net', 1),
    ('Medicare', 'Public Senior/Disabled', 2),
    ('Commercial / Private', 'Commercial Insurance', 3),
    ('Self-Pay / Uninsured', 'Uninsured / Self-Pay', 4),
    ('Indigent Programs', 'County Safety-Net', 5),
    ('Other / Government / WC', 'Other', 6),
    ('Other Payers', 'Other', 7)
) AS t(payer_group, payer_category, sort_order);

-- Dimension 4: California CMS Hospitals (keyed by 6-digit CCN)
CREATE OR REPLACE TABLE dim_hospital_cms AS
SELECT
    ccn,
    facility_name,
    address,
    city,
    zip5,
    county_name,
    hospital_type,
    hospital_ownership,
    ownership_group,
    has_emergency_services,
    star_rating
FROM stg_cms_hospital_info
ORDER BY ccn;

-- Dimension 5: California HCAI ED Facilities (latest observed attributes)
CREATE OR REPLACE TABLE dim_hospital_hcai AS
SELECT
    oshpd_id,
    facility_name,
    county_name,
    er_service_level,
    MIN(year) AS first_ed_year,
    MAX(year) AS latest_ed_year
FROM stg_ed_facility
GROUP BY oshpd_id, facility_name, county_name, er_service_level
QUALIFY ROW_NUMBER() OVER (PARTITION BY oshpd_id ORDER BY MAX(year) DESC, facility_name) = 1;

-- Fact 1: County PQI Preventable Hospitalizations (2005-2024, ICD-9 & ICD-10)
CREATE OR REPLACE TABLE fact_county_pqi AS
SELECT
    p.year,
    p.county_name,
    p.pqi_code,
    p.coding_system,
    p.hospitalization_count,
    p.adult_population,
    p.observed_rate_per_100k,
    p.risk_adj_rate_per_100k,
    p.is_suppressed,
    p.annotation_code,
    p.annotation_desc
FROM stg_pqi_county p
INNER JOIN dim_county c ON p.county_name = c.county_name;

-- Fact 2: Hospital ED Encounters (2012-2025, pivoted to 1 row per hospital-year)
CREATE OR REPLACE TABLE fact_hospital_ed AS
SELECT
    e.year,
    e.oshpd_id,
    MAX(e.facility_name) AS facility_name,
    e.county_name,
    MAX(e.er_service_level) AS er_service_level,
    COALESCE(SUM(CASE WHEN e.encounter_type = 'ED_Visit' THEN e.encounter_count END), 0) AS ed_treat_and_release,
    COALESCE(SUM(CASE WHEN e.encounter_type = 'ED_Admit' THEN e.encounter_count END), 0) AS ed_admitted_inpatient,
    COALESCE(SUM(e.encounter_count), 0) AS ed_total_encounters,
    CASE
        WHEN COALESCE(SUM(e.encounter_count), 0) > 0
        THEN ROUND(100.0 * COALESCE(SUM(CASE WHEN e.encounter_type = 'ED_Admit' THEN e.encounter_count END), 0)
                   / SUM(e.encounter_count), 2)
        ELSE NULL
    END AS ed_admit_conversion_pct
FROM stg_ed_facility e
INNER JOIN dim_county c ON e.county_name = c.county_name
GROUP BY e.year, e.oshpd_id, e.county_name;

-- Fact 3: County Inpatient Expected Payer Mix (2012-2025, harmonized payer groups)
CREATE OR REPLACE TABLE fact_county_payer AS
SELECT
    p.year,
    p.county_name,
    p.payer_group,
    SUM(CASE WHEN NOT p.is_suppressed THEN COALESCE(p.discharges, 0) ELSE 0 END) AS discharges,
    BOOL_OR(p.is_suppressed) AS has_suppressed_cells,
    COUNT(*) FILTER (WHERE p.is_suppressed) AS suppressed_subcategories
FROM stg_payer_county p
INNER JOIN dim_county c ON p.county_name = c.county_name
GROUP BY p.year, p.county_name, p.payer_group;

-- Fact 4: Historical Hospital Payer Discharges & Net Patient Revenue (2010-2015)
CREATE OR REPLACE TABLE fact_hospital_payer_financial AS
WITH disch AS (
    SELECT
        year, oshpd_id, county_name, payer_group,
        MAX(facility_name) AS facility_name,
        MAX(ownership_type) AS ownership_type,
        MAX(teaching_status) AS teaching_status,
        MAX(rural_status) AS rural_status,
        MAX(licensed_beds) AS licensed_beds,
        SUM(payer_discharges) AS discharges,
        MAX(total_discharges) AS facility_total_discharges
    FROM stg_hcai_payer_disch_hist
    GROUP BY year, oshpd_id, county_name, payer_group
),
rev AS (
    SELECT
        year, oshpd_id, payer_group,
        SUM(payer_net_revenue) AS net_patient_revenue,
        MAX(total_net_revenue) AS facility_total_net_revenue
    FROM stg_hcai_payer_rev_hist
    GROUP BY year, oshpd_id, payer_group
)
SELECT
    d.year,
    d.oshpd_id,
    d.facility_name,
    d.county_name,
    d.ownership_type,
    d.teaching_status,
    d.rural_status,
    d.licensed_beds,
    d.payer_group,
    d.discharges,
    d.facility_total_discharges,
    r.net_patient_revenue,
    r.facility_total_net_revenue,
    CASE WHEN d.discharges > 0 AND r.net_patient_revenue IS NOT NULL
         THEN r.net_patient_revenue / d.discharges
         ELSE NULL
    END AS net_rev_per_discharge
FROM disch d
LEFT JOIN rev r
  ON d.year = r.year
 AND d.oshpd_id = r.oshpd_id
 AND d.payer_group = r.payer_group
INNER JOIN dim_county c ON d.county_name = c.county_name;

-- Fact 5: CMS FY 2026 Hospital Readmissions Reduction Program (California)
CREATE OR REPLACE TABLE fact_cms_hrrp AS
SELECT
    h.ccn,
    d.county_name,
    h.measure_code,
    h.condition_label,
    h.discharges,
    h.readmissions,
    h.excess_readmission_ratio,
    h.predicted_readm_rate,
    h.expected_readm_rate,
    (h.excess_readmission_ratio > 1.0) AS is_penalized_err,
    h.is_suppressed,
    h.start_date,
    h.end_date
FROM stg_cms_hrrp h
LEFT JOIN dim_hospital_cms d ON h.ccn = d.ccn;

-- Fact 6: CMS Medicare Inpatient Utilization & Payment by Hospital & MS-DRG
CREATE OR REPLACE TABLE fact_cms_drg AS
SELECT
    g.ccn,
    d.county_name,
    g.drg_code,
    g.drg_description,
    g.total_discharges,
    g.avg_submitted_charge,
    g.avg_total_payment,
    g.avg_medicare_payment,
    ROUND(g.total_discharges * g.avg_submitted_charge, 2) AS total_submitted_charges,
    ROUND(g.total_discharges * g.avg_total_payment, 2) AS total_all_payments,
    ROUND(g.total_discharges * g.avg_medicare_payment, 2) AS total_medicare_payments,
    CASE WHEN g.avg_medicare_payment > 0
         THEN ROUND(g.avg_submitted_charge / g.avg_medicare_payment, 2)
         ELSE NULL
    END AS charge_to_medicare_ratio
FROM stg_cms_drg g
LEFT JOIN dim_hospital_cms d ON g.ccn = d.ccn;

-- Wide County SDOH / Chronic Disease Feature Table (from CDC PLACES)
CREATE OR REPLACE TABLE fact_county_sdoh AS
SELECT
    county_name,
    MAX(CASE WHEN measure_id = 'ACCESS2'     THEN pct_value END) AS uninsured_pct,
    MAX(CASE WHEN measure_id = 'DIABETES'    THEN pct_value END) AS diabetes_pct,
    MAX(CASE WHEN measure_id = 'COPD'        THEN pct_value END) AS copd_pct,
    MAX(CASE WHEN measure_id = 'BPHIGH'      THEN pct_value END) AS hypertension_pct,
    MAX(CASE WHEN measure_id = 'CASTHMA'     THEN pct_value END) AS asthma_pct,
    MAX(CASE WHEN measure_id = 'CHD'         THEN pct_value END) AS chd_pct,
    MAX(CASE WHEN measure_id = 'OBESITY'     THEN pct_value END) AS obesity_pct,
    MAX(CASE WHEN measure_id = 'CSMOKING'    THEN pct_value END) AS smoking_pct,
    MAX(CASE WHEN measure_id = 'DISABILITY'  THEN pct_value END) AS disability_pct,
    MAX(CASE WHEN measure_id = 'DEPRESSION'  THEN pct_value END) AS depression_pct,
    MAX(CASE WHEN measure_id = 'CHECKUP'     THEN pct_value END) AS annual_checkup_pct,
    MAX(CASE WHEN measure_id = 'FOODINSECU'  THEN pct_value END) AS food_insecurity_pct,
    MAX(CASE WHEN measure_id = 'HOUSINSECU'  THEN pct_value END) AS housing_insecurity_pct,
    MAX(CASE WHEN measure_id = 'LACKTRPT'    THEN pct_value END) AS transport_barrier_pct,
    MAX(CASE WHEN measure_id = 'SHUTUTILITY' THEN pct_value END) AS utility_threat_pct,
    MAX(CASE WHEN measure_id = 'FOODSTAMP'   THEN pct_value END) AS snap_receipt_pct,
    MAX(CASE WHEN measure_id = 'GHLTH'       THEN pct_value END) AS fair_poor_health_pct
FROM stg_cdc_places
GROUP BY county_name;

-- Dimension 6: Official Hospital Crosswalk (OSHPD_ID / HCAI_ID <-> CMS 6-digit CCN)
-- Prioritizes HADR 2024 exact acute reporting link, backfilled by official Oct 2024 ELMS-ASPEN-OSHPD crosswalk
CREATE OR REPLACE TABLE dim_hospital_crosswalk AS
WITH hadr_link AS (
    SELECT
        ccn,
        oshpd_id,
        'HADR_2024' AS link_source,
        1 AS priority
    FROM stg_hadr_2024
    WHERE ccn IS NOT NULL AND oshpd_id IS NOT NULL
      AND LENGTH(ccn) = 6
      AND dis_total > 0
),
cw_link AS (
    SELECT
        ccn,
        oshpd_id,
        'ELMS_ASPEN_OSHPD' AS link_source,
        2 AS priority
    FROM stg_facility_crosswalk
    WHERE ccn IS NOT NULL AND oshpd_id IS NOT NULL
      AND LENGTH(ccn) = 6
      AND (facility_type_desc ILIKE '%Hospital%' OR facility_type_desc = '')
),
unioned AS (
    SELECT * FROM hadr_link
    UNION ALL
    SELECT * FROM cw_link
)
SELECT
    ccn,
    oshpd_id,
    link_source
FROM unioned
QUALIFY ROW_NUMBER() OVER (PARTITION BY ccn ORDER BY priority, oshpd_id) = 1;

-- Fact 7: 2024 CA HCAI Comparable Hospital Financials & Payer Mix (Hospital-level)
-- Rolls up mid-year ownership-change split filings (e.g., UCI Health / UCLA 2024 acquisitions)
-- to exactly 1 row per oshpd_id: sums flow metrics and keeps latest-period attributes.
CREATE OR REPLACE TABLE fact_hospital_financial_2024 AS
WITH comp AS (
    SELECT h.*
    FROM stg_hadr_2024 h
    INNER JOIN dim_county c ON h.county_name = c.county_name
    WHERE h.hospital_type = 'Comparable'
),
latest_attr AS (
    SELECT
        oshpd_id,
        ccn,
        facility_name,
        county_name,
        hospital_type,
        ownership_type,
        teaching_rural,
        licensed_beds,
        staffed_beds
    FROM comp
    QUALIFY ROW_NUMBER() OVER (PARTITION BY oshpd_id ORDER BY end_date DESC NULLS LAST, dis_total DESC) = 1
),
summed_flows AS (
    SELECT
        oshpd_id,
        COUNT(*) AS filing_periods_2024,
        SUM(COALESCE(report_days, 0)) AS total_report_days_2024,
        SUM(er_visits_2024) AS er_visits_2024,
        SUM(dis_medicare) AS dis_medicare,
        SUM(dis_medi_cal) AS dis_medi_cal,
        SUM(dis_commercial) AS dis_commercial,
        SUM(dis_indigent) AS dis_indigent,
        SUM(dis_other) AS dis_other,
        SUM(dis_total) AS dis_total,
        SUM(netrv_medicare) AS netrv_medicare,
        SUM(netrv_medi_cal) AS netrv_medi_cal,
        SUM(netrv_commercial) AS netrv_commercial,
        SUM(netrv_indigent) AS netrv_indigent,
        SUM(netrv_other) AS netrv_other,
        SUM(net_patient_revenue) AS net_patient_revenue,
        SUM(other_operating_revenue) AS other_operating_revenue,
        SUM(COALESCE(net_from_operations, 0)) AS net_from_operations,
        SUM(COALESCE(net_income, 0)) AS net_income
    FROM comp
    GROUP BY oshpd_id
)
SELECT
    a.oshpd_id,
    a.ccn,
    a.facility_name,
    a.county_name,
    a.hospital_type,
    a.ownership_type,
    a.teaching_rural,
    a.licensed_beds,
    a.staffed_beds,
    f.filing_periods_2024,
    f.total_report_days_2024,
    f.er_visits_2024,
    f.dis_medicare,
    f.dis_medi_cal,
    f.dis_commercial,
    f.dis_indigent,
    f.dis_other,
    f.dis_total,
    f.netrv_medicare,
    f.netrv_medi_cal,
    f.netrv_commercial,
    f.netrv_indigent,
    f.netrv_other,
    f.net_patient_revenue,
    f.other_operating_revenue,
    f.net_from_operations,
    f.net_income,
    CASE WHEN f.dis_total > 0 THEN ROUND(100.0 * f.dis_medi_cal / f.dis_total, 2) END AS medi_cal_disch_share_pct,
    CASE WHEN f.dis_total > 0 THEN ROUND(100.0 * f.dis_medicare / f.dis_total, 2) END AS medicare_disch_share_pct,
    CASE WHEN f.dis_total > 0 THEN ROUND(100.0 * f.dis_commercial / f.dis_total, 2) END AS commercial_disch_share_pct,
    CASE WHEN (f.net_patient_revenue + f.other_operating_revenue) > 0
         THEN ROUND(100.0 * f.net_from_operations / (f.net_patient_revenue + f.other_operating_revenue), 2)
    END AS operating_margin_pct
FROM latest_attr a
INNER JOIN summed_flows f ON a.oshpd_id = f.oshpd_id;

-- Fact 8: County Provider Supply & 5-Year Physician Retirement Share (58 counties)
CREATE OR REPLACE TABLE fact_county_provider_supply AS
WITH sup AS (
    SELECT
        county_name,
        MAX(CASE WHEN license_type = 'Physician' THEN cty_provider_per_100k END) AS physician_per_100k,
        MAX(CASE WHEN license_type = 'Nurse Practitioner' THEN cty_provider_per_100k END) AS np_per_100k,
        MAX(CASE WHEN license_type = 'Physician Assistant' THEN cty_provider_per_100k END) AS pa_per_100k
    FROM stg_provider_supply
    GROUP BY county_name
),
ret AS (
    SELECT
        county_name,
        ROUND(100.0 * SUM(COALESCE(pct_phys, 0)), 1) AS phys_retiring_5yr_pct
    FROM (
        SELECT county_name, years_to_retirement, MAX(pct_phys) AS pct_phys
        FROM stg_physician_retirement
        WHERE years_to_retirement IN ('0-2 years', '3-5 years')
        GROUP BY county_name, years_to_retirement
    ) t
    GROUP BY county_name
)
SELECT
    c.county_name,
    s.physician_per_100k,
    s.np_per_100k,
    s.pa_per_100k,
    ROUND(COALESCE(s.physician_per_100k, 0) + COALESCE(s.np_per_100k, 0) + COALESCE(s.pa_per_100k, 0), 1) AS total_clinicians_per_100k,
    r.phys_retiring_5yr_pct
FROM dim_county c
LEFT JOIN sup s ON c.county_name = s.county_name
LEFT JOIN ret r ON c.county_name = r.county_name
ORDER BY c.county_name;
