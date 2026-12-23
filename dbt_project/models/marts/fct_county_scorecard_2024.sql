WITH pqi_2024 AS (
    SELECT *
    FROM {{ ref('stg_county_pqi_icd10') }}
    WHERE year = 2024
),
payer_latest AS (
    SELECT county_name, medi_cal_share_pct, commercial_share_pct
    FROM {{ source('raw_warehouse', 'mart_county_payer_mix') }}
    WHERE year = (SELECT MAX(year) FROM {{ source('raw_warehouse', 'mart_county_payer_mix') }})
)
SELECT
    c.county_name,
    c.ca_region,
    c.adult_population_18plus,
    p.hospitalization_count AS pqi90_count_2024,
    p.risk_adj_rate_per_100k AS pqi90_risk_adj_rate_2024,
    p.is_suppressed AS pqi90_suppressed,
    pm.medi_cal_share_pct,
    pm.commercial_share_pct,
    ps.physician_per_100k,
    ps.np_per_100k,
    ps.pa_per_100k,
    ps.phys_retiring_5yr_pct,
    s.diabetes_pct,
    s.uninsured_pct,
    s.food_insecurity_pct
FROM {{ source('raw_warehouse', 'dim_county') }} c
LEFT JOIN pqi_2024 p ON c.county_name = p.county_name
LEFT JOIN payer_latest pm ON c.county_name = pm.county_name
LEFT JOIN {{ source('raw_warehouse', 'fact_county_provider_supply') }} ps ON c.county_name = ps.county_name
LEFT JOIN {{ source('raw_warehouse', 'fact_county_sdoh') }} s ON c.county_name = s.county_name
ORDER BY c.county_name
