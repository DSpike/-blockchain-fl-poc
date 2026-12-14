# TNSE rewrite of paper_tifs/main.tex (agreed 2026-12-11)

Decision: rewrite paper_tifs/main.tex IN PLACE for IEEE TNSE (no new manuscript
folder; the TIFS version is commit e07cf37 and stays recoverable from git).
Folder name stays paper_tifs. Style models: notes/carpe_diem_presentation_lessons.md
(figures/tables) and notes/carpe_diem_authoring_lessons.md (prose), plus the
ieee-senior-author house style. British spelling, no em dashes.

Order: front matter + Introduction + method first; results only after the
attack runs are final (free-rider runs finishing 2026-12-12 ~01:00).

## Method as it will be stated

FairPoC = 0.7 ValAcc + 0.3 GradNorm^mc (median-clip), 2-sigma filter decides
AGGREGATION only, every non-slashed client is PAID by its score, slash if
normalised score < 0.3/n.
Note: the TIFS manuscript's Algorithm 1 already pays all non-blacklisted
clients (H_t = not blacklisted) and Fig. 1 says the same. The CODE's deployed
`ours` method paid filtered clients 0. The correction (`ours_pf`) aligns the
code with what the paper already described. Say this in the response letter /
reproducibility notes, not as a new contribution in the paper.

## Evidence ledger: which claim rests on which run (CHECK BEFORE EVERY SENTENCE)

| claim | variant actually run | live or offline replay | status |
|---|---|---|---|
| clean fairness, 26 partitions, mean +18.8 vs PoCL rule +14.4, below ceiling 2 vs 6 | mc+pf | OFFLINE replay of max-norm signal runs | usable with "replayed on logged signals" wording; live mc+pf runs do not exist |
| pre-registered safe test PASS (6/8, +33.0 vs -24.5) | max+pf | live | applies to the max-norm variant only; report as ablation variant or not at all |
| GradScale: attacker 0.60-0.79x, honest fairness > PoCL 3/4 | mc+pf | offline replay of max-norm-aggregated runs | accuracy under attack NOT measured for mc+pf aggregation |
| LabelFlip: honest fairness > PoCL 4/4; no rule detects attacker | mc+pf | offline | usable |
| FreeRider: PoCL pays 1.40x | PoCL rule | offline, 1 run so far | FairPoC 0.00x is a round-1 slashing artefact; NO free-rider robustness claim for FairPoC |
| n=50: FairPoC wins 6 of 8 on fairness, best accuracy | max-norm, filtered paid 0 (deployed `ours`) | live | NOT the method as stated; use only as variant evidence or rerun |
| GradScale accuracy collapse of max-norm (17.8% vs 55.5%) | max-norm | live (adversarial_results.csv) | usable as the motivation for median-clip |
| R3T CLP detector: 39/39 rounds, 1.29x drain; median-clip 0 rounds | -- | live, 3 seeds, tau = 0.05 | usable; attack costs 60 accuracy points, state as detection-indifferent adversary |
| equal-payment ceiling predicted to within 8e-9 in 16 configs | -- | live | usable |
| gas: 200-client round 5.6M gas | -- | measured | usable |

Gap a reviewer will find: the headline method (mc+pf) has no LIVE runs. The
fix is a live mc+pf method in run_comparison.py and a rerun of the clean and
attack cells. NOT queued: user said write-up only on 2026-12-11; raise it
when the results section is drafted.

## Concessions that must appear in the paper
- PoCL wins or ties on CIFAR-10 partitions where its filter is harmless.
- PoCL deters gradient scaling harder (slashes the attacker every run).
- The correction pays attackers the filter catches (0.60x vs 0.09x).
- No rule detects label flipping.
- One offline replay below ceiling (FM 4444, -58.8 for mc+pf; one client with 0.1% of the data).

