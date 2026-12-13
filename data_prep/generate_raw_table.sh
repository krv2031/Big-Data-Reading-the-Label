#!/bin/bash
src="${1:-en.openfoodfacts.org.products.csv.gz}"
hdfsUser="${USER:-$(whoami)}"
zcat "$src" | head -1 | tr '\t' '\n' | tr -d '\r' > header.txt
{
echo "DROP TABLE IF EXISTS products_raw_export;"
echo "CREATE EXTERNAL TABLE products_raw_export ("
awk '{n=tolower($0); gsub(/[^a-z0-9_]/,"_",n); if(n ~ /^[0-9]/) n="c_" n; if(seen[n]++) n=n "_" NR; sep=(NR>1)?",":" "; printf "%s `%s` STRING\n", sep, n}' header.txt
echo ")"
echo "ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'"
echo "STORED AS TEXTFILE"
echo "LOCATION '/user/$hdfsUser/food_label/raw'"
echo "TBLPROPERTIES ('skip.header.line.count'='1');"
} > 01_create_raw_table.hql
echo "columns: $(wc -l < header.txt)"
