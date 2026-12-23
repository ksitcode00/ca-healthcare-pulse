SELECT
    oshpd_id,
    ccn,
    facility_name,
    county_name,
    ownership_type,
    staffed_beds,
    dis_total,
    dis_medi_cal,
    dis_medicare,
    dis_commercial,
    medi_cal_disch_share_pct,
    commercial_disch_share_pct,
    net_patient_revenue,
    net_from_operations,
    operating_margin_pct
FROM {{ source('raw_warehouse', 'fact_hospital_financial_2024') }}
WHERE dis_total > 0
