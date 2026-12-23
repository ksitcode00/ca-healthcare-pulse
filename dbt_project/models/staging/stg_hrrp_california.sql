SELECT
    ccn,
    county_name,
    measure_code,
    condition_label,
    discharges,
    readmissions,
    excess_readmission_ratio,
    is_penalized_err,
    is_suppressed
FROM {{ source('raw_warehouse', 'fact_cms_hrrp') }}
