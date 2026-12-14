# Can TFFL, TAFL and FLARE be re-implemented as the authors did? (extracted 2026-12-12 ~01:00)

Sources: full texts (TFFL/TAFL local PDFs in Documents\PhD\BlockFed, equations checked on page images; FLARE full HTML,
mdpi.com/1424-8220/26/5/1720/htm, MathML transcribed). No official code exists for any of the three (searched paper
text, GitHub API, web). TAFL first author verified on PDF p.1: Md Mamunur Rashid (bib entry rashid2026tafl correct).

## FLARE (Chai et al., Sensors 26(5):1720, 2026) -> FAITHFUL PAYOUT POSSIBLE
- Eq. (6) phi(S) = ln(1 + S/theta), S = ||g||_2^2; Eq. (7) w = phi(S) * R_rsc; Eq. (8) r_i = w_i / sum_{j in C'_t} w_j * B
  (paper typo W_j = w_j). C'_t = clients passing the zk proof S >= theta; others implicitly paid 0 (not stated explicitly).
- Reputation (Eqs. 9-14) drives committee selection only, never payment.
- Needs only the update L2 norm if R_rsc is constant (oracle resource score, not simulated in the paper -> set R_rsc = 1, state it).
- theta: "automatically adjusted by the system", rule NOT given. It is also the exclusion threshold. Must be chosen and
  reported; report sensitivity over theta.

## TFFL (Rashid et al., TIFS 20:2868-2882, 2025) -> NOT REPRODUCIBLE AS SPECIFIED
- Three inconsistent allocation rules: Eq. (20)/(21) psi = psi0 (1 + gamma b^HSL) ||dM||, tau = tau0 (1 + beta d^HSL) ||dM||;
  Shapley Eq. (18) over additive v(S) (reduces to Gamma_i f(C_i), f undefined); Lagrangian Eq. (27) (zeta, Omega undefined).
- b^HSL depends on interaction evidence from an unspecified "attack detection scheme", undefined EMD/accuracy/reliability-to-
  opinion maps, and ~15 undefined constants (nu0, kappa, eta, Gamma0, theta_rep/drop/rel/cons, psi0, tau0, gamma, beta...).
- Any implementation would be our reconstruction, not the authors' rule. Note Eq. (20) pays in proportion to ||dM||: rewards
  gradient inflation (the weakness our Lemma addresses) -- usable as a qualitative point with citation.

## TAFL (Rashid et al., TIFS 2026) -> NOT REPRODUCIBLE FROM OUR SIGNALS, AND REWARD TERM UNDEFINED
- Reward_i = nu_t QS_i + psi_t [dF^rec]_+ / max(1, DIP) + TRB_i (Eqs. 27-30). QS_i ("bounded quality score") is never defined.
- Trust needs EMD of normalised update vectors to the coordinate-wise median, SHAP drift on the penultimate layer, cohort
  churn; ~30 constants without values.
- Never-isolated client with full participation: Reward = nu0 * QS_i -> the reward is whatever QS is.

## Decision proposed to user
Implement FLARE (replay, final protocol, R_rsc = 1, theta sensitivity reported). Do NOT implement TFFL/TAFL as baselines;
explain why in the Baselines subsection with the specific missing definitions, and compare qualitatively.

## FLARE implemented and verified (2026-12-12 ~01:30)
- evaluation/replay_final.py flare_payments; independent check (scratchpad flare_check.py): max diff 1e-11 on real data.
- Fixes after the check: non-strict S >= theta with no epsilon; empty valid set pays nothing; theta from PREVIOUS round's median (public input fixed before submission), same-round in round 1.
- Stated simplifications: R_rsc = 1, all clients in the committee, tau_min reputation exclusion not applied.
- theta sensitivity (clean 26): c=0.001 mean +17.6 worst -9.5 below 2/22 (FairPoC wins 14/26); c=0.01 +16.7/-21.1/2; c=0.1 +3.7/-144.4/4; c=1 -305.6/-1500.5/21. Reported at c=0.001 (most favourable).
- Attacks at c=0.001: gradscale attacker 1.27-1.49x (profitable every run), honest kappa mean 19.7 (FairPoC better 3/4); labelflip 0.78-1.08x, honest 25.7 (FairPoC better 3/4); free-rider 0.00x all 4 (zero update fails theta), honest 24.5 (FairPoC better 3/4).
- Figures: 4 series; FairPoC-max drawn in neutral grey (#7a7974) because 4 hues fail the all-pairs CVD check; blue/orange/aqua validated.
- Paper: FLARE bullet + theta paragraph + TFFL/TAFL not-re-implemented paragraph in Setup; intro contribution 4 lists FLARE; clean and attack subsections updated.

## CFFL implemented and verified (2026-12-12 ~01:15)
- evaluation/baseline_cffl.py loads the AUTHORS' compute_reputations_sinh / compute_reputation_threshold unchanged from third_party/cffl/Federated_Learner.py (official repo, no licence -> git-ignored local copy, SOURCE.txt records URL).
- Independent check (scratchpad cffl_check.py): agrees to 3.4e-6 on all 8 safe_test files. Verdict: faithful with caveats.
- Caveats to state: input is V(w_g + dw_j) = CFFL's theta_u < 1 server-side evaluation without top-k masking/clipping (NOT theta_u = 1, which needs persistent per-client models); score-only replay on FedAvg trajectories; alpha held at 5 (authors' default alpha_decay -> 10 collapses every run, so constant 5 favours CFFL); paper Alg. 1 formula differs from code (we follow code).
- Behaviour: sinh of accumulated reputation is positive feedback -> on 26 clean partitions reputation collapses to ONE client in 12, partial exclusion in 1, all kept in 13. Report as "collapses to a single client in 12 of 26", not "excludes 42%".
- Clean: mean -62.9, worst -565.7, below ceiling 14/22, FairPoC better 22/26. Attacks: gradscale attacker 0.03-0.08x (honest kappa mean -201.4); labelflip 0.18-1.10x; freerider 0.00-4.99x (C10 789: 4.99x as the reputation collapses onto the free-rider whose global-model accuracy is highest).

## Model snapshots for CGSV / GTG-Shapley / ShapFed (2026-12-12 ~01:20)
- run_fixes.py saves, ONLY when outdir basename == "signals_v2", per round: global state_dict fp32 + each client's (local - global) delta fp16 (integer buffers as is) to <outdir>/models_<tag>/rNNN.pt, after attack injection, before aggregation.
- Smoke (FM 2 rounds): 41 MB/round (~2 GB/run FM, ~1.5 GB/run C10, ~70 GB for the 38 v2 runs; 136 GB free at check). Reconstruction check: global + delta model val_acc vs logged val_acc max diff 0.0005 (1 of 2000 samples, fp16 rounding).

## CGSV implemented and verified (2026-12-13 ~09:40)
- Official code third_party/cgsv (main.py, utils.py, arguments.py; MIT; branches main=master). Adapter evaluation/baseline_cgsv.py = line-by-line transcription of main.py 232-267 (the recursion is inline in the training loop, not a function). Cached shares results/signals_v2/cgsv_<tag>.npy (evaluation/run_cgsv_all.py, ~8 s/run).
- Known-answer tests: identical clients -> equal shares; x10 scaling -> max diff 5.8e-6 (fp16); zero update -> floor 0.001.
- Independent re-implementation: max diff 0.0 on models_fashionmnist_seed42_gradscale and models_cifar10_seed789_freerider. alpha = 0.95 as paper and code; Gamma cancels (measured 9.5e-7 / 5e-6). Paper vs code: code clamps rs at 1e-3 and uses FedAvg weights in iteration 0; adapter follows code.
- Payment share = rs (the paper's contribution measure); q/Sum q correlates 0.9999 with rs, optional sensitivity.
- Label to use: "open-loop, score-only replay of CGSV's reputation update on the host protocol's training trajectories (every client restarts from the shared global model; no reward-gradient feedback)". In real CGSV low-reputation agents drift, which would likely concentrate rs further.
- Results (v2, 26 clean): mean -160.5, median -102.5, worst -1062.5, below 16/22, FairPoC fairer 23/26 (C10 -219.7, FM -109.8). rs concentrates: on CIFAR by round 50 five of ten clients at the floor and three hold 97%, honest clients incl. the largest-data one driven to the floor.
- Attacks: gradscale attacker 0.03/0.09/0.67/0.88 (honest kappa -15.8 vs FairPoC +43.3, FairPoC better 3/4); labelflip 0.06/0.22/1.33/0.78 (honest -207.1); freerider 0.01-0.02 (caught; honest -211.6, FairPoC better 4/4).

## ShapFed implemented and verified (2026-12-13 ~10:20)
- Official code third_party/shapfed/main_cifar10.py (Apache-2.0). Adapter evaluation/baseline_shapfed.py transcribes compute_cssv_cifar + round loop (aggregation == 2). Independent re-implementation: max diff 1.4e-7 (FM gradscale), 3.1e-6 (C10 none).
- Released code evaluates only the grand coalition (combinations(range(n), n)) = class-wise cosine to the weighted aggregate on the last layer; the paper (Sec. 4.1, Eq. 5) also uses this cosine as its CSSV approximation (citing CGSV). Describe as "class-wise cosine approximation of class-specific Shapley values", never exact Shapley.
- PRIMARY payment = paper Eq. (6): gamma = (1 + sv)/2, normalised, fed back as next weights (shapfed_<tag>.npy). Code-exact sv/sum(sv) breaks on CIFAR-10 (sum swings around 0 from round 15, weights to -23.5): kept only as sensitivity (shapfedcode_<tag>.npy; first cache renamed, not deleted).
- Results, paper variant (v2, 26 clean): mean +20.3, worst -115.5, below 2/22, FairPoC fairer 13/26 -> CLOSEST COMPETITOR ON MEAN FAIRNESS. Attacks: gradscale attacker 1.04-1.50x (profitable every run; unnormalised aggregate lets the scaled update dominate), honest +3.7 vs FairPoC +43.3; labelflip 0.61-1.08x, honest +30.9 vs +43.9; freerider 0.81-0.92x (free-rider paid ~ an equal share), honest +30.3 vs +41.3.
- Code variant: mean -223.9, gradscale attacker up to 4.88x.

## GTG-Shapley implemented and verified (2026-12-13 ~10:00)
- Code chain: liuzelei13/GTG-Shapley -> cyyever/distributed_learning_simulator (ShapleyValueAlgorithm: subset metric = accuracy of the FedAVG data-size-weighted aggregate) -> cyy_torch_algorithm GTGShapleyValue (third_party/gtg). Adapter evaluation/baseline_gtg.py; workers evaluation/run_gtg_all.py (2 in parallel), caches gtg_/gtgsv_/gtgevals_<tag>.npy.
- Independent check: transcription exact (verbatim port incl. best_S: max diff 0.0 over 12 runs; best_S was never the full set). Exact-Shapley test (1024 subsets) on FM 42 rounds 2/10/30, 2 seeds: max abs error 4.8-9.3% of value scale, Spearman 0.927-0.988; clipped payment shares noisy in late rounds (L1 ~0.2) because many values are near 0. GTG evaluated 780-956 of 1023 subsets (little saving at n = 10).
- FIX APPLIED (before any result was saved): v(empty) = V(M(t)), the round's starting global model (paper Alg. 1 line 2), not the previous full-set metric (authors' code, equal only under data-weighted FedAVG server). In our runs they differ by mean 0.0167 (16-80x eps) and flip the gain's sign in late rounds. All-clipped rounds now NaN like truncated rounds; truncated rounds excluded from per-round fairness (GTG pays 0).
- Timing: 751 s for one FM run (pre-fix, GPU shared with SLM-MTD trials); relaunched 09:59 detached (PIDs 80460, 75452); expected finish ~15:30-16:30.
- Write-up caveats: payment share = clipped normalised values (our adaptation); truncated rounds excluded and counted; late-round shares noise-limited at 2000-sample validation resolution (eps = 0.001 = 2 samples); FLCE reimplementation differs (no convergence rule, eps 1e-6, truncation bug, no normalisation): we follow the authors' code.
- GTG speed (2026-12-13 ~11:15): first relaunch finished no run in 50 min (CIFAR-10 runs evaluation-bound: ~800-1000 subset models per round). Subset rebuild optimised (one tensordot per tensor). fp16+channels_last would be 3x faster but changed accuracy on 36/160 models by up to 0.0015 (> eps = 0.001), so fp32 KEPT for faithfulness; only cudnn.benchmark added (identical predictions). ~54 s/round on CIFAR-10 -> ~45 min/run; FM ~12 min/run; GPU-bound. Expected finish ~03:00-05:00 on 2026-12-14.

## GTG-Shapley COMPLETE (all 38 runs, finished overnight 2026-12-14)
- Clean (26): mean -401.0, median -226.6, worst -1635.9 (C10 1111), best +16.7 (C10 123), below equal payment 21/22; FairPoC fairer 25/26 (only loss C10 123, 13.7 vs 16.7). Rounds without allocation per run: mean 1.8, max 6. Subset evaluations per round: mean 843 (of 1023 possible).
- Free-rider (4 runs): GTG pays 5.29x (C10 42), 2.36x (C10 789), 3.63x (FM 42), 1.25x (FM 789) -> overpays a zero-update client in 4/4; FairPoC 0.00x in 4/4.
- Gradient scaling (4): GTG 0.00x in 4/4 (FairPoC 0.59-0.79x).
- Label flipping (4): GTG 0.00x (C10 42), 0.98x (C10 789), 1.16x (FM 42), 0.04x (FM 789) -> detected in 2 of 4 (FairPoC 0.89-1.08x).
- Honest-client fairness under attack: FairPoC better in 12/12 runs (GTG -77 to -664; FairPoC -3.8 to +70.8).
- Cost: mean 5785 s per CIFAR-10 run, 1709 s per FashionMNIST run (two workers sharing one GPU, fp32), vs seconds for FairPoC scoring.
- Paper wording: "no rule detected label flipping" must become "only GTG-Shapley detected label flipping, in two of four runs, at the cost of fairness to honest clients".

## !!! PoCL baseline is NOT the published PoCL (found 2026-12-14 ~10:30)
- Source: arXiv 2407.13018v2 = IEEE Blockchain 2024, DOI 10.1109/blockchain62396.2024.00055 (no journal version).
- Published PoCL: miners predict on test records; other miners vote by ranking predictions most to least accurate (Sec. III-C); top K by votes win (K = 5 of 10 in their experiments, Sec. III-D); ONLY winners are aggregated and ONLY winners are rewarded, reward proportional to Eq. (1) = layer-averaged mean absolute difference between the winner's local weights and the global weights (Sec. III-F), paid by a smart contract. No outlier filter, no stake, no slashing.
- Ours (baselines/pocl.py, `valscore`, replay "PoCL-nofilter"): payment proportional to validation accuracy for all clients (+ our 2-sigma filter / slash variants). That is an accuracy-proportional rule, NOT PoCL.
- Affects: every "PoCL" number in the paper (abstract 15.7 pts, clean results, held-out live test, live confirmation Table IV, attack results, Table I PoCL row measured cells, 50-client table).
- Replayable faithfully from signals_v2 snapshots: ranking by validation accuracy (vote ranking by prediction accuracy), top-5 winners, reward share proportional to layer-averaged mean |delta| among winners, losers 0.
- Decision needed (user): implement faithful PoCL and relabel the current rule as an accuracy-proportional baseline (recommended).

## TFFL on chain: YES (Table I cell)
- TIFS 20:2868-2882: "we utilize blockchain and smart contracts ..." (abstract p.2868); "Incentive SC: Manages the distribution of rewards and penalties using RewardAllocation() and PenaltyAllocation()" (Sec. III-C p.2871); Solidity on Remix/Hardhat local chain (Sec. VI-A). "Consensus" in the title = Dynamic Reputation Consensus (reputation-weighted committee), not block ordering.

## Contract final (2026-12-14 ~10:30): settle-once + open-round checks added
- FairPoCERC20.sol: mapping settled[round]; currentRound; stake requires round >= currentRound && !settled[round]; submitAndSettle requires !settled[round], sets it, advances currentRound. 13/13 checks PASS (incl. re-settle reverts, staking for settled round reverts). results/gas_final2/gas_final.csv.
- Gas: deploy 2,113,894; settle 10/25/50/100/200 = 450,773 / 826,396 / 1,499,191 / 2,929,708 / 5,786,582 (+3.9% to +10.6% vs scale-invariant version); fit 125,418 + 28,222 n. Paper updated.

## Faithful PoCL implemented, verified and scored (2026-12-14 ~09:50)
- Official code: github.com/tcdt-lab/FL-Validated-Learning (no licence), third_party/pocl (aggregator.py reward Eq. 1, voteAssign.js Borda, miner.py voting on 50 random own test records, app1.js winnerCount = 5). Adapter evaluation/baseline_pocl.py; caches pocltrue_<tag>.npy / pocltruewin_<tag>.npy.
- Independent check: winner sets identical 50/50 rounds in 4 runs, payment shares within 6.2e-9. Caveats: random tie-breaks (official: submission time / JS insertion order; within seed noise); paper text says votes rank by loss, code ranks by accuracy (we follow code); own test split = disjoint 1/n validation shard; score-only replay.
- Results (26 clean): mean -307.9, median -144.3, worst -1482.4, best +29.6, below equal payment 21/22, FairPoC fairer 25/26 (PoCL wins only C10 123). Only the 5 winners are paid each round, so half the clients get 0 every round.
- Attacks: gradscale attacker 0x (4/4, never wins); free-rider 0x (wins ~49/50 rounds but zero weight change -> zero reward); label flip 0 / 1.59 / 1.23 / 1.12x (pays in 3/4); honest fairness FairPoC better 12/12.
- The old accuracy-proportional rule ("PoCL-nofilter"/valscore) is REMOVED from replays and figures (user: replace, don't add). It stays only as the opponent of the two live tests (Sec. VIII-C, VIII-D, Table IV), described in one phrase as an accuracy-proportional rule.
