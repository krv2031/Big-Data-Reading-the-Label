# Reading the Label - Stage 2 Analysis

## Overview

Stage 2 investigates the relationship between nutritional
quality, food processing, nutrient composition, and additives
using the Open Food Facts dataset.

All analysis was performed using HiveQL on NYU Dataproc
with Apache Hive 3.1.3.

## Dataset

Dataset downloaded: December 3, 2026
Raw products: 4,946,052
Cleaned US products: 277,419
Distinct barcodes: 277,419
Sample table: 5,625 products

Stage 1 originally contained 277,367 cleaned products.
Stage 2 reproduced the preparation pipeline using a newer
dataset snapshot, resulting in 52 additional products.

Tables:
- products_clean_orc: Main analysis table
- products_clean_text: Plain-text benchmark table
- products_sample: Sample table for testing
- products_raw_export: Original dataset

The ORC table is partitioned by nova_group and bucketed
into 16 buckets by main_category, using SNAPPY compression.

## Analysis Files

Every HiveQL query is stored in queries/.
Its corresponding CSV output is stored in results/.

| Query | Purpose |
|---|---|
| 01_nutrients_by_nova | Nutrient averages by NOVA group |
| 02_nutrients_by_category_nova | Nutrient comparisons within food categories |
| 03_grade_by_nova | Nutri-Score distribution by NOVA group |
| 04_nutrients_by_grade | Nutrient averages by Nutri-Score |
| 05_nova4_ab_summary | Main research question statistics |
| 06_nova4_ab_by_category | Categories with favorable NOVA 4 grades |
| 07_nova4_ab_examples | Individual ultra-processed product examples |
| 08_nova4_ab_vs_de | Comparison of favorable and unfavorable NOVA 4 grades |
| 09_brand_rankings | Brand rankings |
| 10_category_rankings | Food category rankings |

## Key Findings

### 1. Processing and nutritional composition

- 184,968 products (66.67%) are NOVA 4.
- NOVA 4 products average 3.72 additives per product.
- NOVA 3 products average 0.35 additives.
- NOVA 4 products average 18.16g sugar per 100g.
- NOVA 1 products average 6.95g sugar per 100g.
- NOVA 2 has the highest average sugar and saturated fat.
- NOVA 3 has the highest average salt.
- Nutrient values do not increase uniformly across NOVA groups.

### 2. Nutri-Score and NOVA

Percentage receiving Nutri-Score A or B:
- NOVA 1: 74.52%
- NOVA 2: 37.22%
- NOVA 3: 28.81%
- NOVA 4: 14.27%

Average sugar, salt, saturated fat, and additive counts
increase consistently from Nutri-Score A to E.

### 3. Main research question

Of 184,968 ultra-processed products:

- 13,725 receive an A.
- 12,670 receive a B.
- 26,395 receive an A or B.
- 14.27% of NOVA 4 products receive an A or B.

Of all 67,260 products receiving an A or B,
39.24% are classified as ultra-processed.

### 4. Ultra-processed food categories

Categories with the largest counts of NOVA 4 products
receiving an A or B include:

- Yogurts: 2,255
- Frozen foods: 1,115
- Groceries: 1,041
- Breads: 949
- Frozen seafood: 644

Among NOVA 4 products, tomatoes have an A/B rate of
87.50%, canned common beans have a rate of 79.90%,
and Greek-style yogurts have a rate of 78.02%.

### 5. Comparing grades within NOVA 4

| Metric | A/B | D/E |
|---|---:|---:|
| Products | 26,395 | 123,268 |
| Average sugar | 3.69 | 24.34 |
| Average salt | 0.38 | 1.49 |
| Average saturated fat | 0.57 | 7.44 |
| Average additives | 2.37 | 4.14 |

Grade C is excluded from this comparison.

Even among ultra-processed products, Nutri-Score
distinguishes products with different nutrient profiles.

### 6. Brands and categories

509 brands and 292 categories qualified for ranking.

Ronzoni and Creamette have 100% A/B products.

Oikos is particularly interesting: 100% of its 54
products are NOVA 4, but 90.74% receive an A or B.

Spring waters and frozen broccoli have 100% A/B products.

Examples of brands with no A/B products include
Twizzlers, Velveeta, Lofthouse Cookies, and Palmer.

## Conclusion

Nutri-Score and NOVA measure complementary aspects of food.
Nutri-Score reflects nutritional composition, while NOVA
reflects the nature and degree of processing.

A favorable nutritional grade does not necessarily
indicate that a product is minimally processed.

## Methodology and Limitations

- Analysis is restricted to US-tagged products.
- Results describe database records, not consumption patterns.
- Only products with valid Nutri-Score, NOVA, sugar,
  salt, and saturated fat values were included.
- Nutrient values are measured in grams per 100g.
- Additives are counts per product, not grams.
- Missing additive values are excluded from averages.
- Missing brands: 34.4%.
- Missing main categories: 8.7%.
- Missing food groups: 32.9%.
- Category/NOVA comparisons require at least 50 products
  per combination.
- Brand and category rankings require at least 50 products.
- Rankings are based on percentage of A/B products.
- Rankings contain ties and are not definitive health judgments.
- Brands may sell different types of food.
- Category naming inconsistencies were retained.
- Product examples were selected for high additive counts
  and are not representative or independently verified.
- Additive counts do not directly measure health risk.
- The dataset snapshot may change with future downloads.

## Stage 3 Handoff

### Visualization

Use the existing CSV files in results/ to create charts.
There is no need to rerun the analysis just to make charts.

Recommended visualizations:

1. Nutrient averages by NOVA group (CSV 01).
2. Within-category nutrient comparisons (CSV 02).
3. 100% stacked Nutri-Score bars by NOVA group (CSV 03).
4. Nutrient averages across grades A-E (CSV 04).
5. NOVA 4 products with A/B grades (CSV 05).
6. Categories with the most NOVA 4 A/B products (CSV 06).
7. Nutrient comparisons within NOVA 4 (CSV 08).
8. Highest and lowest ranked brands/categories (CSV 09-10).

Read product barcodes as strings to preserve leading zeros.

### Performance testing

Run identical HiveQL queries under four configurations:

1. Plain-text table + MapReduce
2. Plain-text table + Tez
3. ORC table + MapReduce
4. ORC table + Tez

Use products_clean_text for the plain-text configuration
and products_clean_orc for the ORC configuration.

Set hive.execution.engine=mr or hive.execution.engine=tez.

Queries 01, 02, 03, and 06 are good starting points
because they cover aggregations, window functions,
and filtering on the NOVA partition column.

Repeat each benchmark under consistent conditions and
record runtimes, execution engine, table type, and results.
Verify that the compared tables contain identical data.

Note that the ORC table also uses partitioning and bucketing,
so the benchmark measures the combined storage optimizations.

Use the December 3 dataset snapshot for exact reproduction.
Coordinate with the Stage 2 owner for access to that snapshot.
Do not assume a newly downloaded dataset will be identical.

Performance testing and final charts belong to Stage 3.
