# Citation verification, conference paper (2026-12-03)

Triggered by catching an invented claim in the Introduction ("In each case
the enforcement is sound and the measurement is not"), which had no support
and contradicted §II-B. That prompted an audit of every sentence making an
absolute or evaluative claim about a cited work. PDFs read from
`Documents\PhD\BlockFed\` and `Documents\FL\CL Selection\`.

## Verified against the source PDF

**`ziaeinejad2026context`** (Ziaeinejad and Samet, *Information Fusion* 136:104446)
Paper claims: incentive design is placed first among FL's unresolved problems,
and is described as a foundational requirement for FL at scale that must
jointly address client heterogeneity, contribution quality and fairness.
Their text, Section 6 "Gaps and open problems in federated learning":

> "This makes the design of incentive mechanisms a foundational requirement
> for FL to function at scale. Crafting such mechanisms remains a practical
> challenge in FL and requires consideration of client heterogeneity,
> contribution quality, and fairness [51,65]."

Supported almost verbatim. "Placed first" holds positionally: it is the
opening gap of Section 6 and the first item in that section's own recap
("These include encouraging real-world client participation, handling
dynamic environments, improving privacy and security, ..."). Note they write
"A major challenge", not "the foremost", so the claim is sound as ordering
and should not be escalated to a ranking of importance. Changed "Recent
surveys place" to "A recent survey places", since one survey is cited.

**`gtgshapley2022`** (Liu, Chen, Yu, Liu, Cui, ACM TIST 13(4), Article 60, May 2022)
Paper claims: GTG-Shapley returns zero for every participant in any round
whose total marginal gain falls below a threshold. Their text, describing
between-round truncation:

> "It performs between-round truncation first. If the marginal gain of the
> t-th round |v_N - v_0| is not larger than a predefined threshold eps_b, the
> entire round t is ignored and GTG-Shapley returns 0 for every participant.
> Otherwise, GTG-Shapley estimates the t-th round's SVs."

Verified verbatim. Only nuance: they write "not larger than" (<=) where the
paper says "falls below" (<), which differs only at the boundary.
Bibliography corrected: the entry said pp. 1--21; it is Article 60, so
pages are now 60:1--60:21.

**`geimer2025volatility`** (Geimer, Fiz, State, IJCNN 2025,
DOI 10.1109/IJCNN64981.2025.11228157, also arXiv:2405.08044)
Paper claims: Shapley allocations are unstable across aggregation rules.
Their abstract:

> "We provide an extensive analysis of the discrepancies of Shapley values
> across a set of aggregation strategies and examine them on an overall and
> a per-client level. We show that, between different aggregation
> techniques, Shapley values lead to unstable reward allocations among
> participants."

Verified verbatim. The paper is published, not a preprint; the bib entry's
arXiv note is kept for open access but the venue is IJCNN 2025.

**`he2026blockflmd2c`** (He, *Discover Computing* 29:383)
Paper claims: uses a dispersion measure, the Gini coefficient of payouts;
and evaluates a larger federation. Confirmed: their fairness metric is the
"Gini coefficient of incentive distribution", with "smaller coefficient
indicates better fairness of incentive distribution", and they report
results on 500 nodes. The paper's critique, that such a measure is
minimised by paying every client equally, is correct against their own
definition, since Gini is zero at perfect equality.

**`fragility2025contrib`** (Pejo, Frank, Varga, Veliczky, Biczok, arXiv:2509.19921)
Used for "manipulating a contribution metric to inflate one's own share is
an established attack class". Supported: they implement "Self Improvement"
(raise the attacker's own score) and "Targeted Decrease" attacks. They do
**not** support any claim separating measurement from enforcement: the paper
studies only the scoring stage, has no reward-distribution component, and
never asserts the enforcement side is robust. Two arXiv versions carry
different titles ("Contribution Score Computation" in v1 and the v2
listing, "Contribution Evaluation" in the v2 full text) and four versus five
authors; the bib entry matches the arXiv listing page.

**`rashid2025tffl`** (TFFL, IEEE TIFS 2025) Equations 20, 21 and 29 were
verified against the PDF p. 2876 and an earlier misstatement corrected; see
`notes/prior_art_check_2026_11_15.md` section 4. Six Solidity contracts and
the Nash/Pareto/core guarantees are confirmed in the reference memory from
the supplied PDF.

**`chai2026flare`** (FLARE, *Sensors* 2026) The logarithmic reward transform
("inflating by s adds only log s") was corrected against the PMC full text;
see `notes/prior_art_check_2026_11_15.md`.

**TFFL Algorithm 1 line numbers** (checked 2026-12-03 against
`refs/Trustworthy_and_Fair_Federated_Learning_via_Reputation-Based_Consensus_and_Adaptive_Incentives.pdf`). Paper claims the
KL-divergence and Mahalanobis screen sits at lines 22--23 and fires only
after a reputation-drop test. Their Algorithm 1 reads:

> 20: if |theta^t_ij - theta^(t-1)_ij| / |theta^(t-1)_ij| >= delta_drop
>     or ... >= delta_rel then
> 21:     Flag client j:
> 22:     Compute divergence of Delta M_i using KL divergence.
> 23:     Validate Delta M_i against peer updates using Mahalanobis...

Confirmed. One correction applied: the paper said the client is
"flagged at line 20"; line 20 is the trigger and line 21 is the flag,
so the sentence now reads "only once the reputation-drop test at
line~20 has flagged the client".

## Not checked against a source

- `behera2021federated`: characterised as encoding FL incentivisation rules
  on Ethereum from a scalar contribution derived from weight updates. Low
  risk, matches the title and abstract, but not read.
- `ace2024attack`: co-cited with Pejo for the attack-class framing, which
  Pejo alone already supports.

## Numerical claims checked against result files

| claim | source | verdict |
|---|---|---|
| GradNorm tracks gt at r ~ 0.85 | `results/stability_alpha01.csv` | 0.854 |
| LOO tracks gt at r ~ 0.70 | same | 0.711 |
| GradNorm rho 0.70--0.83 | same | 0.697--0.830 |
| LOO rho 0.38--0.64 | same | 0.377--0.636 |
| gradient norms bounded away from zero | same | min 0.19 over all rounds and clients |
| norms remain client-ordered | same | rank corr 0.966 vs round 1, no client moves more than 2 of 10 places |
| gamma sweep, ranking holds for gamma <= 0.75 | `results/m3_ablation/gamma_sensitivity.csv` | holds, 3 seeds, all four alpha |
| FedAVG 0.256 and FairPoC 0.285 at gamma = 1 | same | exact |
| best accuracy in 5 of 8, best GT-Fairness in 4 of 8 | Tables I and II | exact |

**Corrected:** §VI-B said the three accuracy margins were "an order of
magnitude below the seed-to-seed standard deviation". Each margin is 0.1
points against standard deviations of 0.3, 0.1 and 0.5, giving ratios of
0.33, 1.00 and 0.20. One margin equals the deviation. This contradicted both
the abstract and the table note. Now "No margin exceeds one seed-to-seed
standard deviation".

Careful with `results/m3_ablation_smoke/` versus `results/m3_ablation/`: the
smoke directory holds a single-seed run of the same sweep and reports
different values. The paper uses `m3_ablation`, which is the three-seed run.
