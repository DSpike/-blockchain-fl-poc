#!/usr/bin/env bash
# Simple attacks with per-client signal logging (notes/safe_rule_test_2026_12_11.md,
# post-test finding). Replaces the tail of run_safe_test.sh so only two GPU jobs
# run at once (commit memory ~4 GB free). Finished runs are skipped, never overwritten.
set -u
cd "$(dirname "$0")/.."
OUT=results/attack_signals; LOG=results/attack_signals_queue.log
mkdir -p "$OUT/smoke"
echo "--- started $(date '+%m-%d %H:%M') ---" >> "$LOG"
# 1. wait for the safe-test FedAVG run already in progress
while tasklist //FI "PID eq ${WAIT_PID:-0}" 2>/dev/null | grep -q python; do sleep 30; done
echo "previous run finished $(date '+%m-%d %H:%M:%S')" >> "$LOG"
# 2. smoke test: 1 round per attack, must exit 0 and flag the attacker
for AT in gradscale labelflip freerider; do
  python -I -u simulation/run_fixes.py --dataset fashionmnist --seed 42 --attack "$AT" \
    --rounds 1 --outdir "$OUT/smoke" > "$OUT/smoke/log_$AT.txt" 2>&1
  rc=$?; F="$OUT/smoke/signals_fashionmnist_seed42_$AT.csv"
  if [ $rc -ne 0 ] || ! grep -q "^1,0,1," "$F"; then
    echo "SMOKE FAILED $AT rc=$rc -- aborting attack runs" >> "$LOG"; SMOKE_BAD=1; break
  fi
  echo "smoke ok $AT" >> "$LOG"
done
# 3. attack runs
if [ -z "${SMOKE_BAD:-}" ]; then
  for AT in gradscale labelflip freerider; do
    for S in 42 789; do
      for DS in fashionmnist cifar10; do
        F="$OUT/signals_${DS}_seed${S}_${AT}.csv"
        if [ -s "$F" ]; then echo "SKIP $DS $S $AT" >> "$LOG"; continue; fi
        echo "===== $DS seed $S $AT  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
        python -I -u simulation/run_fixes.py --dataset "$DS" --seed "$S" --attack "$AT" \
          --outdir "$OUT" > "$OUT/log_${DS}_seed${S}_${AT}.txt" 2>&1
        echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
      done
    done
  done
fi
echo "=== attack signals done ===" >> "$LOG"
# 4. remaining FedAVG accuracy runs of the safe test (moved here from run_safe_test.sh)
SO=results/safe_test
for S in 1111 2222 3333 4444; do
  for DS in fashionmnist cifar10; do
    CSV="$SO/${DS}_seed${S}_fedavg.csv"
    if [ -s "$CSV" ]; then echo "SKIP $DS $S fedavg" >> "$LOG"; continue; fi
    echo "===== $DS seed $S fedavg  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
    python -u simulation/run_scale.py --dataset "$DS" --clients 10 --alpha 0.1 \
      --seed "$S" --methods fedavg --workers 2 --out "$CSV" > "$SO/${DS}_seed${S}_fedavg.log" 2>&1
    echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
  done
done
python -I evaluation/score_safe_test.py > "$SO/verdict_with_fedavg.txt" 2>&1
echo "=== all done ===" >> "$LOG"
