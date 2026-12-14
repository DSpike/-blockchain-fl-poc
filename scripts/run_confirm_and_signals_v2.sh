#!/usr/bin/env bash
# (1) live confirmation of the final rule, criteria in notes/confirm_final_test_2026_12_12.md
# (2) signal logging v2 (adds BLADE-FL cosine, FLTrust trust, Multi-Krum keep) on the 26 clean
#     partitions and 12 simple-attack cells, so all baselines can be replayed on identical signals.
# Starts after run_attack_signals.sh prints "=== all done ===" (keeps two GPU jobs at most).
# A finished run is skipped, never overwritten.
set -u
cd "$(dirname "$0")/.."
LOG=results/confirm_signals_v2_queue.log
echo "--- queued $(date '+%m-%d %H:%M') ---" >> "$LOG"
until grep -q "=== all done ===" results/attack_signals_queue.log 2>/dev/null; do sleep 60; done
echo "start $(date '+%m-%d %H:%M:%S')" >> "$LOG"
CO=results/confirm_final
for S in 9191 9292 9393 9494; do
  for DS in fashionmnist cifar10; do
    for M in ours_final valscore; do
      CSV="$CO/${DS}_seed${S}_${M}.csv"
      if [ -s "$CSV" ]; then echo "SKIP $DS $S $M" >> "$LOG"; continue; fi
      echo "===== confirm $DS seed $S $M  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
      python -u simulation/run_scale.py --dataset "$DS" --clients 10 --alpha 0.1 --seed "$S" \
        --methods "$M" --workers 2 --out "$CSV" > "$CO/${DS}_seed${S}_${M}.log" 2>&1
      echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
    done
  done
done
python -I evaluation/score_confirm_final.py > "$CO/verdict.txt" 2>&1
echo "=== confirm verdict ready ===" >> "$LOG"
SV=results/signals_v2
sig() {  # dataset seed attack
  local F="$SV/signals_$1_seed$2_$3.csv"
  if [ -s "$F" ]; then echo "SKIP $1 $2 $3" >> "$LOG"; return; fi
  echo "===== v2 $1 seed $2 $3  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
  python -I -u simulation/run_fixes.py --dataset "$1" --seed "$2" --attack "$3" \
    --outdir "$SV" > "$SV/log_$1_seed$2_$3.txt" 2>&1
  echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
}
mkdir -p "$SV"
for AT in gradscale labelflip freerider; do for S in 42 789; do for DS in fashionmnist cifar10; do sig "$DS" "$S" "$AT"; done; done; done
for S in 42 123 456 789 1011 1111 2222 3033 3333 4444 5055 6066; do sig cifar10 "$S" none; done
for S in 42 123 456 789 1011 1111 2024 2222 3333 4444 5055 6066 7077 8088; do sig fashionmnist "$S" none; done
echo "=== signals v2 done ===" >> "$LOG"
