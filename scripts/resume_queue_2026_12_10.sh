#!/usr/bin/env bash
# Resume after the machine restarted at 23:32 on 2026-12-09 (queue died during
# cifar10 seed 42 adaptive_mimic, nothing saved for that cell). Order: the six
# filter-test partitions first, then the remaining attack cells, then the
# adaptive seed 456 rerun. Finished cells are skipped, never overwritten.
set -u
cd "$(dirname "$0")/.."
OUT=results/fixes_filter; LOG=results/fixes_filter_queue.log
mkdir -p "$OUT"
echo "--- machine restart 23:32 on 12-09 killed all queues; resumed $(date '+%m-%d %H:%M'), filter cells first ---" >> "$LOG"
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
echo "--- machine restart 23:32 on 12-09 killed the queue (cifar10 42 adaptive_mimic mid-run, nothing saved); resumed $(date '+%m-%d %H:%M') ---" >> results/fixes_cov_queue.log
bash scripts/run_fixes_cov.sh >> results/fixes_cov_queue.log 2>&1
if [ ! -e results/adaptive/adaptive_seed456.csv ]; then
  echo "=== seed 456 rerun started $(date) ===" >> results/adaptive/run.log
  python -I -u simulation/run_adversarial.py --seed 456 \
    --attacks adaptive_median,adaptive_graze,adaptive_mimic \
    --datasets cifar10,fashionmnist --out results/adaptive/adaptive_seed456.csv \
    --telemetry results/adaptive/telemetry_seed456.csv >> results/adaptive/run.log 2>&1
  echo "=== all seeds done ===" >> results/adaptive/run.log
fi
