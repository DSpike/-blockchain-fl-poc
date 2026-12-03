#!/bin/sh
# Three-seed TMC-Shapley baseline for Table II.
# Pass 1 fills the two levels already in the paper (0.1, 1.0) so the
# essential cells land first and the job can be stopped after it.
# Pass 2 fills the two levels currently dashed (0.5, 10.0).
#
# Reliability note: build_client_loaders spawns 12 DataLoaders x 2
# persistent workers. On Windows these are spawn-based, and under load a
# child can die with "EOFError: Ran out of input" (seen 2026-11-25 on
# seeds 42 and 123). num_workers is deliberately left at its default so
# the augmentation RNG stream matches the runs behind Table II; instead
# each cell is verified and retried here. A failed CSV is moved aside,
# never deleted.
cd /c/Users/Dspike/Documents/PhD/blockchain-fl-poc || exit 1
OUT=results/shapley_3seed
mkdir -p "$OUT"
MAXTRY=3

run_cell() {    # $1=pass  $2=alphas  $3=seed
  N=$1; AL=$2; SEED=$3
  NALPHA=$(echo "$AL" | tr ',' '\n' | grep -c .)
  EXP=$((1 + NALPHA * 3))          # header + alphas x 3 methods
  CSV="$OUT/pass${N}_seed${SEED}.csv"
  TRY=1
  while [ "$TRY" -le "$MAXTRY" ]; do
    echo "===== PASS $N  alphas=$AL  seed $SEED  (attempt $TRY/$MAXTRY) ====="
    date
    python -u simulation/run_shapley_comparison.py \
        --seed "$SEED" --alphas "$AL" --out "$CSV" 2>&1
    RC=$?
    if [ "$RC" -eq 0 ] && [ -f "$CSV" ]; then
      GOT=$(grep -c . "$CSV")
      if [ "$GOT" -eq "$EXP" ]; then
        echo "---- OK  pass $N seed $SEED  ($GOT lines) ----"
        return 0
      fi
      echo "---- BAD SCHEMA pass $N seed $SEED: $GOT lines, expected $EXP ----"
    else
      echo "---- FAILED pass $N seed $SEED (exit $RC) ----"
    fi
    [ -f "$CSV" ] && mv "$CSV" "${CSV}.failed_attempt${TRY}"
    TRY=$((TRY + 1))
  done
  echo "!!!! GIVING UP pass $N seed $SEED after $MAXTRY attempts !!!!"
  return 1
}

for PASS in "1 0.1,1.0" "2 0.5,10.0"; do
  N=$(echo "$PASS" | cut -d' ' -f1)
  AL=$(echo "$PASS" | cut -d' ' -f2)
  for SEED in 42 123 456; do
    run_cell "$N" "$AL" "$SEED"
  done
  echo "######## PASS $N COMPLETE ########"
done

echo "================ MANIFEST ================"
for N in 1 2; do
  for SEED in 42 123 456; do
    C="$OUT/pass${N}_seed${SEED}.csv"
    if [ -f "$C" ]; then
      echo "OK      $C  ($(grep -c . "$C") lines)"
    else
      echo "MISSING $C"
    fi
  done
done
echo "SHAPLEY 3SEED ALL DONE"
