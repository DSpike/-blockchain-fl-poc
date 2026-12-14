#!/usr/bin/env bash
# Test fixed in notes/safe_rule_test_2026_12_11.md. One process per run.
# A finished cell is skipped, never overwritten. Output: results/safe_test/.
set -u
cd "$(dirname "$0")/.."
OUT=results/safe_test; LOG=results/safe_test_queue.log
mkdir -p "$OUT"
echo "--- started $(date '+%m-%d %H:%M') ---" >> "$LOG"
sig() {  # dataset seed
  if [ -s "$OUT/signals_$1_seed$2_none.csv" ]; then echo "SKIP $1 $2 signals" >> "$LOG"; return; fi
  echo "===== $1 seed $2 signals  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
  python -I -u simulation/run_fixes.py --dataset "$1" --seed "$2" --attack none \
    --outdir "$OUT" > "$OUT/log_$1_seed$2_none.txt" 2>&1
  echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
}
meth() {  # dataset seed method
  local CSV="$OUT/$1_seed$2_$3.csv"
  if [ -s "$CSV" ]; then echo "SKIP $1 $2 $3" >> "$LOG"; return; fi
  echo "===== $1 seed $2 $3  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
  python -u simulation/run_scale.py --dataset "$1" --clients 10 --alpha 0.1 \
    --seed "$2" --methods "$3" --workers 2 --out "$CSV" > "$OUT/$1_seed$2_$3.log" 2>&1
  echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
}
for S in 1111 2222 3333 4444; do
  for DS in fashionmnist cifar10; do
    sig "$DS" "$S"; meth "$DS" "$S" valscore; meth "$DS" "$S" ours_pf
  done
done
python -I evaluation/score_safe_test.py > "$OUT/verdict.txt" 2>&1
echo "=== safe test verdict ready ===" >> "$LOG"
for S in 1111 2222 3333 4444; do
  for DS in fashionmnist cifar10; do meth "$DS" "$S" fedavg; done
done
python -I evaluation/score_safe_test.py > "$OUT/verdict.txt" 2>&1
echo "=== safe test done ===" >> "$LOG"
