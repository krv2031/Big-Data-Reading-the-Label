SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;

DROP TABLE IF EXISTS products_clean_orc;

CREATE TABLE products_clean_orc (
  code STRING,
  product_name STRING,
  brand STRING,
  main_category STRING,
  food_group STRING,
  categories STRING,
  energy_kcal_100g DOUBLE,
  sugars_100g DOUBLE,
  salt_100g DOUBLE,
  saturated_fat_100g DOUBLE,
  additives_n INT,
  nutriscore_grade STRING,
  nutriscore_score INT
)
PARTITIONED BY (nova_group INT)
CLUSTERED BY (main_category) INTO 16 BUCKETS
STORED AS ORC
TBLPROPERTIES ('orc.compress'='SNAPPY');

INSERT OVERWRITE TABLE products_clean_orc PARTITION (nova_group)
SELECT code, product_name, brand, main_category, food_group, categories,
       energy_kcal_100g, sugars_100g, salt_100g, saturated_fat_100g,
       additives_n, nutriscore_grade, nutriscore_score, nova_group
FROM products_clean_text;
