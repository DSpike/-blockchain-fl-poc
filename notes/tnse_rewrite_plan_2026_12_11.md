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

## 2026-12-14: professor review, M1 done in text, M3 running

M3 live runs launched 12-14 10:12 (`scripts/run_final_attacks.sh 0 2` and `1 2`, 80 runs, logs results/final_attacks_worker{0,1}.log, outputs results/final_attacks/). Analysis and Section VIII text still to do.

M1 measurement (`evaluation/m1_scaling_gain.py`, results/m1_scaling_gain.npy): 4 runs (C10 1011/3333, FM 42/4444) x rounds 5/15/30/50, 80 below-median client-rounds. Scaling to the median raised payment in 57/80, median +1.7%, max +20.9%. By own norm/median: 0.8-1.0 n=47 median +2.3% (44 gain); 0.5-0.8 n=26 -0.3% (12); <0.5 n=7 -9.7% (1). Scaled-model accuracy change: median -0.024, min -0.723.

Own-honest benchmark (attack run vs the same client 0 on the clean run of the same partition, replay_final FairPoC): gradscale 0.89/0.70/0.55/0.65 of own honest payment (C10 42/789, FM 42/789); labelflip 1.00/1.01/1.00/1.01; freerider 0.

M1 text applied to paper_tifs/main.tex:
- Honest utility now sum_t (r_a^H + v - c) (same client's honest payoff); deterrence condition now sufficient K > w(T_s) + c.
- Theorem 9 retitled "Round-Wise Best Responses": (i) zero update slashed any round, unprofitable under Eq. deterrence; (ii) inflation from at/above median not rewarded (median and other scores unchanged) and, with update clipping, does not change the model; (iii) label flip under premise. Explicitly not dominant; "unique NE" and grim-trigger clause removed.
- New Remark rem:uncovered: partial scaling numbers; disguised free-rider gains when c > r^H - r^D (logged 0.59-0.91 of equal share at 0.1 median, slashed 1/8).
- Remark rem:empirical_val now against own honest payment; rem:labelflip_limit merged into it.
- Lemma 1 proof: replaced "||dw_i|| <= ||dw_a^0|| under typical magnitudes" with explicit q_a = max_j||dw_j||/||dw_a^0||, S >= q_a, bound q_a/S.
- Table I: FairPoC "Equilibrium proof" -> approx, note defines the column; "Inflation not rewarded" note now "well beyond the honest range".
- Intro contribution 3 and Related Work closing sentence no longer claim dominance; limitations grim-trigger sentence replaced by Eq. deterrence failure near convergence.
- Supplement Theorem S1 rewritten (Coalition Best Responses): free-riders slashed; scaling members from above median gain nothing; states that scaling coalitions are never slashed (consistent with Table S3).
- M3 part already in text: Eq. eq:aggregate (median-norm update clipping, FLAME cited, nguyen2022flame added to refs.bib, USENIX Sec 2022 pp. 1415-1432 verified); live results pending.

Still to do: M2 trust-model text; M3 analysis + replace coalition subsection/Table S3 with live final-rule runs; Corollary 5 bound.

## 2026-12-14: M2 applied

Contract hardening (blockchain/contracts/FairPoCERC20.sol): `_classifyAndSlash` requires stakes[client] > 0 for every scored address (blocks unstaked, blacklisted, duplicate and aggregator-as-recipient); `stake` requires msg.sender != aggregator. Before this the aggregator could pay any address it listed.
- `evaluation/measure_final_gas2.py` -> results/gas_final3/gas_final.csv: 17/17 PASS (4 new hardening checks). Sweep now uses REAL staked clients (old sweep scored unstaked synthetic addresses, now rejected). deploy 2,226,540; stake median 62,601 (max 77,589, 385 stakes); settle n=10/25/50/100/200 = 281,767 / 609,611 / 1,116,749 / 2,160,600 / 4,248,246; G(n)=78,419+20,844n, R^2=0.99999. Per-client round cost ~83.4k (stake + settle share). Old gas_final/ gas_final2/ untouched.
- Removed the stale overhead percentages (4.6% scale-invariant pass, 3.9-10.6% rules, ERC-20 31.7/43.8/6.2-10.7%): measured on older variants with unstaked synthetic clients, not comparable. Re-measure if a reviewer asks.
- Slither on hardened contract (results/slither_final2/): still 0 high/medium/low, 1 informational solc-version. Supplement adds property 5 "Staked recipients only".
- Text: III-A trust paragraph now states guarantees given submitted scores; aggregator can reallocate the pool and slash by zero score; assumption = aggregator computes scores as specified; what chain adds (escrowed stakes, logged scores, transferable token); token economics two sentences; verification extension (hash commits + QBFT validators recompute in a challenge window) described as NOT implemented. Aggregator-interface paragraph corrected. Corollary 5 -> "Bounded Payout" (supply and recipients bounded, split is not). Related-work "compromised aggregator cannot reverse it" softened. Algorithm 1 step 7 and Fig. 1 now say norm-clipped aggregation (Eq. aggregate). Abstract/conclusion 5.8M -> 4.2M gas.

Remaining for M1-M3: M3 analysis when the 80 live runs finish (~16-20 h from 10:12 12-14), then rewrite the coalition subsection / Table S3 and the attack section with live final-rule numbers (accuracy, attacker earnings, clip vs noclip, noisyfree = disguised free-rider live number).

## 2026-12-14 (late morning): professor's second review, response

Clipping question: CONFIRMED text-ahead-of-code. `ours_final` (simulation/run_comparison.py), which produced Table IV, aggregates RAW updates (weighted_fedavg). Eq. aggregate was added to the paper before any live run used it. Fix: new method `ours_final_clip` in run_comparison.py (identical except `_clipped_fedavg`: params = global + sum w_i min(1, med_K/norm_i) delta_i; float buffers weighted mean; int buffers kept). Smoke test 3 rounds FM 9191: clip 68.9% vs raw 79.4% (slower early). Queue `scripts/run_confirm_clip.sh` -> results/confirm_final_clip/ (8 held-out partitions, same gt and scorer; results/confirm_final untouched), started 10:50. Table IV, abstract "22.0 vs 10.7", conclusion and accuracy claims must be replaced when it finishes (PoCL/AccProp runs reused unchanged).

First M3 result: FM s42 gradscale m=3: fairpoc_clip acc 88.92%, attacker share 0.68; fairpoc_noclip 63.59%, 0.66.

M5/M6 replays (`evaluation/review2_replays.py` -> results/review2_replays.txt):
- Wilcoxon (Holm over 13): vs ShapFed p=0.86 (median diff -2.9), vs FLARE p=0.24 (+12.2): NOT significant. Significant vs PoCL, CGSV, GTG, CFFL, BLADE-FL, FLTrust, Krum (p<=0.0006). FairPoC-max significantly fairer than FairPoC (p=0.010, 5/26).
- DataSize mean -65.4; NormOnly (beta=1, clipped, FairPoC pipeline) -3.5; NormProp (raw norm, TFFL-like) +4.0, n.s. on clean, pays gradscale attacker 2.42-4.18x.
- gamma: 0 -> FairPoC 17.8 best mean (ShapFed 14.5); 0.25 -> 20.4 best; 0.5 -> 23.9; 0.75 -> FLARE 27.2 vs 26.9, NormProp 38.6; 1 -> DataSize 100 by construction, FLARE 9.2 > 6.8.
- Worst kappa across all gamma: FairPoC -2.2; BLADE-FL -12.7; all others <= -49.2. Headline reframed to this (abstract, contribution 3, conclusion, VIII-B, limitations).
Exact Shapley alt-GT (`evaluation/exact_shapley_gt.py` -> results/exact_shapley/, rounds 10/30/50, all 1024 subsets): running. Round 50 is degenerate (v(N)-v(0) = -0.0005 on C10 1011), consistent with the convergence argument; plan: rank agreement of each rule's cumulative payment with summed SV of rounds 10+30+50.

M4: update norm tracks volume: median Spearman with n_i 0.85 (FM) / 0.92 (C10), with H_i 0.57 / 0.55, with gt positive on 26/26 (median 0.70); pooled 0.88 / 0.49. IV-C rewritten (K_i = E ceil(n_i/B) steps), Prop 6 proof fixed (eta K_i, IID-limit sentence), Prop 7 + Cor (decoupling) DELETED (contradicted by data: claimed independence of n_i). Fig S1 (`evaluation/plot_norm_vs_data.py`, figs/fig_norm_vs_data.pdf) in new supplement section.

Contract commitments: submitAndSettle(clients, scoresE4, updateHashes, valSetHash, modelHash, rewardPool, round); ScoreSubmitted carries updateHash; RoundCommitted(round, valSetHash, modelHash); emission in `_commit` helper (stack depth). `evaluation/measure_final_gas3.py` -> results/gas_final4: 20/20 PASS. deploy 2,336,024; stake median 62,579; settle 10/25/50/100/200 = 296,737 / 641,093 / 1,175,695 / 2,274,414 / 4,472,036; G=82,403+21,943n; commitments +5.3%; per client 84.9k; 200 clients 17.0M incl. stakes. Slither (results/slither_final3): 1 informational. Paper: gas table/text/abstract/conclusion (4.5M settle, 17.0M with staking), III-A and III-B text, Algorithm 2 (onlyAggregator, staked check, commit emission), Algorithm 1 call.

Other fixes: Theorem renamed "Round-Wise Unprofitable Deviations" (and supplement S1), not a best response in general; supplement P5 proof added, "five properties"; 8e-9 removed from abstract/contribution/conclusion (replaced by headroom-distribution finding), Sec V verification reframed as identity check; Fraboni AISTATS 2021 added (PMLR 130:1846-1854, verified); "rule deployed before this revision" -> "coupled rule" defined in VIII-B (max-norm score, threshold from round 1, no zero rule, payment withheld from filtered) and replay trajectory rule stated; stake symbol K -> delta in Sec VII; baseline count "nine methods ... FedAVG as reference", TMC-Shapley item removed; training-protocol seed paragraph corrected (seed draws partition); VIII-C seeds 1111-4444 stated; supplement LabelFlip explanation now accuracy-based (attacker ValAcc >= honest mean in 3/4 runs, norm > median in 2/4), matching main Remark.

## 2026-12-14 (evening): clipped held-out, coalition block, exact Shapley written into the paper

Held-out with ours_final_clip (results/confirm_final_clip): kappa clip/noclip/AccProp and acc clip/noclip/AccProp:
C10 9191 +66.4/+63.0/+24.0, 59.5/63.9/62.4; C10 9292 +13.6/+13.1/+10.6, 66.5/69.6/69.1; C10 9393 +13.2/+13.8/+34.8, 64.7/64.0/64.4; C10 9494 +50.3/+50.4/+58.0, 64.2/65.6/64.7; FM 9191 +5.6/+4.7/+8.7, 89.3/90.1/89.9; FM 9292 +14.6/+13.1/-13.5, 88.1/88.4/88.3; FM 9393 +13.0/+12.5/-2.8, 87.3/88.9/88.7; FM 9494 +6.6/+5.7/-34.4, 89.1/90.3/89.7.
Mean kappa +22.9 vs +10.7 (margin 12.2), worst +5.6 vs -34.4, wins 5/8 (same losses) -> same verdict 3/4. Clean accuracy cost of clipping: FM -1.0, C10 -2.1 mean, max -4.4 (C10 9191); below AccProp acc 7/8. Mean acc 76.1 / 77.2 / 77.6 (clip / AccProp / noclip).
Coalition gradscale m=3 x10 (results/final_attacks): acc C10 42/789, FM 42/789: clip 67.3/73.2/88.9/89.4; noclip 21.7/27.1/63.6/68.4; Krum 62.7/72.6/87.1/88.0; FedAVG 25.2/14.1/40.8/52.2. Attacker earnings clip 0.68-0.86, noclip 0.66-0.88, Krum 0, FedAVG 1.
Exact Shapley (`evaluation/score_exact_shapley.py`): round-50 total value negative on 17/26. Rank agreement of cumulative payment with summed SV (r10+30+50): median rho FairPoC 0.62, ShapFed 0.37, FLARE 0.24, PoCL 0.73, GTG 0.70, FairPoC-max 0.70, CFFL 0.68, DataSize 0.18, NormOnly 0.21, NormProp 0.24, Krum -0.38. Holm over 12 (BLADE-FL constant payments excluded): vs ShapFed 0.0023, FLARE 0.00038, PoCL 0.045 (PoCL higher), GTG 0.04 (GTG higher), FairPoC-max 0.006 (max higher), CFFL 0.22, FLTrust 0.22.
Paper: Table IV replaced (clipped rule, No-clip accuracy column), VIII-D text, new coalition subsection with Table tab:coalition_live (old Theoretical Bound subsubsection condensed), supplement S3 discussion pointer, abstract/conclusion/limitations live numbers and clipping trade-off, Shapley sentence in VIII-B. main 20 pages, supplement 4.
Still running: attack queue (single-attacker gradscale, noisyfree, freerider, labelflip; clip vs noclip; Krum; FedAVG).

## 2026-12-14 (night): professor's third pass, items 1-7 applied

1 diversity framing: IV-B now "scale of parameter update tracks mainly data volume and, more weakly, class coverage"; alpha>beta sentence; IV-C title "Gradient Norm as a Contribution Signal"; convergence-stability paragraph ("ordered mainly by data volume", "property of data volume and distribution"); VIII-F "function of data volume and distribution".
2 "2.2%" now "never more than 2.2% of the attainable range below equal payment" (abstract, contribution, conclusion).
3 "on average" added to 1.0-2.1 cost (abstract, VIII coalition "on average and at most 4.4", conclusion).
4 II-C: "and a proof that the named deviations are unprofitable".
5 Algorithm 2 stake(): require msg.sender != aggregator.
6 Supplement: S-I.C and Table S4 caption -> "coupled rule of Section VIII-B"; S-II "future work" sentence replaced by pointer to the 26 re-seeded partitions.
7 Section V last line: "settlement cost of Table gas".
Optional: gamma set {0, 0.25, 0.5, 0.75, 1} named in VIII-B.

Fig. 4 redrawn (`evaluation/plot_stability_v2.py` -> figs/fig_stability.pdf, old PNG untouched), now both datasets. FOUND: the old claim "LOO collapses after round 30" is NOT supported by our own data. results/stability_*alpha01.csv (LOO at rounds 10-50): C10 mean |LOO| 0.019-0.027, ranking stable (consecutive Spearman 0.92-0.98); FM |LOO| ~0.01, ranking unstable (-0.44 to 0.37); norm ranking stable on both (C10 0.98-1.00, FM 0.79-0.96). Text corrected in IV-A (LOO paragraph), IV-C convergence stability, VIII-F, Fig caption; intro "collapse" -> "shrink towards measurement noise [PoShapley]"; related work "avoid that loss of resolution". Prop 6 (theoretical limit) kept.
Build: main 20 pages, supplement 4, clean except the long-standing 6.9pt overfull at the trust paragraph.

## 2026-12-14 (night): figures restyled to Carpe Diem (TNSE 2026) presentation
- Fig. 1 replaced: pictorial architecture + one-round workflow (figs/fig_system.tex standalone TikZ -> fig_system.pdf): aggregator (server icon, off-chain steps 4/5/7), consortium blockchain layer (QBFT validators, FairPoCERC20 box), clients with device + data icons; arrows (1) stake, (2) theta, (3) local training + upload, (6) scores/hashes and rewards/slash. Caption in their enumerated style. Old inline TikZ removed.
- Figs. 2-3 (evaluation/plot_draft_figures.py): sans-serif, bold axis labels, boxed axes + grid, framed legend, subcaptions under panels, rotated value labels (no overlap), clipped values printed in black at floor; short captions.
- Table VI (coalition) -> Fig. coalition_live (evaluation/plot_coalition_live.py): accuracy vs round, mean of seeds 42/789, inset final-accuracy table (their Fig. 13 style).
- Fig. 4 and Fig. S1 restyled to the same sans-serif style.
- Fig. 1 final: draw.io version (paper_tifs/figs/drawio/make_fig_system.py -> fig_system.drawio, editable; exported figs/fig_system_drawio.pdf via draw.io CLI) with clip-art icons (server rack, towers, office building, laptop, workstation, databases, coins, AWS blockchain glyph, Azure file icon). TikZ version figs/fig_system.tex kept but unused.
- 12-14 night: one validated palette for all figures (dataviz validator PASS; contrast WARN covered by axis labels + hatches): FairPoC #2a78d6, FairPoC-max #8fb8ea, PoCL #eb6834, FLARE #1baf7a, ShapFed #8e6bbf, Multi-Krum #c0392b, GTG #b5a642, CFFL/CGSV/FedAVG greys. Fig. 3 fonts 9/8/7 pt, height 7.4in, legend above, no overlapping labels. Fig. 4 Blues ramp. Coalition fig Multi-Krum red.

## 2026-12-14 (late): simulated TNSE review (AE: major revision), no-training items applied
Format: abstract 240 words (was ~400); main 18 pages incl. refs (was 20); supplement 6 pages.
Cuts: Algorithm 1 deleted; Table II -> one sentence; proofs of Props 3-4, Table V (defences), Fig. attack_fair,
Fig. stability, Fig. beta -> supplement (main refs them via xr \externaldocument[S-]{supplement}); VIII-C shortened;
contract-function prose condensed; R3T prose condensed.
M4: Corollary 2 restated (weight independent of S for S >= gbar/||dw_a^0||; ordering above median lost);
Prop 6 'curvature' -> eta K_i ||grad L_i(theta*)||; honest-no-slash now Assumption 2; branch (iii) moved into
Remark rem:uncovered; Section VII renamed 'Deviation Analysis'; delta procedure after (13) (price w(T)+c, stake
returned so it costs liquidity); Assumption 1 MEASURED (evaluation/review3_replays.py): attacker ValAcc below its
clean-run value in 50/50 rounds in all 4 gradscale runs (0.10-0.15 vs 0.18-0.75).
M2 (results/review3_replays.txt): L1(mean share, gt): FairPoC 0.242, ShapFed 0.250, FLARE 0.251 (ties),
FairPoC-max 0.208 (sig. better), equal pay 0.308, PoCL 0.666, GTG 1.015 (Holm p=3e-7). Rank rho with gt: FairPoC
0.68, ShapFed 0.72, FLARE 0.70, PoCL 0.47. Exact Shapley totals vs cumulative ValAcc rho 0.82, vs gt 0.45 -> why PoCL
ranks high. 'fair' qualified as volume/coverage gt. Supplement Table tab:l1.
M7 clip factor c (supplement tab:clipc): c=1.5 mean 31.6 worst +3.5, fairer than c=1 on 22/26, GS earn 0.64-0.89;
c=3 earn up to 1.13. Paper keeps c=1 (live runs used it). DECISION FOR USER: adopt c=1.5? needs held-out live rerun.
M3: recompute cost (evaluation/time_recompute.py, results/recompute_cost/timing.txt): 0.84 s/client FM, 4.1 s
ResNet-8, 4 CPU threads, measured with 2 training workers running; collusion paragraph in III-A.
M6: bonded-stake sentence in gas section; Besu not measured -> limitations. M5 -> limitations + future work.
M8: Code and Data Availability section (released on publication; user to confirm wording).
Minor: 1 (ref -> subsec:coalition), 2 (4.7), 3 (32.6 -> ShapFed 30.9 / FLARE 25.7, fairer than both in 3/4 runs;
old 'all four' was false), 4 (II-A and VI-B LOO wording), 5 (CGSV <= 0.02), 6 (fig order), 7 (S1-S3 Coupled-max /
Coupled-MC; Table S6 deleted; 'deployed rule' -> 'coupled rule'), 8 (\eqref, tau_s), 9, 10.
NOT DONE (needs training): M1 live ShapFed/FLARE/FairPoC-max on 9191-9494 (not implemented live in
run_comparison.py); M5 n=50 final rule; M6 Besu.

## 2026-12-15 Gas remeasured: old figures were under pre-Berlin pricing
- The paper's gas (gas_final4, G(n)=82,403+21,943n, 4.47M @200) came from `ganache-cli` = Ganache CLI v6.12.2
  (ganache-core 2.13.2, 2020, pre-Berlin gas schedule, no EIP-2929 cold-access costs). Reproduced exactly on v6.12.2
  (results/gas_check_ganache612_solc0819: 4,472,000 @200).
- Remeasured on Ganache v7.9.2 (default hardfork Shanghai, verified in its source), solc 0.8.20 matching the pragma,
  optimiser off: results/gas_final5_solc0820. G(n)=80,423+25,574n, 5,196,673 @200 (+16%), all 20 semantic checks PASS.
  Compiler is not the cause: solc 0.8.19 on v7.9.2 gives 5,220,760 (results/gas_check_solc0819_sameNode).
- Commitment overhead recomputed against a no-commitment variant on v7.9.2 (results/gas_final5_nocommit_ref, contract
  copy inside): 4.5% (was 5.3%).
- main.tex updated: abstract 5.2M, gas section (tools named, numbers, slope 25.6k, 91.4k/client, 18.3M with staking,
  bond 26k), Table tab:gas, limitations wording, conclusion. Supplement: new section S-III Experimental Environment,
  Table S6 (tab:env).
- measure_final_gas3.py: SOLC now read from env var (default 0.8.19 unchanged). Use `npx ganache` (v7.9.2), not
  `ganache-cli` (v6.12.2), for any future gas run.

## 2026-12-15 Third (critical) review: M1 and M3 verified
- M3 CONFIRMED: vol_frac sums to 1 (mean 0.100) while entropy mean 0.28-0.46, so at gamma 0.5 entropy is 74-84% of gt
  (balancing gamma 0.76-0.84). Line 1732 "weights volume and diversity equally" is false.
- Rescoring, 26 clean replay partitions (evaluation/review4_gt_balance.py -> results/review4_gt_balance.txt; first
  part of that file is review2 re-running on import). Balanced gt (n/max n or mean-normalised terms, gamma 0.5):
  FairPoC kappa +25.6 mean, worst +0.3/+0.6 (still >= equal payment on all 26); FLARE +28.6-29.8 (tie, Holm p=1);
  FairPoC-max +33 (beats FairPoC, Holm p~0.005-0.02); NormProp (raw-norm proportional, TFFL-like) +48-50, beats
  FairPoC on 20-22/26 (Holm p~0.003) BUT pays the gradscale attacker 2.42-4.18x (review2). ShapFed drops to +18-19.
  => "fairest" claim dies under balanced gt; defensible claim is Pareto: only rule with kappa >= 0 on every partition
  AND attacker < 1 equal share. G_orig reproduces paper (+23.9, L1 0.242).
- M1 CONFIRMED algebraically (s_i >= beta_p = 0.3 >= tau_s * mean(s) for norm >= median). New attack noisemed
  (global model + noise at 1.0 x honest median norm) added to run_final_attacks.py. 2-round smoke: attacker share x n
  1.19 in round 2. Queued: scripts/run_review4.sh (waits for M1-live workers): noisemed fairpoc_clip seeds 42/789 x 2
  datasets -> results/final_attacks_noisemed; then the 8 live FairPoC held-out runs rerun with --dump ->
  results/confirm_final_clip_dump (the originals stored only mean fairness, so cannot be rescored).
- Also verified true: M4 (single-class client gt ~ 0), M8 (2 equal colluders z = 2, filter keeps them), M10 (clients
  do not sign update hashes), M7 (Table S7 rank 0.68 lowest of four; "ordering held" wrong), M9 Table I equilibrium tick.

## 2026-12-15 Proof audit applied (main.tex + supplement.tex)
- Thm 7(ii), Thm S1(ii): "at or above the median" was false for a client whose norm sets the median (scaling moves
  it up, raises g-bar, lowers others' terms). Now "exceeds the norms that set the median"; Remark rem:uncovered
  states the median-setting case. Cor 2 restated (fixed only once the attacker exceeds the median-setting honest
  norms; weight then depends on S only through ValAcc_a) and given a proof.
- Lemma 1: "every practical case" removed; limit holds ValAcc fixed; added a note that Assumption 1 lowers ValAcc_a,
  consistent with FairPoC-max GS earnings 1.33/1.15 (C10) vs 0.80/0.74 (FM) (results/review3_replays.txt l.164).
- Prop 6 rewritten as a real result: stationary point of F, beta-smooth L_i, K_i steps of GD, eta*beta*K_i <= 1/2,
  g_i > 0 => ||dw_i|| -> c_i in [0.35, 1.65] eta K_i g_i (proof via d_k recursion, e^{1/2}-1 < 0.65). LOO claim
  removed from the proposition (it was unproven and contradicted by CIFAR-10).
- Prop 3: "exactly proportional" -> within one unit (floor). Prop 4: balance invariant via _move; proof now counts
  returned stakes. Settlement proofs use the proof environment. Coalition proof 0.3 -> tau_s.
- Table I column "Equilibrium proof" -> "Deviation analysis".
- PENDING: Remark item for the median-norm noise free-rider (M1) after results/final_attacks_noisemed lands.
- main.pdf is now 19 pages (half a column of references over the 18-page limit); to be recovered in the rewrite
  (reviewer suggested moving the R3T section to the supplement).