## Rewrite progress
- 2026-12-11: title, \markboth (TNSE), abstract, keywords, Introduction (Carpe Diem arc: definition -> However -> three obstacles -> one-sentence research question -> approach -> 4 numbered contributions with pointers -> short roadmap) rewritten in place. Compiles clean, 18 pages.
- Removed with the old intro: the commented-out "extension statement" block (it was a disabled comment; still in git at e07cf37).

## To verify before submission (do not drop)
- Does the PoCL paper itself specify an outlier filter whose excluded clients are paid 0, or is that only our implementation (`valscore`)? Intro now says "in our evaluation" to stay accurate. Read pocl2024 and settle the wording.
- Theorem (Nash, honest participation dominant) was derived for the TIFS payment rule. Check its proof still holds when filtered clients are paid by score (pay-filtered); update the theorem's statement if needed.
- Abstract and intro use replay numbers for mc+pf (see evidence ledger); the live mc+pf rerun gap is still open.
- 5 em dashes remain in older sections of main.tex (algorithm comments etc.); remove when those sections are rewritten.

## CRITICAL: free-rider step of the Nash theorem proof is contradicted by our own data (found 2026-12-11 ~23:55)
- paper_tifs/main.tex, proof of Theorem (honest participation dominant), FreeRider case (~line 1428): claims the free-rider's score uses the previous global accuracy, "strictly lower than honest clients' post-training accuracy in all rounds before convergence", hence s_i > s_a and slash fires in round 1.
- Measured (results/attack_signals/signals_fashionmnist_seed42_freerider.csv): free-rider ValAcc vs honest median = 0.585 vs 0.424 (round 2), 0.781 vs 0.520 (round 5), 0.877 vs 0.640 (round 20). Under non-IID data the unchanged global model scores HIGHER on the shared validation set than honest local models.
- Consequence: the proof holds only for a free-rider present from round 1 (random init, ValAcc_0 ~ 1/C). A free-rider that starts later is not slashed by this argument. The theorem as stated ("in all rounds before convergence") is wrong for non-IID data.
- Same reliance in: line ~706 (aggregator cannot reward a zero-gradient client), coalition bound (rho ~ 0.13 "round 1"), Appendix coalition corollary. All are round-1 arguments.
- Options (user decision): (a) restrict the theorem to free-riders active from round 1 and state the late-start case as a limitation; (b) add a mechanism that catches zero-norm updates directly (e.g. slash if raw update norm < epsilon * median), then re-prove; (c) test a late-start free-rider empirically first (user declined the run on 2026-12-11).
- Do not leave the current statement in the submitted paper.

## Zero-update rule check, offline (evaluation/check_zero_norm_rule.py), 2026-12-12 ~00:05
- Rule: slash if raw update norm < eps * round median norm.
- Honest client-rounds below eps over 64 logged runs (610 round-1 + 29,890 later): eps 0.01 -> 0 and 0; eps 0.05 -> 2 and 8; eps 0.10 -> 3 and 116. Smallest honest ratio after round 1: 0.039. Use eps = 0.01: never fires on an honest client in any logged run, so EVERY existing result is unchanged (no rerun needed).
- Late-start free-rider replay (FM 42, C10 42), earnings x fair share, start round 1 / 5 / 10:
  FairPoC without rule 0.00 / 0.85-0.87 / 0.87-0.88; with eps=0.01 rule 0.00 at every start; PoCL 1.40-1.60 / 1.42-1.66 / 1.41-1.69.
- Limit to state: a free-rider that adds random noise of >= 1% of the median norm evades the rule, and median clipping then credits that noise. The adaptive_median / adaptive_graze results (FairPoC 0.65-1.23x) are the evidence for that smarter free-rider.
- Replay caveat: the late-start replay drops rounds < k from a run where the free-rider was present from round 1; aggregation trajectory differs slightly from a true late start.

