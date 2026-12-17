# FairPoC: status and proposed direction (draft for discussion, 16 December 2026)

## What happened

1. **A simulated critical review found a gap in the threat model.** A free-rider that skips training and submits
   the global model plus random noise scaled to the median honest update norm is never slashed. It earns 1.23 to
   1.31 equal shares, measured live on four partitions (CIFAR-10 and FashionMNIST, seeds 42 and 789). The cause:
   on non-IID data an unchanged global model scores higher validation accuracy than honest local models, and the
   noise saturates the clipped norm term. A second disguised attack, replaying the last global update at median
   norm, earns 1.16 to 1.25 equal shares live on the same four partitions and is never slashed. Neither attack
   contradicts the paper's theorem, which already excludes clients that submit a non-zero update without
   training; they break only the measured example in its remark and any wording that implies free-rider pay is
   bounded.

2. **We tried to fix it by replacing the score, and the fix failed.** Before looking at any result we wrote down
   pass criteria. We then screened three replacement signals (alignment with the validation gradient,
   leave-one-out accuracy and leave-one-out loss) on development partitions. Every candidate was 73 to 137 points
   of fairness (kappa) below the current rule on all four clean runs, and some slashed 2 to 6 honest clients.
   The reason is structural: signals that measure marginal effect on the model do not track the data-based
   ground truth on non-IID data (rank correlation -0.12 to +0.12), whereas the update norm does (0.67) but can be
   faked.

3. **Prior-art check.** Defeating disguised free-riders needs protocol-level audits. That route is already
   covered: Auricchio et al. (DAI 2024) give the game theory (volume-based reward plus probabilistic
   proof-of-training), and OPFL (arXiv 2609.37011) gives the mechanics (deposits, random re-execution audits,
   tolerance to GPU nondeterminism). The alignment signal itself appears in HGS-Shapley (arXiv 2611.40268).

4. **The ground truth was rebalanced.** The old ground truth let entropy supply 76 to 84% of the value at
   gamma = 0.5, so it did not weight volume and diversity equally. It is now 0.5 n_i/max n + 0.5 H_i, fixed
   before any new result was seen.

## The key result: FairPoC is non-dominated

The table below uses the rebalanced ground truth, 26 clean partitions and 4 runs per attack. Attacker pay is the
range over the 4 runs, in equal shares.

| Rule | Clean fairness (kappa) | Gradient scaling | Label flip | Zero-update free-rider |
|---|---|---|---|---|
| NormProp | +49.6 | 2.42 to 4.18 | 0.43 to 1.23 | 0 |
| FairPoC-max | +33.1 | 0.74 to 1.33 | 0.86 to 1.07 | 0 |
| FLARE | +29.8 | 1.28 to 1.49 | 0.78 to 1.08 | 0 |
| **FairPoC** | **+25.7** | **0.59 to 0.79** | 0.89 to 1.08 | **0** |
| ShapFed | +18.3 | 1.04 to 1.50 | 0.61 to 1.08 | 0.81 to 0.92 |

Every rule that is fairer on clean data lets gradient scaling pay. FairPoC is also fairer to honest clients
during the attacks: +35 against +18 to +27 for FLARE.

FairPoC is not the fairest rule on clean data. NormProp and FairPoC-max are significantly fairer (Holm-corrected
p = 0.003 and 0.02), and FLARE is level with it (p = 1). Its distinctive property on clean data is a different
one: across all 26 partitions and every weighting of the ground truth from gamma = 0 to 1, it never fell more than
2.2% below equal payment. The next-best rule, BLADE-FL, fell 21% below; FLARE fell 49% below and NormProp 539%
below.

## Proposal: a method paper with a scoped threat model

- **Claim:** FairPoC is the only rule that is not beaten on clean fairness and attacker pay at the same time, and
  the rule whose worst case across ground-truth weightings is closest to equal payment (-2.2%). The second
  property is empirical; it is the argument for choosing FairPoC when the true value of data is uncertain.
- **Theory already in the paper (unchanged by the new attacks):**
  - Lemma and corollary: under max-norm scoring a gradient-scaling attacker's weight is amplified above a fair
    share; median clipping removes the amplification, so scaling beyond the median changes only the attacker's
    own validation accuracy.
  - Theorem (round-wise unprofitable deviations): a client that submits the global model unchanged is slashed,
    and an above-median client that scales its update is paid no more than if honest. A coalition version is in
    the supplement.
  - Contract properties: reward proportionality, token conservation, bounded payout; and a proposition that the
    update norm stays client-specific at a stationary point.
  - Stated limits: honest play is not a dominant strategy; below-median scaling gains a few per cent (measured);
    label flipping is covered only when it lowers the flipper's validation accuracy, and live it was paid about an
    equal share (0.89 to 1.08), neither rewarded nor penalised.
- **Out of scope, stated with measurements:** free-riders that disguise themselves at honest update magnitude
  (median-norm noise 1.23 to 1.31 equal shares, replay 1.16 to 1.25). The theorem's remark already says such
  clients need a verifiable proof of training; we would add these measurements there and cite the protocol-level
  audit layer (Auricchio et al., OPFL) as complementary to FairPoC.
- **Effort:** about 1 to 2 weeks, with no large reruns. The work is to rescore everything under the rebalanced
  ground truth, rewrite the contributions and threat model, and update the headroom section. One of its claims
  changes: the SVHN partition is no longer uninformative.
- **Venue:** TNSE remains plausible: the paper has the model, theorem and proof structure TNSE papers use, and
  its threat model is broader than that of Carpe Diem (TNSE 2026), which assumes truthful clients. Its formal
  guarantees are weaker than full incentive compatibility, which is the main risk there. TNSM is the fallback,
  with IoTJ and Computer Networks after it.
- **Alternative:** an evaluation paper for TNSM about what contribution-scoring rules can and cannot achieve on
  non-IID data. It would be built on the same results and is lower risk, but makes a smaller contribution.

**Question for you:** should we pursue the scoped method paper, or the evaluation paper, and which venue?
