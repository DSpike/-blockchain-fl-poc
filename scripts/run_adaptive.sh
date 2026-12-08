#!/usr/bin/env bash
# Adaptive-adversary evaluation: three attacks that know the defence.
# Three seeds, both datasets, all six methods, into a new results folder.
set -u
cd "$(dirname "$0")/.."
for S in 42 123 456; do
  echo "=== seed $S ==="
  python -I simulation/run_adversarial.py \
    --seed "$S" \
    --attacks adaptive_median,adaptive_graze,adaptive_mimic \
    --datasets cifar10,fashionmnist \
    --out "results/adaptive/adaptive_seed${S}.csv" \
    --telemetry "results/adaptive/telemetry_seed${S}.csv"
done
echo "=== all seeds done ==="
