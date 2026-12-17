#!/bin/bash
# 2026-12-16: ShapFed and FLARE trained LIVE under gradient scaling (one attacker x10), on the same four partitions as
# the FairPoC live attack runs (results/final_attacks, seeds 42 and 789), so the attacker-pay comparison is live for
# every rule. Methods added to simulation/run_final_attacks.py (shapfed_live, flare_live), ported from
# simulation/run_comparison.py; smoke-tested 2 rounds. Waits until both locked-dump pass-2 workers have finished,
# then runs two at a time (memory: ~25-30 GB commit per run). Usage: run_baselines_gradscale_live.sh WORKER (0|1)
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc
W=$1; O=results/final_attacks_baselines_live; mkdir -p $O
until grep -q "pass2 worker 0 done" results/locked_dumps_pass2_worker0.log 2>/dev/null && \
      grep -q "pass2 worker 1 done" results/locked_dumps_pass2_worker1.log 2>/dev/null; do sleep 120; done
if [ "$W" = 0 ]; then L="shapfed_live:cifar10:42 flare_live:cifar10:789 shapfed_live:fashionmnist:789 flare_live:fashionmnist:42"
else L="flare_live:cifar10:42 shapfed_live:cifar10:789 flare_live:fashionmnist:789 shapfed_live:fashionmnist:42"; fi
for j in $L; do
  m=${j%%:*}; r=${j#*:}; ds=${r%%:*}; s=${r##*:}
  f=$O/${ds}_seed${s}_gradscale_m1_${m}.npz
  [ -e "$f" ] || python -u simulation/run_final_attacks.py --dataset $ds --seed $s --attack gradscale --method $m \
      --outdir $O > $O/log_${ds}_seed${s}_${m}.txt 2>&1
done
echo "baselines-gradscale worker $W done"
