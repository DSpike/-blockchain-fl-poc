# The headroom envelope (2026-12-08)

Answers reviewer points M1, M2 and the partition half of M3/M6 with no
training. Data `results/ceiling_sweep_v2/`, scripts scratchpad
`ceiling_sweep.py`, `headroom_table.py`.

**Superseded:** `results/ceiling_sweep/` (v1) swept the fourth heterogeneity
level as alpha=100. The paper's grid is {0.1, 0.5, 1.0, **10.0**}: the result
file tags drop the decimal point, so `alpha100` means 10.0, not 100. v1 is
kept but only its fourth column is wrong. v2 uses the correct grid.

**Convention:** the manuscript's tables report GT-Fairness **averaged over
rounds**, so all captured fractions below use that convention. Final-round
figures differ slightly (71.9% becomes 68.0% on CIFAR-10 at alpha=0.1).

## Definitions

Under uniform rewards GT-Fairness reduces to `J(1/gt)`, a pure function of the
partition, so FedAVG's score is the **attainable ceiling** and needs no model.
**Headroom** = `1 - J(1/gt)` is the entire range any contribution-scoring rule
can capture. **Captured fraction** = `(method - ceiling) / headroom`.

## 1. The ceiling is an identity, not a correlation

Predicted `J(1/gt)` against measured FedAVG GT-Fairness, all 16
configurations, n=10, partition seed 42: **worst absolute disagreement
7.6e-09**. Examples: CIFAR-10 alpha=0.1 measured 0.9044208291 against
predicted 0.9044208273; FashionMNIST alpha=0.1 0.6491289552 against
0.6491289476. This is the strongest single piece of evidence in the paper and
now sits in Section V, Table II.

## 2. Headroom over 50 re-drawn partitions, n=10, gamma=0.5

| dataset | alpha | mean | range | P(hr<0.05) |
|---|---|---|---|---|
| CIFAR-10 | 0.1 | 0.2067 | 0.044 to 0.877 | 2% |
| CIFAR-10 | 0.5 | 0.0188 | 0.004 to 0.070 | 94% |
| CIFAR-10 | 1.0 | 0.0051 | 0.002 to 0.014 | 100% |
| CIFAR-10 | 10.0 | 0.0001 | 0.000 to 0.000 | 100% |
| FashionMNIST | 0.1 | 0.2887 | 0.047 to 0.893 | 2% |
| FashionMNIST | 0.5 | 0.0165 | 0.003 to 0.072 | 96% |
| SVHN | 0.1 | 0.3042 | 0.013 to 0.899 | 4% |
| SVHN | 0.5 | 0.0219 | 0.004 to 0.147 | 94% |
| CIFAR-100 | 0.1 | 0.0042 | 0.001 to 0.012 | 100% |

At n=50, alpha=0.1 the mean headroom rises to 0.695 (CIFAR-10), and 3 to 7
draws in 50 place a client with no data, leaving J(1/gt) undefined. Those are
recorded and excluded, not imputed. Full 32-configuration grid in the CSV.

## 3. Measured cells against their own headroom distribution

Round-averaged convention. Percentile is where the evaluated draw sits in its
own 50-draw headroom distribution.

| cell | headroom | FairPoC | PoCL | percentile |
|---|---|---|---|---|
| CIFAR-10 alpha=0.1 | 0.0956 | **+71.9%** | +25.6% | 14th |
| CIFAR-10 alpha=0.5 | 0.0192 | +67.1% | +30.0% | 62nd |
| CIFAR-10 alpha=1.0 | 0.0066 | +23.0% | -310% | 76th |
| FashionMNIST alpha=0.1 | 0.3509 | **-13.5%** | -38.1% | 70th |
| FashionMNIST alpha=0.5 | 0.0237 | +68.3% | -79.3% | 86th |
| SVHN alpha=0.1 | 0.0133 | -106% | -375% | **lowest of 50** |
| SVHN alpha=0.5 | 0.0268 | **-10.5%** | -286% | 74th |
| SVHN alpha=1.0 | 0.0109 | +18.7% | -290% | 82nd |
| CIFAR-10 n=50 alpha=0.1 | 0.6566 | **+4.2%** | **+39.7%** | 51st |

Captured fraction is noise below headroom 0.03 in the near-IID columns: a
+-0.03 absolute swing on a headroom of 0.0002 prints as hundreds of percent.

## 4. What the numbers say

**The band is narrow and headroom alone is not sufficient.** FairPoC captures
a majority of the range in 3 of the 12 n=10 cells, all with headroom between
0.019 and 0.096. SVHN at alpha=0.5 has headroom 0.027, inside that interval,
and FairPoC still falls 10.5% below equal payment. It never captures a
majority below headroom 0.014 or above 0.35.

**The SVHN alpha=0.1 loss was an unwinnable draw.** Mean headroom there is
0.304 across 50 partitions; the evaluated partition has 0.0133, the **smallest
of the fifty**. Nothing could have won that cell.

**The FashionMNIST alpha=0.1 loss is real.** Headroom 0.3509 at the 70th
percentile, a typical draw with the largest room of any n=10 cell, and FairPoC
loses 13.5% of the range.

**The n=50 failure is representative.** 51st percentile. PoCL captures 39.7%
where FairPoC captures 4.2%; beta_p fixed at 0.3 for all n is the cause.

**CIFAR-100 cannot discriminate at all.** Headroom never exceeds 0.0122 across
all 400 draws, every alpha, both client counts, because 100 classes drive
every H_i to 1.

**Three of four alpha columns are dead.** At alpha >= 0.5, 84% to 100% of
partitions leave less than 0.05 of room.

## 5. Accuracy, which headroom does not bound

FairPoC beats FedAVG on accuracy in 12 of 16 cells, but only four are outside
the standard deviations: CIFAR-10 n=50 alpha=0.1 **+3.88 pp** (55.02+-0.35 to
58.90+-0.57), CIFAR-10 n=10 alpha=0.1 **+1.92 pp**, CIFAR-10 alpha=0.5
+0.67 pp, SVHN alpha=0.1 +0.46 pp. The rest are +0.03 to +0.14 pp against
stds of 0.1 to 0.3.

At n=50 the two axes split: the gradient-norm term buys the most accuracy
(+3.9 pp, and +1.6 pp over PoCL) exactly where it allocates rewards worst.
Neither method dominates the other there.
