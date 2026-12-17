#!/bin/bash
# 2026-12-17: pass 3. Pass 2 (06:24, 16 Dec) failed with MemoryError / WinError 1455 and two runs hung; the session then
# ended, which also killed the queued live gradscale baselines. Crashed logs kept as *.failed_0626.log / *.failed_0358.log.
# Each worker runs its missing locked dumps, then its live gradscale baselines; two workers = two runs at a time.
# Usage: run_locked_and_baselines_pass3.sh WORKER (0|1)
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc
W=$1; F=results/confirm_final_clip_dump; A=results/confirm_accprop_dump; O=results/final_attacks_baselines_live; mkdir -p $O
if [ "$W" = 0 ]; then
  D="ours_final_clip:cifar10:9191 ours_final_clip:cifar10:9393 ours_final_clip:fashionmnist:9494 valscore:cifar10:9191"
  L="shapfed_live:cifar10:42 flare_live:cifar10:789 shapfed_live:fashionmnist:789 flare_live:fashionmnist:42"
else
  D="ours_final_clip:cifar10:9292 ours_final_clip:cifar10:9494 valscore:cifar10:9393"
  L="flare_live:cifar10:42 shapfed_live:cifar10:789 flare_live:fashionmnist:789 shapfed_live:fashionmnist:42"
fi
for j in $D; do
  m=${j%%:*}; r=${j#*:}; ds=${r%%:*}; s=${r##*:}; Od=$F; [ "$m" = valscore ] && Od=$A
  echo "$(date) start dump $j"
  [ -e "$Od/${ds}_seed${s}_${m}.npz" ] || python -u simulation/run_scale.py --dataset $ds --clients 10 --alpha 0.1 \
     --seed $s --methods $m --workers 2 --out "$Od/${ds}_seed${s}_${m}.csv" --dump "$Od/${ds}_seed${s}_{method}.npz" \
     > "$Od/${ds}_seed${s}_${m}.log" 2>&1
  echo "$(date) end dump $j rc=$?"
done
for j in $L; do
  m=${j%%:*}; r=${j#*:}; ds=${r%%:*}; s=${r##*:}; f=$O/${ds}_seed${s}_gradscale_m1_${m}.npz
  echo "$(date) start baseline $j"
  [ -e "$f" ] || python -u simulation/run_final_attacks.py --dataset $ds --seed $s --attack gradscale --method $m \
      --outdir $O > $O/log_${ds}_seed${s}_${m}.txt 2>&1
  echo "$(date) end baseline $j rc=$?"
done
echo "pass3 worker $W done"
