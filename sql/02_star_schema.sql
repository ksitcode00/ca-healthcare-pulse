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
