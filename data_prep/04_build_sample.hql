DROP TABLE IF EXISTS products_sample;

CREATE TABLE products_sample
STORED AS ORC
AS
SELECT * FROM products_clean_orc WHERE rand(42) < 0.02;
