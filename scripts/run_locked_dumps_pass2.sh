#!/bin/bash
# 2026-12-16: second pass of run_locked_dumps.sh. Six runs crashed at start-up at 03:52-04:02 with Windows error 1455
# (paging file too small) while the screening workers released memory; their logs were kept as *.failed_0355.log.
# Waits until both first-pass workers 0 and 1 print their "done" line, then reruns the six, two at a time.
# Usage: run_locked_dumps_pass2.sh WORKER   (WORKER = 0 or 1)
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc
W=$1
until grep -q "worker 0 done" results/locked_dumps_worker0.log 2>/dev/null && \
      grep -q "worker 1 done" results/locked_dumps_worker1.log 2>/dev/null; do sleep 120; done
F=results/confirm_final_clip_dump; A=results/confirm_accprop_dump
if [ "$W" = 0 ]; then JOBS="ours_final_clip:cifar10:9191 ours_final_clip:cifar10:9393 valscore:cifar10:9191"
else JOBS="ours_final_clip:cifar10:9292 ours_final_clip:cifar10:9494 valscore:cifar10:9393"; fi
for j in $JOBS; do
  m=${j%%:*}; r=${j#*:}; ds=${r%%:*}; s=${r##*:}
  O=$F; [ "$m" = valscore ] && O=$A
  [ -e "$O/${ds}_seed${s}_${m}.npz" ] || python -u simulation/run_scale.py --dataset $ds --clients 10 --alpha 0.1 \
     --seed $s --methods $m --workers 2 --out "$O/${ds}_seed${s}_${m}.csv" --dump "$O/${ds}_seed${s}_{method}.npz" \
     > "$O/${ds}_seed${s}_${m}.log" 2>&1
done
echo "locked-dump pass2 worker $W done"
