#!/bin/bash
set -e
cd "$(dirname "$0")"
mkdir -p outputs logs
echo "query,table,engine,run,seconds" > timings.csv

for config in text_mr text_tez orc_mr orc_tez; do
  table=${config%_*}
  engine=${config#*_}
  for run in 1 2 3; do
    echo "Running $config, run $run"
    beeline -u jdbc:hive2://localhost:10000/$USER --outputformat=csv2 -f ??_$config.hql > outputs/${config}_run$run.csv 2> logs/${config}_run$run.log
    grep "Completed executing" logs/${config}_run$run.log | tail -4 | sed -E 's/.*Time taken: ([0-9.]+) seconds.*/\1/' > times.txt
    paste -d, <(printf "Q01\nQ02\nQ03\nQ06\n") times.txt | sed "s/,/,$table,$engine,$run,/" >> timings.csv
  done
done
rm times.txt

for config in text_tez orc_mr orc_tez; do
  if diff -q outputs/text_mr_run1.csv outputs/${config}_run1.csv > /dev/null; then
    echo "$config: same results as text_mr"
  else
    echo "$config: DIFFERENT results from text_mr"
  fi
done > results_check.txt

cat timings.csv results_check.txt
