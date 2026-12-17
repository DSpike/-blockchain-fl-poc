#!/bin/bash
# replay (adaptive free-rider) screening runs, added 2026-12-15 at the user's request
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc
for seed in 42 789; do for ds in fashionmnist cifar10; do
  f=results/screen_scores/${ds}_seed${seed}_replay.npz
  [ -e "$f" ] || python -u simulation/screen_scores.py --dataset $ds --seed $seed --attack replay \
     > results/screen_scores/log_${ds}_seed${seed}_replay.txt 2>&1
done; done
echo "replay worker done"
