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
- **defends with a norm bound** plus reputation-based outlier detection
  on each client's norm history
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
