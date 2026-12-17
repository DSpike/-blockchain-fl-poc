#!/bin/bash
# usage: run_screen.sh WORKER NWORKERS ; static split of the 24-run screening matrix (option 1, 2026-12-15)
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc
W=$1; N=$2; i=0
for attack in none noisemed noisyfree gradscale labelflip freerider; do
 for seed in 42 789; do
  for ds in cifar10 fashionmnist; do
   if [ $((i % N)) -eq $W ]; then
     f=results/screen_scores/${ds}_seed${seed}_${attack}.npz
     [ -e "$f" ] || python -u simulation/screen_scores.py --dataset $ds --seed $seed --attack $attack \
        > results/screen_scores/log_${ds}_seed${seed}_${attack}.txt 2>&1
   fi
   i=$((i+1))
  done
 done
done
echo "worker $W done"
