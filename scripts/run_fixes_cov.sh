#!/usr/bin/env bash
# Coverage-signal evaluation. Same cells as run_fixes.sh, with the runner
# that also logs each local model's prediction profile. Development cells
# first, then held-out, then the attack cells.
# Writes to results/fixes_cov/. A finished cell is skipped, never overwritten.
set -u
cd "$(dirname "$0")/.."
OUT=results/fixes_cov
mkdir -p "$OUT"
cell() {  # dataset seed attack
  local F="$OUT/signals_$1_seed$2_$3.csv"
  if [ -s "$F" ]; then echo "SKIP $1 $2 $3 (exists)"; return; fi
  echo "===== $1 seed $2 $3  $(date +%H:%M:%S)"
  python -I -u simulation/run_fixes.py --dataset "$1" --seed "$2" \
    --attack "$3" --outdir "$OUT" > "$OUT/log_$1_seed$2_$3.txt" 2>&1
  echo "----- exit $?  $(date +%H:%M:%S)"
}
for DS in cifar10 fashionmnist; do
  for S in 42 123 456; do cell "$DS" "$S" none; done
done
echo "=== development cells done ==="
for S in 789 1011 3033; do cell cifar10 "$S" none; done
for S in 789 1011 2024; do cell fashionmnist "$S" none; done
echo "=== clean cells done ==="
for DS in cifar10 fashionmnist; do
  for S in 42 789; do
    for A in adaptive_median stale_median adaptive_graze stale_graze adaptive_mimic; do
      cell "$DS" "$S" "$A"
    done
  done
done
python -I evaluation/score_reward_rules.py "$OUT" > "$OUT/rule_scores.txt" 2>&1
echo "=== fixes_cov done ==="
echo "=== fixes done ===" >> results/fixes_queue.log
