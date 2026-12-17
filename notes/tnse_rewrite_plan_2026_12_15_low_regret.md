# 2026-12-15 low-regret text fixes (applied to main.tex / supplement.tex)
- Abstract: gt dependence ("follows from the data partition and the ground truth"), "not significantly fairer than
  ShapFed or FLARE", "five ground-truth weightings", missed criterion (5 of 8 vs pre-set 6), "zero-update free-rider";
  247 words.
- Intro + contributions 1/3/4 and conclusion aligned (zero-update; not significantly different; five weightings; met
  three of four criteria). Line "weights volume and diversity equally" replaced by the measured fact (entropy 76-84% of
  gt at gamma 0.5; balance near 0.8). "The ordering held" replaced (rank agreement 0.68 lowest of the four leading
  rules; L1 vs ShapFed/FLARE Holm p = 1, results/review3_replays.txt l.115-118).
- R3T section moved to supplement (new S-section sec:clp with eq. S1, Table tab:clp); main keeps a 4-sentence summary
  under the same label subsec:clp. Supplement equations now numbered S1...
- Acronyms expanded at first use: non-IID, EVM, PoC, QBFT, LOO, SGD; heading CLP -> "Critical-Period".
- Related work: FedCoin (arXiv 2002.11711, verified) and Refiner (VLDB J. 33(3):807-831, 2024, doi
  10.1007/s00778-024-00839-y, verified via Crossref) added; label subsec:trust added. dong2024flock note trimmed.
- Proof-paragraph and Lemma 1 note tightened to recover the page. main = 18 pages, supplement = 7.
- NOT done (SUGGESTED to user): ORCID iDs as in the PPO-Proto manuscript; remove the 2026-10-27 bookkeeping comment
  block in the author section of main.tex (lines 41-49) before source submission.
- run_final_attacks.py now saves cos_loo, norms, val_acc, score per round (diagnostics; smoke: noise attacker cos 0.000
  vs honest 0.10-0.45; its val_acc and score highest in round 2).

## Tables in Carpe Diem (TNSE 2026) style (user decision 2026-12-15: "use carpe diem style and apply all four")
- Table I rebuilt: one column, Work/Venue/Year/F1-F6, two shaded italic group banners ordered by year, filled/half/
  empty circles (tikz macros \fc \hc \ec), legend in caption + F-codes in note, FairPoC bold last row. Cell values
  unchanged from the previous checkmark table. Venues from refs.bib (CFFL = LNCS book chapter, FLock = NeurIPS-W).
- No bold or shading in any results table, main + supplement (rowcolor removed in 3 supplement tables; three notes
  that mentioned bold edited). Headers stay bold.
