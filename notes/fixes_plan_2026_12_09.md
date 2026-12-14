# Method fixes: what was built and how it will be judged (2026-12-09)

Written before any full run. Only a three-round smoke test exists.

## Built

1. Commit-reveal (blockchain/contracts/FairPoCCommitReveal.sol, generated from
   FairPoCERC20.sol with the phase added; the measured ERC-20 contract is
   untouched). evaluation/test_commit_reveal.py: 15 of 15 phase-rule checks
   pass, including that a byte-for-byte copied commitment cannot be opened by
   the copier. Measured cost per client per round: commitUpdate 48,289 gas,
   revealUpdate 48,749, plus about 1,500 in settlement and 44,789 once per
   round for openReveal. That is about 98.5k per client on top of the 27.3k
   marginal settlement cost. Sweep limited to 16 clients because every client
   must be a real signing account.
2. Signal-logging runner (simulation/run_fixes.py) and offline scorer
   (fl/reward_rules.py, evaluation/score_reward_rules.py). The deployed rule
   filters and slashes; kept clients are averaged uniformly; so rewards do not
   feed back into training and every rule is scored on one trajectory. With
   the deployed reward rule this is the ours_uniagg ablation, not "ours".
   Rules: legacy (0.7 ValAcc + 0.3 GradNorm), valacc, gain ((ValAcc - 1/C)+),
   prod (gain x GradNorm), loo (EMA 0.8 of leave-one-out gain, clipped at 0).
3. stale_median and stale_graze: the copy attacks as they exist under
   commit-reveal (previous round's mean direction and median norm; honest
   training in round 1).

Slashing still uses the deployed additive score. A floor-free reward score
puts honest weak clients near zero, so using it for slashing would slash
honest clients; reward and slash scores are deliberately decoupled.

## Known before running

Leave-one-out gain does not track the ground truth on saved data (five rounds
per cell from results/partition_seeds): Spearman with gt is +0.45, +0.16,
+0.81 on CIFAR-10 and -0.60, -0.07, -0.36 on FashionMNIST, and rewards
proportional to it fall below the uniform ceiling in five of six cells. It is
kept as a rule for the record and is not the candidate.

## Protocol

Development partitions (diagnosis was made on these): seeds 42, 123, 456.
Held-out partitions (fixed before any result): CIFAR-10 789, 1011, 3033;
FashionMNIST 789, 1011, 2024. CIFAR-10 seed 2024 was on the list and is
replaced by 3033 because one client receives a single sample.

| dataset | seed | ceiling | headroom |
|---|---|---|---|
| CIFAR-10 | 789 | 0.8996 | 0.1004 |
| CIFAR-10 | 1011 | 0.6294 | 0.3706 |
| CIFAR-10 | 3033 | 0.7933 | 0.2067 |
| FashionMNIST | 789 | 0.8746 | 0.1254 |
| FashionMNIST | 1011 | 0.9637 | 0.0363 |
| FashionMNIST | 2024 | 0.7491 | 0.2509 |

Rule selection uses development partitions only. The primary candidate named
in advance is prod; gain is the secondary. Whichever is selected on
development is then judged on held-out by round-averaged GT-Fairness:

- Success: beats legacy in at least 5 of 6 held-out cells and is never below
  the ceiling.
- Failure: anything else. A rule that wins on development and fails held-out
  is reported as such and not adopted.

Security (seeds 42 and 789): for each rule, the attacker's reward share
relative to the same client's clean share under adaptive_median versus
stale_median. Commit-reveal is worth its gas only if the stale attack earns
clearly less than the in-round attack; if the two are equal, the copy attack
does not depend on the in-round view and commit-reveal does not address it.

## Development exploration, CIFAR-10 only (2026-12-09, about 16:00)

evaluation/explore_rules_dev.py, which reads development seeds only. No
held-out cell has been scored. Twenty rule variants were tried on three
cells, so the numbers below are selected and optimistic by construction.

The two rules named in advance do not survive development: prod captures
-29% on seed 42 (below the ceiling) and gain +21.5%. The deployed score
captures +76 / +21 / +35% on seeds 42 / 123 / 456.

