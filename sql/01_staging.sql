-- =============================================================================
-- 01_staging.sql
-- Purpose: Clean, normalize, type-cast, and harmonize 9 official public tables
--          into DuckDB staging views/tables before building the star schema.
-- Key Data Engineering Controls:
--   * Reusable norm_county() SQL macro fixes casing, whitespace & "County" suffixes
--   * CMS CCN (Facility ID) preserved as zero-padded VARCHAR(6)
--   * HCAI PQI ICD-9 (2005-2015) and ICD-10 (2016-2024) unified with coding_system flag
--   * Small-cell & complementary privacy suppression preserved as boolean flags
--   * 'STATEWIDE' and 'Out of State/Homeless'/'Unknown' separated to avoid double-counting
-- =============================================================================

CREATE OR REPLACE MACRO norm_county(raw_name) AS (
    CASE
        WHEN raw_name IS NULL THEN NULL
        WHEN UPPER(TRIM(raw_name)) IN ('STATEWIDE', 'CALIFORNIA', 'UNKNOWN', 'OUT OF STATE/HOMELESS') THEN UPPER(TRIM(raw_name))
        ELSE list_aggr(
            list_transform(
                string_split(
                    REGEXP_REPLACE(
                        REGEXP_REPLACE(LOWER(TRIM(raw_name)), '\s+county$', ''),
                        '\s+', ' ', 'g'
                    ),
                    ' '
                ),
                lambda w: UPPER(LEFT(w, 1)) || SUBSTRING(w, 2)
            ),
            'string_agg', ' '
        )
    END
);

CREATE OR REPLACE MACRO parse_money(raw_val) AS (
    TRY_CAST(NULLIF(REPLACE(REPLACE(REPLACE(TRIM(raw_val), '$', ''), ',', ''), ' ', ''), '') AS DOUBLE)
);

CREATE OR REPLACE MACRO parse_pct(raw_val) AS (
    TRY_CAST(NULLIF(REPLACE(REPLACE(TRIM(raw_val), '%', ''), ',', ''), '') AS DOUBLE)
);

CREATE OR REPLACE MACRO parse_num(raw_val) AS (
    TRY_CAST(NULLIF(REPLACE(REPLACE(TRIM(raw_val), ',', ''), ' ', ''), '') AS DOUBLE)
);

-- -----------------------------------------------------------------------------
-- 1. CA HCAI Preventable Hospitalizations (PQI) by County (2005-2024)
--    Unifies ICD-9 (2005-2015) and ICD-10 (2016-2024) into tidy long grain:
--    1 row per (year, county_name, pqi_code, coding_system)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_pqi_all AS
WITH raw AS (
    SELECT * FROM read_csv_auto('data/raw/hcai_pqi_county.csv', all_varchar=true, header=true)
),
unioned AS (
    SELECT
        TRY_CAST(Year AS INTEGER) AS year,
        norm_county(County) AS county_name,
        TRY_CAST(PQI AS INTEGER) AS pqi_code,
        -- Harmonize renamed PQI labels across years (e.g., Overall Composite -> Prevention Quality Overall Composite)
        CASE TRY_CAST(PQI AS INTEGER)
            WHEN 90 THEN 'Prevention Quality Overall Composite'
            WHEN 91 THEN 'Prevention Quality Acute Composite'
            WHEN 92 THEN 'Prevention Quality Chronic Composite'
            WHEN 93 THEN 'Diabetes Composite'
            ELSE TRIM(PQIDescription)
        END AS pqi_description,
        'ICD-9' AS coding_system,
        parse_num(Count_ICD9) AS hospitalization_count,
        parse_num(Population_ICD9) AS adult_population,
        parse_num(ObsRate_ICD9) AS observed_rate_per_100k,
        parse_num(RiskAdjRate_ICD9) AS risk_adj_rate_per_100k,
        TRIM(COALESCE(AnnotationCode, '')) AS annotation_code,
        TRIM(COALESCE(AnnotationDesc, '')) AS annotation_desc
    FROM raw
    WHERE (
        NULLIF(TRIM(Count_ICD9), '') IS NOT NULL
        OR NULLIF(TRIM(ObsRate_ICD9), '') IS NOT NULL
        OR TRY_CAST(Year AS INTEGER) <= 2015
    )

    UNION ALL

    SELECT
        TRY_CAST(Year AS INTEGER) AS year,
        norm_county(County) AS county_name,
        TRY_CAST(PQI AS INTEGER) AS pqi_code,
        CASE TRY_CAST(PQI AS INTEGER)
            WHEN 90 THEN 'Prevention Quality Overall Composite'
            WHEN 91 THEN 'Prevention Quality Acute Composite'
            WHEN 92 THEN 'Prevention Quality Chronic Composite'
            WHEN 93 THEN 'Diabetes Composite'
            ELSE TRIM(PQIDescription)
        END AS pqi_description,
        'ICD-10' AS coding_system,
        parse_num(Count_ICD10) AS hospitalization_count,
        parse_num(Population_ICD10) AS adult_population,
        parse_num(ObsRate_ICD10) AS observed_rate_per_100k,
        parse_num(RiskAdjRate_ICD10) AS risk_adj_rate_per_100k,
        TRIM(COALESCE(AnnotationCode, '')) AS annotation_code,
        TRIM(COALESCE(AnnotationDesc, '')) AS annotation_desc
    FROM raw
    WHERE (
        NULLIF(TRIM(Count_ICD10), '') IS NOT NULL
        OR NULLIF(TRIM(ObsRate_ICD10), '') IS NOT NULL
        OR TRY_CAST(Year AS INTEGER) >= 2016
    )
)
SELECT
    year,
    county_name,
    pqi_code,
    pqi_description,
    coding_system,
    hospitalization_count,
    adult_population,
    observed_rate_per_100k,
    risk_adj_rate_per_100k,
    annotation_code,
    annotation_desc,
    (annotation_code IN ('1', '2')) AS is_suppressed
