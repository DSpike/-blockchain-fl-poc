# Corrected FairPoC against PoCL on fresh partitions: test fixed 2026-12-11 before any run

Origin: exploratory comparison on the 18 logged partitions
(notes/fixes_plan_2026_12_09.md, "Design alternatives looked at"): corrected
FairPoC beat PoCL's reward rule in 13 of 18, mean +28.5 against +15.6, worst
cell -8.0 against -66.6. That comparison was post hoc. This is its test.

Method under test: `ours_pf` in simulation/run_comparison.py. Aggregation as
FairPoC (score-weighted over the clients the 2-sigma filter keeps); a filtered
client is still paid by its score. Scoring formula and all hyperparameters
unchanged (0.7 ValAcc + 0.3 GradNorm, 50 rounds, n = 10, alpha_D = 0.1).

Comparators.
  PoCL as implemented (`valscore`, own training run): the paper's baseline.
  PoCL rule with the same correction (ValAcc-proportional, every client paid),
  scored offline on the signal log of the same partition, against corrected
  FairPoC scored offline on that same log (like for like).

Partitions: seeds 1111, 2222, 3333, 4444 for CIFAR-10 and for FashionMNIST,
the first four of the list 1111..6666, none has a client under 10 samples, no
selection. Never used before. Headrooms: C10 0.045, 0.493, 0.238, 0.234;
FM 0.062, 0.168, 0.257, 0.100.

Runs per partition, each its own process: run_fixes.py (signal log),
valscore, ours_pf; fedavg afterwards for the accuracy reference.
Output results/safe_test/. Scorer evaluation/score_safe_test.py.
Measure: captured fraction = (round-averaged GT-Fairness - ceiling)/(1 - ceiling).

Pass requires all four:
  S1  ours_pf is below equal pay (captured < 0) only where headroom < 0.07.
  S2  ours_pf beats PoCL as implemented in at least 6 of 8 partitions.
  S3  mean captured of ours_pf exceeds PoCL as implemented by at least 5
      points, and offline corrected FairPoC exceeds the corrected PoCL rule
      on the mean.
  S4  the worst partition of ours_pf is better than the worst of PoCL as
      implemented, and likewise offline against the corrected PoCL rule.
Also reported, not part of the verdict: wins against the corrected PoCL rule
offline, final accuracy of each method, deployed FairPoC offline.
Under a coin-flip null S2 alone passes with probability 0.145.
If it passes: the claim is a safer contribution-reward rule than PoCL at
n = 10 under label skew, nothing about n = 50 or attacks.

## Outcome (recorded 2026-12-11 19:05, after all 8 partitions): PASS

| cell | headroom | ours_pf | PoCL | offline corr | offline PoCL rule | acc pf / PoCL |
|---|---|---|---|---|---|---|
| FM 1111 | 0.062 | +76.4 | -90.4 | +77.7 | +62.2 | 91.4 / 91.3 |
| C10 1111 | 0.045 | +44.0 | -48.8 | +45.7 | +5.9 | 69.6 / 68.0 |
| FM 2222 | 0.168 | +31.3 | -59.1 | +31.4 | -4.5 | 89.6 / 88.4 |
| C10 2222 | 0.493 | +26.8 | -0.7 | +12.6 | +36.1 | 78.2 / 76.4 |
| FM 3333 | 0.257 | +5.8 | -7.8 | +7.1 | -4.9 | 88.3 / 88.1 |
| C10 3333 | 0.238 | +37.1 | +52.6 | +40.7 | +51.2 | 69.8 / 68.1 |
| FM 4444 | 0.100 | +6.7 | -78.6 | -50.5 | -91.5 | 88.5 / 88.1 |
| C10 4444 | 0.234 | +35.8 | +36.8 | +38.0 | +38.3 | 66.6 / 67.1 |

Means: ours_pf +33.0 vs PoCL -24.5; offline corrected +25.3 vs PoCL rule +11.6.
Worst: ours_pf +5.8 vs PoCL -90.4; offline -50.5 vs -91.5.
S1 PASS, S2 PASS (6/8), S3 PASS, S4 PASS.

Caveats to disclose (do not drop):
- Wins concentrate where PoCL's own 2-sigma filter pays excluded clients 0 (all FM partitions). On CIFAR-10 partitions where PoCL's filter is harmless, PoCL wins or ties (C10 3333 clear loss; C10 4444 loss by 1.0 pt; offline C10 2222 loss).
- FM 4444: one client with 0.1% of data, filtered all 50 rounds; offline replay of the corrected rule gives -50.5 (below ceiling) although the live run gives +6.7. Safety claim holds for live runs only; state it with this case.
- Accuracy higher than PoCL in 7/8 (C10 4444: 66.6 vs 67.1).

## Post-test finding (2026-12-11 ~19:40): the tested rule is not the attack-safe variant

- Every fairness test (fixes, fixes_cov, fixes_filter, safe_test) used max-norm GradNorm (`ours`, grad_norm_clip="max").
- Under GradScale the max-norm rule collapses: results/adversarial_results.csv, CIFAR-10 acc 17.8% vs FedAVG 55.5%, attacker 1.42x. The paper's own defence is median-clip (FairPoC-MC, paper_tifs Sec. "GradScale Self-Amplification and the Median-Clip Fix"): 68.1%, attacker 0.78x.
- Offline replay of median-clip + pay-filtered on all 26 clean signal-logged partitions (evaluation/score_mc_pf_offline.py):
  mean max+pf +27.6, mc+pf +18.8, PoCL rule (pays all) +14.4; worst -50.5 / -58.8 / -91.5;
  below ceiling (headroom >= 0.07): 1 / 2 / 6; mc+pf beats PoCL rule 16/26; mc+pf >= max+pf only 3/26.
- Simple attacks (GradScale, LabelFlip, FreeRider) were never run with per-client signal logging, so pay-filtered under those attacks cannot be replayed; run_fixes.py supports them via adv._inject_attack.
- Consequence: the pre-registered PASS applies to max-norm + pay-filtered, which is not safe under GradScale. The method a paper can defend is mc+pf, whose clean-fairness margin over PoCL rule is 4.4 pts (below the 5-pt S3 bar) and which has no attack test yet.

## Attack runs with signal logging (results/attack_signals, evaluation/score_attack_signals.py), 2026-12-11 night

- GradScale (4 runs): mc+pf attacker 0.60-0.79x, never profitable; honest fairness beats PoCL 3/4. max-norm pays 1.33x / 1.16x on CIFAR-10. PoCL slashes the attacker every run (0.01-0.13x).
- LabelFlip (4 runs): no rule detects it (attacker in aggregation 100%, ~1x under all rules); mc+pf honest fairness beats PoCL 4/4 (+58.1 vs +51.2, -2.0 vs -42.0, +49.4 vs -34.2, +70.2 vs +48.7).
- FreeRider FM 42 (first run): PoCL pays the free-rider 1.40x because an unchanged global model scores HIGHER validation accuracy than honest non-IID local models (0.877 vs 0.640 at round 20). This is a real weakness of ValAcc-only scoring.
  FairPoC pays 0.00x, BUT only because the free-rider was slashed in round 1 (global model still random, val_acc 0.109). From round 2 on its val_acc exceeds the honest median, so a free-rider that joins after round 1 would likely NOT be slashed under FairPoC either (rough estimate ~0.8x under mc). The FairPoC result is a timing artefact until a late-start free-rider is tested. Do not claim free-rider robustness from these runs.
- Draft figures: evaluation/plot_draft_figures.py -> results/plots/drafts/fig_attacks.{pdf,png}, fig_clean_fairness.{pdf,png}.
