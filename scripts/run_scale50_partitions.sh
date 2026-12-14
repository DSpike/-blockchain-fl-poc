#!/usr/bin/env bash
# n=50, alpha_D=0.1, accuracy AND fairness per method on several partitions.
# Design in notes/scale50_partitions_plan_2026_12_10.md.
# Pass 1: fedavg, valscore (PoCL), ours (FairPoC), one invocation per method so
#         a restart costs one method-run. CIFAR-10 seed 42 is reused from
#         results/scale50 (same partition), not rerun.
# Pass 2: cosinefilter (BLADE-FL) on the same partitions.
# Waits for the adaptive seed 456 rerun so the GPU is not shared.
# A finished cell is skipped, never overwritten. Output: results/scale50_partitions/.
set -u
cd "$(dirname "$0")/.."
OUT=results/scale50_partitions
LOG=results/scale50_partitions_queue.log
mkdir -p "$OUT"
adaptive_busy() {
  grep -q "fixes_cov done" results/fixes_cov_queue.log || return 0
  powershell -NoProfile -Command "if (Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -match 'run_adversarial|run_fixes\.py' -and \$_.Name -match 'python' }) { exit 0 } else { exit 1 }"
}
echo "waiting for attack cells and adaptive rerun  $(date '+%m-%d %H:%M')" >> "$LOG"
sleep 90
while adaptive_busy; do sleep 180; done
cell() {  # dataset seed method
  local CSV="$OUT/$1_seed$2_$3.csv"
  if [ -s "$CSV" ]; then echo "SKIP $1 $2 $3 (exists)" >> "$LOG"; return; fi
  echo "===== $1 seed $2 $3  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
  python -u simulation/run_scale.py --dataset "$1" --clients 50 --alpha 0.1 \
    --seed "$2" --methods "$3" --workers 0 --out "$CSV" \
    > "$OUT/$1_seed$2_$3.log" 2>&1
  echo "----- exit $?  $(date '+%m-%d %H:%M:%S')" >> "$LOG"
}
C10="123 789 1011 3033"
FM="42 123 456 1011 2024"
pass() {  # methods...
  local i c f
  local ca=($C10) fa=($FM)
  for i in 0 1 2 3 4; do
    f=${fa[$i]:-}; c=${ca[$i]:-}
    for M in "$@"; do [ -n "$f" ] && cell fashionmnist "$f" "$M"; done
    for M in "$@"; do [ -n "$c" ] && cell cifar10 "$c" "$M"; done
  done
}
pass ours valscore fedavg
echo "=== pass 1 done ===" >> "$LOG"
pass cosinefilter
echo "=== scale50 partitions done ===" >> "$LOG"