FROM unioned
-- Drop empty ICD-9 rows emitted in >=2016 or empty ICD-10 rows emitted in <=2015
WHERE NOT (
    (year >= 2016 AND coding_system = 'ICD-9' AND observed_rate_per_100k IS NULL AND hospitalization_count IS NULL)
    OR (year <= 2015 AND coding_system = 'ICD-10' AND observed_rate_per_100k IS NULL AND hospitalization_count IS NULL)
)
-- Keep canonical 2015 transition strictly tagged once per coding system (note: 2015 has partial ICD-9/10 transition in CA)
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY year, county_name, pqi_code, coding_system
    ORDER BY (observed_rate_per_100k IS NOT NULL) DESC, (hospitalization_count IS NOT NULL) DESC
) = 1;

-- Separate Statewide benchmark from 58-county table so county sums never double-count
CREATE OR REPLACE TABLE stg_pqi_statewide AS
SELECT * FROM stg_pqi_all WHERE county_name = 'STATEWIDE';

CREATE OR REPLACE TABLE stg_pqi_county AS
SELECT * FROM stg_pqi_all WHERE county_name != 'STATEWIDE';

-- -----------------------------------------------------------------------------
-- 2. CA HCAI Hospital ED Encounters by Facility (2012-2025)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_ed_facility AS
SELECT
    TRY_CAST(year AS INTEGER) AS year,
    TRIM(oshpd_id) AS oshpd_id,
    TRIM(facility_name) AS facility_name,
    norm_county(county_name) AS county_name,
    COALESCE(NULLIF(TRIM(er_service_level_desc), ''), 'UNSPECIFIED') AS er_service_level,
    TRIM(type) AS encounter_type,
    TRY_CAST(parse_num(count) AS BIGINT) AS encounter_count
FROM read_csv_auto('data/raw/hcai_ed_facility.csv', all_varchar=true, header=true)
WHERE norm_county(county_name) IS NOT NULL
  AND TRY_CAST(year AS INTEGER) IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 3. CA HCAI Inpatient Expected Payer by Patient County (2012-2025)
--    Preserves AnnotationCode 1 (small numbers) & 2 (complementary suppression)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_payer_county AS
SELECT
    TRY_CAST(dsch_yr AS INTEGER) AS year,
    norm_county(patcnty1) AS county_name,
    TRIM(pay_cat1) AS payer_raw,
    CASE
        WHEN TRIM(pay_cat1) = 'Medi-Cal' THEN 'Medi-Cal'
        WHEN TRIM(pay_cat1) = 'Medicare' THEN 'Medicare'
        WHEN TRIM(pay_cat1) = 'Private Coverage' THEN 'Commercial / Private'
        WHEN TRIM(pay_cat1) = 'Self-Pay' THEN 'Self-Pay / Uninsured'
        WHEN TRIM(pay_cat1) IN ('County Indigent Program', 'Other Indigent') THEN 'Indigent Programs'
        ELSE 'Other / Government / WC'
    END AS payer_group,
    TRY_CAST(parse_num(Discharges) AS BIGINT) AS discharges,
    TRIM(COALESCE(AnnotationCode, '')) AS annotation_code,
    TRIM(COALESCE(AnnotationDesc, '')) AS annotation_desc,
    (TRIM(COALESCE(AnnotationCode, '')) IN ('1', '2')) AS is_suppressed