Best worst-case on development: "shares w=0.7",
    s_i = 0.7 * share_i((ValAcc - 1/C)+) + 0.3 * share_i(GradNorm),
where share_i(x) = x_i / sum_j x_j within the round. It captures +66 / +68 /
+52%. It keeps the paper's 0.7/0.3 weights and adds no hyperparameter; it
differs from the deployed score in two ways: accuracy is measured above
chance, and each signal is normalised to shares before blending. Rationale:
the deployed score adds raw quantities on different scales (max-normalised
GradNorm sums to about 6 over ten clients, ValAcc to about 3), so the
effective weight on GradNorm is near 46%, not 30%.

Selection rule, fixed now: after the three FashionMNIST development cells
land, the candidate is the hyperparameter-free rule (weights restricted to
the paper's 0.7/0.3 or to 0.5/0.5) with the best worst-case captured
fraction over all six development cells. It is written here before any
held-out cell is scored.

## Candidate frozen (2026-12-09 16:35), before any held-out cell was scored

At the user's request the rule is frozen now, on the three CIFAR-10
development cells only, so that finished held-out cells can be scored without
waiting. Applying the selection rule above to the cells available gives

    shares:  s_i = 0.7 * share_i((ValAcc - 1/C)+) + 0.3 * share_i(GradNorm)

Consequence: the three FashionMNIST seeds 42, 123, 456 played no part in the
choice, so for this rule they are also unseen. The test set is therefore nine
cells: CIFAR-10 789, 1011, 3033 and FashionMNIST 42, 123, 456, 789, 1011,
2024. Success criterion scaled accordingly: beats the deployed score in at
least 7 of 9 and is never below the ceiling.

## Outcome for the frozen "shares" rule, interim (17:15)

Unseen cells scored so far: CIFAR-10 789 (legacy +77.5%, shares +73.2%), 1011
(+12.0%, +3.7%), 3033 (+57.5%, +84.0%), FashionMNIST 42 (-11.9%, -12.6%).
Shares wins 1 of 4 and falls below the ceiling once, so it cannot reach 7 of 9
and is not adopted. Final count to be taken from results/fixes_cov.

## Label-coverage signal: plan written before any full run (17:45)

Motivation. The ground truth is gt = norm(0.5*vol_frac + 0.5*entropy). vol_frac
sums to 1 over clients and entropy lies in [0,1] per client, so the entropy
term carries most of gt. Neither deployed signal measures label diversity.
New signal: cov_i = normalised Shannon entropy of the predicted-class
histogram of client i's local model on the shared validation set. No extra
training and no extra gas; the aggregator already evaluates every local model.
The full histogram and per-class recall are logged (ph*, rc* columns).

Only a two-round smoke test exists. Runs go to results/fixes_cov (results/fixes
is kept as is; its cells lack the new columns).

Declared family, nothing else will be tried for selection:
  cov          cov
  cov_mirror   0.5*share(GradNorm) + 0.5*cov      (mirrors the gt formula)
  cov_shares   0.5*share(cov) + 0.5*share(GradNorm)
  cov_prod     cov * GradNorm
  cov_three    mean of share(cov), share((ValAcc-1/C)+), share(GradNorm)

Selection: best worst-case captured fraction over the six development cells
(seeds 42, 123, 456, both datasets). Frozen in this file before any held-out
cell is scored.
Test: the six held-out cells (CIFAR-10 789, 1011, 3033; FashionMNIST 789,
1011, 2024). Success: beats the deployed score in at least 5 of 6 and is never
below the ceiling. Anything else is a failure and the rule is not adopted.

Caveats recorded in advance. (a) A reviewer can object that a signal built to
estimate label entropy is fitted to a ground truth defined by label entropy;
the defence is that the paper declares data quality as volume plus diversity
and the signal estimates it without access to the data. (b) A copied update
predicts as broadly as the crowd, so coverage does not address the copy
attack. (c) Nothing here speaks to 50 clients.

## Coverage rule frozen (2026-12-09 19:40, before any held-out cell exists)

Script: evaluation/select_cov_rule_dev.py (reads seeds 42, 123, 456 only). At
the time of freezing results/fixes_cov held six signals files, all
development cells; the first held-out cell (CIFAR-10 789) was still training.

Captured fraction (%), development cells:

  rule         c10/42  c10/123  c10/456  fm/42  fm/123  fm/456   mean    min  >legacy
  cov_prod      +28.1    +79.3    +21.8  +20.7   +52.4   +47.8  +41.7  +20.7   3/6
  cov_shares    +79.8    +37.4    +33.9   +2.5   +32.5   +39.8  +37.6   +2.5   4/6
  cov_three     +71.2    +62.1    +41.6   -8.1   +22.8   +48.5  +39.7   -8.1   4/6
  cov_mirror    +51.3    +91.2    +23.0  -16.3   +11.6   +49.1  +35.0  -16.3   2/6
  cov           +26.2    +84.5     +7.0  -22.8    +5.3   +49.9  +25.0  -22.8   2/6
  legacy        +76.3    +21.2    +34.6  -12.5   +17.4   +48.7  +30.9  -12.5
  shares        +66.1    +67.9    +52.2  -13.3   +19.9   +52.9  +41.0  -13.3   4/6

Spearman(coverage, gt): CIFAR-10 +0.83, +0.96, +0.71; FashionMNIST -0.27,
+0.22, +0.76.

FROZEN: cov_prod (coverage x GradNorm), by the declared selection rule (best
worst-case). It is the only rule above the ceiling in all six cells, and the
only one positive on FashionMNIST 42.

Recorded before the test: cov_prod beats legacy in only 3 of 6 development
cells (it loses CIFAR-10 42 by 48 points and CIFAR-10 456 by 13), so the
5-of-6 criterion is unlikely to be met on the held-out cells. Its strength is
the floor, not the win count. The criterion is not changed. Secondary,
descriptive only: cov_shares and cov_three are also reported on the held-out
cells, and the worst-case captured fraction of cov_prod against legacy.

## Held-out outcome for cov_prod (2026-12-09, 5 of 6 cells; FashionMNIST 2024 rerunning after a session exit killed the queue at 21:33)

  cell      headroom  cov_prod  legacy  cov_shares  cov_three  shares
  c10/789      0.100     +72.0   +77.6       +74.7      +72.9   +73.1
  c10/1011     0.371     +24.3   +12.1       +15.1       +9.0    +3.9
  c10/3033     0.207     +77.7   +57.5       +68.1      +82.2   +84.0
  fm/789       0.125     -65.4   -33.1       -32.7      -33.2   -35.2
  fm/1011      0.036    -319.1    -8.0       -52.3      -13.6   -16.6

FAILED at the fourth cell: 2 wins of 5, below the ceiling twice. Not adopted.

## Exploratory, in-sample, after the verdict (all 11 cells already seen)

Scripts: evaluation/explore_filter_exclusion.py, explore_signal_agreement.py.

(a) Two of the three below-ceiling cells are caused by the 2-sigma filter,
not by the reward weights. The filter drops one honest client in 54% of rounds
(FashionMNIST 42) and 92% (FashionMNIST 789) and its reward is zeroed. No
client is dropped in any other cell. Paying every non-slashed client by its
score while still excluding filtered clients from aggregation ("leg-all"):
fm/42 -12.5 -> +2.7, fm/789 -33.1 -> +40.1, other cells unchanged; legacy is
then below the ceiling only on fm/1011 (-8.0, headroom 0.036); mean +26.5 ->
+34.5. This corrects the earlier reading that "every rule is negative there
because the signals are uninformative".
Open: paying filtered clients may pay an attacker that the filter caught;
to be scored on the attack cells (offline, same logs).

(b) Mean pairwise Spearman between ValAcc, GradNorm and coverage (no ground
truth needed) correlates +0.69 with the captured fraction of legacy over the
11 cells; the three below-ceiling cells have agreement 0.11-0.18, all others
0.38-0.80. A per-round gate toward equal pay built on it did not help,
because the loss in those cells came from (a), not from the weights.

Neither is tested on unseen partitions. Any claim needs fresh cells and a
criterion fixed beforehand.

Final held-out cell (21:55): fm/2024 headroom 0.251: cov_prod +8.9, legacy
+11.0, cov_shares +16.2, cov_three +13.9, shares +13.0. Final count for
cov_prod: beats legacy in 2 of 6, below the ceiling in 2. No client dropped
by the filter in this cell, so (a) leaves it unchanged; over all 12 cells
legacy mean +25.2, below ceiling in 3; with filtered clients still paid mean
+32.6, below ceiling in 1.

## Filter-exclusion correction: held-out test, fixed 2026-12-09 22:20 before any new cell is run

Change under test ("pay-filtered"): a client removed by the 2-sigma filter is
still excluded from aggregation but is paid by its deployed score; only
blacklisted (slashed) clients are paid nothing. Scoring formula unchanged.
Offline-scorable because aggregation is unaffected.

New partitions, taken in order from the list 5055, 6066, 7077, 8088 with no
selection (none has a client under 10 samples): CIFAR-10 5055, 6066;
FashionMNIST 5055, 6066, 7077, 8088. Four of six are FashionMNIST because the
filter fired only there (2 of 6 FashionMNIST cells, 0 of 6 CIFAR-10).
Headrooms: C10 0.153, 0.182; FM 0.263, 0.417, 0.051, 0.284.
Output: results/fixes_filter. Script: evaluation/score_filter_fix_heldout.py.

Criterion (captured fraction, round-averaged, per cell):
  P1  pay-filtered is not below the deployed rule in any cell (tolerance 1 pt).
  P2  pay-filtered is below the ceiling only in cells with headroom < 0.06.
  P3  in every cell where the filter drops a client in at least 10% of
      rounds, pay-filtered beats the deployed rule by at least 5 points.
Pass = P1 and P2 and P3 with at least one triggering cell. If the filter
fires in no cell, P3 is untested and the result is reported as "no evidence
either way" for the correction, with P2 still reported for the deployed rule.
Security side, scored separately on the attack cells of results/fixes_cov:
attacker reward share under pay-filtered against the deployed rule.

## Filter-exclusion correction: held-out outcome (2026-12-10 13:24) PASSED

  cell       headroom  drop rounds  deployed  pay-filtered
  c10/5055      0.153           6%     +19.8         +23.6
  c10/6066      0.182           2%     +24.4         +25.4
  fm/5055       0.263          92%     -15.4         +13.8
  fm/6066       0.417           0%      +8.5          +8.5
  fm/7077       0.051           0%     +35.6         +35.6
  fm/8088       0.284           0%     +16.0         +16.0

P1 true, P2 true, P3 true with one triggering cell (fm/5055, +29 points).
Over all 18 clean cells the filter drops an honest client in at least 10% of
rounds in 3 (all FashionMNIST), and the deployed rule is below the ceiling in
4; pay-filtered is below the ceiling in 1 (fm/1011, headroom 0.036).
Limits: one triggering cell in the test; security side (does it pay a caught
attacker) still to be scored on the attack cells.
Queue history: a Windows Update restart at 23:29 on 12-09 killed the overnight
queue; resumed 11:37 on 12-10 with these cells first.

## Attack cells complete (2026-12-10 21:10): 20 cells, 4 partitions

Table: results/fixes_cov/attack_cells_summary.txt (evaluation/score_attack_cells.py).

Commit-reveal. Attacker share relative to the same client in the clean run,
same-round copy -> one-round-stale copy, deployed rule:
  median  C10/42 1.13 -> 1.09 | C10/789 1.04 -> 0.99 | FM/42 1.05 -> 1.03 | FM/789 1.26 -> 1.25
  graze   C10/42 0.80 -> 0.83 | C10/789 slashed in round 1 -> 0.78 | FM/42 0.99 -> 0.98 | FM/789 1.06 -> 1.06
A stale copy earns what a fresh copy earns (within 0.05) in every cell.
Commit-reveal removes same-round copying as a capability; it does not reduce
what a copier earns. Largest attacker gain 1.26x its clean share; accuracy
cost up to 3.4 points (C10/789 median 74.8 -> 72.1 / 71.4). No honest client
slashed in any of the 20 cells; the attacker is slashed once (graze, C10/789).

Pay-filtered, security side. The filter drops the attacker in 0% of rounds in
19 cells (the 20th is the slashed one), so pay-filtered and the deployed rule
give the attacker the same relative share. No extra payment to these
attackers. OPEN: these adaptive attackers are built to stay inside the
filter; the non-adaptive attacks the filter does catch (GradScale, LabelFlip)
were not rerun, and there pay-filtered would pay a filtered attacker unless
it is also slashed. Needs a check before the correction goes in the paper.

Queue incident: FM/789 stale_graze hung 17:50-20:32 (loader worker failed
with WinError 1455 after a concurrent n=50 smoke test with 100 workers
exhausted commit memory); killed and rerun cleanly at 20:50.

## Check of a "robustness-led" positioning (2026-12-11), adaptive seeds 42 and 123

Question: can reward robustness under adaptive attackers be the headline, as
in TAFL? Tabulated results/adaptive/adaptive_seed{42,123}.csv (6 methods, 3
attacks, 2 datasets).
- Against Krum and FLTrust FairPoC wins clearly: attacker share Krum 1.25x in
  every cell, FLTrust up to 2.25x, FairPoC 0.65-1.23x (0.56-1.06 of the same
  client's clean share); accuracy under attack FairPoC 66-75% on CIFAR-10
  against Krum 48-62% and FLTrust 41-63%.
- Against FedAVG and BLADE-FL there is no reward-robustness win: they pay
  equally, so the attacker gets exactly 1.00x by construction, and their
  accuracy under attack is within about 2.5 points of FairPoC.
- PoCL is not in the adaptive runs at all. It is the closest competitor.
- No honest client slashed by any method in any cell.
Verdict: not a headline. Krum and FLTrust are robust aggregators, not
incentive schemes, so the clear wins are over methods a reviewer will call
the wrong comparison. The defensible statement is a safety property:
contribution-based rewards without giving an adaptive attacker more than
about its honest share and without false slashing. To test further: PoCL
under the same attacks (not run).

## Design alternatives looked at (2026-12-11), exploratory, logs on disk only

(1) Corrected FairPoC against PoCL's reward rule (valacc, all non-slashed
clients paid), offline on the 18 clean signal logs (same uniform-aggregation
trajectory for both rules, so this is the rule comparison, not PoCL's own
training run):
  mean captured   deployed +21.7 | corrected +28.5 | PoCL rule +15.6
  worst cell      deployed -33.1 | corrected  -8.0 | PoCL rule -66.6
  below equal pay deployed 4/18  | corrected 1/18  | PoCL rule 5/18
  corrected beats the PoCL rule in 13/18 (5 of the 6 cells of
  results/fixes_filter); loses C10/123, 456, 3033, 6066 and FM/456.
Post hoc: all 18 cells had been seen, the comparison was not fixed in
advance, and PoCL's true runs differ somewhat from the offline rule (true
PoCL: C10 42/123/456 +21.6/+78.2/+43.7, FM -38.2/-4.0/+39.1). A real test
needs fresh partitions with PoCL trained as itself and the criterion fixed.

(2) Declare-and-audit (client declares its label histogram, stake slashed if
its model's prediction profile contradicts the claim). Consistency of the
predicted-class histogram with the true label histogram: mean total variation
0.15-0.25 on CIFAR-10 but 0.38-0.48 on FashionMNIST, where a local model's
predictions look closer to uniform than to its own labels (AUC of the
consistency audit 0.88-1.00 on CIFAR-10, 0.00-0.57 on FashionMNIST). The
entropy-gap version scored AUC 1.00 but is vacuous at alpha_D = 0.1 because
no honest client has near-uniform data. Not viable with this audit signal.
