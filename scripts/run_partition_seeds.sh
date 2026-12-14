#!/usr/bin/env bash
# Partition variance for the comparison tables.
#
# Since commit a17121e, partition_seed follows cfg["seed"], so varying the
# seed re-draws the Dirichlet split rather than only the model init. This
# gives the GT-Fairness numbers variance over the quantity that drives them.
#
# Scope: alpha_D = 0.1 only. Section V shows that at alpha >= 0.5 between 84%
# and 100% of partitions leave less than 0.05 of headroom, so variance in
# those columns is bounded by construction and three times the compute buys
# nothing the metric can resolve.
#
# Writes to results/partition_seeds/. Existing results are never touched.
set -u
cd "$(dirname "$0")/.."
OUT=results/partition_seeds
mkdir -p "$OUT"
for DS in cifar10 fashionmnist; do
  for S in 42 123 456; do
    TAG="${DS}_seed${S}"
    # run_comparison.py omits the dataset tag for cifar10 only.
    if [ "$DS" = cifar10 ]; then F="$OUT/comparison_alpha01_seed${S}.csv"
    else F="$OUT/comparison_${DS}_alpha01_seed${S}.csv"; fi
    if [ -s "$F" ]; then
      echo "SKIP $TAG (exists)"; continue
    fi
    echo "===== $TAG  $(date +%H:%M:%S)"
    python -I -u simulation/run_comparison.py \
      --dataset "$DS" --alpha 0.1 --seed "$S" --outdir "$OUT" \
      > "$OUT/${TAG}.log" 2>&1
    echo "----- $TAG exit $?  $(date +%H:%M:%S)"
  done
done
echo "=== partition seeds done ==="
