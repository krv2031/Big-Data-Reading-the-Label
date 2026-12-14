# Final project - Reading the Label
 
Analyzing Nutrition, Processing (NOVA) and Nutri-Score Across Packaged Food
 
**Team Members:** Tibian Elsheikh (tme268), Karthik Velvadapu (krv2031), Ishaan Kaushik (ik2957)  
**Semester:** Fall 2026  
**Course:** CS-GY 6513-E Big Data
 
## Overview
 
This project uses Hadoop and Hive on NYU Dataproc to analyze the Open Food Facts product database. It asks how often ultra-processed foods (NOVA group 4) still receive a favorable Nutri-Score of A or B. Nutri-Score grades a food on its nutrients, from A (best) to E (worst), while NOVA groups a food by how processed it is, from 1 (minimally processed) to 4 (ultra-processed). The project also compares how query speed changes with the file format and execution engine.
 
## Repository Structure
 
### `data_prep`
Loads the raw export into Hive, cleans it, and builds the tables used by the rest of the project.
- **`run_data_prep.sh`**: runs the whole data preparation
- **`01_create_raw_table.sh`**: writes the raw table definition from the file header
- **`02_clean_products.hql`**: keeps clean US products with both grades and removes duplicates
- **`03_build_orc_table.hql`**: builds the partitioned, bucketed ORC table
- **`04_validate_counts.hql`**: checks row counts, duplicates and partitions
- **`row_counts.txt`**: validation output from the reported run
 
### `stage2_analysis`
The HiveQL queries that answer the research question.
- **`run_analysis.sh`**: runs every query and saves each result as a CSV
- **`queries/`**: the 10 analysis queries
- **`results/`**: the CSV results from the reported run
 
### `performance_testing`
Times four of the analysis queries on plain text vs ORC tables and on MapReduce vs Tez.
- **`run_benchmark.sh`**: runs each configuration three times and records the times
- **`01_text_mr.hql`** to **`04_orc_tez.hql`**: one file per configuration
- **`timings.csv`** and **`results_check.txt`**: timings and result check from the reported run
 
### `charts`
- **`make_charts.ipynb`**: builds the charts from the analysis results and timings
 
## Technologies
 
Data is stored in HDFS and processed with Hive on NYU Dataproc, run through Beeline. The clean data is stored both as plain text and as ORC, partitioned by NOVA group and bucketed by main category. Queries are run on both MapReduce and Tez. Charts are made in a Jupyter notebook with pandas and matplotlib, using only the CSV results from Hive.
 
## Getting Started
 
Clone this repository. All Hive steps run on NYU Dataproc and use `$USER`, so they work on any account without changes.
 
### Setting Up the Data
- Copy the `data_prep` folder to `~/data_prep` on Dataproc.
- Download the [Open Food Facts](https://world.openfoodfacts.org/data) export into that folder:
 
```bash
wget -O ~/data_prep/en.openfoodfacts.org.products.csv.gz https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz
```
 
The reported results use the December 14, 2026 snapshot. Open Food Facts updates the export continuously, so a new download gives slightly different counts.
 
### Running the Project
Run these in order:
- **Data preparation**: `bash ~/data_prep/run_data_prep.sh` (about 10 to 30 minutes)
- **Analysis**: `bash stage2_analysis/run_analysis.sh`
- **Performance testing**: `bash performance_testing/run_benchmark.sh` (about 45 to 60 minutes)
- **Charts**: open `charts/make_charts.ipynb` and run all cells. It needs `pandas`, `matplotlib` and `notebook`.
 
 
