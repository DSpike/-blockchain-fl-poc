#!/usr/bin/env bash
# Six new clean partitions for the filter-exclusion test (criterion fixed in
# notes/fixes_plan_2026_12_09.md). Waits for the attack cells of
# run_fixes_cov.sh, then runs. A finished cell is skipped, never overwritten.
set -u
cd "$(dirname "$0")/.."
OUT=results/fixes_filter
LOG=results/fixes_filter_queue.log
mkdir -p "$OUT"
echo "waiting for fixes_cov  $(date +%H:%M:%S)" >> "$LOG"
until grep -q "fixes_cov done" results/fixes_cov_queue.log; do sleep 60; done
cell() {
  local F="$OUT/signals_$1_seed$2_none.csv"
  if [ -s "$F" ]; then echo "SKIP $1 $2 (exists)" >> "$LOG"; return; fi
  echo "===== $1 seed $2 none  $(date +%H:%M:%S)" >> "$LOG"
  python -I -u simulation/run_fixes.py --dataset "$1" --seed "$2" \
    --attack none --outdir "$OUT" > "$OUT/log_$1_seed$2_none.txt" 2>&1
  echo "----- exit $?  $(date +%H:%M:%S)" >> "$LOG"
}
for S in 5055 6066 7077 8088; do cell fashionmnist "$S"; done
for S in 5055 6066; do cell cifar10 "$S"; done
python -I evaluation/score_filter_fix_heldout.py "$OUT" > "$OUT/verdict.txt" 2>&1
echo "=== fixes_filter done ===" >> "$LOG"
