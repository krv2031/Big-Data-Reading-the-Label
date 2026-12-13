SELECT
  COUNT(*) AS rawRows,
  SUM(CASE WHEN countries_tags LIKE '%en:united-states%' THEN 1 ELSE 0 END) AS usRows,
  SUM(CASE WHEN countries_tags LIKE '%en:united-states%'
            AND lower(trim(nutriscore_grade)) IN ('a', 'b', 'c', 'd', 'e')
            AND CAST(nova_group AS INT) BETWEEN 1 AND 4 THEN 1 ELSE 0 END) AS usGradedRows
FROM products_raw_export;

SELECT 'cleanText' AS tbl, COUNT(*) AS n FROM products_clean_text
UNION ALL SELECT 'cleanOrc', COUNT(*) FROM products_clean_orc
UNION ALL SELECT 'sample', COUNT(*) FROM products_sample;

SELECT nova_group, COUNT(*) AS n FROM products_clean_orc GROUP BY nova_group ORDER BY nova_group;

SELECT nutriscore_grade, COUNT(*) AS n FROM products_clean_orc GROUP BY nutriscore_grade ORDER BY nutriscore_grade;

SELECT COUNT(DISTINCT code) AS distinctCodes, COUNT(*) AS n FROM products_clean_orc;

SELECT
  ROUND(AVG(CASE WHEN brand IS NULL THEN 1 ELSE 0 END) * 100, 1) AS brandNullPct,
  ROUND(AVG(CASE WHEN main_category IS NULL THEN 1 ELSE 0 END) * 100, 1) AS mainCategoryNullPct,
  ROUND(AVG(CASE WHEN food_group IS NULL THEN 1 ELSE 0 END) * 100, 1) AS foodGroupNullPct
FROM products_clean_orc;
