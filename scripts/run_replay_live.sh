#!/bin/bash
# live replay-attack runs with the CURRENT FairPoC rule (fairpoc_clip), 2026-12-15, scoped-method-paper check
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc
W=$1
if [ "$W" = 0 ]; then L="fashionmnist:42 cifar10:789"; else L="cifar10:42 fashionmnist:789"; fi
for x in $L; do ds=${x%%:*}; s=${x##*:}
  f=results/final_attacks_replay/${ds}_seed${s}_replay_m1_fairpoc_clip.npz
  [ -e "$f" ] || python -u simulation/run_final_attacks.py --dataset $ds --seed $s --attack replay --method fairpoc_clip \
      --outdir results/final_attacks_replay > results/final_attacks_replay/log_${ds}_seed${s}.txt 2>&1
done
echo "replay-live worker $W done"
