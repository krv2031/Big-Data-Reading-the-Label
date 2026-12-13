SELECT
    brand,
    COUNT(*) AS total_products,
    ROUND(100.0 * SUM(CASE
        WHEN nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_ab,
    ROUND(100.0 * SUM(CASE
        WHEN nutriscore_grade IN ('d','e')
        THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_de,
    ROUND(100.0 * SUM(CASE
        WHEN nova_group = 4
        THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_nova4,
    ROUND(AVG(sugars_100g), 2) AS avg_sugar,
    ROUND(AVG(salt_100g), 2) AS avg_salt,
    ROUND(AVG(saturated_fat_100g), 2) AS avg_saturated_fat,
    ROUND(AVG(additives_n), 2) AS avg_additives,
    COUNT(additives_n) AS products_with_additive_data
FROM products_clean_orc
WHERE brand IS NOT NULL
    AND TRIM(brand) <> ''
    AND LOWER(TRIM(brand)) NOT IN ('null','unknown')
GROUP BY brand
HAVING COUNT(*) >= 50
ORDER BY pct_ab DESC, total_products DESC, brand;
