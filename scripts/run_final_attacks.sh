#!/usr/bin/env bash
# Review item M3: live attack runs with the final FairPoC rule (with and without update clipping), FedAVG, Multi-Krum.
# Usage: run_final_attacks.sh <worker k> <workers K>; worker k takes jobs k, k+K, ...  Finished runs are skipped.
set -u
cd "$(dirname "$0")/.."
K=$1; KK=$2; OUT=results/final_attacks; LOG=results/final_attacks_worker$K.log
mkdir -p "$OUT"; echo "--- worker $K start $(date '+%m-%d %H:%M:%S')" >> "$LOG"
jobs=()
for AM in "gradscale 3" "gradscale 1" "noisyfree 1" "freerider 1" "labelflip 1"; do
  for S in 42 789; do for DS in fashionmnist cifar10; do
    for M in fairpoc_clip fairpoc_noclip fedavg krum; do jobs+=("$DS $S $AM $M"); done
  done; done
done
i=0
for j in "${jobs[@]}"; do
  if [ $((i % KK)) -eq "$K" ]; then
    set -- $j; F="$OUT/${1}_seed${2}_${3}_m${4}_${5}.npz"
    if [ -s "$F" ]; then echo "SKIP $j" >> "$LOG"; else
      echo "===== $j  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
      python -u simulation/run_final_attacks.py --dataset "$1" --seed "$2" --attack "$3" --m "$4" --method "$5" \
        --outdir "$OUT" > "$OUT/log_${1}_seed${2}_${3}_m${4}_${5}.txt" 2>&1
      echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
    fi
  fi
  i=$((i+1))
done
echo "=== worker $K done $(date '+%m-%d %H:%M:%S') ===" >> "$LOG"
