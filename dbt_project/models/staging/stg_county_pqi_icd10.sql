SELECT
    year,
    county_name,
    hospitalization_count,
    adult_population,
    observed_rate_per_100k,
    risk_adj_rate_per_100k,
    is_suppressed
FROM {{ source('raw_warehouse', 'fact_county_pqi') }}
WHERE coding_system = 'ICD-10'
  AND pqi_code = 90
  AND year >= 2016
