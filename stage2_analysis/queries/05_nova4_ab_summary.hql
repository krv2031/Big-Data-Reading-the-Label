SELECT
    COUNT(*) AS total_products,
    SUM(CASE WHEN nova_group = 4 THEN 1 ELSE 0 END)
        AS total_nova4,
    SUM(CASE WHEN nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END) AS total_ab,
    SUM(CASE WHEN nova_group = 4
        AND nutriscore_grade = 'a'
        THEN 1 ELSE 0 END) AS nova4_a,
    SUM(CASE WHEN nova_group = 4
        AND nutriscore_grade = 'b'
        THEN 1 ELSE 0 END) AS nova4_b,
    SUM(CASE WHEN nova_group = 4
        AND nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END) AS nova4_ab,
    ROUND(
        100.0 * SUM(CASE WHEN nova_group = 4
        AND nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END) /
        SUM(CASE WHEN nova_group = 4
        THEN 1 ELSE 0 END), 2
    ) AS pct_nova4_with_ab,
    ROUND(
        100.0 * SUM(CASE WHEN nova_group = 4
        AND nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END) /
        SUM(CASE WHEN nutriscore_grade IN ('a','b')
        THEN 1 ELSE 0 END), 2
    ) AS pct_ab_that_are_nova4
FROM products_clean_orc;
