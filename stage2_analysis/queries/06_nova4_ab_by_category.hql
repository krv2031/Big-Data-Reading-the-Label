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
FROM products_clean_orc
WHERE nova_group = 4
    AND main_category IS NOT NULL
    AND TRIM(main_category) <> ''
GROUP BY main_category
HAVING COUNT(*) >= 50
ORDER BY nova4_ab_products DESC, main_category;
