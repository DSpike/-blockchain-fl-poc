#!/usr/bin/env bash
# Review 2026-12-14: Table IV was produced by ours_final, which aggregates RAW updates; the paper's Eq. (aggregate) clips
# each admitted update to the median norm. Re-run the 8 held-out confirmation partitions with ours_final_clip, same
# harness, ground truth and scorer. Outputs to results/confirm_final_clip/ (results/confirm_final/ untouched).
set -u
cd "$(dirname "$0")/.."
CO=results/confirm_final_clip; LOG=$CO/queue.log; mkdir -p "$CO"
cp -n results/confirm_final/gt_*.csv "$CO/"
echo "--- start $(date '+%m-%d %H:%M:%S')" >> "$LOG"
for S in 9191 9292 9393 9494; do for DS in fashionmnist cifar10; do
  M=ours_final_clip; CSV="$CO/${DS}_seed${S}_${M}.csv"
  if [ -s "$CSV" ]; then echo "SKIP $DS $S" >> "$LOG"; continue; fi
  echo "===== $DS $S $M $(date '+%m-%d %H:%M:%S')" >> "$LOG"
  python -u simulation/run_scale.py --dataset "$DS" --clients 10 --alpha 0.1 --seed "$S" \
    --methods "$M" --workers 2 --out "$CSV" > "$CO/${DS}_seed${S}_${M}.log" 2>&1
  echo "----- exit $? $(date '+%m-%d %H:%M:%S')" >> "$LOG"
done; done
echo "=== all done $(date '+%m-%d %H:%M:%S') ===" >> "$LOG"
