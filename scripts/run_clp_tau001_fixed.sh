#!/bin/bash
# R3T critical-period detector attack at R3T's published tau_CLP = 0.01
# (Carpe Diem, TNSE 2026, Table II), with the EPS_OVER knife-edge fix of
# commit 12f0bb0. Same settings as results/clp_tau05 except --tau.
cd "$(dirname "$0")/.." || exit 1
OUT=results/clp_tau001_fixed
for SEED in 42 123 456; do
  echo "================ TAU=0.01 SEED $SEED ================"
  python simulation/verify_clp_attack.py --rounds 40 --tau 0.01 --seed $SEED \
    --out $OUT/clp_tau001_seed$SEED.csv || exit 1
done
python evaluation/aggregate_clp_seeds.py --glob "$OUT/clp_tau001_seed*.csv" \
  --out $OUT/clp_tau001_multiseed_summary.csv --tau 0.01
echo DONE
