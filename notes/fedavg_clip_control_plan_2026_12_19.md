# FedAvg+clip control: plan (written 2026-12-19, before any run)

Status: PLAN ONLY. Nothing implemented, nothing started. Criteria below are fixed before the runs.

## Question
How much of FairPoC's accuracy under inflation, and how much of its accuracy cost on clean data, comes from clipping the
aggregated updates (FLAME's norm bound) and how much from the score (score weights + 2-sigma filter + slash rule)?

Not a question for this control: payment. FedAvg+clip pays every client 1/n, so the attacker earns exactly 1.00 of an
equal share and kappa = 0 by construction. Nothing here can change the payment results.

## Design: complete the 2 x 2
|                      | raw updates            | clipped updates        |
|----------------------|------------------------|------------------------|
| uniform weights      | FedAvg                 | FedAvg+clip  (MISSING) |
| FairPoC score        | FairPoC without clip   | FairPoC                |

FedAvg+clip: all n clients admitted, weight 1/n, each update scaled by min(1, med/norm), med = median norm of all n
updates. FairPoC takes the median over its ADMITTED set; this difference belongs to the score/filter and stays.

## Runs (24)
Same settings as the paper: n = 10, Dirichlet 0.1, 50 rounds, same loaders and seeds.

Block A, attack, simulation/run_final_attacks.py, new method fedavg_clip -> results/final_attacks_fedavg_clip/
- gradscale x10, m = 3 and m = 1, CIFAR-10 and FashionMNIST, seeds 42 and 789: 8 runs.
- The other three cells exist for all of these in results/final_attacks/.

Block B, clean, simulation/run_scale.py, -> results/confirm_fedavg_clip/
- fedavg and fedavg_clip on the 8 held-out partitions (both datasets, seeds 9191, 9292, 9393, 9494): 16 runs.
- Plain FedAvg was never run on these partitions, so it is needed as the reference.
- FairPoC: results/confirm_final_clip_dump/. FairPoC without clip: results/confirm_final/.

Not run: free-rider, label-flip and noise attacks. The paper makes no clipping claim for them.

Estimated time: about 6 h with two runs at a time, from the 17 Dec logs (attack 48 min CIFAR-10, 33 min FashionMNIST;
clean 30 and 18 min). Never more than two at once: earlier queues failed with MemoryError / WinError 1455.

## Noise floor
The same rule and partition run twice differed by 0.37 points on average and 1.74 at most (16 pairs: FairPoC and the
accuracy-proportional rule on the 8 held-out partitions). Margin for a single partition: 2 points. Margin for the
mean over the 8 clean partitions: 1 point.

## Measures
Primary: final-round test accuracy, as in the paper. Check: mean of the last 5 rounds. Under attack accuracy swings
between rounds (FedAvg, CIFAR-10 seed 42, m = 1: 52.7 final, 45.9 over the last 5), so a verdict must hold on both
measures, otherwise it is "mixed".

## Criteria
A. D = FairPoC - FedAvg+clip, m = 3, four partitions. Four pairs cannot give p < 0.125, so no test; descriptive only.
- A1 clip explains it: |D| <= 2 on at least 3 of 4 and |mean D| <= 2.
- A2 score adds accuracy: D > 2 on at least 3 of 4 and mean D > 2.
- A3 score costs accuracy: D < -2 on at least 3 of 4 and mean D < -2.
- A4 mixed: anything else; report the four differences and claim nothing.
m = 1 is reported the same way but does not decide the verdict.

B. Clean, 8 partitions, two paired differences, two-sided Wilcoxon, Holm over the 2 tests:
- clip cost = FedAvg - FedAvg+clip;  score cost = FedAvg+clip - FairPoC.
- A mean above 1 point is a material cost; "significant" only if Holm p < 0.05.

## What each outcome does to the paper
- A1 (my expectation): say that the accuracy recovery under inflation is the clip's, i.e. FLAME's bound, and that the
  score's contribution is payment. The text after Eq. (aggregate) already calls the payment clip the contribution and the update clip "needed".
  Check abstract, contribution list, Sec. VIII-D and conclusion for wording that credits the mechanism as a whole.
- A2: say the score added accuracy beyond the clip on these four partitions; no significance claim.
- A3: disclose it, and state that uniform clipped aggregation with FairPoC's payment is a valid configuration, since
  payment and aggregation are separate. Do not change the rule after seeing the result.
- A4: report, no claim.
- B: attribute the 1.0 / 2.7 point clean cost to clip, score or both. If the score cost is material, add it to
  Limitations.
Presentation: one curve in fig:coalition_live and one or two sentences; no new table.

## Implementation and checks before launch
1. run_final_attacks.py: add fedavg_clip next to fedavg, calling the existing aggregate(..., clip=True).
2. run_comparison.py: add fedavg_clip, calling the existing _clipped_fedavg with the norms of all n updates.
3. Existing methods stay untouched.
4. Unit checks: every clipped update has norm <= median; with no update above the median the result equals FedAvg;
   one x10 update is cut to the median norm.
5. Two-round smoke test per script and dataset, written to the scratch folder.
6. Launcher: skip finished runs, check that each .npz loads (exit code 0 proved unreliable on 17 Dec), keep crashed
   logs under a new name, never overwrite.
7. Score with one script that applies the criteria above and prints all 24 runs.

## Result (24 of 24 runs finished 2026-12-19 07:01, no failures)
- A, m = 3: A1, the clip explains the recovery. FairPoC - FedAvg+clip: +0.4, +3.9, +0.8, +0.3 (mean +1.3).
  m = 1 (does not decide): mixed.
- B, clean: clip cost 2.0 points (CIFAR-10 2.9, FashionMNIST 1.1), Holm p = 0.016, material. FairPoC is 0.9 above
  FedAvg+clip, Holm p = 0.055, not significant and not material: the score has no measured accuracy cost.
- Applied to main.tex after approval: one sentence in the live comparison, two in the coalition section, a clause in
  contribution 4, and the FedAVG + clip curve in fig:coalition_live.
