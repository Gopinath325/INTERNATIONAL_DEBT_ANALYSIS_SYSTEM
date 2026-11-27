
USE world_bank_debt_db;

-- 1. Total records
SELECT COUNT(*) AS total_records
FROM debt_observations;

-- 2. Total countries / areas
SELECT COUNT(DISTINCT country_code) AS total_countries
FROM debt_observations;

-- 3. Total debt indicators
SELECT COUNT(DISTINCT indicator_name) AS total_indicators
FROM debt_observations;

-- 4. Available year range
SELECT MIN(year) AS first_year,
       MAX(year) AS last_year
FROM debt_observations;

-- 5. List all indicators
SELECT DISTINCT indicator_name
FROM debt_observations
ORDER BY indicator_name;

-- 6. List all countries / areas
SELECT DISTINCT country_name, country_code
FROM debt_observations
ORDER BY country_name;

-- 7. Records by year
SELECT year, COUNT(*) AS total_records
FROM debt_observations
GROUP BY year
ORDER BY year;

-- 8. Records by indicator
SELECT indicator_name, COUNT(*) AS total_records
FROM debt_observations
GROUP BY indicator_name
ORDER BY total_records DESC;

-- 9. Records by counterpart area
SELECT counterpart_area, COUNT(*) AS total_records
FROM debt_observations
GROUP BY counterpart_area
ORDER BY total_records DESC;

-- 10. Missing counterpart area records
SELECT COUNT(*) AS missing_counterpart_records
FROM debt_observations
WHERE counterpart_area IS NULL
   OR counterpart_area = '';

-- 11. Total value by country for one indicator and year
SELECT country_name, SUM(debt_value) AS total_value
FROM debt_observations
WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
  AND year = 2022
  AND counterpart_area = 'World'
GROUP BY country_name
ORDER BY total_value DESC;

-- 12. Top 10 countries for an indicator and year
SELECT country_name, SUM(debt_value) AS total_value
FROM debt_observations
WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
  AND year = 2022
  AND counterpart_area = 'World'
GROUP BY country_name
ORDER BY total_value DESC
LIMIT 10;

-- 13. Bottom 10 countries with available observations
SELECT country_name, SUM(debt_value) AS total_value
FROM debt_observations
WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
  AND year = 2022
  AND counterpart_area = 'World'
GROUP BY country_name
ORDER BY total_value ASC
LIMIT 10;

-- 14. Indicator values for India
SELECT year, indicator_name, debt_value
FROM debt_observations
WHERE country_name = 'India'
ORDER BY year, indicator_name;

-- 15. Indicator values for China
SELECT year, indicator_name, debt_value
FROM debt_observations
WHERE country_name = 'China'
ORDER BY year, indicator_name;

-- 16. Indicator values for USA
SELECT year, indicator_name, debt_value
FROM debt_observations
WHERE country_name = 'United States'
ORDER BY year, indicator_name;

-- 17. Year-wise value for a selected indicator
SELECT year, SUM(debt_value) AS total_value
FROM debt_observations
WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
  AND counterpart_area = 'World'
GROUP BY year
ORDER BY year;

-- 18. Country count by year for a selected indicator
SELECT year, COUNT(DISTINCT country_code) AS country_count
FROM debt_observations
WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
  AND counterpart_area = 'World'
GROUP BY year
ORDER BY year;

-- 19. Highest value by indicator
SELECT indicator_name, MAX(debt_value) AS highest_value
FROM debt_observations
GROUP BY indicator_name
ORDER BY highest_value DESC;

-- 20. Lowest value by indicator
SELECT indicator_name, MIN(debt_value) AS lowest_value
FROM debt_observations
GROUP BY indicator_name
ORDER BY lowest_value ASC;

-- 21. Average value by indicator
SELECT indicator_name, AVG(debt_value) AS average_value
FROM debt_observations
GROUP BY indicator_name
ORDER BY average_value DESC;

-- 22. Country-wise average for a selected indicator
SELECT country_name, AVG(debt_value) AS average_value
FROM debt_observations
WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
  AND counterpart_area = 'World'
GROUP BY country_name
ORDER BY average_value DESC;

-- 23. Countries with more than 1000 observations
SELECT country_name, COUNT(*) AS observation_count
FROM debt_observations
GROUP BY country_name
HAVING COUNT(*) > 1000
ORDER BY observation_count DESC;

-- 24. Duplicate observation check
SELECT country_code, counterpart_code, year,
       indicator_name, COUNT(*) AS duplicate_count
FROM debt_observations
GROUP BY country_code, counterpart_code, year, indicator_name
HAVING COUNT(*) > 1;

-- 25. Check negative values
SELECT COUNT(*) AS negative_value_count
FROM debt_observations
WHERE debt_value < 0;

-- 26. Top 3 countries per year for a selected indicator
WITH ranked_data AS (
    SELECT country_name, year,
           SUM(debt_value) AS total_value,
           DENSE_RANK() OVER (
               PARTITION BY year
               ORDER BY SUM(debt_value) DESC
           ) AS country_rank
    FROM debt_observations
    WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
      AND counterpart_area = 'World'
    GROUP BY country_name, year
)
SELECT country_name, year, total_value, country_rank
FROM ranked_data
WHERE country_rank <= 3
ORDER BY year, country_rank;

-- 27. Year-over-year change for a selected indicator
WITH yearly_data AS (
    SELECT year, SUM(debt_value) AS total_value
    FROM debt_observations
    WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
      AND counterpart_area = 'World'
    GROUP BY year
),
comparison AS (
    SELECT year, total_value,
           LAG(total_value) OVER (ORDER BY year) AS previous_value
    FROM yearly_data
)
SELECT year, total_value, previous_value,
       total_value - previous_value AS absolute_change
FROM comparison
ORDER BY year;

-- 28. Cumulative value by year for a selected indicator
WITH yearly_data AS (
    SELECT year, SUM(debt_value) AS total_value
    FROM debt_observations
    WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
      AND counterpart_area = 'World'
    GROUP BY year
)
SELECT year, total_value,
       SUM(total_value) OVER (
           ORDER BY year
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS cumulative_value
FROM yearly_data
ORDER BY year;

-- 29. Create a view for top country observations
CREATE OR REPLACE VIEW selected_indicator_country_view AS
SELECT country_name, country_code, year,
       indicator_name, counterpart_area, debt_value
FROM debt_observations
WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
  AND counterpart_area = 'World';

-- View verification
SELECT *
FROM selected_indicator_country_view
ORDER BY debt_value DESC
LIMIT 20;

-- 30. Country-wise percentage contribution for 2022
WITH country_values AS (
    SELECT country_name,
           SUM(debt_value) AS total_value
    FROM debt_observations
    WHERE indicator_name = 'BX_KLT_DREM_CD_DT'
      AND counterpart_area = 'World'
      AND year = 2022
    GROUP BY country_name
)
SELECT country_name,
       total_value,
       ROUND(
           total_value * 100.0 /
           NULLIF(SUM(total_value) OVER (), 0),
           2
       ) AS percentage_contribution
FROM country_values
ORDER BY total_value DESC;
