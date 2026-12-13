SELECT
    CASE
        WHEN nutriscore_grade IN ('a','b') THEN 'A-B'
        ELSE 'D-E'
    END AS grade_group,
    COUNT(*) AS total_products,
    ROUND(AVG(sugars_100g), 2) AS avg_sugar,
    ROUND(AVG(salt_100g), 2) AS avg_salt,
    ROUND(AVG(saturated_fat_100g), 2) AS avg_saturated_fat,
    ROUND(AVG(additives_n), 2) AS avg_additives,
    COUNT(additives_n) AS products_with_additive_data
FROM products_clean_orc
WHERE nova_group = 4
    AND nutriscore_grade IN ('a','b','d','e')
GROUP BY
    CASE
        WHEN nutriscore_grade IN ('a','b') THEN 'A-B'
        ELSE 'D-E'
    END
ORDER BY grade_group;
