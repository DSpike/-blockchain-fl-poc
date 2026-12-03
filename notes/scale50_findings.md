# Client-scale experiment (n = 50), CIFAR-10, alpha_D = 0.1

Run 2026-12-02. Raw data in `results/scale50/`. Runner: `simulation/run_scale.py`,
driven by `scripts/run_scale50.sh` (pass 1 and 2) and `scripts/run_pocl_seeds.py`
(PoCL seeds 123, 456). Nothing in `results/` was overwritten.

## Why it was run

GT-Fairness is Jain's index of `r_i / gt_i`, so a uniform allocation scores
`J(1/gt)`, a quantity fixed by the partition and computable before training.
At n = 10, alpha_D = 0.1 that ceiling is 0.904, which leaves only 0.096 of the
metric's range for any scoring rule to win. The n = 50 partition drops the
ceiling to 0.343 and opens 0.657. The question was whether FairPoC captures
headroom when there is headroom to capture.

## The ceiling diagnostic held a fourth time

Predicted from the partition alone: 0.3434. Measured FedAVG, all three seeds:
0.3433837. Identical to seven decimal places, and identical across seeds
because `build_client_loaders` does not forward `cfg["seed"]` to
`dirichlet_partition` (see below). BLADE-FL also sits at the ceiling (0.3430),
as expected: it filters on cosine similarity and then weights uniformly.

Earlier confirmations: n = 10 CIFAR-10 (0.904), FashionMNIST (0.649), CIFAR-100
(0.997), SVHN (0.987).

## Result

Mean-over-rounds GT-Fairness, and the fraction of the attainable range each
method captures, `(fair - ceiling) / (1 - ceiling)`:

| | n = 10 (ceiling 0.904) | | n = 50 (ceiling 0.343) | |
|---|---|---|---|---|
| | fairness | captured | fairness | captured |
| FedAVG | 0.9044 | 0.0% | 0.3434 | 0.0% |
| BLADE-FL (`cosinefilter`) | 0.9044 | 0.0% | 0.3430 | -0.1% |
| PoCL (`valscore`) | 0.9289 | 25.6% | 0.6043 | 39.7% |
| **FairPoC (`ours`)** | **0.9731** | **71.9%** | **0.3708** | **4.2%** |

Final accuracy at n = 50: FairPoC 58.9 +/- 0.6%, PoCL 57.3 +/- 0.6%,
BLADE-FL 55.4% (seed 42 only), FedAVG 55.0 +/- 0.4%.

Per-seed fairness, seeds 42 / 123 / 456:
FairPoC 0.37100 / 0.37184 / 0.36948 (sd 0.0012),
PoCL 0.59454 / 0.60462 / 0.61379 (sd 0.0096),
FedAVG 0.3433837 on all three.

## What it means

The ordering inverts with scale. FairPoC captures 72% of the attainable range at
n = 10 and 4% at n = 50, while PoCL goes the other way, 26% to 40%. FairPoC
keeps the accuracy lead in both regimes, by 1.6 points at n = 50 against a
seed spread of 0.6.

The cause is the diversity term, and the paper's own theory predicts it. PoCL is
FairPoC without that term: it scores on validation accuracy alone
(`run_comparison.py:92`), where FairPoC scores
`0.7 * ValAcc + 0.3 * GradNorm`. Proposition 2 states that gradient norms stop
tracking data volume as class concentration rises, and Corollary 1 states that
small clients are then over-rewarded relative to their GT weight. The n = 50
partition is exactly that regime, more severely than n = 10:

| | n = 10 | n = 50 |
|---|---|---|
| normalised entropy H, min | 0.263 | 0.018 |
| H, coefficient of variation | 0.288 | 0.494 |
| classes present, min | 3 | 2 |
| gt max/min | 3.5 | 30.9 |

Proportional allocation across the 50-client partition demands a 31:1 spread of
rewards against 3.5:1 across 10. The 0.3 * GradNorm term lifts precisely the
small, single-class clients whose reward should be smallest, so it compresses
the spread where spread is needed. Dropping it does better, which is what PoCL
measures.

This is a boundary, not a refutation: the mechanism works in the regime the
paper claims (cross-silo, tens of organisations with capital at risk) and the
theory already names the regime where it stops. The result is worth more to the
journal version, where the ceiling diagnostic is the framing, than to the
conference paper, where it belongs in Limitations.

## Prepared manuscript change (not applied)

`notes/scale50_limitation.patch` folds this into the conference paper's
Limitations: it replaces the stale "untested at 100 or more clients" clause,
merges the n = 50 result with the existing FashionMNIST limitation as one
mechanism with two manifestations, and pays for the space by compressing the
setup paragraph's scale defence and cutting a sentence that rebutted a
limitation instead of stating it. Verified at 8 pages, 0 errors, 0 undefined
references, 0 overfull boxes.

    git apply notes/scale50_limitation.patch     # apply
    git checkout -- paper/main.tex               # revert

The judgement it embodies: the clause is literally still true, since 50 is not
100, but it reads as "no scale evidence exists" while we hold scale evidence,
and a reviewer who later sees the journal version would notice.

## Code-name to paper-name mapping

Verified by matching n = 10, alpha_D = 0.1 fairness values against Table I:

| code | paper | n=10 fairness |
|---|---|---|
| `fedavg` | FedAVG | .904 |
| `valscore` | PoCL | .929 |
| `cosinefilter` | BLADE-FL | .904 |
| `fltrust` | FLTrust | .533 |
| `krum` | Multi-Krum | .842 |
| `ours` | FairPoC | .973 |

## Open items

- `build_client_loaders` calls `dirichlet_partition(train_ds, num_clients, alpha)`
  with no seed, so the partition is always seed 42 and the reported spread
  excludes partition variance. Disclosed in the paper's setup. Fixing it will
  stop the code reproducing the published numbers, so tag an as-submitted commit
  first.
- `beta_p` is fixed at 0.3 for all n. Whether a smaller `beta_p` at larger n
  recovers the advantage is untested and is the obvious next experiment: a single
  n = 50 run at `beta_p = 0` should land near PoCL, and the crossover point would
  locate the adaptive rule.
- n = 100 is not available at alpha_D = 0.1: the partition leaves a client with
  no data, which makes `gt_i` undefined.
- Adversarial and coalition runs at n = 50 not attempted.
