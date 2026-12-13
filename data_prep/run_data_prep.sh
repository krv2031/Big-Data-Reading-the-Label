#!/bin/bash
set -e
cd ~/data_prep

bash generate_raw_table.sh en.openfoodfacts.org.products.csv.gz

hdfs dfs -mkdir -p /user/$USER/food_label/raw
hdfs dfs -put -f en.openfoodfacts.org.products.csv.gz /user/$USER/food_label/raw/

beeline -u jdbc:hive2://localhost:10000/$USER -f 01_create_raw_table.hql
beeline -u jdbc:hive2://localhost:10000/$USER -f 02_clean_products.hql
beeline -u jdbc:hive2://localhost:10000/$USER -f 03_build_orc_table.hql
beeline -u jdbc:hive2://localhost:10000/$USER -f 04_build_sample.hql
beeline -u jdbc:hive2://localhost:10000/$USER -f 05_validate_counts.hql