- New Table tab:params (Param/Value pairs) replaces the training-protocol prose.
- Gas table: "Round, FairPoC" 18,284,873 gas and "Round, FedAVG" N/A rows.
- FACT FIX found on the way: accuracy is measured on the FULL test split, which includes the 2,000 validation
  samples (data/*_loader.py: val = first 2,000 of test; full_val_loader = whole test set). "ensuring no test-set
  leakage" replaced by an accurate statement. Consider evaluating on the held-out 8,000 in future runs.
- Latent layout bug fixed: \parbox notes under 6 tables overlapped the bottom rule; converted to threeparttable notes.

## Full-grid tables (user: "ok", 2026-12-15), checked against the Carpe Diem PDF itself (pp. 3, 12, 16)
- All 15 tables (5 main, 10 supplement) converted by scripts/grid_tables.py: box + vertical rules, \hline under every
  row, merged first-column groups as \multirow with \cline{k-n} (nested merges handled), cmidrule -> cline,
  parameter/environment tables boxed with header rule only (Carpe Diem Table II style).
- Table I: Work = citation number only, centred columns, centred red!12 group bands, F-codes bold italic with italic
  definitions in the note; caption reworded in own words ("Properties of Contribution-Scoring and Blockchain-Based FL
  Systems: ... Holds, ... Holds Partially, ... Does Not Hold") to avoid echoing Carpe Diem's caption sentence.
- Formatting is not plagiarism (presentation convention); only wording/content would be. Backups:
  scratchpad main_before_grid.tex / supplement_before_grid.tex.

## Median-norm noise free-rider (noisemed) result, 2026-12-15 20:50

4 runs (FM, C10 x seeds 42, 789), fairpoc_clip, results/final_attacks_noisemed/.
- Attacker paid 1.23-1.31 equal shares on average over 50 rounds (above 1 in 48-49 of 50 rounds); never slashed. M1 confirmed empirically.
- Mechanism: the attacker's val_acc is the HIGHEST of all clients (C10 0.49 vs honest 0.30; FM 0.80-0.87 vs 0.56-0.64), because global+small noise ~ global model, which beats non-IID local models on the balanced validation set. Norm term saturates (ratio 1.00). So the flaw is in ValAcc(local model), not only in the norm term.
- Direction gate (cos_loo > threshold): FAILS. Honest cos_loo turns negative after a few rounds (mean -0.01 to -0.11; 61-85% of honest client-rounds < 0.02).
- Orthogonality signature (|cos_loo| ~ 0): attacker |cos| <= 0.0022 every round; honest 1st percentile 0.002-0.007. Single-round gate falsely flags honest clients; "|cos| < 0.005 for 3 consecutive rounds" flags 1/36 honest clients, catches attacker. Defeated by an adaptive attacker that adds a small multiple of the previous global update.
- Principled fix candidate: replace ValAcc(local) with aggregate leave-one-out accuracy gain; costs n extra evaluations per round; moves FairPoC toward the LOO baseline.

## Option 1 chosen by the user (2026-12-15 ~21:10): redesign the score, rerun everything

Stopped the old-rule dump queue (run_review4.sh, both workers; no partial files written). The old-rule dump reruns
are moot under option 1.

### Stage 1: screening (simulation/screen_scores.py -> results/screen_scores/), dev seeds 42, 789 only
Neutral trajectory (uniform, median-clipped); per round and client: val_acc, norm, cos_loo, align (=-<delta,
grad L_val>), loo_acc, loo_loss. 2 datasets x 2 seeds x 6 attacks (none, noisemed, noisyfree, freerider, gradscale,
labelflip), m = 1, 50 rounds. Payment rules applied offline with the existing slashing logic (zero-update rule,
share < tau_s/n from round 2, tau_s = 0.3).

### Pre-registered acceptance criteria (written BEFORE any screening result was seen)
A candidate rule passes only if, on all four dev runs (2 datasets x 2 seeds):
 1. noisemed and noisyfree attacker: cumulative pay < 0.5 equal shares;
 2. zero-update free-rider: slashed in round 1;
 3. gradscale (x10) attacker: cumulative pay <= 1.0 equal share;
 4. labelflip attacker: cumulative pay < 0.5 equal shares;
 5. attack = none: no honest client slashed more often than under the current rule on the same trajectory;
 6. attack = none: mean kappa (vs J(1/gt), gamma = 0.5) not more than 5 points below the current rule on the same
    trajectory.
Among passing candidates, pick the highest mean kappa on the dev runs; ties -> the simpler/cheaper rule.
If no candidate passes, report that and stop (fall back to option 2 is the user's decision).
### Stage 2: live confirmation of the chosen rule on the held-out partitions 9191-9494 (both datasets), then the full
paper rerun matrix (to be enumerated before launch).
- Added (user request, 21:40): attack "replay" (adaptive free-rider: global + last global update rescaled to the
  honest median norm; round 1 Gaussian noise) in run_final_attacks.inject; 4 screening runs (scripts/run_screen_replay.sh).
  Criterion added BEFORE results: replay attacker cumulative pay < 0.5 equal shares (same as criterion 1).
  Smoke test (3 rounds FM s42): align ranks replay 4/10, cos_loo 0.79 (highest), loo_loss ranks it 10/10.

### Prior-art check for the candidate scores (2026-12-15 ~22:00)
- ALIGN (s_i = <delta_i, -grad L_val>) is NOT new: HGS-Shapley, Cheng, Dai, Wang, Sun (Oxford/FLock.io/Manchester),
  arXiv 2611.40268, accepted DAI 2026, uses s_i = <g_i, g_val> as the within-cluster split ("projecting their gradient
  onto the validation gradient"), gated by s_i > 0, softmax; claims free-rider/adaptive-adversary detection (AUROC >= 0.92;
  free-rider experiment unverified). Must be cited if we use alignment.
- TSV, Kuznetsov & Wang, ECC 2026 (arXiv 2605.30336): Shapley over coalitions of Euclidean distance to a server
  validation reference update (K SGD steps on 500 samples); aggregation weights only, no payment, no free-riders.
- CGSV, Xu et al. NeurIPS 2021: cosine of update with aggregate, no validation set, reward via sparsified download.
- FedVG (arXiv 2602.21399): validation-gradient NORM per client for aggregation weights.
- LOO with validation accuracy/loss: classic (already our baseline; VLDB FLCE study).
- CSDD (arXiv 2612.01544): class-wise Shapley dispersion for free-rider DETECTION.
- Fraboni et al. AISTATS 2021: disguised free-riders (our noisyfree/noisemed).
Implication: the score itself cannot be the novelty. Novelty must sit in the mechanism: slashing rule + payment
bounds (proved), the attack-cost analysis incl. median-norm and replay free-riders, the headroom diagnostic, and the
on-chain settlement. Whatever signal wins the screening is positioned as an adopted signal with citation.

### Stage-2/3 tooling built while screening runs (2026-12-15 ~22:30)
- fl/fairpoc_v2.py: one implementation of the v2 rule (signal align|loo_loss, slash round|cum (r0), agg
  uniform|score, optional hybrid norm term). No 2-sigma filter: aggregation is uniform over non-slashed clients with
  median clipping, so payments do not feed back into training (replay of any payment variant on the logged signals
  is then EXACT; beta_p / clip / slashing sensitivities need no extra runs).
- simulation/run_final_attacks.py: --method fairpoc_v2 (+ --signal --slash --agg --hybrid_beta --r0 --clients).
  Verified: reproduces screening loo_loss signal; round-1 norm diff 4e-5 = GPU (cuDNN) nondeterminism in local
  training, which compounds over rounds (true of all earlier runs as well). 50-client smoke ok.
- simulation/run_fixes.py: --rule v2 -> FairPoC v2 drives the trajectory; adds columns loo_loss, align, v2_score,
  v2_pay; snapshots saved for outdir signals_v3 (~1.7 GB/run, 26 runs ~45 GB, 120 GB free). Legacy mode unchanged.
- Observation: align + per-round slashing at n = 50 slashed 2 honest clients by round 2 (smoke).

### Stage-3 run list (draft; launch only after the screening verdict and the user's go)
 A. Clean partitions, logger v2 -> results/signals_v3 (26): CIFAR-10 seeds 42 123 456 789 1011 1111 2222 3033 3333
    4444 5055 6066; FashionMNIST 42 123 456 789 1011 1111 2024 2222 3333 4444 5055 6066 7077 8088.
    Baselines (AccProp, ShapFed, FLARE, CGSV, GTG, FLTrust, Krum, NormProp, LOO, FairPoC v1) replayed on the same
    trajectory from the logged signals/snapshots, as in the paper's protocol.
 B. Held-out live (stage 2, 8): seeds 9191 9292 9393 9494 x 2 datasets, run_final_attacks fairpoc_v2 attack none.
 C. Attacks m = 1, run_final_attacks fairpoc_v2 (24): {gradscale, labelflip, freerider, noisyfree, noisemed,
    replay} x seeds 42 789 x 2 datasets. Baseline gaps: fedavg + krum for noisemed and replay (16).
 D. Coalition m = 3 gradscale (4): seeds 42 789 x 2 datasets; supplement table m = 2, 3 x {freerider, gradscale,
    labelflip}, CIFAR-10 seed 42 (6).
 E. 50 clients (8 or 9 partitions; check tab:scale50): CIFAR-10 123 789 1011 3033; FashionMNIST 42 123 456 1011 2024.
 F. No runs: beta_p, clip factor, slashing variants, stability (offline on A).
 Total ~92 runs (+ 50-client runs ~3x cost) ~ 20 GPU hours at 4 workers.

### Ground truth LOCKED (user, 2026-12-15 ~22:55), before any screening result was evaluated
gt = normalise(0.5 n_i/max n + 0.5 H_i)  (fl.contribution.compute_data_quality_gt_balanced). Criterion 6 now uses
this gt. run_final_attacks saves gt_bal, vol_frac, entropy; run_fixes already saves vol/ent; screen_scores_eval
rebuilds partitions and asserts they reproduce the saved original gt (passed). The gamma sweep stays as robustness.

### First screening look (2 of 28 runs: FM s42 none, FM s42 replay), seen right after the lock (~23:00)
- Every new signal is far less fair than CUR under the balanced gt: kappa (cum slashing) P_* -168 to -261,
  H_* -82 to -137, CUR +1.8. Not per-round noise: kappa on cumulative pay is similar (-66 to -237).
- Reason: Spearman(mean signal, gt): norm 0.67, val_acc -0.26, align 0.12, loo_loss -0.12, loo_acc -0.32.
  Marginal contribution to the model (LOO/alignment) is a different construct from data volume + diversity.
- Exploratory (post hoc, NOT pre-registered): "norm sets the amount, sign of running-mean loo_loss gates" fails on
  the clean run: honest clients 0 (gt x n 1.20) and 6 have running-mean loo_loss <= 0 in 43 and 46 of rounds 5-50
  (final -0.0055, -0.0062), against the replay attacker's -0.011 in its run. No safe margin.
- loo_loss separates the replay attacker cleanly in its own run (negative 46/46 rounds; all honest positive).
- Provisional reading (wait for all 28): option 1 as pre-registered likely fails criteria 5/6.

### Novelty check: audit-based blockchain FL (user request, 2026-12-15 ~23:30)
Closest prior art (read):
- Auricchio, Clough, Ho, Bian, Dong, Yang, Zhang, "A Game Theory Reward Model for Federated Learning with
  Probabilistic Verification", DAI 2024 (ACM, doi 10.1145/3719545.3721106). Reward R_t n_i/N (proportional to
  REPORTED data size), probabilistic Proof-of-Training audit vector p, caught free-rider loses reward and is
  removed; characterises (R, p) that is individually rational + incentive compatible and minimises CN cost;
  numerical experiments. No stake, no blockchain, PoT abstract (cost V n_i), no non-IID fairness, no disguised FR.
  => the "pay by volume + random audit + deterrence condition" idea is TAKEN at the theory level.
- OPFL, Su, Yao, Wang, Viswanath, arXiv 2609.37011 (Sep 2026): FL clients lock a deposit on a blockchain;
  random audits re-execute sampled client steps (in MPC) and compare to an EMPIRICAL BOUNDARY calibrated on
  honest runs (handles GPU nondeterminism, FRR 0% with 100 calibration steps); slashing; utility condition on
  audit rate vs deposit. No payment rule/contribution score, no non-IID, no gas, gradient reuse only (no noise FR).
- OVIG (same group, arXiv 2606.21045): single-provider training audit, deposit/slash, expected-payoff condition,
  ~0.8M gas audit path on Base Sepolia.
- Nautilus (BlockSys 2026, arXiv 2606.23017): 5% random spot checks + small zk proofs of compliance (epochs,
  Top-K, bitwidth), reputation penalty; would not catch noise FR.
- Proof-of-Learning, Jia et al. S&P 2021; spoofing: Fang et al., EuroS&P 2023 ("more broken than you think").
- PASS (IoTJ 2024, parameter audit vs free-riders), zkFL (aggregator proofs, IEEE TBD), FALAFEL (ePrint 2026/1335,
  ZK proofs of training in FL; not read, 403), BFLP (Springer 2026; not read, login).
Assessment: every component of the audit route exists (deterrence game, audit with tolerance, deposit/slash,
on-chain commitment). Remaining novelty = integration: contribution-proportional payment on non-IID + measured
disguised/replay free-riders + audit deterrence + on-chain settlement with gas. Defensible as a systems paper,
weak as a TNSE method contribution. Estimated chance (method paper, TNSE): ~25-35%, down from 40-50%.

### SCREENING VERDICT (2026-12-15 23:10): option 1 FAILS as pre-registered
All four no-attack dev runs are in (C10 42/789, FM 42/789), so criterion 6 is decided; the 20 remaining runs
cannot change it. kappa (balanced gt, cum slashing): CUR 55.3 52.5 1.8 27.2; best candidate per run H_align -17.9,
H_align -54.7, H_loo_acc -81.7, H_loo_acc -109.9 -> every candidate is 73 to 137 points below CUR on every run
(criterion: within 5). Per-round slashing is worse. P_* candidates also slash 2-6 honest clients per clean run
(criterion 5 fails). On the attacks seen so far, P_loo_loss (cum) is the only one paying both noisemed and replay
~0 (slashed round 5), at the price of 3-5 honest clients slashed on CIFAR-10.
Remaining 20 runs continue overnight for the evaluation paper's signal x attack table (user decision).

### Scoped-method-paper check: Pareto under the LOCKED gt (2026-12-15 ~23:45), results/review5_pareto.txt
(evaluation/review5_pareto.py; replay data results/signals_v2, old trajectories; the first block of the txt is
review2's module-level output under the OLD gt and is to be ignored.)
clean kappa (26) | max attacker earnings over 4 runs: gradscale / labelflip / freerider
  NormProp +49.6 | 4.18 / 1.23 / 0      FairPoC-max +33.1 | 1.33 / 1.07 / 0     FLARE +29.8 | 1.49 / 1.08 / 0
  FairPoC  +25.7 | 0.79 / 1.08 / 0      NormOnly +24.4 | 1.16 / 1.15 / 0        ShapFed +18.3 | 1.50 / 1.08 / 0.92
No rule dominates FairPoC. FLARE: +4.1 kappa fairer on clean data (old-gt Holm p = 0.24, i.e. not significant),
but pays the gradient-scaling attacker 1.28-1.49 vs 0.59-0.79, and honest-client kappa under attack is lower
(gradscale +18.0 vs +35.1, labelflip +26.9 vs +35.7, freerider +26.4 vs +33.3). Labelflip: FLARE ~= FairPoC.
=> Scoped method paper is defensible as a non-dominance claim. Disguised FR (noisemed 1.23-1.31; replay live runs
pending) stated out of scope with measurements + audit layer as complementary (Auricchio DAI 2024, OPFL).

### Headroom table under the locked gt (evaluation/headroom_sweep_locked.py -> results/headroom_locked/)
Validated: original-gt recomputation reproduces ceiling_sweep.csv on 1586/1586 non-degenerate rows.
Text changes needed in Sec. V (n = 10 unless stated):
- alpha 0.1: CIFAR-10 mean 0.2165 (was 0.2067), range 0.087-0.838 (was 0.044-0.877); P[<0.05] 0% on C10/FM/SVHN.
- "Once alpha reaches 0.5, between 84% and 100% of draws leave < 0.05" -> at alpha 0.5: 76% C10, 84% FM, 78% SVHN
  (n = 10), 92/92/88% (n = 50); at alpha >= 1: 100% everywhere. Conclusion (only alpha 0.1 informative) holds.
- n = 50, alpha 0.1: CIFAR-10 mean 0.518 (was 0.695).
- CIFAR-100 max headroom 0.045 over all 400 draws (was 0.0122): still below 0.05, conclusion holds.
- SVHN experiment partition (alpha 0.1, seed 42): headroom 0.0133 -> 0.0784 under the locked gt. The paper's claim
  that this partition is uninformative (Sec. V, "a sharper case") NO LONGER HOLDS; SVHN results become a comparison.

### Sec. subsec:clean under the LOCKED gt (evaluation/review6_clean_locked.py -> results/review6_clean_locked.txt)
- 26 partitions: headroom 0.061-0.550 (was 0.036-0.719); 25 with headroom >= 0.07 (was 22).
- kappa mean / worst: NormProp +49.6/-20.2, FairPoC-max +33.1/+1.7, FLARE +29.8/+1.7, FairPoC +25.7/+0.3,
  NormOnly +24.4, ShapFed +18.3/-64.6, DataSize +17.2; PoCL -257, CGSV -149, GTG -349, CFFL -79.
- FairPoC never below equal payment on the 25 (FLARE and FairPoC-max neither). vs FLARE: fairer on 10/26,
  median diff -6.7, Holm p = 1. vs ShapFed 11/26, p = 1. NormProp (p = 0.003) and FairPoC-max (p = 0.02) are
  SIGNIFICANTLY fairer than FairPoC on clean data. FairPoC significantly fairer than PoCL, CGSV, GTG, CFFL, BLADE-FL,
  FLTrust, Krum (p <= 2.1e-6).
- L1: FairPoC 0.303 vs equal pay 0.370; NormProp 0.190, DataSize 0.228, FairPoC-max 0.259 significantly better;
  FLARE 0.290 / ShapFed 0.313 n.s. Rank agreement FairPoC 0.70 (FLARE 0.88, NormProp 0.88).
- gamma sweep (locked family): FairPoC rank 2 at gamma 0 and 0.25, 4 at 0.5, 6 at 0.75 and 1.
  WORST kappa over all gammas and partitions: FairPoC -2.2 (best of all rules), next BLADE-FL -21.0, FLARE -49.2,
  FairPoC-max -59.5, ShapFed -128.5, NormProp -538.6.
=> Defensible headline for the scoped paper: FairPoC is the only rule that never fell more than 2.2% below equal
   payment under any weighting of the ground truth AND kept the gradient-scaling attacker below an equal share.
   It is NOT the fairest on clean data under the locked gt (NormProp, FairPoC-max significantly fairer; FLARE tie).
### Live confirmation table: 14 dump reruns queued (scripts/run_locked_dumps.sh, start after screening):
   FairPoC 6 (C10 9191-9494, FM 9393, 9494) -> results/confirm_final_clip_dump; AccProp 8 -> results/confirm_accprop_dump.
   ShapFed/FLARE/FairPoC-max live dumps already exist (results/confirm_m1_live). Suggest dropping subsec:heldout
   (seeds 1111-4444, pre-final rule, no per-round payments saved).
- APPLIED (user, 2026-12-16 ~00:30): subsec:heldout (seeds 1111-4444) removed from main.tex; its four pre-set
  criteria and the AccProp definition moved into subsec:confirm; evaluation-protocol and limitations references
  repointed. Backup: scratchpad main_before_drop_heldout.tex. Compiles: 18 pages, 0 errors/undefined/overfull.

## 2026-12-16: live replay result (4 runs, fairpoc_clip, results/final_attacks_replay)
Attacker (client 0) = global + last global update rescaled to honest median norm. Mean attacker share x n:
C10 s42 1.25, C10 s789 1.16, FM s42 1.23, FM s789 1.21; above equal share in 46-49 of 50 rounds; never slashed.
Attacker val_acc 0.48/0.48/0.81/0.86 vs honest mean 0.32/0.38/0.59/0.65 (same mechanism as noisemed).
Noisemed for comparison (same script): 1.28/1.31/1.25/1.23. Final acc with replay 0.696/0.763/0.847/0.904.
Use: second measured out-of-scope disguised attack in the limitations / threat-model scope statement.

## 2026-12-16: disguised free-rider, offline cross-rule check + remark edit
evaluation/disguised_offline.py -> results/disguised_offline.txt (screening trajectories; offline FairPoC matches live
within 0.02). Attacker earnings (x equal share), noisemed / replay ranges over 4 runs:
FairPoC 1.24-1.31 / 1.17-1.24; FairPoC-max 1.18-1.29 / 1.14-1.18; AccProp 1.36-1.49 / 1.21-1.38; NormOnly 1.07-1.13;
NormProp 0.71-1.05 / 0.68-1.05; FLARE 0.94-1.02 / 0.93-1.02; DataSize = its size share (blind). No rule pays 0.
Norm-only rules pay about an equal share but pay gradscale above equal (FLARE 1.28-1.49, NormProp 2.42-4.18).
Not computable from logs: ShapFed, CGSV, GTG, CFFL, FLTrust, Krum, BLADE-FL.
Edit: main.tex Remark rem:uncovered extended (live 1.16-1.31, cross-rule replay, audit cites auricchio2024pot,
su2026opfl added to refs.bib; Auricchio author names verified from the DAI PDF title page). Builds: 18 pp, 0 errors,
0 undefined, 0 overfull. Backups: scratchpad main_before_disguised_remark.tex, refs_before_audit_cites.bib.
Style check vs Carpe Diem (TNSE 2026): they scope adversaries out in a footnote ("We assume that clients are truthful")
plus one future-work sentence, no measurement; our remark is measured, so it is at least as conservative.

## 2026-12-16: three offline checks for the 12-15 peer review (evaluation/review7_offline_checks.py -> results/review7_offline_checks.txt)
Locked gt; 26 clean partitions + 12 attack runs (signals_v2) + screening trajectories. Sanity: Full/separated == FairPoC replay (4e-17).
A. Equal-pay mixing (M7). FairPoC: mean +25.7, worst-all -2.2. Best mixed competitor at mean >= FairPoC:
   FairPoC-max lam .25 -> worst-all -34.4; FLARE lam .15 -> -35.9; NormOnly lam .45 -> -38.2; NormProp lam .70 -> -67.8;
   ShapFed and all others never reach FairPoC's mean. ONLY DataSize mixed 80% with equal pay dominates on clean
   (mean +30.6, worst-all -1.7). But DataSize is blind to the update: it pays a zero-update free-rider its size share
   (FairPoC 0), trusts self-reported n_i, and volume is half of the gt itself (review M6 circularity). Mixed competitors
   that pay gradscale above equal stay above equal under any lam (FLARE, ShapFed, NormProp, NormOnly; FairPoC-max on CIFAR).
   FairPoC itself mixed: lam .1/.2/.3 -> mean 23.8/21.6/19.3, worst-all -1.9/-1.6/-1.3.
B. 2x2 separation ablation (M5), clean mean / worst(.5) / worst-all:
   Full/separated +25.7/+0.3/-2.2; Full/coupled +12.1/-55.4/-55.4; AccOnly/separated -0.7/-51.3/-160.9;
   AccOnly/coupled -19.2/-111.2/-162.9. Honest kappa under labelflip: separated +35.7 vs coupled +0.5; freerider +33.3 vs -2.8.
   Cost of separation: gradscale attacker paid 0.59-0.79 separated vs 0.10-0.79 coupled.
C. Reviewer's multiplicative score clipnorm x max(ValAcc - 0.1, 0): clean mean -27.0, worst-all -417.3; gradscale 0.00-0.02,
   labelflip 0.34-1.28, freerider 0; noisyfree 0 (all four); noisemed 0.00/1.93/1.64/1.68; replay 1.80/1.42/1.60/1.66
   (FairPoC 1.17-1.31). Worse on clean fairness and pays disguised free-riders more.

## 2026-12-16: review7 results written into the paper (user: "ok apply all three changes")
- subsec:decouple: single-partition evidence (-15.4 -> +13.8) replaced by the 26-partition ablation numbers; remark now
  points to tab:ablation_sep.
- New subsec:ablation_sep + Table tab:ablation_sep (2x2 + multiplicative score) before subsec:ablation_beta.
  Mult score slashes 1.3 honest clients per clean partition (0-3; FairPoC 0), early val_acc 0.21 (checked 2026-12-16).
- subsec:clean: equal-pay mixing paragraph incl. the DataSize-mixed exception and why it does not count.
- supplement S-sec n=50: "Section subsec:clean identifies" -> "the ablation of subsec:ablation_sep identifies".
- Abstract and contribution 4 unchanged: "only rule never more than 2.2% below ... under five weightings" is still
  literally true for the rules as tested (mixtures are a separate family, discussed in subsec:clean).
- KNOWN INCONSISTENCY until the locked-gt rescoring pass: new numbers are LOCKED gt (FairPoC mean 25.7) but
  subsec:clean and subsec:ablation_beta still print old-gt numbers (23.9 mean, -0.8 worst, FairPoC-max 31.2, DataSize
  -65.4, etc.). Resolve with review6_clean_locked.txt numbers in the rescoring pass.
- Build: main 19 pages (was 18), supplement 7, 0 errors/undefined/overfull. Page 19 is reference overflow (~half page).
- Backup: scratchpad main_before_review7_edits.tex.

## 2026-12-16: LOCKED-gt rescoring pass written into the paper (user: "yes do both now")
Scripts: evaluation/review8_locked_rescore.py -> results/review8_locked_rescore.txt (review3 + plot_paper_v3 + beta sweep with
gt_of swapped in memory; figures to scratchpad figs_locked/ only); evaluation/plot_beta_locked.py (beta fig with worst-all line).
Accident: importing evaluation/plot_paper_v3 as a module re-ran it and rewrote paper_tifs/figs/fig_clean_v3, fig_attack_earn,
fig_attack_fair with OLD-gt data; verified pixel-identical to the previous copies and restored the files from the scratchpad build.
main.tex changes: Eq. (14) now n_i/max_j n_j, normalised, "gamma = 0.5 weights them equally"; Sec IV norm-gt Spearman 0.70 -> 0.88;
Sec V headroom table + text (alpha .5: 76-100% < 0.05; alpha >= 1: 100%; C10 a.1 mean 0.217, 0.087-0.838; n=50 mean 0.518;
CIFAR-100 max 0.045); SVHN "uninformative partition" sentence deleted (locked headroom 0.078, 3rd lowest of 50; SVHN only in Sec V);
contribution 1 reworded (most draws at 0.5, every draw at >= 1, all CIFAR-100); FLARE setup: c = 0.001 now justified as best worst
case + lowest attacker pay; c = 0.1 mean 40.7 but worst-all -296.6 and GS 1.77-2.27 (NEW FINDING: under locked gt c=0.001 is not
FLARE's best MEAN); subsec:clean fully rescored (review6 numbers); exact-Shapley and L1 paragraphs moved to supplement subsec:l1
with a 1-sentence summary in main; attacks section honest kappa (35.1 / 35.7 vs 30.0, 26.9) and 25-partition counts;
beta section: mean rises to 33.4 at 0.5, worst-all peaks at 0.3 (-2.2); clip-c paragraph moved to supplement; R3T section cut to
one sentence; limitations rescored (ShapFed/FLARE fairer on 15/16; FairPoC-max and raw-norm significantly fairer); conclusion 25.7,
ShapFed -64.6.
supplement.tex: tab:l1, tab:defences, tab:clipc (+ worst-all column) rescored; fig:ablation_beta caption; n=50 table note says its
fairness uses the old volume term (per-round payments not logged, cannot be rescored without reruns).
Builds (with locked figs substituted in scratch build): main 18 pp, supplement 7, 0 errors/undefined/overfull. Repo figures NOT yet
replaced: fig_clean_v3, fig_attack_fair, fig_beta_final await user approval (scratchpad figs_locked/).
Still old gt: tab:confirm + its text/abstract/conclusion numbers (await 14 dumps), n=50 table (needs reruns).
Backups: scratchpad main_before_locked_rescore.tex, supplement_before_locked_rescore.tex.
- 2026-12-16 ~03:45: user approved; fig_clean_v3, fig_attack_fair, fig_beta_final (pdf+png) installed in paper_tifs/figs; old-gt versions backed up to scratchpad figs_oldgt_backup/. Build from repo sources: see below.

## 2026-12-16 03:54: screening complete (28/28), final table (screen_scores_eval.py, locked gt)
Verdict unchanged: option 1 fails. Clean kappa CUR 55.3/52.5/1.8/27.2 vs best candidate (H_align) -17.9/-54.7/-136.8/-115.7.
Free-rider (zero update): every candidate slashes it in round 1. Label flip (cum): CUR pays 0.51-0.78; P_* slash it at r5 but
slash 1-4 honest clients. Only P_loo_loss (cum) zeroes every attack incl. noisemed and replay, at clean kappa -165 to -239 and
2-4 honest slashed. Dump reruns (14) started after screening; C10 9191-9494 ours_final_clip logs present at 03:55.

## 2026-12-16 ~04:30: four text items from the 12-15 review (user: "yes fix the four text items now")
- M10: validator paragraph now says recomputation catches a score that mismatches its logged update, but the aggregator
  submits the hashes and could log a substitute; client signatures not implemented. Limitations + future work updated.
- M4: evidence check (signals_v2 clean, Full score 2-sigma filter, locked gt): filter removed 19 honest clients on 17/26
  partitions, 32% of rounds on average, 18/19 in the LOWER half of gt (ranks 6-10). So "filtered clients are the most
  valuable" was false. Intro, cosine paragraph and subsec:decouple reworded: coupling pays a low-gt client nothing when
  its data still warrant a small share.
- M6: Section V operator sentence now uses declared sizes/class counts only to decide whether to score; paying by them
  would reward overstatement.
- M9: Proposition 6 (genericity argument) and Table I F6 ("short of an equilibrium") were already fixed; no change.
- Also: limitations "the two rules FairPoC ties" -> "closest to FairPoC"; "Every run used ten clients" -> "Every run of
  the final rule"; conclusion R3T clause dropped; several limitation sentences tightened (live-test sentence no longer
  quotes the old-gt 12.2 margin). Build: main 18 pp, supplement 7, 0 errors/undefined/overfull.

## 2026-12-16 ~04:40: live ShapFed / FLARE / FairPoC-max comparison (user: "yes add the live ShapFed and FLARE comparison")
Script: evaluation/live_comparison_locked.py (locked gt, eps 1e-12 as in the paper; writes results/live_comparison_locked.txt
only when all 40 runs exist). 24 m1 live runs present; FairPoC (2/8) and AccProp (0/8) dumps still running; background watcher
runs the script when both reach 8.
PARTIAL (8 partitions, locked gt): kappa mean / worst / worst over 5 gammas
  FairPoC-max +34.6 / +1.2 / -7.7; ShapFed +14.8 / +8.2 / +0.0; FLARE +22.9 / +0.7 / -0.6; FairPoC (2 runs) +16.4 / +12.2 / -2.0.
WARNING: live, ShapFed and FLARE do NOT collapse as in the replays (replay worst-all -128.5 / -49.2). The replay-based
headline "only rule never more than 2.2% below equal payment" may not hold live. Decide wording after the full table.

## 2026-12-16: code-name convention (user: "yes apply it to both"), modelled on Carpe Diem (TNSE 2026) and Zainudin et al.
(IoTJ 2024, attached 12-15): neither names a .sol file; both name contract functions with "()" in algorithm + key prose;
Zainudin describes token functions in plain words. Applied: FairPoCERC20.sol removed everywhere (main 6, supplement 5) ->
"the FairPoC contract, written in Solidity" / "the contract"; ERC-20 interface, totalSupply, Transfer event, _distribute in
main prose -> plain words; function names in prose now stake(), submitAndSettle(), isBlacklisted(). Algorithm, gas table and
the supplement's security analysis keep code-level names. Build 18 + 7 pp, clean. Backups: scratchpad *_before_codenames.tex.

## 2026-12-16: contribution list rewritten (user: "yes apply them and hold item 4")
Compared with Carpe Diem (4 labelled bullets: framework, mechanism, evaluation, PoC) and Zainudin (5 numbered "We ..." items).
Applied: order now mechanism (+Lemma, Corollary, Table V ablation) -> contract + Theorem + Remark (disguised free-riders)
-> headroom; research question no longer says the filtered clients are the most worth paying; M6 "too small to separate
any two rules" corrected in abstract, intro, Sec V (2 places) to "no rule can improve measurably on equal payment ...
although a rule can still fall below it by any amount". HELD: item 4 (evaluation) until the live comparison; proposed
replacement headline = only rule that both pays gradscale < 1 equal share and stays above equal payment on every clean
partition with headroom >= 0.07 (replay-verified; CGSV pays gradscale < 1 but is below EP on 23/25). Drop R3T from item 4.
Build 18 + 7 pp clean (verified in a temporary folder; preview main.pdf locked by the viewer).

## 2026-12-16 05:40: locked-dump reruns, crash and second pass
6 of 14 dump runs crashed at start-up 03:52-04:02 with WinError 1455 (paging file too small) / truncated pickle while the
screening workers released memory: FairPoC C10 9191/9292/9393/9494, AccProp C10 9191/9393. AccProp C10 9191 (PID 91212)
hung after a child crashed and blocked worker 0 for 1.5 h; stopped by me (taskkill /T). Crash logs kept as *.failed_0355.log.
Each run spawns ~20 helper processes at ~1.3 GB commit each; with 2 runs going, 21 of 165 GB commit was free, so no
third concurrent run. scripts/run_locked_dumps_pass2.sh (2 workers, balanced 3 + 3) waits for first-pass workers 0 and 1
to finish, then reruns the six. Done so far: FairPoC FM 9191/9292/9393; AccProp C10 9292, FM 9292. Expected finish ~08:30.

## 2026-12-16 ~05:50: DECISION RULE for the route, fixed BEFORE the full live comparison is seen
(FairPoC live results available at this time: FM 9191 +12.2, FM 9292 +20.5, FM 9393 done but not yet scored; no CIFAR-10.)
Method route holds if, on the 8 live held-out partitions under the locked gt (evaluation/live_comparison_locked.py):
FairPoC is above equal payment (kappa > 0) on >= 7 of 8, AND its mean is not significantly below ShapFed's or FLARE's
(Wilcoxon, Holm over the 4 comparisons). Headline then = trade-off claim (only rule with gradscale pay < 1 that stays above
equal payment on every clean partition with headroom >= 0.07).
Switch to the TNSM evaluation paper if FairPoC is below equal payment on >= 2 live partitions where ShapFed and FLARE are
not, or is significantly less fair than either.
Open gap either way: ShapFed/FLARE attack results are replays only; proposed 8 live gradscale runs (2 rules x 4).

## 2026-12-16 ~06:00: live gradscale runs for ShapFed and FLARE queued (user: "yes queue the live gradscale runs")
simulation/run_final_attacks.py: new methods shapfed_live, flare_live (ported verbatim from run_comparison.py; existing
methods untouched); 2-round smoke test FM s42 OK (shares sum to 1; attacker 1.39 / 1.41 after round 2).
scripts/run_baselines_gradscale_live.sh (2 workers, 4 runs each) -> results/final_attacks_baselines_live/; starts when both
locked-dump pass-2 workers finish (~08:30); ~2 h -> expected ~10:30. Compare with FairPoC live gradscale
results/final_attacks/*_gradscale_m1_fairpoc_clip.npz (0.59-0.79 equal shares).

## 2026-12-17 16:40, pass 3 relaunch
Pass 2 (16 Dec 06:24) failed: MemoryError / WinError 1455 on CIFAR-10 FairPoC 9191, 9292, 9494; 9191 and 9494 hung until
17 Dec 16:36. The session ended, which killed the queued live gradscale baselines (none ran) and the watcher.
State at relaunch: FairPoC dumps 3/8 (FM 9191, 9292, 9393), AccProp 6/8 (missing C10 9191, 9393).
Killed my hung runs and the old pass-2 loops; crashed logs kept as *.failed_0626.log, *.failed_0358.log, *.killed_1636.log.
Relaunched scripts/run_locked_and_baselines_pass3.sh, workers 0 and 1 (2 runs at a time): 7 dumps, then 8 live
gradscale baselines -> results/final_attacks_baselines_live/. Watcher runs evaluation/live_comparison_locked.py at 16/16.
Decision rule (recorded 16 Dec 05:50) unchanged.
- 2026-12-17 19:45: FairPoC C10 9292 crashed at start-up 16:40 (truncated pickle; log *.failed_1640.log; script's rc=0 was the echo, not python). Requeued after pass3 worker 1 finishes.

## 2026-12-17 ~20:30: redundancy / verbosity audit of main.tex (read in full; NOT applied, awaiting user)
Repeated claims (line numbers as of commit dbfd3dd):
- unchanged global model out-scores honest models on validation set: 148-151, 478-482, 808-812, 1440-1443, 1493-1495, 1986-1988 (6x)
- separation argument: 121-135, 174-179, item 1, 328-339, 590-592, 1040-1055, 2128-2131; numbers 12.1->25.7 / -55.4->-2.2 at 1052-1055 and 2128-2129 and Table
- signal-vs-payout (median clip vs FLARE log): 316-323 and 988-997; FLARE 1.28-1.49 at 319-321, 1963-1965; FairPoC-max 1.33/1.15 at 144, 955-959, 1961
- LOO ~0.01 unstable on FashionMNIST: 261-263, 763-768, 1236-1238, 2046-2049
- GTG 843 subset models: 771-772, 1808-1810
- aggregator misreport / unimplemented signatures: 522-533, 564-569, 695-707 (whole subsection), 2348-2352
- honest round-1 slashing, 64 runs / 30,500 client-rounds: 815-826, 1398-1399, 1527-1529, 2343-2345
- disguised free-rider at 0.1 median: 1485-1490 and 2025-2028 (near verbatim); mimic attacker 10/20 up to 1.21: 2020-2024, 2329-2331
- Remark rem:empirical_val (1513-1530) restates Sec VI-C results
- clipping cost 1.0-2.1 / 4.4: abstract, 1886-1890, 2103-2105, 2310-2312, conclusion
- Multi-Krum below EP on all 25: 2012-2014, 2100-2102; exclusion caveat 1647-1654
- norm stability: 887-895 vs 2050-2054; norm tracks volume: 784-786, 832-836, 851-861, 1726-1729
- PoCL five winners: 123-124, 356-358, 1562-1565, 1804-1806; CFFL 12/26 collapse: 335-337, 1811-1812; CFFL described twice 331-334, 374-376
- non-circular gt: 343-346 and 1723-1725; three-threads paragraph 450-458 repeats contributions + 397-401
Verbose / meta: 841-843, 988-989, 1100-1103, 1285-1289, 1403-1405, 828-831, 2239-2241, 2247-2253.
Stale (found during audit): conclusion 2373-2375 "too little of it to separate any two rules" (M6 wording fixed elsewhere);
conclusion 2378-2380 and abstract 86-87 "only rule never more than 2.2%" (false live); limitations 2358-2359 "replay only"
(outdated after live runs).
- 2026-12-17 ~20:45: redundancy cuts APPLIED to Sections II-VI (user: 'yes apply the redundancy cuts now'); backup scratchpad main_before_redundancy_cuts.tex; 63 insertions / 139 deletions; build 18 pp (p.18 now ~24 lines of references, ~0.9 page freed), 0 errors/undef/overfull. Not touched: abstract, item 4, tab:confirm text, limitations, conclusion (wait for live results).
- 2026-12-17 ~20:40: USER DECISION: disguised free-riders stay OUT OF SCOPE (option A; remark + audit citations). No detector experiment. Tonight: trade-off scatter figure (clean kappa vs gradscale attacker pay; show before install), worst-over-gamma reported as tie not lead, tab:confirm with both gt scorings + disclosure, round-wise theory kept + multi-round as future work.

## 2026-12-17 ~21:00: prof checklist review of main.tex (NOT applied)
Must fix: intro l.129-131 "six of eight" wrong (tab:confirm: AccProp below EP on 3 of 8); zhan2021incentive is a SURVEY
but text describes a reverse-auction mechanism; xu2020rffl title/arXiv id unverified (RFFL known as arXiv 2011.10464
"A Reputation Mechanism Is All You Need"); cao2020fltrust year 2022 -> NDSS 2021; lin2019free typed inproceedings with
arXiv booktitle; l.505 "aggregator cannot pay itself" overclaim (can use another address).
Consistency: J^star (Sec V) vs J^eq (Sec VI) and equal-payment fairness called "ceiling"; scale factor S (lemma) vs k
(theorem); c overloaded (training cost, clip c, FLARE c, c_i); delta stake vs delta_i^t LOO; theta model vs FLARE
threshold; r_i tokens vs share; GradScale/FreeRider/LabelFlip vs plain words; "median-clip" noun vs "median clipping";
headroom cut-offs 0.05 (Table headroom) vs 0.07 (criteria); "closest" used for TFFL/TAFL, FLock and ShapFed/FLARE.
Abstract: alpha_D and non-IID undefined. GT-Fairness/gt used in Sec IV-V before definition in Sec VI-A.
Traps: Prop nondegen eta*beta*K_i<=1/2 unrealistic for K_i~hundreds (state as conservative); empty payment set
(all slashed) unspecified; validation set inside test split; replay FLARE worst-all <= -49.2 vs live -0.6 (explain:
low-headroom replay partitions); median breakdown claim uncited; Dirichlet protocol uncited (Hsu et al. 2019).
Bib hygiene: many IEEE entries lack DOI; uncited entries li2020federated, buterin2014ethereum, erc20,
jain1984quantitative, nguyen2021federated, zhao2018federated, ziaeinejad2026context, zhu2023blockchain, xu2021cgsv,
cheng2026hgs (harmless with bibtex). Em dashes: none.
- 2026-12-17 ~21:20: prof checklist fixes APPLIED (user: 'yes apply all of it including moving the metric'): six-of-eight->three; zhan reworded as survey; xu2020rffl corrected to arXiv 2011.10464 (old id was a BERT paper); FLTrust 2021; lin2019free type; PoShapley authors+pages fixed from Crossref; BLADE-FL 2nd author Yumeng; PoCL now IEEE Blockchain 2024; years/DOIs for kim, wang, ding, song, weng, bladefl, kang; added rousseeuw1987robust, hsu2019measuring. Notation: scale factor k, c_tr training cost, c_F FLARE, vartheta FLARE threshold, nu_i, LOO_i^t; J^eq->J^star; metric+kappa moved to Sec V (renamed 'Fairness Reference and Attainable Range'); e_a normalised by round total; 0.05 vs 0.07 explained; traps: aggregator own address, empty payment set, Prop conservative, val-in-test, why-chain sentence in intro. Build 18+7 clean. Backups scratchpad *_before_checklist.*
- 2026-12-18: fig_tradeoff INSTALLED (user 'ok'), Fig. 4 in subsec:attacks + one sentence; script evaluation/plot_tradeoff.py. Supplement checklist pass APPLIED: env table said CPU but all 161 training logs ran on CUDA (RTX 4070 Ti SUPER, torch 2.6.0+cu124) -> fixed; dangling 'Bold = best' and dagger note fixed; coalition caption title case; 'honest reading' + emph removed; EIP->ERC naming; 'itself'->'its own address'; P2 rounding parenthetical replaced by pointer; coalition H symbol removed (clashed with payment set); R3T tau -> tau_CLP; main FLARE threshold now tau_F (vartheta clashed with R3T bonus coefficient). NOT changed: supplement contract proofs use code identifiers (blacklisted, stakes, balances) vs Algorithm 1 names. Drafts for live results in paper_tifs/drafts/live_results_draft_2026_12_18.tex awaiting approval; clip cost changes 1.0-2.1/max 4.4 -> 1.0-2.7/max 4.0 (new dump runs vs old no-clip runs).
- 2026-12-18: four live-result drafts APPLIED (user: 'yes apply all four drafts'): abstract, item 4, Sec VI-B 'Live Comparison on Held-Out Partitions' + 5-rule tab:confirm, limitations x3, conclusion + future work (multi-round). Page fit to 18: shortened replay-vs-live sentence, dropped GTG 5.29 from conclusion and the 'each fairer rule overpays' clause after Fig.4 ref, TFFL/TAFL paragraph, clip-c sentence -> pointer, bond sentence, coalition pointer, 0.05/0.07 sentence. Build 18+7 clean. Backup scratchpad main_before_live_drafts.tex. Not committed.
