#!/bin/bash
# 2026-12-19: FedAvg+clip control, plan in notes/fedavg_clip_control_plan_2026_12_19.md. 24 runs, two workers = two runs
# at a time. Finished runs are skipped; a crashed or unreadable run is renamed, never deleted, and retried once.
# Usage: run_fedavg_clip_control.sh WORKER (0|1)
cd "$(dirname "$0")/.." || exit 1
W=$1; A=results/final_attacks_fedavg_clip; B=results/confirm_fedavg_clip; mkdir -p $A $B
ok() { [ -s "$1" ] && python -c "import sys,numpy as np; z=np.load(sys.argv[1]); sys.exit(0 if len(z['acc'])==50 and np.isfinite(z['acc']).all() and len(z['W'])==50 else 1)" "$1" 2>/dev/null; }
J=()
for m in 3 1; do for s in 42 789; do for ds in cifar10 fashionmnist; do J+=("A $ds $s $m fedavg_clip"); done; done; done
for s in 9191 9292 9393 9494; do for ds in cifar10 fashionmnist; do for q in fedavg_clip fedavg; do J+=("B $ds $s 0 $q"); done; done; done
bad=0
for i in "${!J[@]}"; do
  set -- ${J[$i]}; k=$1 ds=$2 s=$3 m=$4 q=$5
  # balance datasets over workers: job index pairs alternate
  [ $(( (i / 2 + i) % 2 )) -eq "$W" ] || continue
  if [ $k = A ]; then f=$A/${ds}_seed${s}_gradscale_m${m}_$q.npz; l=$A/log_${ds}_seed${s}_gradscale_m${m}_$q.txt
  else f=$B/${ds}_seed${s}_$q.npz; l=$B/${ds}_seed${s}_$q.log; fi
  if ok "$f"; then echo "$(date '+%m-%d %H:%M:%S') SKIP ${J[$i]}"; continue; fi
  for t in 1 2; do
    st=$(date +%m%d_%H%M%S)
    [ -e "$f" ] && mv -n "$f" "$f.failed_$st"; [ -e "$l" ] && mv -n "$l" "$l.failed_$st"
    echo "$(date '+%m-%d %H:%M:%S') start ${J[$i]} try $t"
    if [ $k = A ]; then
      python -u simulation/run_final_attacks.py --dataset $ds --seed $s --attack gradscale --m $m --method $q --outdir $A > "$l" 2>&1
    else
      python -u simulation/run_scale.py --dataset $ds --clients 10 --alpha 0.1 --seed $s --methods $q --workers 2 \
        --out "$B/${ds}_seed${s}_$q.csv" --dump "$B/${ds}_seed${s}_{method}.npz" > "$l" 2>&1
    fi
    rc=$?
    if ok "$f"; then echo "$(date '+%m-%d %H:%M:%S') OK ${J[$i]}"; break; fi
    echo "$(date '+%m-%d %H:%M:%S') FAILED ${J[$i]} rc=$rc try $t"; [ $t = 2 ] && bad=$((bad+1)); sleep 30
  done
done
echo "$(date '+%m-%d %H:%M:%S') worker $W done, $bad runs failed twice"
exit $bad