## Zero-update rule ADOPTED (user: "ok but verify first"), 2026-12-12 ~00:20
- Verified independently by a separate checker writing its own code from raw CSVs (scratchpad verify_zero_rule.py): 0 honest flags at eps 0.005/0.01/0.02 over 64 runs (610 + 29,890 client-rounds); free-rider raw_norm exactly 0 in 50/50 rounds of both runs; late-start replay identical to evaluation/check_zero_norm_rule.py to 3 decimals. Smallest honest ratio 0.035 (C10 2222, round 1); margin ~3.5x; eps 0.05 already gives false slashes.
- Paper edits done: Eq. zero_rule in PoC Score Definition (s_i <- 0 if ||dw_i|| < 0.01 * median), Theorem nash proof FreeRider step re-argued from the rule (any start round T_s, coalition < n/2), aggregator-interface sentence fixed. Compiles, 19 pages.
- STILL TO DO:
  * Code: add the rule to the scoring code (fl/contribution.py or run_comparison.py) AFTER the running 50-client queue finishes (changing it now would alter queued `ours` runs mid-queue).
  * Coalition section (rho ~ 0.13 "round 1") and Appendix coalition corollary still use the round-1 argument; redo with the zero-update rule (m < n/2).
  * Limitations: rule catches literal zero updates only; noise of >= 1% median evades it (adaptive_median/graze results are the evidence); median defeated if >= n/2 zero-update colluders; untested at 50 clients (no per-client logs at n=50); only 2 free-rider runs (seed 42), late-start numbers are counterfactual replays.

## Coalition parts rewritten with the zero-update rule (2026-12-12 ~00:40)
- Theorem proof coalition paragraph, Experiments "Theoretical Bound", Appendix coalition proof, and the old "Slash Threshold is Tight" corollary (now a Remark on eps_0 and tau_s, label kept) all use Eq. zero_rule (m < n/2). rho after the first rounds = 0.78-0.94 (from attacker share 0.08-0.095 in the free-rider replays, rho = 9 s/(1-s)).

## FOUND: honest clients ARE slashed, round 1 only (assumption of Theorem nash violated)
- Logged runs: 4 of 64 runs slash an honest client in round 1 (safe_test C10 2222 client 3; safe_test FM 4444 client 4 = the 0.1%-data client; fixes_filter C10 5055 client 0; fixes_filter FM 6066 client 2). Under mc scoring replay, the only honest client-rounds below 0.3/n are those same 4, all in round 1; none in rounds >= 2.
- Proposed fix (NOT adopted, awaiting user): one-round warm-up, no tau_s slash in round 1 (zero-update rule still active from round 1).
- Clean replay effect (26 partitions): FairPoC mean +18.8 -> +23.8, worst -58.8 -> -0.6, below ceiling 2 -> 1 of 22; PoCL (own spec, round-1 slash) +14.4 / -91.5 / 6 of 22; FairPoC beats PoCL 16/26 either way. Changed cells: C10 2222 +6.0 -> +23.7, FM 4444 -58.8 -> +12.7, C10 5055 +17.1 -> +39.4, FM 6066 +4.0 -> +22.5.

## Warm-up ADOPTED (user: "verify and adopt it"), 2026-12-12 ~00:15
- Independent check (scratchpad verify_warmup.py, own code): FairPoC round-1 slash 18.77 mean / -58.80 worst / 2 of 22 below; warm-up 23.78 / -0.57 / 1 of 22; honest clients blacklisted 4 -> 0 across 64 runs.
- PROTOCOL CHANGE: PoCL now scored with ITS OWN slash rule (val_acc share < 0.3/n, from round 1): mean 8.22, worst -117.84, 9 of 22 below (11 of 26). Earlier 14.4 reused FairPoC's logged slashing; do not use 14.4 again. FairPoC warm-up beats PoCL 17/26 (13/22 with headroom >= .07). PoCL wins: C10 3333, 4444, 6066, 123, 3033, 456; FM 6066, 2024, 456.
- REGRESSION to disclose: C10 789 adaptive_graze attacker, caught by the accidental round-1 slash before, escapes under warm-up and earns 0.754x (< 1). Graze attackers (update ~0.1x median) escape in 6/8 (round-1) and 7/8 (warm-up) graze files anyway.
- Sensitivity: honest round-1 shares 0.020-0.027 vs threshold 0.030; PoCL shares 0.0285-0.0299 near threshold: results sensitive to tau.
- Paper edits: warm-up sentence in PoC Score Definition, Algorithm 1 contract condition (s_i = 0, or t >= 2 and share < tau/n), abstract numbers (23.8 vs 8.2; 1 of 22 vs 9), theorem assumption note, Remark empirical_val, Limitations premise.
- CONTRACT TO DO: FairPoC.sol must slash score==0 in any round and threshold only for round >= 2; currently threshold from round 1 and no zero test. Re-run contract tests + gas after the change.
- FIGURE TO DO: regenerate fig_clean_fairness with warm-up + own-slash protocol (plot_draft_figures.py currently uses logged slashing).

