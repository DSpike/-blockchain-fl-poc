# Prior-art and correctness check, 2026-11-15

Run at the user's request before reframing the paper around the fragility
findings. Two of the three load-bearing claims did not survive.

---

## 1. The noise-floor result is an artifact of our own threshold. FATAL.

Section VI-E's headline is "tau = 0.01 sits 1.09 standard deviations
inside the signal's own fluctuation band."

**R3T's public implementation ships tau = 0.05.**
(github.com/linhnt31/R3T: server `--threshold` default 0.05, and
`run_seeds.sh` sets THRESHOLD=0.05. The Carpe Diem paper itself gives no
numeric value, only "empirically determined".)

Recounted from our own clean-arm CSVs, rounds > 10, three seeds:

    seed      sd      max|rc|   n>=.01   n>=.05   up>=.05
    42     0.00735    0.0175      11        0        0
    123    0.00859    0.0219      11        0        0
    456    0.01206    0.0296      13        0        0

    mean sd = 0.00933
    tau=0.01 -> 1.07 sd      tau=0.05 -> 5.36 sd
    rounds exceeding tau:  11.7  ->  0.0
    false positives:        0.7  ->  0.0

At their actual threshold the detector has **zero** false positives and
tau sits 5.4 sd clear of the noise. The largest relative change we ever
observed in an attack-free run is 0.0296, well under 0.05.

The finding is true only at a threshold we chose and never justified. Any
reviewer who opens their repo kills it in one minute. It cannot go in the
paper as written.

What might survive, much weaker: a tuning-tension claim, that the
detector is clean at 0.05 but inside its noise band below roughly 0.015,
so sensitivity to genuine small transitions trades against false
positives. That needs a tau sweep and is a minor point, not a headline.

## 2. The manipulation result is unverified at their threshold. NEEDS A RERUN.

The adaptive attacker solved for the minimum scale that keeps each round
above tau = 0.01. At tau = 0.05 it must force a 5x larger relative jump
every round, so the attack is either far more expensive or infeasible.
This **cannot** be recomputed offline, because the attacker's scale
trajectory depends on tau.

Rerun needed: all arms at tau = 0.05, three seeds. ~22 min/seed.
Until that runs we do not know whether the attack survives.

Note also that the repo marks CLP detection "[Optional]" and
`--clp_aware` is off by default, which weakens "load-bearing", though the
paper's contract schedule (h(t_k), Algorithm 1) does depend on it.

## 3. Prior art on the attack exists, and it is close. C3 IS NOT NOVEL.

FLARE, *Sensors* 2026, DOI 10.3390/s26051720, "Federated Learning with
Assured Privacy and Reputation-Driven Incentives for Internet of
Vehicles":

- uses the squared L2 gradient norm as the reward's contribution metric
- **states the attack**: "a malicious client may attempt to inflate its
  contribution metric by scaling its gradient (e.g. g' = alpha g,
  alpha > 1)", and tests alpha = 2
- **defends with a logarithmic reward transform** (reward grows as
  log of the squared norm, so inflation pays sub-linearly) plus
  reputation-based outlier detection on each client's norm history.
  NOTE: an earlier version of this line said "norm bound". That was a
  search-summary artifact, corrected against the PMC full text. FLARE
  bounds the *payout curve*, not the norm, and this matters: a payout
  transform does nothing to a detector that tests a round-over-round
  ratio, because the test sits upstream of payout.
- a public MDPI reviewer report on it makes essentially our critique:
  a client can amplify gradients to inflate rewards while harming
  convergence, and a norm-inflation robustness analysis is missing

So "gradient-magnitude scoring is a manipulable primitive and bounding it
corrects it" is published. C3 as currently worded is not a contribution.

Also adjacent: ACE (USENIX Sec 2024) attacks contribution evaluation
methods generally; DeFL (AAAI 2023) already uses gradient-norm vectors
for joint CLP and malicious-client detection.

## 4. Proposition 1 misstates TFFL's equations. MUST FIX, result survives.

TFFL's actual Eq. 20 and 21 (verified against the PDF, p. 2876):

    psi_i(t) = psi_0 (1 + b_SHSL(t)) ||dM_i||
    tau_i(t) = tau_0 (1 + d_SHSL(t)) ||dM_i||

