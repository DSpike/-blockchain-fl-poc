# TNSM preparation: proposed cuts and abstract (2026-12-19)

Status: APPLIED 2026-12-19, after the user chose TNSM. See Section F for the result.

## Result

The paper body ends at 18.2 pages today (19 printed). With the cuts below it ends at 15.7
(16 printed), leaving about 0.3 page for the FedAvg+clip sentences. Measured by building a
scratch copy with short replacement text; no citation is lost and there are no overfull lines.
TNSM: 10 pages free, US$220 per extra page, stated maximum 16 (comsoc.org, checked
2026-12-19). At 16 pages the charge is about US$1,320.

## A. Proposed cuts (pages saved, each measured in sequence)

Moved to the supplement in full:

| Item | Saved | What stays in the paper |
|---|---|---|
| Algorithm 1 (contract pseudocode) | 0.34 | The prose description of the contract functions |
| Proofs of Lemma 1, Corollary 2 | 0.26 (with proof of Prop. 6) | The statements |
| Prop. 6 (norm non-degeneracy), whole subsection | 0.22 | One sentence; its step-size condition is far from met in our runs, and no contribution cites it |
| Baseline implementation details (FLARE threshold, CFFL, PoCL, snapshots) | 0.22 | One sentence; TFFL/TAFL explanation stays |
| Sensitivity to beta_p | 0.18 | Two sentences with the key numbers, including that beta_p was chosen on the evaluation partitions |
| Convergence stability of the norm | 0.12 | One sentence with the correlations |
| Critical-period detector (R3T) subsection | 0.09 | Already in the supplement; the Introduction keeps its mention of R3T |
| Robust aggregation rules as payment rules | 0.06 | One sentence |

Shortened in place:

| Item | Saved | What changes |
|---|---|---|
| Abstract | 0.12 | 296 to under 200 words (Section C) |
| Why existing signals fail (Sec. IV-A) | 0.22 | One paragraph; repeats Related Work |
| Baseline list | 0.21 | Bulleted list becomes one paragraph |
| Attacks and defences (Sec. II-D) | 0.17 | One paragraph, same citations |
| Trust assumptions (Sec. III-A) | 0.14 | Recomputation argument condensed; the missing signatures and challenge stay disclosed |
| Comment on Assumption 1 | 0.08 | Argument cut; the empirical check stays |
| Section roadmap in the Introduction | 0.06 | One sentence on the supplement |

## B. Cuts measured but NOT recommended

Together about 0.4 page. Only the headroom rows are needed, once biographies are counted (Section E).

- Limitations paragraph "does not dominate every baseline" (0.10): an honest concession, and
  the only place that says beta_p was not varied with n.
- Partial-scaling numbers in Remark 2 (0.06): they answer an obvious reviewer question.
- Mixing a rule with equal payment (0.06): answers "why not just mix?".
- Headroom table rows at alpha_D = 1 and 10 (0.06): now recommended, see Section E.
- Gas table rows (0.05), gas price paragraph (0.03), consensus choice (0.00): TNSM readers are
  likely to care about deployment.

## C. Draft abstract (199 words; TNSM allows 75 to 200)

```latex
Federated learning (FL) offered as a service across organisations must
pay each client for what it contributes.
Blockchain-based mechanisms usually let one contribution score decide
both which updates enter the model and who is paid.
Under non-independent and identically distributed (non-IID) data this
coupling withholds payment from honest clients with unusual data,
while scores built on update norms are easy to inflate.
This paper presents FairPoC, which scores updates by validation accuracy
and a median-clipped update norm, applies its outlier filter only to
aggregation, slashes zero updates, and pays every remaining client
through one smart-contract transaction.
We also derive the fairness of equal payment, which shows before
training how much any scoring rule can gain.
Against nine baselines on 26 replayed partitions, FairPoC is the only
rule that stays above equal payment wherever the headroom is appreciable
and pays a gradient-scaling attacker less than an equal share in every
run.
Trained live on eight held-out partitions, it captures $29.6\%$ of the
attainable fairness range against $14.8\%$ to $22.9\%$ for ShapFed,
FLARE and an accuracy-proportional rule, a difference that is not
significant.
Update clipping costs $1.0$ to $2.7$ points of clean accuracy, and
settling a 200-client round costs 5.2M gas.
```

Changes from the current abstract: opens on FL as a service across organisations; drops the
"up to 46 accuracy points" claim, which the FedAvg+clip control credits to the clip and not to
our score; drops the attacker pay range 0.63 to 0.80 (kept in the results and conclusion).

## D. Other changes for TNSM

- Running header: to "IEEE Transactions on Network and Service Management".
- Introduction: light reframing towards service management, not yet drafted.
- References to moved items must point to the supplement, and the supplement needs the
  moved text; its page count will grow from 7.
- CHECKED 2026-12-19 on TNSM's own pages (comsoc.org, policies-guidelines and submit-manuscript):
  the maximum is 16 printed pages, and the count includes title, abstract, figures, tables,
  references, biographies and author pictures. The rules do not mention supplementary material,
  so ask the editorial office whether a supplement is accepted and how it is counted. This
  matters: the plan moves about 1.5 pages there.

## E. Effect of biographies (measured, scratch copy)

| Build | Ends at page |
|---|---|
| Recommended cuts | 15.71 |
| + about 70 words for the control result | 15.78 |
| + two biographies with photos, about 130 words each | 16.12 (17 printed, over the limit) |
| + headroom table rows at alpha_D = 1 and 10 moved to the supplement | 15.99 |

Revised recommendation: also move those headroom rows (the text already says they are 100% for
every dataset) and trim about 0.15 page from the Introduction, for a safety margin.

## F. Result after applying

- main.pdf 16 pages, supplement.pdf 9 pages (was 19 and 7); no errors or undefined references.
- Checked by script: no number and no cited reference was lost between the two documents; moved
  text is verbatim. One typo fixed in the proof of the norm proposition (limit c_i is nu_i).
- Section E was too optimistic. With the real text the paper fills page 16 (ends at 16.0), so
  two biographies do not fit: they need about 0.4 page more. Moving the gas table to the
  supplement saves about 0.15 to 0.25; the text already gives its key numbers.
- Open: ask TNSM whether a supplement is accepted and counted; introduction not yet reframed
  towards service management.

## G. Six review comments applied (2026-12-19)

- Attacker-earnings figure moved to the supplement (now Fig. S2). The paper ends at about 15.7, so two biographies
  with photos, up to about 110 words each, fit in 16 pages. Supplement: 10 pages.
- Table IV note now says the criteria were fixed under an earlier ground truth and six wins was then missed by one.
- Sec. VIII-A: FLTrust trains its reference model on the 2,000 validation samples (confirmed in fl/contribution.py);
  the old sentence said no model did.
- Secs. II-A and II-B no longer imply that the chain removes trust in the aggregator's scores.
- Trade-off figure: GTG-Shapley -348.6 corrected to -338.9. GTG truncates 48 of 1,300 rounds; the paper excludes
  them, whereas review6_clean_locked.py counted them as zero payment. No other rule has such rounds.

## H. Table I redesigned (2026-12-19)

The old layout (F1 to F6 codes, pink group bands, Venue and Year) followed Table I of the R3T paper closely. New layout:
system names with citations, worded column headings, plain group rows, grey FairPoC row, no venue or year (user's
choice). All 84 marks are unchanged, checked by script.
