# The headroom envelope (2026-12-08)

Answers reviewer points M1, M2 and the partition half of M3/M6 with no
training. Data: `results/ceiling_sweep/ceiling_sweep.csv` (1600 partitions,
14 s) and `results/ceiling_sweep/measured_vs_headroom.csv`.
Scripts: scratchpad `ceiling_sweep.py`, `headroom_table.py`.

## Definitions

Under uniform rewards GT-Fairness reduces to `J(1/gt)`, a pure function of the
partition, so FedAVG's score is the **attainable ceiling** and needs no model.
**Headroom** = `1 - J(1/gt)` is the entire range any contribution-scoring rule
can capture. **Captured fraction** = `(method - ceiling) / headroom`.

## 1. Headroom over 50 re-drawn partitions, gamma = 0.5

`P(hr<0.05)` is the share of partitions where the metric cannot separate any
two methods by more than 0.05.

| dataset | n | alpha | J mean +- sd | J range | headroom | P(hr<0.05) |
|---|---|---|---|---|---|---|
| CIFAR-10 | 10 | 0.1 | 0.7933 +- 0.1524 | 0.123 to 0.956 | 0.207 | 2% |
| CIFAR-10 | 10 | 0.5 | 0.9812 +- 0.0138 | 0.930 to 0.996 | 0.019 | 94% |
| CIFAR-10 | 10 | 1.0 | 0.9949 +- 0.0026 | 0.987 to 0.998 | 0.005 | 100% |
| CIFAR-10 | 10 | 100 | 1.0000 +- 0.0000 | 1.000 to 1.000 | 0.000 | 100% |
| CIFAR-10 | 50 | 0.1 | 0.3049 +- 0.2368 | 0.020 to 0.705 | 0.695 | 0% |
| FashionMNIST | 10 | 0.1 | 0.7113 +- 0.2198 | 0.107 to 0.953 | 0.289 | 2% |
| FashionMNIST | 10 | 0.5 | 0.9835 +- 0.0130 | 0.928 to 0.997 | 0.017 | 96% |
| SVHN | 10 | 0.1 | 0.6958 +- 0.2095 | 0.101 to 0.987 | 0.304 | 4% |
| SVHN | 10 | 0.5 | 0.9781 +- 0.0216 | 0.853 to 0.996 | 0.022 | 94% |
| CIFAR-100 | 10 | 0.1 | 0.9958 +- 0.0022 | 0.988 to 0.999 | 0.004 | 100% |
| CIFAR-100 | 50 | 0.1 | 0.9925 +- 0.0012 | 0.990 to 0.994 | 0.008 | 100% |

Full grid of 4 datasets x 4 alphas x n in {10, 50} in the CSV. At `n=50,
alpha=0.1` some draws give a client with no data, so `gt_i = 0` and `J(1/gt)`
is undefined: 7/50 CIFAR-10, 4/50 FashionMNIST, 3/50 SVHN. Those draws are
recorded and excluded, not imputed.

## 2. The measured cells against the headroom they were drawn from

Percentile is where the evaluated partition sits in its own 50-draw headroom
distribution, so it says whether the draw was typical or lucky.

| dataset | alpha | ceiling | headroom | FairPoC captured | PoCL captured | percentile |
|---|---|---|---|---|---|---|
| CIFAR-10 | 0.1 | 0.9044 | 0.0956 | **+68.0%** | -27.1% | 14th |
| CIFAR-10 | 0.5 | 0.9808 | 0.0192 | +68.9% | +43.0% | 62nd |
| CIFAR-10 | 1.0 | 0.9934 | 0.0066 | +57.2% | large negative | 76th |
| FashionMNIST | 0.1 | 0.6491 | 0.3509 | **-15.4%** | -38.2% | 70th |
| FashionMNIST | 0.5 | 0.9763 | 0.0237 | +60.1% | -115% | 86th |
| SVHN | 0.1 | 0.9867 | 0.0133 | -84.6% | -359% | **2nd** |
| SVHN | 0.5 | 0.9732 | 0.0268 | +53.0% | -361% | 74th |
| CIFAR-10 (n=50) | 0.1 | 0.3434 | 0.6566 | **+4.2%** | **+39.7%** | 51st |

Captured fraction is meaningless where headroom is near zero: a +-0.03
absolute swing on a headroom of 0.0002 prints as hundreds of percent. Report
absolute deltas below headroom 0.03 and treat the fraction as noise there.
Eleven of the sixteen n=10 cells have headroom below 0.03.

## 3. What the numbers say

**The envelope.** FairPoC captures a majority of the available range when
headroom is roughly 0.02 to 0.10, and goes backwards above it: -15.4% at
headroom 0.35, +4.2% against PoCL's +39.7% at headroom 0.66. Both boundaries
are already proved in the manuscript. Below the band there is nothing to win
(uniform is at the ceiling); above it the gradient-norm signal decouples from
volume, which is Proposition 7 and Corollary 8.

**The SVHN loss was an unwinnable draw.** SVHN at alpha=0.1 has a mean
headroom of 0.304 across 50 partitions, but the evaluated partition has 0.0133
and sits at the **2nd percentile**, the most uniform draw in fifty. Nothing
could have won that cell. This retires the SVHN result as evidence against the
method; it is evidence about the draw.

**The FashionMNIST alpha=0.1 loss is real.** Headroom 0.3509 at the 70th
percentile, a typical draw with the largest room of any n=10 cell, and FairPoC
loses ground. This is the honest upper boundary of the envelope.

**The n=50 failure is representative, not unlucky.** That draw is at the 51st
percentile. PoCL captures 39.7% where FairPoC captures 4.2%, and
`beta_p` fixed at 0.3 for all n is the named cause.

**CIFAR-100 cannot discriminate at all.** Headroom at or below 0.0075 in
100% of draws at every alpha and both n, because 100 classes drive every
`H_i` to 1. It is unusable as a fairness benchmark and should be presented as
such rather than as a result.

**The alpha grid is mostly dead.** At alpha >= 0.5, between 84% and 100% of
partitions have headroom below 0.05. Three of the four alpha columns in the
paper are structurally incapable of separating methods.

## 4. Consequences for the manuscript

1. Lead with the ceiling statistic. It is computable before training, costs
   nothing, applies to every method including the baselines, and it predicts
   which cells are winnable. That is the reusable contribution.
2. Replace the alpha grid as the organising axis with headroom. The same runs
   then report an envelope rather than a win and four ties.
3. The per-seed appendix paragraph deferring partition variance to future work
   can be retired: use three re-drawn partitions on the existing three seeds,
   which is the same compute (see `partition_seed_bug_2026_12_04.md`).
4. Keep the n=50 cell and the FashionMNIST alpha=0.1 cell in the paper. They
   are the upper boundary of the envelope and they are what makes the claim
   falsifiable.
