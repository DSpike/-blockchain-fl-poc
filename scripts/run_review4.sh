#!/usr/bin/env bash
# Third (critical) review, 2026-12-15. Worker k waits for M1-live worker k (scripts/run_m1_live.sh) to finish, then:
#  (a) M1: median-norm noise attacker (noisemed, one attacker) under FairPoC with clipping, seeds 42/789 x 2 datasets
#      -> results/final_attacks_noisemed/ (same harness as results/final_attacks);
#  (b) M3: the 8 held-out live FairPoC runs (results/confirm_final_clip) rerun with per-round payments dumped, so they
#      can be rescored under any ground truth -> results/confirm_final_clip_dump/.
# Jobs k, k+K, ...; finished outputs skipped. Usage: run_review4.sh <worker k> <workers K>
set -u
cd "$(dirname "$0")/.."
K=$1; KK=$2; A=results/final_attacks_noisemed; L=results/confirm_final_clip_dump; LOG=results/review4_worker$K.log
mkdir -p "$A" "$L"; cp -n results/confirm_final_clip/gt_*.csv "$L/"
echo "--- worker $K waiting for M1-live worker $K $(date '+%m-%d %H:%M:%S')" >> "$LOG"
until grep -q "=== worker $K done" "results/confirm_m1_live/worker$K.log" 2>/dev/null; do sleep 300; done
echo "--- worker $K start $(date '+%m-%d %H:%M:%S')" >> "$LOG"
jobs=()
for S in 42 789; do for DS in fashionmnist cifar10; do jobs+=("atk $DS $S"); done; done
for S in 9191 9292 9393 9494; do for DS in fashionmnist cifar10; do jobs+=("live $DS $S"); done; done
i=0
for j in "${jobs[@]}"; do
  if [ $((i % KK)) -eq "$K" ]; then
    set -- $j
    if [ "$1" = atk ]; then
      F="$A/${2}_seed${3}_noisemed_m1_fairpoc_clip.npz"
      if [ -s "$F" ]; then echo "SKIP $j" >> "$LOG"; else
        echo "===== $j $(date '+%m-%d %H:%M:%S')" >> "$LOG"
        python -u simulation/run_final_attacks.py --dataset "$2" --seed "$3" --attack noisemed --m 1 \
          --method fairpoc_clip --outdir "$A" > "$A/log_${2}_seed${3}_noisemed_m1_fairpoc_clip.txt" 2>&1
        echo "----- exit $? $(date '+%m-%d %H:%M:%S')" >> "$LOG"
      fi
    else
      CSV="$L/${2}_seed${3}_ours_final_clip.csv"
      if [ -s "$CSV" ]; then echo "SKIP $j" >> "$LOG"; else
        echo "===== $j $(date '+%m-%d %H:%M:%S')" >> "$LOG"
        python -u simulation/run_scale.py --dataset "$2" --clients 10 --alpha 0.1 --seed "$3" --methods ours_final_clip \
          --workers 2 --out "$CSV" --dump "$L/${2}_seed${3}_{method}.npz" > "$L/${2}_seed${3}_ours_final_clip.log" 2>&1
        echo "----- exit $? $(date '+%m-%d %H:%M:%S')" >> "$LOG"
      fi
    fi
  fi
  i=$((i+1))
done
echo "=== worker $K done $(date '+%m-%d %H:%M:%S') ===" >> "$LOG"
