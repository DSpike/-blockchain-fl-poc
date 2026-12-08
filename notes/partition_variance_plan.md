# Plan: partition variance for the comparison tables

Answers the reviewer's standing objection that "the fairness results still
have no variance over the quantity that drives them (the partition)".
Not yet launched: the GPU is running the adaptive attacks.

## What makes this possible now

Commit a17121e made `partition_seed` follow `cfg["seed"]`, so running with
seeds 42, 123 and 456 re-draws the Dirichlet split. Before that fix the three
"seeds" shared one partition and FedAVG's GT-Fairness was identical to 16
digits across all of them.

## Scope, and why it is not the full grid

**alpha_D = 0.1 only, both datasets, three partition seeds. Six runs.**

Section V establishes that at alpha >= 0.5 between 84% and 100% of partitions
leave less than 0.05 of headroom. Variance in those columns is therefore
bounded by construction and can be stated from the sweep without training
anything. Running the full 4-alpha grid would cost 24 invocations against 6
and buy nothing the metric can resolve. This is a scope decision the paper
can defend, not a shortcut.

## Cost

The July adversarial run gives the calibration: 32 single-method runs of 50
rounds in 7h01m, so roughly 13 minutes per method-run. Six methods per
invocation is about 80 minutes, and six invocations about **8 hours**, the
same order as one seed of the adaptive-attack run.

## Safety

`run_comparison.py` wrote to a fixed path and would have overwritten
`results/comparison_alpha01.csv` and the rest of the published set. It now
takes `--outdir`, `--seed`, `--alpha` and `--dataset`; the default path is
unchanged, and the driver writes to `results/partition_seeds/`.

Launch with `scripts/run_partition_seeds.sh`. It skips any cell whose CSV
already exists, so it is safe to resume.

## Methodological trap to avoid when reporting

Each partition has its own ceiling J(1/gt), so **raw GT-Fairness cannot be
averaged across seeds**: the three numbers are measured against three
different maxima. Averaging them would mix method quality with partition
luck, which is the error the whole Section V argument exists to prevent.

Report instead, per seed: the ceiling, the method's score, and the captured
fraction `(score - ceiling) / (1 - ceiling)`. Average the **captured
fraction** across seeds, and give the ceiling range alongside it so a reader
can see how much the partitions differed.

## What goes in the paper

1. Tables IV and V, alpha_D = 0.1 column: add mean +- std of the captured
   fraction over three partitions, replacing a number that currently has no
   partition variance at all.
2. One sentence for alpha >= 0.5 citing Section V: variance there is bounded
   below what the metric resolves, so it is reported from the sweep rather
   than from training.
3. The per-seed ceilings in the table note, so the spread of the draws is
   visible.

## What this does not fix

FairPoC plus Multi-Krum as the proposed system, and a second orthogonal
fairness metric. Both remain open from the third review.
