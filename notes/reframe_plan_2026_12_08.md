# Reframe plan for the journal manuscript (2026-12-08)

Nothing in `paper_tifs/main.tex` is rewritten yet beyond two mechanical
fixes. Read section 2 below, say go, and the rest is applied.

## 1. Why

The pre-submission review's M1 is correct and unanswerable by experiment:
FairPoC beats uniform allocation only where uniform allocation is beatable.
The 1600-partition sweep (`notes/headroom_envelope_2026_12_08.md`) turns that
from a weakness into the organising result, because the ceiling is computable
before training and applies to every method in the literature, baselines
included. The reviewer reached the same conclusion unprompted and named the
statistic as the reusable contribution.

## 2. New abstract (draft, for approval)

> Reward allocation in federated learning is usually judged by comparing a
> contribution-scoring rule against equal payment, but whether any rule can
> beat equal payment is a property of the data partition rather than of the
> rule. Where allocation fairness is measured as Jain's index of reward over a
> ground truth built from data volume and class diversity, equal payment
> already attains a ceiling that is computable from the partition alone,
> before any model is trained. This paper presents FairPoC, a
> proof-of-contribution mechanism that scores clients on validation accuracy
> and a median-clipped gradient norm and settles rewards atomically in an
> ERC-20 smart contract that stakes and slashes on chain, together with the
> partition statistic that predicts when such a mechanism can help at all.
> Across 1600 Dirichlet partitions of four datasets, the range available
> above the ceiling falls below 0.05 in 84 to 100 per cent of draws once the
> concentration parameter reaches 0.5, so most published evaluation settings
> cannot separate two scoring rules. Within the range where room exists,
> FairPoC raises accuracy over FedAVG by 3.9 points at 50 clients and 1.9
> points at 10 under severe heterogeneity and captures 68 per cent of the
> attainable fairness range; above that range the gradient-norm signal
> decouples from data volume and the mechanism gives ground to a simpler
> scoring rule, which Corollary 8 predicts. A Nash equilibrium analysis shows
> honest participation to be dominant under stake-and-slash, a lemma
> characterises the self-amplifying failure of max-norm scoring under
> gradient inflation and proves that median-clip normalisation removes it,
> and the same inflation channel is shown to defeat the critical-learning-
> period detector of a published incentive framework at its shipped
> threshold. The contract is plain EVM bytecode over a standard ERC-20 base
> and needs no custom consensus on any EVM-compatible chain.

Changes from the current abstract: the partition statistic moves from
contribution (iii) to the opening; the "highest GT-Fairness at every
$\alpha_D \leq 1.0$" claim is replaced by the range statement and an explicit
concession; the four-item enumeration moves to the introduction, where house
style puts it; the three em dashes and the one emphasis italic are removed.

## 3. New section order

| # | Section | Change |
|---|---|---|
| I | Introduction | lead with the ceiling; numbered contributions keep (i) to (iv) |
| II | Related Work | unchanged, trim to pay for section V |
| III | System Design | unchanged |
| IV | Non-IID-Aware Proof of Contribution | **median-clip becomes the definition**, max-norm demoted to the ablation |
| V | **The Attainable Range of Contribution Scoring** | **new**: ceiling, headroom, the 1600-partition sweep, exact-match validation, CIFAR-100 as the degenerate case |
| VI | Theoretical Analysis | unchanged; Prop. 7 and Cor. 8 reframed as the upper boundary of the range |
| VII | Game-Theoretic Security | unchanged |
| VIII | Experiments | reorganised by headroom, not by alpha (see below) |
| IX | Static Analysis and Invariant Checking | renamed from "Formal Verification" |
| X | Limitations | drop the items section V now answers |
| XI | Conclusion | restate the range, not the win |

Experiments reorganised:

- A. Setup
- B. **Accuracy against FedAVG**, which headroom does not bound: +3.88 pp at
  n=50 and +1.92 pp at n=10, both outside the standard deviations, against
  +0.03 to +0.14 pp in the low-heterogeneity cells
- C. **Fairness within the attainable range**: captured fraction per cell with
  the percentile of each draw
- D. **Where the range ends**: FashionMNIST at alpha=0.1 (headroom 0.351, 70th
  percentile, FairPoC loses 15.4%) and n=50 (headroom 0.657, 51st percentile,
  FairPoC 4.2% against PoCL 39.7%), with beta_p fixed at 0.3 as the cause
- E to I. Adversarial, coalition, R3T, Shapley and beta, blockchain overhead,
  all unchanged

## 4. What the headroom work does and does not answer

| Point | Status |
|---|---|
| M1 win holds in 4 of 8 cells, rest unwinnable | **answered**, and promoted to the lead |
| M2 metric and method share a latent quantity | **largely answered**: accuracy is the orthogonal metric the reviewer asked for, and FairPoC wins it by 3.9 pp at n=50 |
| M6 single partition, thin design | **mostly answered**: 1600 partitions analytically, n=50 included, 3 seeds kept by your decision, partition re-draw now a flag |
| M3 Theorem 9 premises | **half**: false-slash across partitions is now runnable but not run; attacker ValAcc still unmeasured |
| M4 deterrence covers only free-riding | **not addressed**: needs FairPoC + Multi-Krum reported as a primary configuration |
| M5 economic model omits saved compute and model value | **not addressed**: text-only fix |
| M7 non-adaptive threat model | **not addressed**: the three adaptive attacks are the one remaining compute item |

## 5. Journal versus conference differentiation

Checked rather than assumed.

**Shared** (7 artefacts): `tab:cifar10`, `tab:fashionmnist`, `fig:stability`,
`tab:adversarial`, `tab:clp`, `fig:ablation_beta`, `tab:gas`.

**Journal only** (7 artefacts): `tab:positioning`, `tab:shapley`,
`tab:adversarial_fmnist`, `tab:coalition`, `fig:gas`, `tab:per_seed`,
`tab:ablation_full`; plus the entire game-theoretic analysis (threat model,
utility functions, Theorem 9, coalition extension in the appendix), Lemma 1
and Corollary 2, and the Slither and invariant sections.

**Method differs, not only scope.** The conference paper defines GradNorm by
max-norm alone and treats median-clip as the FairPoC-MC variant. The journal
defines both and makes the median-clipped form the method, with Lemma 1 and
Corollary 2 as the reason. So the two papers propose different normalisations.

That is comfortably beyond the usual extension threshold. The practical
constraint is different: the conference paper has **not been submitted**, so
there is nothing to cite as prior work and no venue has claimed the shared
material. Submitting both at once with seven shared artefacts would be a
dual-submission problem. Pick one. If the journal goes first, the conference
version should be withdrawn or cut down to material the journal does not use.
