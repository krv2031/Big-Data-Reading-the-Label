#!/bin/bash

set -euo pipefail

cd "$(dirname "$0")"

DB="${1:-$USER}"

mkdir -p results logs

export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:-} -Ddisable.quoting.for.sv=false"

for query in queries/*.hql; do
    name=$(basename "$query" .hql)

    echo "Running $name..."

    beeline -u "jdbc:hive2://localhost:10000/$DB" \
        --silent=true \
        --showHeader=true \
        --outputformat=csv2 \
        -f "$query" \
        > "results/$name.csv.tmp" \
        2> "logs/$name.log"

    mv "results/$name.csv.tmp" "results/$name.csv"

    echo "Completed $name"
done

echo "All analysis queries completed successfully."