## Results section rebuilt (2026-12-12 ~01:00)
- Removed old "Main Results" (alpha-sweep tables tab:cifar10/tab:fashionmnist of the old coupled max-norm rule; still in git e07cf37) and old 50-client text/table. Kept tab:shapley (moved before TMC-Shapley subsection), convergence stability, live adversarial table (renamed "Live Adversarial Runs"), coalition, CLP detector, beta, Shapley, overhead.
- New: setup metrics (kappa = captured range, attacker earnings e_a), evaluation protocol (replay vs live), VIII-B Fairness on Clean Partitions (fig_clean_fairness), VIII-C Live Verification on Held-Out Partitions (safe test, max-norm + separated payment, PoCL with filter), VIII-D Robustness to Attacks (fig_attacks; gradscale, labelflip, freerider incl. late-start replay, adaptive/stale limits), VIII-E Scaling to 50 Clients (new Table IV, deployed-rule caveat).
- Protocol code: evaluation/replay_final.py (single source); figures from evaluation/plot_draft_figures.py copied to paper_tifs/figs.
- GT-Fairness text fixed: per-round index averaged over rounds (code: run_comparison final_fair = mean(trackers.fairness)), not cumulative.
- Free-rider row has 3 runs; C10 789 freerider still running at 01:00 -> rerun plot_draft_figures.py, recopy figs, update numbers (PoCL 1.60/1.35 "two of the three runs").
- Still to rewrite: Limitations, Conclusion, light Related Work pass; old Live Adversarial Runs text needs a consistency read.
- 2026-12-12 00:15: Limitations and Conclusion rewritten (evidence-base limit first: final rule measured on the logs that shaped it; PoCL fairer on 9/26; adaptive copy 1.21x; theorem premises; off-chain scoring). Setup pointer for CIFAR-100/SVHN now points to Section attainable. 0 em dashes left in main.tex. 20 pages.
- Remaining: (1) C10 789 freerider lands ~00:30 -> rerun plot_draft_figures.py, recopy both PDFs to paper_tifs/figs, update "two of the three runs" sentence; (2) consistency read of "Live Adversarial Runs", coalition table text, CLP, beta, Shapley, overhead subsections; (3) light Related Work pass + capability table row update; (4) page budget check for TNSE.

## Queued 2026-12-12 00:30 (user "ok"): scripts/run_confirm_and_signals_v2.sh, log results/confirm_signals_v2_queue.log
- Waits for "=== all done ===" in results/attack_signals_queue.log (~03:30), then:
  (1) live confirmation, 16 runs: ours_final vs valscore on FM/C10 seeds 9191-9494 (criteria fixed in notes/confirm_final_test_2026_12_12.md; verdict -> results/confirm_final/verdict.txt, "=== confirm verdict ready ===")
  (2) signals v2, 38 runs -> results/signals_v2 (adds cos_mean, fltrust, krum_keep columns): 12 attack cells then 26 clean partitions. "=== signals v2 done ===".