FROM read_csv_auto('data/raw/hcai_payer_county.csv', all_varchar=true, header=true)
WHERE TRY_CAST(dsch_yr AS INTEGER) IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 4. CA HCAI Hospital Discharges & Net Patient Revenue by Payer (2010-2015)
--    Historical facility-level financial benchmark showing Medi-Cal vs Commercial
--    discharge share vs. net patient revenue share gap.
--    Note: Fixes casing duplicates (112 raw -> 58 canonical counties), trailing
--    whitespace on payer labels, and double-space column name in revenue CSV.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_hcai_payer_disch_hist AS
SELECT
    TRY_CAST(Year AS INTEGER) AS year,
    TRIM(OSHPD_ID) AS oshpd_id,
    TRIM("Facility Name") AS facility_name,
    norm_county(County) AS county_name,
    TRIM("Type of Ownership") AS ownership_type,
    TRIM("Hospital Type") AS hospital_type,
    COALESCE(NULLIF(TRIM(Teaching), ''), 'Non-Teaching') AS teaching_status,
    COALESCE(NULLIF(TRIM("Small/Rural"), ''), 'Non-Rural') AS rural_status,
    TRY_CAST(parse_num("Licensed Beds") AS INTEGER) AS licensed_beds,
    TRY_CAST(parse_num("Discharge by Payer") AS DOUBLE) AS payer_discharges,
    TRY_CAST(parse_num("Total Discharges") AS DOUBLE) AS total_discharges,
    parse_pct("Discharge Payer Percent") AS discharge_payer_pct,
    CASE TRIM(Payer)
        WHEN 'MediCal' THEN 'Medi-Cal'
        WHEN 'Medicare' THEN 'Medicare'
        WHEN 'Other 3rd Party (Private Ins.)' THEN 'Commercial / Private'
        WHEN 'County/Other Indigent' THEN 'Indigent Programs'
        ELSE 'Other Payers'
    END AS payer_group
FROM read_csv_auto('data/raw/hcai_payer_discharges.csv', all_varchar=true, header=true)
WHERE TRY_CAST(Year AS INTEGER) IS NOT NULL
  AND TRIM("Hospital Type") = 'Comparable';

CREATE OR REPLACE TABLE stg_hcai_payer_rev_hist AS
SELECT
    TRY_CAST(Year AS INTEGER) AS year,
    TRIM(OSHPD_ID) AS oshpd_id,
    TRIM("Facility Name") AS facility_name,
    norm_county(County) AS county_name,
    TRIM("Type of Ownership") AS ownership_type,
    TRIM("Hospital Type") AS hospital_type,
    parse_money("Total by Payer") AS payer_net_revenue,
    parse_money("Total  Net Patient Rev") AS total_net_revenue,
    parse_pct("Net Patient Rev Payer Percent") AS revenue_payer_pct,
    CASE TRIM(Payer)
        WHEN 'MediCal' THEN 'Medi-Cal'
        WHEN 'Medicare' THEN 'Medicare'
        WHEN 'Other 3rd Party (Private Ins.)' THEN 'Commercial / Private'
        WHEN 'County/Other Indigent' THEN 'Indigent Programs'
        ELSE 'Other Payers'
    END AS payer_group
FROM read_csv_auto('data/raw/hcai_payer_revenue.csv', all_varchar=true, header=true)
WHERE TRY_CAST(Year AS INTEGER) IS NOT NULL
  AND TRIM("Hospital Type") = 'Comparable';

