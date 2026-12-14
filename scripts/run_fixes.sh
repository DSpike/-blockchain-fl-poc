#!/usr/bin/env bash
# Evaluate candidate reward rules and the commit-reveal copy attacks.
#
# One training run per (dataset, seed, attack) logs raw per-client signals;
# evaluation/score_reward_rules.py then scores every rule offline. Seeds 42,
# 123 and 456 are the partitions the diagnosis was made on (development);
# 789, 1011 and 2024 (3033 for cifar10) were fixed before their results were seen (held-out).
#
# Writes to results/fixes/. A finished cell is skipped, never overwritten.
# Optional first argument: a file to wait for before starting, and the text
# it must contain (used to queue behind another GPU job).
set -u
cd "$(dirname "$0")/.."
OUT=results/fixes
mkdir -p "$OUT"
if [ $# -ge 2 ]; then
  echo "waiting for '$2' in $1  $(date +%H:%M:%S)"
  until grep -q "$2" "$1" 2>/dev/null; do sleep 120; done
fi
cell() {  # dataset seed attack
  local F="$OUT/signals_$1_seed$2_$3.csv"
  if [ -s "$F" ]; then echo "SKIP $1 $2 $3 (exists)"; return; fi
  echo "===== $1 seed $2 $3  $(date +%H:%M:%S)"
  python -I -u simulation/run_fixes.py --dataset "$1" --seed "$2" \
    --attack "$3" --outdir "$OUT" > "$OUT/log_$1_seed$2_$3.txt" 2>&1
  echo "----- exit $?  $(date +%H:%M:%S)"
}
# clean runs first: they carry the fairness test
# cifar10 seed 2024 gives one client a single sample (below one batch), so
# it is replaced by the next seed on the list, 3033, fixed before any run.
for S in 42 123 456 789 1011 3033; do cell cifar10 "$S" none; done
for S in 42 123 456 789 1011 2024; do cell fashionmnist "$S" none; done
# attacks on one development and one held-out partition
for DS in cifar10 fashionmnist; do
  for S in 42 789; do
    for A in adaptive_median stale_median adaptive_graze stale_graze adaptive_mimic; do
      cell "$DS" "$S" "$A"
    done
  done
done
python -I evaluation/score_reward_rules.py "$OUT" > "$OUT/rule_scores.txt" 2>&1
echo "=== fixes done ==="