- Code changes: run_fixes.py logs the three baseline signals (smoke-tested 2 rounds FM gradscale: Krum drops attacker, FLTrust sums 1); run_comparison.py new method ours_final (smoke-tested 3 rounds; state reset at round 1 to avoid id() reuse; decision logic unit-tested).
- evaluation/write_gt.py writes partition ground truth without training (verified identical to logged gt for FM 4444).
- Estimated: confirmation ~6 h (done ~09:30), signals v2 ~15 h (done ~Sunday 01:00) if no restart.
- After it: replay BLADE-FL (equal pay among cos 2-sigma kept), FLTrust (trust-proportional), Multi-Krum (equal pay among kept) with replay_final, add to Figs. 2-3, recompute all replay numbers from signals_v2 (new runs, so numbers may shift slightly).

## Intro + Related Work updated (2026-12-12 ~01:40, user request)
- Bib: added (Crossref-verified) liu2022gtg, tastan2024shapfed, chen2024flce, chen2024fdfl, sun2023shapleyfl, liu2024fairfed, bornstein2024fact; lyu2020cffl corrected to LNCS 12500 chapter (DOI 10.1007/978-3-030-63076-8_14). RFFL entry still arXiv (workshop, non-archival) and has the old "TODO verify" comment.
- Related work: GTG-Shapley/ShapleyFL/FairFed/FLCE added to contribution measurement; CGSV description corrected (cosine of normalised gradient to reputation-weighted aggregate, scale-invariant) + ShapFed; TFFL/TAFL "not reproducible, no code"; FDFL; FLARE measured 1.27-1.49x; FACT; NEW paragraph on coupling of exclusion and payment with CFFL collapse 12/26; free-rider paragraph now cites the validation-accuracy weakness (PoCL up to 1.60x) and Eq. zero_rule.
- Intro: FLARE result and accuracy-based free-rider weakness in obstacle 2; zero-update rule in the approach paragraph; contribution 4 lists CFFL.
- Setup: CFFL bullet + adaptation sentence; clean subsection: CFFL sentence. Figures 2-3 do NOT yet show CFFL (to add with the v2 baselines in one rebuild).
- TODO: capability table (tab:positioning) still the old 3 columns x 5 rows; rebuild with verified cells only (memory: Table I audit lesson) once CGSV/GTG/ShapFed are in.

## Positioning table rebuilt (2026-12-12 ~02:00), cell sources
- Old rows FLock / PoShapley-BCFL / Behera / Xu(CGSV): "stable", "on-chain", "NE proof" cells kept as in the previous vetted table.
- CGSV inflation-not-rewarded = check: gradients normalised before scoring (official main.py, notes/baseline_faithfulness).
- CFFL: inflation check(m): gradscale attacker 0.03-0.08x; zero-update caught = x(m): free-rider paid 4.99x on C10 789 (0.46x C10 42); payment separate = x: excluded clients leave R and get nothing (official compute_reputations_sinh); on-chain x (centralised).
- PoCL: inflation check(m) 0.01-0.24x; zero update x(m): 1.35-1.60x in 3/4; payment-separate "--" because the PoCL paper's own filter/payment rule is still unverified; on-chain check (blockchain consensus).
- FLARE: inflation x(m) 1.27-1.49x; zero update check(m) (S >= theta proof fails; 0.00x in 4/4); on-chain check (smart contract, EconChain, Ganache per Sec. 6).
- TFFL: inflation x from Eq. (20) psi proportional to ||dM||; everything else "--" (spec incomplete; on-chain not verified).
- FairPoC: stable check (Fig. stability), inflation check(m) 0.60-0.79x, zero update check(m) 4/4 + any-start replay, separate check (Eq. payment), on-chain check, equilibrium check (Theorem nash, round-1-independent free-rider step).
- RISK to re-check before submission: TFFL on-chain cell left "--" on purpose; PoCL separate-payment cell depends on reading pocl2024.