-- -----------------------------------------------------------------------------
-- 5. CMS Hospital General Information (Oct 2026, California acute hospitals)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_cms_hospital_info AS
SELECT
    LPAD(TRIM("Facility ID"), 6, '0') AS ccn,
    TRIM("Facility Name") AS facility_name,
    TRIM(Address) AS address,
    TRIM("City/Town") AS city,
    TRIM(State) AS state,
    LPAD(LEFT(TRIM("ZIP Code"), 5), 5, '0') AS zip5,
    norm_county("County/Parish") AS county_name,
    TRIM("Hospital Type") AS hospital_type,
    TRIM("Hospital Ownership") AS hospital_ownership,
    CASE
        WHEN TRIM("Hospital Ownership") ILIKE '%non-profit%' THEN 'Non-Profit'
        WHEN TRIM("Hospital Ownership") ILIKE '%Proprietary%' THEN 'For-Profit'
        WHEN TRIM("Hospital Ownership") ILIKE '%Government%'
             OR TRIM("Hospital Ownership") ILIKE '%Veterans%'
             OR TRIM("Hospital Ownership") ILIKE '%Defense%' THEN 'Government / Public'
        ELSE 'Other'
    END AS ownership_group,
    (TRIM("Emergency Services") = 'Yes') AS has_emergency_services,
    TRY_CAST(NULLIF(TRIM("Hospital overall rating"), 'Not Available') AS INTEGER) AS star_rating
FROM read_csv_auto('data/raw/cms_hospital_info.csv', all_varchar=true, header=true)
WHERE TRIM(State) = 'CA';

-- -----------------------------------------------------------------------------
-- 6. CMS FY 2026 Hospital Readmissions Reduction Program (HRRP, California)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_cms_hrrp AS
SELECT
    LPAD(TRIM("Facility ID"), 6, '0') AS ccn,
    TRIM("Facility Name") AS facility_name,
    TRIM("Measure Name") AS measure_code,
    CASE TRIM("Measure Name")
        WHEN 'READM-30-AMI-HRRP' THEN 'Heart Attack (AMI)'
        WHEN 'READM-30-CABG-HRRP' THEN 'Coronary Bypass (CABG)'
        WHEN 'READM-30-COPD-HRRP' THEN 'COPD'
        WHEN 'READM-30-HF-HRRP' THEN 'Heart Failure'
        WHEN 'READM-30-HIP-KNEE-HRRP' THEN 'Hip/Knee Replacement'
        WHEN 'READM-30-PN-HRRP' THEN 'Pneumonia'
        ELSE TRIM("Measure Name")
    END AS condition_label,
    TRY_CAST(NULLIF(NULLIF(TRIM("Number of Discharges"), 'N/A'), 'Too Few to Report') AS INTEGER) AS discharges,
    TRY_CAST(NULLIF(NULLIF(TRIM("Excess Readmission Ratio"), 'N/A'), 'Too Few to Report') AS DOUBLE) AS excess_readmission_ratio,
    TRY_CAST(NULLIF(NULLIF(TRIM("Predicted Readmission Rate"), 'N/A'), 'Too Few to Report') AS DOUBLE) AS predicted_readm_rate,
    TRY_CAST(NULLIF(NULLIF(TRIM("Expected Readmission Rate"), 'N/A'), 'Too Few to Report') AS DOUBLE) AS expected_readm_rate,
    TRY_CAST(NULLIF(NULLIF(TRIM("Number of Readmissions"), 'N/A'), 'Too Few to Report') AS INTEGER) AS readmissions,
    (TRIM("Number of Readmissions") = 'Too Few to Report' OR TRIM("Excess Readmission Ratio") = 'N/A') AS is_suppressed,
    TRIM("Start Date") AS start_date,
    TRIM("End Date") AS end_date
FROM read_csv_auto('data/raw/cms_hrrp.csv', all_varchar=true, header=true)
WHERE TRIM(State) = 'CA';

-- -----------------------------------------------------------------------------
-- 7. CMS Medicare Inpatient Hospitals by Provider & Service (CA MS-DRG)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_cms_drg AS
SELECT
    LPAD(TRIM(Rndrng_Prvdr_CCN), 6, '0') AS ccn,
    TRIM(Rndrng_Prvdr_Org_Name) AS hospital_name,
    TRIM(Rndrng_Prvdr_City) AS city,
    LPAD(LEFT(TRIM(Rndrng_Prvdr_Zip5), 5), 5, '0') AS zip5,
    TRY_CAST(Rndrng_Prvdr_RUCA AS DOUBLE) AS ruca_code,
    TRIM(Rndrng_Prvdr_RUCA_Desc) AS ruca_desc,
    TRIM(DRG_Cd) AS drg_code,
    TRIM(DRG_Desc) AS drg_description,
    TRY_CAST(Tot_Dschrgs AS DOUBLE) AS total_discharges,
    TRY_CAST(Avg_Submtd_Cvrd_Chrg AS DOUBLE) AS avg_submitted_charge,
    TRY_CAST(Avg_Tot_Pymt_Amt AS DOUBLE) AS avg_total_payment,
    TRY_CAST(Avg_Mdcr_Pymt_Amt AS DOUBLE) AS avg_medicare_payment
