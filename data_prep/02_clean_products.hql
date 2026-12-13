DROP TABLE IF EXISTS products_clean_text;

CREATE TABLE products_clean_text
STORED AS TEXTFILE
AS
SELECT code, product_name, brand, main_category, food_group, categories,
       energy_kcal_100g, sugars_100g, salt_100g, saturated_fat_100g,
       additives_n, nutriscore_grade, nutriscore_score, nova_group
FROM (
  SELECT
    trim(code) AS code,
    nullif(trim(product_name), '') AS product_name,
    nullif(lower(trim(split(brands, ',')[0])), '') AS brand,
    CASE WHEN regexp_replace(lower(trim(main_category)), '^[a-z]{2}:', '') IN ('', 'undefined') THEN NULL
         ELSE regexp_replace(lower(trim(main_category)), '^[a-z]{2}:', '') END AS main_category,
    CASE WHEN lower(trim(pnns_groups_1)) IN ('', 'unknown') THEN NULL
         ELSE trim(pnns_groups_1) END AS food_group,
    nullif(categories_en, '') AS categories,
    CASE WHEN CAST(energy_kcal_100g AS DOUBLE) BETWEEN 0 AND 900 THEN CAST(energy_kcal_100g AS DOUBLE)
         ELSE NULL END AS energy_kcal_100g,
    CAST(sugars_100g AS DOUBLE) AS sugars_100g,
    CAST(salt_100g AS DOUBLE) AS salt_100g,
    CAST(saturated_fat_100g AS DOUBLE) AS saturated_fat_100g,
    CAST(additives_n AS INT) AS additives_n,
    lower(trim(nutriscore_grade)) AS nutriscore_grade,
    CAST(nutriscore_score AS INT) AS nutriscore_score,
    CAST(nova_group AS INT) AS nova_group,
    ROW_NUMBER() OVER (PARTITION BY trim(code) ORDER BY CAST(last_modified_t AS BIGINT) DESC) AS rn
  FROM products_raw_export
  WHERE countries_tags LIKE '%en:united-states%'
) t
WHERE rn = 1
  AND code IS NOT NULL AND code <> ''
  AND nutriscore_grade IN ('a', 'b', 'c', 'd', 'e')
  AND nova_group BETWEEN 1 AND 4
  AND sugars_100g BETWEEN 0 AND 100
  AND salt_100g BETWEEN 0 AND 100
  AND saturated_fat_100g BETWEEN 0 AND 100
  AND (additives_n IS NULL OR additives_n >= 0);