## Rewrite on the new logs + venue framing (2026-12-13 ~09:30, user "ok")
- ALL replay numbers and Figs. 2, 3 and the beta figure now come from results/signals_v2 (38 runs, one source); evaluation/paper_numbers_v2.py prints every cited number. They reproduce the old-log numbers to within a few tenths (FairPoC 23.9 vs 23.8, PoCL 8.2, FLARE 17.6, CFFL -64.1 vs -62.9).
- Framing per notes/tnse_framing_venue_check_2026_12_13.md: average vs best-performing baseline (FLARE, +6.3 pts; PoCL +15.7), stability stated as "stays within 0.8% of equal payment on every partition" (not "worst case"), concession sentence in results (PoCL fairer on 9/26, mostly C10: C10 mean 25.5 vs 27.9; FM -6.7 vs 20.4).
- New: VIII "Live Confirmation of the Final Rule" + Table (8 held-out partitions, 3 of 4 criteria met, 5/8 wins); Table "Robust Aggregation Rules Used as Payment Rules" (BLADE-FL, FLTrust, Multi-Krum; Krum pays free-rider and label-flipper ~1.25x). \usepackage[table]{xcolor} for the shaded FairPoC row.
- Abstract, contribution 4, limitations (live tests), conclusion updated.
- Still to do: CGSV, GTG-Shapley, ShapFed (snapshots ready for all 38 runs); contract (zero rule + warm-up) and gas; consistency of old subsections (live adversarial table, coalition table, TMC-Shapley table); PoCL payment-rule and TFFL on-chain checks; length (21+ pages).

## Contract updated (2026-12-13 ~12:20, user "ok")
- blockchain/contracts/FairPoCERC20.sol (the contract the paper describes: ERC-20 + scale-invariant slash): slash if score == 0 in any round (zero-update rule, score set to 0 by the aggregator per Eq. zero_rule) OR (roundsSettled > 0 AND share < tau/n) (one-round warm-up); new public counter roundsSettled incremented per settlement. Compiles with solc 0.8.19.
- evaluation/measure_final_gas.py -> results/gas_final/gas_final.csv (results/gas_erc20 untouched). 10/10 checks PASS (warm-up spares low scorer in settlement 1; zero score slashed in settlement 1; low scorer slashed after warm-up; supply invariant; EIP-20).
- Gas: deploy 1,977,923; settle n=10/25/50/100/200 = 422,847 / 798,470 / 1,471,265 / 2,901,782 / 5,758,656 (+3.4% to +3.7% vs scale-invariant version); fit G(n) = 97,492 + 28,222 n, R2 = 0.9998. stake unchanged (code unchanged) 75,743.
- Paper: abstract + conclusion 5.8M gas; gas subsection, Table gas, fit, slope 28.2k, deployment 1.98M (fixed old 1.85M/24.6k inconsistencies); Algorithm 2 shows the zero test and the rounds counter.
- KNOWN MISMATCHES left (pre-existing): paper calls the contract FairPoC.sol but the measured file is FairPoCERC20.sol; Algorithm 2 lists settled[t] / currentRound checks the Solidity code does not implement. Decide: rename/merge contract files or align Algorithm 2 before release.

## Single pass, part 1 (2026-12-14 ~09:30, user "ok")
- Figs. 2-3 now show all incentive rules: FairPoC, FairPoC-max, ShapFed, FLARE, PoCL, CFFL, CGSV, GTG-Shapley (Fig. 2 full width again, one column per method; GTG rounds without allocation excluded from fairness and earnings).
- Text: abstract (nine baselines; +3.6 over best-performing ShapFed; GTG pays free-rider up to 5.29x), contribution 4, setup bullets + adaptation paragraph for CGSV/ShapFed/GTG, clean results (ShapFed closest; CGSV/GTG concentrate payment; GTG cost 843 subset evals/round, ~97 min per CIFAR-10 run), attacks (ShapFed gradscale 1.04-1.50x; PoCL + GTG pay scaled attacker 0; only GTG detects label flipping in 2/4; GTG overpays free-rider 1.25-5.29x in 4/4, explanation stated as "likely cause"; CGSV pays free-rider 0), limitations and conclusion updated; Table I rows ShapFed and GTG-Shapley (measured cells).
- Removed: TMC-Shapley subsection + Table (superseded by GTG-Shapley; still in git e07cf37); motivation sentence re-pointed. 22 pages.
- NEXT (needs care): "Live Adversarial Runs" (old-rule live table, tab:adversarial referenced 5x in the theorem remarks and limitations) and the coalition empirical table (tab:coalition, old rule) -> rewrite the theorem remarks to cite Fig. 3 / Table V and move both old tables to a supplementary file; then contract name / Algorithm 2 checks, Table I PoCL/TFFL checks, length.