FROM read_json_auto('data/raw/cms_medicare_drg_ca.json');

-- -----------------------------------------------------------------------------
-- 8. CDC PLACES County Health, Chronic Burden & SDOH (California, 58 counties)
--    Keep Age-adjusted prevalence where available; fallback to Crude for SDOH
--    measures if Age-adjusted is not reported.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_cdc_places AS
SELECT
    norm_county(locationname) AS county_name,
    LPAD(TRIM(locationid), 5, '0') AS county_fips,
    TRY_CAST(year AS INTEGER) AS year,
    TRIM(category) AS category,
    TRIM(measureid) AS measure_id,
    TRIM(short_question_text) AS measure_label,
    TRIM(data_value_type) AS data_value_type,
    TRY_CAST(data_value AS DOUBLE) AS pct_value,
    TRY_CAST(low_confidence_limit AS DOUBLE) AS ci_low,
    TRY_CAST(high_confidence_limit AS DOUBLE) AS ci_high,
    TRY_CAST(totalpopulation AS BIGINT) AS total_population,
    TRY_CAST(totalpop18plus AS BIGINT) AS adult_population_18plus
FROM read_json_auto('data/raw/cdc_places_ca.json')
WHERE data_value_type IN ('Age-adjusted prevalence', 'Crude prevalence')
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY norm_county(locationname), TRIM(measureid)
    ORDER BY
        CASE WHEN data_value_type = 'Age-adjusted prevalence' THEN 0 ELSE 1 END,
        TRY_CAST(year AS INTEGER) DESC
) = 1;

