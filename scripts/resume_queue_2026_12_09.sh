#!/usr/bin/env bash
# Resume after the session exit at about 21:33 on 2026-12-09 killed the queue
# during fashionmnist seed 2024. Finished cells are skipped by run_fixes_cov.sh.
set -u
cd "$(dirname "$0")/.."
echo "--- queue killed by session exit about 21:33 (fashionmnist 2024 mid-run, nothing saved); resumed $(date +%H:%M) ---" >> results/fixes_cov_queue.log
bash scripts/run_fixes_cov.sh >> results/fixes_cov_queue.log 2>&1
if [ ! -e results/adaptive/adaptive_seed456.csv ]; then
  echo "=== seed 456 rerun started $(date) ===" >> results/adaptive/run.log
  python -I -u simulation/run_adversarial.py --seed 456 \
    --attacks adaptive_median,adaptive_graze,adaptive_mimic \
    --datasets cifar10,fashionmnist --out results/adaptive/adaptive_seed456.csv \
    --telemetry results/adaptive/telemetry_seed456.csv >> results/adaptive/run.log 2>&1
  echo "=== all seeds done ===" >> results/adaptive/run.log
fi
