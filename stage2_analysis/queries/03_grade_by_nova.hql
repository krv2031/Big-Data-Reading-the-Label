SELECT
    nova_group,
    UPPER(nutriscore_grade) AS nutriscore_grade,
    COUNT(*) AS total_products,
    ROUND(
        100.0 * COUNT(*) /
        SUM(COUNT(*)) OVER (PARTITION BY nova_group),
        2
    ) AS pct_within_nova
FROM products_clean_orc
GROUP BY nova_group, nutriscore_grade
ORDER BY nova_group, nutriscore_grade;
