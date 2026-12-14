#!/usr/bin/env bash
# Third adaptive seed, run last: waits for the n=50 partition runs to finish.
set -u
cd "$(dirname "$0")/.."
until grep -q "scale50 partitions done" results/scale50_partitions_queue.log; do sleep 300; done
if [ ! -e results/adaptive/adaptive_seed456.csv ]; then
  echo "=== seed 456 rerun started $(date) ===" >> results/adaptive/run.log
  python -I -u simulation/run_adversarial.py --seed 456 \
    --attacks adaptive_median,adaptive_graze,adaptive_mimic \
    --datasets cifar10,fashionmnist --out results/adaptive/adaptive_seed456.csv \
    --telemetry results/adaptive/telemetry_seed456.csv >> results/adaptive/run.log 2>&1
  echo "=== all seeds done ===" >> results/adaptive/run.log
fi
