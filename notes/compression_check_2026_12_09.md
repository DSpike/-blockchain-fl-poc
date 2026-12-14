# Score-compression check (2026-12-09)

Question: does FairPoC fall short at high headroom because the additive score
0.7*ValAcc + 0.3*GradNorm cannot spread rewards widely enough?

Method: evaluation/compression_check.py, from results/partition_seeds/ only
(no training). Per round, with the saved max-normalised gradient norms held
fixed, it finds the highest GT-Fairness the score formula can reach for any
per-client ValAcc in [chance, best global accuracy], and averages over rounds.
This is an upper bound, not a prediction. Per-client ValAcc was not saved, so
the shortfall cannot be decomposed exactly. "GradNorm only" reuses gradient
norms from the FairPoC trajectory and is approximate as a counterfactual.

| cell | ceiling | FairPoC | PoCL | GradNorm only | best case, as defined | best case, median-clip | best case, baseline-subtracted |
|---|---|---|---|---|---|---|---|
| CIFAR-10 s42 | 0.904 | 0.971 | 0.925 | 0.945 | 1.000 | 0.994 | 1.000 |
| CIFAR-10 s123 | 0.281 | 0.414 | 0.843 | 0.288 | 0.601 | 0.521 | 0.687 |
| CIFAR-10 s456 | 0.682 | 0.784 | 0.821 | 0.717 | 0.958 | 0.919 | 0.983 |
| FashionMNIST s42 | 0.649 | 0.596 | 0.515 | 0.696 | 0.988 | 0.952 | 0.997 |
| FashionMNIST s123 | 0.634 | 0.698 | 0.620 | 0.800 | 0.999 | 0.962 | 1.000 |
| FashionMNIST s456 | 0.739 | 0.860 | 0.841 | 0.749 | 0.998 | 0.967 | 1.000 |

Findings:

1. Compression is a hard cap in one cell of six. On CIFAR-10 seed 123 one
   client has gt 18.6x below the largest (near single-class, 3% of the data);
   its GradNorm term alone guarantees it about a quarter of the maximum score
   while a fair reward is 8% of the mean. No ValAcc vector lifts FairPoC above
   0.60 there, and PoCL measures 0.843.
2. In the other five cells the formula could reach 0.96 to 1.00. The measured
   0.60 to 0.97 shortfall is therefore signal quality (ValAcc and GradNorm not
   tracking gt), not dynamic range.
3. Median-clip lowers the attainable fairness in every cell. It should not be
   promoted to the definition on fairness grounds.
4. Baseline subtraction alone moves the seed-123 cap only from 0.60 to 0.69,
   because the additive GradNorm floor remains. A ValAcc-only score has no cap.
5. The better single signal flips by dataset: GradNorm alone beats the blended
   score on FashionMNIST seeds 42 and 123, and is worse on all CIFAR-10 cells.

Next run should log per-client ValAcc per round (cheap) so the shortfall can
be decomposed exactly.
