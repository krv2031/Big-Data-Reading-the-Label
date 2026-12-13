SELECT
    code,
    product_name,
    brand,
    main_category,
    UPPER(nutriscore_grade) AS nutriscore_grade,
    nova_group,
    sugars_100g,
    salt_100g,
    saturated_fat_100g,
    additives_n
FROM products_clean_orc
WHERE nova_group = 4
    AND nutriscore_grade IN ('a','b')
    AND product_name IS NOT NULL
    AND brand IS NOT NULL
ORDER BY additives_n DESC, nutriscore_grade, code
LIMIT 30;