-- -----------------------------------------------------------------------------
-- 9. CA HCAI 2024 CY Hospital Annual Selected File (Oct 2026 Extract)
--    Facility-level discharges, payer net revenue (inpatient + outpatient),
--    operating income, staffed beds, and official CCN (MCAR_PRO#).
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_hadr_2024 AS
SELECT
    TRIM(FAC_NO) AS oshpd_id,
    CASE
        WHEN NULLIF(REGEXP_REPLACE(COALESCE(TRIM("MCAR_PRO#"), ''), '[^0-9]', '', 'g'), '') IS NOT NULL
        THEN LPAD(REGEXP_REPLACE(TRIM("MCAR_PRO#"), '[^0-9]', '', 'g'), 6, '0')
        ELSE NULL
    END AS ccn,
    TRIM(FAC_NAME) AS facility_name,
    norm_county(COUNTY) AS county_name,
    TRIM(END_DATE) AS end_date,
    TRY_CAST(DAY_PER AS INTEGER) AS report_days,
    TRIM(TYPE_HOSP) AS hospital_type,
    TRIM(TYPE_CNTRL) AS ownership_type,
    COALESCE(NULLIF(TRIM(TEACH_RURL), ''), 'Non-Teaching/Urban') AS teaching_rural,
    COALESCE(TRY_CAST(BED_LIC AS DOUBLE), 0) AS licensed_beds,
    COALESCE(TRY_CAST(BED_STF AS DOUBLE), 0) AS staffed_beds,
    COALESCE(TRY_CAST(VIS_ER AS DOUBLE), 0) AS er_visits_2024,
    COALESCE(TRY_CAST(DIS_MCAR_TR AS DOUBLE), 0) + COALESCE(TRY_CAST(DIS_MCAR_MC AS DOUBLE), 0) AS dis_medicare,
    COALESCE(TRY_CAST(DIS_MCAL_TR AS DOUBLE), 0) + COALESCE(TRY_CAST(DIS_MCAL_MC AS DOUBLE), 0) AS dis_medi_cal,
    COALESCE(TRY_CAST(DIS_THRD_TR AS DOUBLE), 0) + COALESCE(TRY_CAST(DIS_THRD_MC AS DOUBLE), 0) AS dis_commercial,
    COALESCE(TRY_CAST(DIS_CNTY AS DOUBLE), 0) + COALESCE(TRY_CAST(DIS_OTH_IND AS DOUBLE), 0) AS dis_indigent,
    COALESCE(TRY_CAST(DIS_OTH AS DOUBLE), 0) AS dis_other,
    COALESCE(TRY_CAST(DIS_TOT AS DOUBLE), 0) AS dis_total,
    COALESCE(TRY_CAST(NETRV_MCAR_TR AS DOUBLE), 0) + COALESCE(TRY_CAST(NETRV_MCAR_MC AS DOUBLE), 0) AS netrv_medicare,
    COALESCE(TRY_CAST(NETRV_MCAL_TR AS DOUBLE), 0) + COALESCE(TRY_CAST(NETRV_MCAL_MC AS DOUBLE), 0) AS netrv_medi_cal,
    COALESCE(TRY_CAST(NETRV_THRD_TR AS DOUBLE), 0) + COALESCE(TRY_CAST(NETRV_THRD_MC AS DOUBLE), 0) AS netrv_commercial,
    COALESCE(TRY_CAST(NETRV_CNTY AS DOUBLE), 0) + COALESCE(TRY_CAST(NETRV_OTH_IND AS DOUBLE), 0) AS netrv_indigent,
    COALESCE(TRY_CAST(NETRV_OTH AS DOUBLE), 0) AS netrv_other,
    COALESCE(TRY_CAST(NET_PT_REV AS DOUBLE), 0) AS net_patient_revenue,
    COALESCE(TRY_CAST(OTH_OP_REV AS DOUBLE), 0) AS other_operating_revenue,
    TRY_CAST(NET_FRM_OP AS DOUBLE) AS net_from_operations,
    TRY_CAST(NET_INCOME AS DOUBLE) AS net_income
FROM read_csv_auto('data/processed/stg_raw_hadr_2024.csv', all_varchar=true, header=true)
WHERE TRIM(FAC_NO) IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 10. CA HCAI Official Facility Crosswalk (ELMS-ASPEN-OSHPD, Oct 2024)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_facility_crosswalk AS
SELECT DISTINCT
    REGEXP_REPLACE(TRIM(COALESCE(HCAI_ID, '')), '\.0$', '') AS oshpd_id,
    CASE
        WHEN NULLIF(REGEXP_REPLACE(COALESCE(TRIM(CCN), ''), '[^0-9]', '', 'g'), '') IS NOT NULL
        THEN LPAD(REGEXP_REPLACE(REGEXP_REPLACE(TRIM(CCN), '\.0$', ''), '[^0-9]', '', 'g'), 6, '0')
        ELSE NULL
    END AS ccn,
    TRIM(COALESCE(NPI, '')) AS npi,
    TRIM(COALESCE(FACNAME, '')) AS facility_name,
    TRIM(COALESCE(FAC_TYPE_DESCRIPTION, '')) AS facility_type_desc
FROM read_csv_auto('data/processed/stg_raw_crosswalk.csv', all_varchar=true, header=true)
WHERE NULLIF(TRIM(COALESCE(HCAI_ID, '')), '') IS NOT NULL
  AND NULLIF(TRIM(COALESCE(CCN, '')), '') IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 11. CA HCAI Provider Supply & Physician Retirement by County
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE stg_provider_supply AS
SELECT
    norm_county(County) AS county_name,
    TRIM(LicenseType) AS license_type,
    TRIM(PQIDescription) AS pqi_description,
    TRY_CAST(CtyPhyRate AS DOUBLE) AS cty_provider_per_100k,
    TRY_CAST(StPhyRate AS DOUBLE) AS st_provider_per_100k,
    TRIM(PhySupplyRateComp) AS supply_comp
FROM read_csv_auto('data/raw/hcai_provider_supply.csv', all_varchar=true, header=true)
WHERE norm_county(County) IS NOT NULL;

CREATE OR REPLACE TABLE stg_physician_retirement AS
SELECT
    norm_county(County) AS county_name,
    TRIM(YearsToRetirement) AS years_to_retirement,
    TRY_CAST(countyPercent_Phys AS DOUBLE) AS pct_phys,
    TRY_CAST(countyPercent_NP AS DOUBLE) AS pct_np,
    TRY_CAST(countyPercent_PA AS DOUBLE) AS pct_pa
FROM read_csv_auto('data/raw/hcai_physician_retirement.csv', all_varchar=true, header=true)
WHERE norm_county(County) IS NOT NULL;