We printed `psi_0 (1 + gamma_T b_i) ||dM_i||`. Two errors: gamma_T and
beta_T **do not exist** in their paper, and b_SHSL / d_SHSL are
coalition-level weighted averages over propositions (their Eq. 29), not
per-client b_i / d_i.

The result holds and is in fact cleaner: with

    A = psi_0 (1 + b_SHSL) - tau_0 (1 + d_SHSL)

A depends only on coalition-level reputation, so the attacker's own
scaling does not move it, and U_i = s ||dM_i|| A - Cost_i is unbounded in
s whenever A > 0. Fix the equation, drop the invented coefficients, and
drop the caveat about the proposition set being unspecified, since Eq. 29
specifies it.

## Net effect on novelty

- Proposition 1: **survives**, and is the one genuinely novel analytic
  result, but it is now "TFFL omits a bound the literature already
  prescribes" rather than a new attack class.
- Noise floor: **dead** at their real threshold.
- Attack on R3T: **unknown** until the tau = 0.05 rerun.

The reframe proposed on 2026-11-14 (lead with the fragility) is not
viable on the current evidence. Decide after the rerun.

## Resolution: tau = 0.05 three-seed rerun (2026-11-15, 18:41)

Run: `simulation/verify_clp_attack.py --rounds 40 --tau 0.05`, seeds
{42, 123, 456}, with the EPS_OVER knife-edge fix. Raw CSVs in
`results/clp_tau05/`, aggregate in
`results/clp_tau05/clp_tau05_multiseed_summary.csv`.

Post-warmup counts (round 1 excluded; 39 post-warmup rounds):

| arm | CLP rnds | drain | peak scale | acc (%) |
|---|---|---|---|---|
| clean | 0.0 +- 0.0 | 1.000x | 1.0 | 69.68 +- 0.33 |
| fixed | 0.0 +- 0.0 | 1.000x | 2.0 | 73.00 +- 0.65 |
| ramp | 28.7 +- 1.2 | 1.191x | 115 | 9.50 +- 0.32 |
| adaptive | 39.0 +- 0.0 | 1.286x | 12.8 +- 0.2 | 9.93 +- 0.25 |
| adaptive_mc | 0.0 +- 0.0 | 1.000x | 1.0 | 69.75 +- 0.47 |

Noise floor, clean arm, rounds > 10: sd 0.00932 +- 0.00220, so tau sits
at **5.36 sd**; **0 of 30** post-warmup rounds exceed tau in magnitude,
**0** upward crossings. Largest upward excursion with no attacker:
0.0165.

### Consequences for the paper

1. **The noise-floor finding is dead and has been removed** from both
   the contributions list and VI-E. At its own author's threshold the
   detector produces no false positives. This is a better position: the
   attack now defeats a clean detector rather than a mistuned one.
2. **The attack survives and is seed-invariant**: 39 of 39 post-warmup
   rounds in all three seeds, drain identical to three decimals, peak
   scale within 2% across seeds. The earlier "20.3 +- 4.1, seed
   dependent" was the float knife-edge bug, not a property of the
   attack.
3. **Median-clip is a complete defence here**, not a partial one:
   0 rounds, 1.000x drain, accuracy within noise of clean.
4. **New binding limitation**: the attack costs 59.8 accuracy points
   (69.7 -> 9.9), so it is conspicuous. VI-E now states the claim as
   "drainable by an adversary indifferent to detection", not a covert
   attack. This narrows C3 and a reviewer will still push on it.

### Venue constraints confirmed (2026-11-15)

- **8 pages including all references and appendices** (EasyChair CFP
  `easychair.org/cfp/ieeebc27`, verbatim: "Page limits, including all
  references and appendices, are 8 pages for full research and industry
  papers"; 4 for short). The official site
  `icbc2027.ieee-icbc.org/authors/call-papers` returns HTTP 418 to
  automated fetches, so this needs one human eyeball to confirm.
- The paper is currently **9 pages**; page 9 holds refs [26]-[34] only.
  This is now a hard violation, not a preference. See the page-budget
  options in `editorial_review.md`.
- **Double-blind**: required. `main.tex` must ship with `\anontrue`.
- **Deadline: 3 December 2026** per the official site and a ComSoc
  announcement. The EasyChair CFP still shows 16 October 2026, which has
  passed; treat 3 December as correct but verify. That is 18 days out.
