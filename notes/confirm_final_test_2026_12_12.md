# Live confirmation of the FINAL FairPoC rule on fresh partitions (criteria fixed 2026-12-12 ~00:40, before any run)

Why: every headline number for the final rule (median clip + zero-update rule + one-round warm-up + separated payment)
is an offline replay on the logs that were used to choose the two new rules. This test runs the final rule LIVE
(`ours_final` in simulation/run_comparison.py) on partitions never used for design or evaluation.

Partitions (alpha_D = 0.1, n = 10, 50 rounds): FashionMNIST and CIFAR-10, seeds 9191, 9292, 9393, 9494.
Ground truth written before any training (evaluation/write_gt.py -> results/confirm_final/gt_*.csv).
Headroom: FM 0.762 / 0.327 / 0.420 / 0.305; C10 0.319 / 0.245 / 0.287 / 0.261 (all >= 0.07, so C1 applies to all 8).
Methods: ours_final (FairPoC, final rule) and valscore (PoCL as implemented live, filter withholds payment), same as the
2026-12-11 safe test. Scorer: evaluation/score_confirm_final.py. kappa = (fair - ceil)/(1 - ceil), ceil = J(1/gt).

PASS requires all four:
- C1: kappa(FairPoC) >= 0 on every partition.
- C2: kappa(FairPoC) > kappa(PoCL) on at least 6 of 8.
- C3: mean kappa(FairPoC) - mean kappa(PoCL) >= 5 points.
- C4: min kappa(FairPoC) > min kappa(PoCL).
Also reported (not criteria): final accuracy per method; number of honest clients blacklisted by ours_final (from log).

Outcome is reported as is. A FAIL goes into the paper as a limitation; criteria are not changed after runs start.

## Outcome (scored 2026-12-12 ~20:50, all 8 partitions): FAIL on C2 only

| cell | headroom | FairPoC (final, live) | PoCL (live) | acc FairPoC / PoCL |
|---|---|---|---|---|
| FM 9191 | 0.762 | +4.7 | +8.7 | 90.1 / 89.9 |
| C10 9191 | 0.319 | +63.0 | +24.0 | 63.9 / 62.4 |
| FM 9292 | 0.327 | +13.1 | -13.5 | 88.4 / 88.3 |
| C10 9292 | 0.245 | +13.1 | +10.6 | 69.6 / 69.1 |
| FM 9393 | 0.420 | +12.5 | -2.8 | 88.9 / 88.7 |
| C10 9393 | 0.287 | +13.8 | +34.8 | 64.0 / 64.4 |
| FM 9494 | 0.305 | +5.7 | -34.4 | 90.3 / 89.7 |
| C10 9494 | 0.261 | +50.4 | +58.0 | 65.6 / 64.7 |

- C1 PASS: FairPoC never below equal payment (worst +4.7).
- C2 FAIL: 5 wins of 8 (needed 6). Losses: FM 9191 (by 4.0), C10 9393 (by 21.0), C10 9494 (by 7.6).
- C3 PASS: mean +22.0 vs +10.7 (margin 11.3 >= 5).
- C4 PASS: worst +4.7 vs -34.4.
- Accuracy: FairPoC higher on 7 of 8 (C10 9393 64.0 vs 64.4).
- Pre-registered verdict: FAIL (strict). Report as is; criteria not changed. Paper must state 5 of 8 with the other three criteria met.