## Single pass, part 2 (2026-12-14 ~10:00)
- Theory section re-pointed from the old live table to Section VIII-E (attacks): net-gain/attacks references; LabelFlip branch bound now uses s_min = 0.48 (smallest mean honest score in the v2 label-flip runs) and states the PREMISE IS NOT MET in our runs (attacker scores 0.42-0.74 vs honest 0.48-0.72; earnings 0.89-1.08x); Remark empirical_val and Remark labelflip_limit rewritten (agree for free-rider and gradient scaling; label flip over-reward up to 1.08x; only GTG-Shapley detects it, 2/4, at a large fairness cost). The theorem statement is conditional and unchanged.
- MOVED (not deleted) to paper_tifs/supplement.tex (new; xr cross-references to main.aux; Tables S1-S3): "Live Adversarial Runs" (old-rule live single-attacker tables, CIFAR-10 + FashionMNIST) and the coalition empirical results (old-rule coalition table). Coalition theory stays in main; main now points to the supplement. Supplement opens with a paragraph saying these runs use the rule deployed before the revision.
- main.pdf 21 pages, supplement.pdf 2 pages; both compile clean (build main first, then supplement).
- NEXT: contract file name + Algorithm 2 settled/currentRound checks; Table I checks (PoCL payment rule, TFFL on-chain); length (21 pages).

## PoCL replaced by the faithful PoCL throughout (2026-12-14 ~10:20, user: replace, don't rename)
- Replays/figures: PoCL = evaluation/baseline_pocl.py (official-code PoCL: top-5 Borda winners, paid by mean |weight change|, losers 0). Clean mean -307.9, below 21/22, FairPoC fairer 25/26; gradscale 0x; free-rider 0x (aggregated ~49/50 rounds); label flip up to 1.59x (3/4 > 1).
- The old accuracy-proportional rule remains ONLY as the opponent of the two live tests, named once as "AccProp" (Sec. VIII-C held-out test, VIII-D confirmation, Table IV). Abstract/conclusion say "an accuracy-proportional rule".
- Removed claims that were about the old rule (PoCL fairer on 9/26, CIFAR-10 25.5 vs 27.9, FM -6.7, slashing explanation, late-start PoCL 1.29-1.69, adaptive 15/20 up to 1.37, honest-fairness 37.3 vs 43.3). Abstract contrast now ShapFed (closest, -115.5 on one partition); conclusion free-rider contrast now GTG-Shapley (up to 5.29x).
- Table I: PoCL row zero-update caught = check(m) (zero weight change -> zero reward), payment separate = x (losers paid nothing); TFFL on-chain = check.
- MOVED to supplement.tex: 50-client subsection + table (old rule vs AccProp) and the old per-seed appendix (relabelled AccProp). Main 20 pages, supplement 3 pages; both compile clean.
- Related work PoCL description corrected (collaborative training replaces PoW; top-voted miners aggregated and paid by weight change).

## Remaining items done (2026-12-14 ~10:45)
- Contract name in the paper: FairPoC.sol -> FairPoCERC20.sol (15 places; matches the measured file).
- Density: moved Section IX (contract static analysis + invariant proofs) and Appendix A (coalition proof, Theorem coalition) to supplement.tex; main points to the supplement. Main 19 pages, supplement 4 pages (theorem environments added; numbering S1...).
- Slither rerun on the FINAL contract (results/slither_final/): 0 high/medium/low, 1 informational (solc-version 0.8.20 known issues, not used). Supplement text updated (the old text described the pre-2026-12-08 threshold fix). Security properties P1-P4 unaffected by the new rules.
