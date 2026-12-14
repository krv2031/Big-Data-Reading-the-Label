SET hive.execution.engine=tez;

SELECT COUNT(*) AS warmUpRows FROM products_clean_text;

SELECT
    nova_group,
    COUNT(*) AS total_products,
    ROUND(AVG(sugars_100g), 2) AS avg_sugar,
    ROUND(AVG(salt_100g), 2) AS avg_salt,
    ROUND(AVG(saturated_fat_100g), 2) AS avg_saturated_fat,
    ROUND(AVG(additives_n), 2) AS avg_additives,
    COUNT(additives_n) AS products_with_additive_data
FROM products_clean_text
GROUP BY nova_group
ORDER BY nova_group;

SELECT
    main_category,
    nova_group,
    COUNT(*) AS total_products,
    ROUND(AVG(sugars_100g), 2) AS avg_sugar,
    ROUND(AVG(salt_100g), 2) AS avg_salt,
    ROUND(AVG(saturated_fat_100g), 2) AS avg_saturated_fat,
    ROUND(AVG(additives_n), 2) AS avg_additives,
    COUNT(additives_n) AS products_with_additive_data
FROM products_clean_text
WHERE main_category IS NOT NULL
    AND TRIM(main_category) <> ''
GROUP BY main_category, nova_group
HAVING COUNT(*) >= 50
ORDER BY main_category, nova_group;

SELECT
    nova_group,
    UPPER(nutriscore_grade) AS nutriscore_grade,
    COUNT(*) AS total_products,
    ROUND(
        100.0 * COUNT(*) /
        SUM(COUNT(*)) OVER (PARTITION BY nova_group),
        2
    ) AS pct_within_nova
FROM products_clean_text
GROUP BY nova_group, nutriscore_grade
ORDER BY nova_group, nutriscore_grade;

SELECT
    main_category,
    COUNT(*) AS total_nova4_products,
    SUM(CASE WHEN nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END) AS nova4_ab_products,
    ROUND(
        100.0 * SUM(CASE
        WHEN nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END) / COUNT(*), 2
    ) AS pct_nova4_with_ab
FROM products_clean_text
WHERE nova_group = 4
    AND main_category IS NOT NULL
    AND TRIM(main_category) <> ''
GROUP BY main_category
HAVING COUNT(*) >= 50
ORDER BY nova4_ab_products DESC, main_category;
