#!/bin/bash
# 2026-12-15: live runs with per-round payments dumped, so the confirmation table can be rescored under the LOCKED gt.
# Waits until the 28 screening runs are done (GPU), then runs: FairPoC (ours_final_clip) on the 6 confirmation
# partitions not yet dumped, and AccProp (valscore) on all 8. Usage: run_locked_dumps.sh WORKER NWORKERS
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc
W=$1; N=$2
until [ $(ls results/screen_scores/*.npz 2>/dev/null | wc -l) -ge 28 ]; do sleep 120; done
F=results/confirm_final_clip_dump; A=results/confirm_accprop_dump; mkdir -p $A
JOBS="ours_final_clip:cifar10:9191 ours_final_clip:cifar10:9292 ours_final_clip:cifar10:9393 ours_final_clip:cifar10:9494
ours_final_clip:fashionmnist:9393 ours_final_clip:fashionmnist:9494
valscore:cifar10:9191 valscore:cifar10:9292 valscore:cifar10:9393 valscore:cifar10:9494
valscore:fashionmnist:9191 valscore:fashionmnist:9292 valscore:fashionmnist:9393 valscore:fashionmnist:9494"
i=0
for j in $JOBS; do
  m=${j%%:*}; r=${j#*:}; ds=${r%%:*}; s=${r##*:}
  if [ $((i % N)) -eq $W ]; then
    O=$F; [ "$m" = valscore ] && O=$A
    [ -e "$O/${ds}_seed${s}_${m}.npz" ] || python -u simulation/run_scale.py --dataset $ds --clients 10 --alpha 0.1 \
       --seed $s --methods $m --workers 2 --out "$O/${ds}_seed${s}_${m}.csv" --dump "$O/${ds}_seed${s}_{method}.npz" \
       > "$O/${ds}_seed${s}_${m}.log" 2>&1
  fi
  i=$((i+1))
done
echo "locked-dump worker $W done"
