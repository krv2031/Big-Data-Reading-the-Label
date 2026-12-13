SELECT
    main_category,
    nova_group,
    COUNT(*) AS total_products,
    ROUND(AVG(sugars_100g), 2) AS avg_sugar,
    ROUND(AVG(salt_100g), 2) AS avg_salt,
    ROUND(AVG(saturated_fat_100g), 2) AS avg_saturated_fat,
    ROUND(AVG(additives_n), 2) AS avg_additives,
    COUNT(additives_n) AS products_with_additive_data
FROM products_clean_orc
WHERE main_category IS NOT NULL
    AND TRIM(main_category) <> ''
GROUP BY main_category, nova_group
HAVING COUNT(*) >= 50
ORDER BY main_category, nova_group;
