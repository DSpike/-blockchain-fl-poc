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

## Pre-registered prediction, recorded before the runs start

Checked 2026-12-08, before launching. Headroom of the six partitions the plan
would train on, computed from the partitions alone:

| dataset | seed | ceiling | headroom | envelope says |
|---|---|---|---|---|
| CIFAR-10 | 42 | 0.9044 | 0.0956 | inside the band, FairPoC should capture a majority |
| CIFAR-10 | 123 | 0.2815 | 0.7185 | above the band, FairPoC should lose |
| CIFAR-10 | 456 | 0.6823 | 0.3177 | above the band, FairPoC should lose |
| FashionMNIST | 42 | 0.6491 | 0.3509 | above the band, FairPoC should lose |
| FashionMNIST | 123 | 0.6345 | 0.3655 | above the band, FairPoC should lose |
| FashionMNIST | 456 | 0.7392 | 0.2608 | above the band, FairPoC should lose |

**Five of the six partitions sit above the band.** Section V therefore predicts
that FairPoC captures a majority of the attainable range on CIFAR-10 seed 42
and on none of the other five. The one cell the paper currently reports as its
headline is the only one of six inside the usable band.

This makes the experiment a test of Section V rather than a routine error-bar
exercise, and the prediction is recorded here before any of it runs so the
test is out-of-sample.

Two outcomes, both worth having:

- The prediction holds. The diagnostic then predicts method failure on unseen
  partitions, which is a far stronger claim than computing a statistic that
  explains results already in hand. This is the best available evidence for
  the paper's lead contribution.
- The prediction fails. Section V is wrong about where the boundary sits, and
  it is better to find that out now than after submission.

Either way the headline cell's status changes: CIFAR-10 at alpha=0.1 seed 42
is the 14th percentile of its own headroom distribution and the only one of
six draws where the mechanism is expected to help. The paper should say so.

## Verified before launch (2026-12-08)

A one-round dry run on CIFAR-10 seed 123 into a scratch directory confirmed:
the CLI overrides work, all four output files are written with the expected
names, the published results are untouched, and the re-drawn partition gives
client sizes completely unlike seed 42's. The measured FedAVG GT-Fairness was
0.2814600102 against a predicted ceiling of 0.2814599875, agreeing to
2.3e-08 on a partition that appears in no earlier sweep.

## Outcome (2026-12-09)

All six cells ran (results/partition_seeds/). Captured fraction is the
round-averaged GT-Fairness against that seed's own ceiling. FedAVG matched the
partition-only ceiling to four decimals in all six cells.

| dataset | seed | headroom | FairPoC captured | PoCL captured | FairPoC / PoCL / FedAVG acc (%) |
|---|---|---|---|---|---|
| CIFAR-10 | 42 | 0.0956 | +69.2% | +21.6% | 74.7 / 71.3 / 73.2 |
| CIFAR-10 | 123 | 0.7185 | +18.5% | +78.2% | 72.0 / 73.3 / 69.0 |
| CIFAR-10 | 456 | 0.3177 | +32.1% | +43.7% | 68.4 / 67.4 / 63.1 |
| FashionMNIST | 42 | 0.3509 | -15.1% | -38.2% | 88.5 / 88.7 / 89.4 |
| FashionMNIST | 123 | 0.3655 | +17.4% | -4.0% | 89.2 / 89.2 / 88.9 |
| FashionMNIST | 456 | 0.2608 | +46.4% | +39.1% | 90.8 / 89.9 / 91.0 |

The prediction as recorded (a majority on CIFAR-10 seed 42 and on none of the
other five) holds 6 of 6. The looser wording in the table above ("FairPoC
should lose") does not: on FashionMNIST seeds 123 and 456 FairPoC is below a
majority but still ahead of both FedAVG and PoCL, and 46.4% at headroom 0.26
is close to the line. The band predicts where FairPoC captures a majority; it
does not predict which method ranks first outside it. FairPoC ranks first on
GT-Fairness in 4 of 6 cells and PoCL in 2 (both CIFAR-10, headroom > 0.3).

A skip-check bug in scripts/run_partition_seeds.sh skipped FashionMNIST on the
first pass (fixed, rerun the same night; first-pass log kept as
run_cifar10.log).
