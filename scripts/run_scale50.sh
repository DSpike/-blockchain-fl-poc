#!/bin/sh
# n=50 client-scale run: does FairPoC capture the headroom that opens at scale?
#
# At n=10, alpha_D=0.1 the uniform-allocation ceiling J(1/gt) is 0.904, so only
# 0.096 of GT-Fairness is available and FairPoC takes 0.063 of it. At n=50 the
# ceiling falls to 0.343 and 0.657 becomes available. The 2-round smoke test
# measured FedAVG at 0.3434, matching the predicted ceiling exactly, so the
# diagnostic holds at this scale. This run measures what FairPoC does with the
# room over a full 50 rounds.
#
# Pass 1 (the decisive one): fedavg vs ours, 3 seeds, ~2.2 h each.
# Pass 2 (breadth, only if pass 1 finishes): the other scoring rules, seed 42.
#
# Each seed is a separate invocation so a crash costs one cell, not the run.
# Output goes to results/scale50/, a new directory; nothing is overwritten.
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc || exit 1
OUT=results/scale50
mkdir -p "$OUT"
MAXTRY=2

run_cell() {   # $1=tag  $2=methods  $3=seed
  TAG=$1; METH=$2; SEED=$3
  NMETH=$(echo "$METH" | tr ',' '\n' | grep -c .)
  EXP=$((1 + NMETH))                      # header + one row per method
  CSV="$OUT/${TAG}_seed${SEED}.csv"
  LOG="$OUT/${TAG}_seed${SEED}.log"
  TRY=1
  while [ "$TRY" -le "$MAXTRY" ]; do
    echo "===== $TAG seed $SEED methods=$METH (attempt $TRY/$MAXTRY) ====="
    date
    python -u simulation/run_scale.py \
        --clients 50 --alpha 0.1 --seed "$SEED" \
        --methods "$METH" --workers 0 --out "$CSV" > "$LOG" 2>&1
    RC=$?
    if [ "$RC" -eq 0 ] && [ -f "$CSV" ]; then
      GOT=$(grep -c . "$CSV")
      if [ "$GOT" -eq "$EXP" ]; then
        echo "---- OK $TAG seed $SEED ($GOT lines) ----"
        tail -4 "$LOG"
        return 0
      fi
      echo "---- BAD SCHEMA $TAG seed $SEED: $GOT lines, expected $EXP ----"
    else
      echo "---- FAILED $TAG seed $SEED (exit $RC) ----"
      tail -15 "$LOG"
    fi
    [ -f "$CSV" ] && mv "$CSV" "${CSV}.failed_attempt${TRY}"
    TRY=$((TRY + 1))
  done
  echo "!!!! GIVING UP $TAG seed $SEED !!!!"
  return 1
}

for SEED in 42 123 456; do
  run_cell core "fedavg,ours" "$SEED"
done
echo "######## PASS 1 COMPLETE ########"

run_cell wide "fedavg,valscore,cosinefilter,ours" 42
echo "######## PASS 2 COMPLETE ########"

echo "================ MANIFEST ================"
for f in "$OUT"/*.csv; do
  [ -f "$f" ] && echo "OK      $f  ($(grep -c . "$f") lines)"
done
echo "SCALE50 ALL DONE"
