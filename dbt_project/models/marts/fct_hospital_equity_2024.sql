WITH hrrp AS (
    SELECT * FROM {{ ref('stg_hrrp_california') }}
),
hosp AS (
    SELECT * FROM {{ source('raw_warehouse', 'dim_hospital_cms') }}
),
xw AS (
    SELECT * FROM {{ source('raw_warehouse', 'dim_hospital_crosswalk') }}
),
fin AS (
    SELECT *
    FROM {{ ref('stg_hospital_financial_2024') }}
    WHERE ccn IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (PARTITION BY ccn ORDER BY dis_total DESC) = 1
)
SELECT
    h.ccn,
    xw.oshpd_id,
    d.facility_name,
    d.county_name,
    d.ownership_group,
    d.star_rating,
    h.measure_code,
    h.condition_label,
    h.excess_readmission_ratio,
    h.is_penalized_err,
    h.is_suppressed,
    f.medi_cal_disch_share_pct AS hosp_medi_cal_share_2024,
    f.operating_margin_pct AS hosp_op_margin_2024,
    f.staffed_beds
FROM hrrp h
INNER JOIN hosp d ON h.ccn = d.ccn
LEFT JOIN xw ON h.ccn = xw.ccn
LEFT JOIN fin f ON h.ccn = f.ccn
