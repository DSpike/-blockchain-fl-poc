#!/usr/bin/env bash
# Simulated TNSE review M1: FairPoC-max, ShapFed and FLARE trained LIVE on the 8 held-out partitions (seeds 9191-9494 x
# FashionMNIST, CIFAR-10), same harness, gt and scorer as results/confirm_final_clip (FairPoC, 12-14). Worker k first
# waits for attack worker k (scripts/run_final_attacks.sh) to finish, then takes jobs k, k+K, ...  Finished runs skipped.
# Usage: run_m1_live.sh <worker k> <workers K>
set -u
cd "$(dirname "$0")/.."
K=$1; KK=$2; OUT=results/confirm_m1_live; LOG=$OUT/worker$K.log
mkdir -p "$OUT"; cp -n results/confirm_final_clip/gt_*.csv "$OUT/"
echo "--- worker $K waiting for attack worker $K $(date '+%m-%d %H:%M:%S')" >> "$LOG"
until grep -q "=== worker $K done" "results/final_attacks_worker$K.log" 2>/dev/null; do sleep 300; done
echo "--- worker $K start $(date '+%m-%d %H:%M:%S')" >> "$LOG"
jobs=()
for S in 9191 9292 9393 9494; do for DS in fashionmnist cifar10; do
  for M in shapfed_live flare_live ours_final_max_clip; do jobs+=("$DS $S $M"); done
done; done
i=0
for j in "${jobs[@]}"; do
  if [ $((i % KK)) -eq "$K" ]; then
    set -- $j; CSV="$OUT/${1}_seed${2}_${3}.csv"
    if [ -s "$CSV" ]; then echo "SKIP $j" >> "$LOG"; else
      echo "===== $j $(date '+%m-%d %H:%M:%S')" >> "$LOG"
      python -u simulation/run_scale.py --dataset "$1" --clients 10 --alpha 0.1 --seed "$2" --methods "$3" --workers 2 \
        --out "$CSV" --dump "$OUT/${1}_seed${2}_{method}.npz" > "$OUT/${1}_seed${2}_${3}.log" 2>&1
      echo "----- exit $? $(date '+%m-%d %H:%M:%S')" >> "$LOG"
    fi
  fi
  i=$((i+1))
done
echo "=== worker $K done $(date '+%m-%d %H:%M:%S') ===" >> "$LOG"
