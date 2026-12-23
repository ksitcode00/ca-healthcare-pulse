-- Singular dbt test: STATEWIDE aggregate must never leak into the 58-county scorecard
SELECT *
FROM {{ ref('fct_county_scorecard_2024') }}
WHERE UPPER(county_name) = 'STATEWIDE'
   OR (SELECT COUNT(*) FROM {{ ref('fct_county_scorecard_2024') }}) != 58
