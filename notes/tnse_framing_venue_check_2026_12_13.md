# TNSE framing venue check: how FL incentive / contribution / fairness papers state results (2026-12-13)

Purpose: collect wording, not judge science. Question: is leading with (a) highest average, (b) best worst-case relative to baselines, and (c) one explicit concession sentence consistent with accepted IEEE TNSE papers in this area?

Method: Crossref search with `filter=issn:2327-4697,from-pub-date:2023-01-01`; every DOI below was resolved on Crossref and returned container-title "IEEE Transactions on Network Science and Engineering" (ISSN 2327-4697). Crossref carries no abstracts for these items, so abstracts were taken from OpenAlex (`abstract_inverted_index`, which reproduces the publisher abstract). Open full text was found for only three papers (Semantic Scholar externalIds, arXiv, institutional repositories); the rest are paywalled and only the abstract was read. Carpe Diem prose was already studied in `carpe_diem_authoring_lessons.md`; this note reuses those page-cited quotes and adds only the abstract.

Verification legend: [FT] full text read; [FT-pre] full text read from a pre-publication version (wording may differ in the final IEEE version); [ABS] abstract only.

## 1. Papers (all verified TNSE on Crossref)

| # | Short name | Title (abridged) | Vol/pages, year | DOI | Text read |
|---|---|---|---|---|---|
| 1 | Carpe Diem (R3T) | Critical Learning Period-Aware Contract-Based Incentives for FL | 13, 10863-10881, 2026 | 10.1109/TNSE.2026.3717827 | [FT] local PDF |
| 2 | FAMuS | Fairness-Aware Multi-Server FL Task Delegation Over Wireless Networks | 12(2), 684-697, 2025 | 10.1109/TNSE.2024.3508594 | [FT-pre] arXiv 2403.09153v1; published abstract identical |
| 3 | ZK-RBFL | Security and Verifiability in FL: A Zero-Knowledge Reputation-Based Blockchain Framework | 13, 8005-8022, 2026 | 10.1109/TNSE.2026.3676154 | [FT-pre] City St George's repository, "PreAccepted" PDF |
| 4 | RABORN | Incentive Mechanism Design for Multi-Round FL With a Single Budget | 12(1), 198-209, 2025 | 10.1109/TNSE.2024.3488719 | [ABS] |
| 5 | SFARL | Toward Sustainable FL: A Learning Incentive Framework Balancing Energy Limits and Fairness | 13, 11700-11718, 2026 | 10.1109/TNSE.2026.3729295 | [ABS] |
| 6 | FedSSV | Client Contribution for Secure FL Aggregation Using Scaled Shapley Values | 13, 7737-7754, 2026 | 10.1109/TNSE.2026.3674950 | [ABS] (CC BY on IEEE, but PDF fetch blocked) |
| 7 | HadAGG | "Malicious or Benign?": Enhancing the Contribution of Model Updates in Byzantine-Robust Heterogeneous FL | 13, 6027-6040, 2026 | 10.1109/TNSE.2026.3654756 | [ABS] |
| 8 | Bayesian BFL | Bayesian Game-Driven Incentive Mechanism for Blockchain-Enabled Secure FL in 6G | 11(5), 4951-4964, 2024 | 10.1109/TNSE.2024.3405070 | [ABS] |
| 9 | Poisson Web3 | A Poisson Game-Based Incentive Mechanism for FL in Web 3.0 | 11(6), 5576-5588, 2024 | 10.1109/TNSE.2024.3450932 | [ABS] |
| 10 | Random selection | Incentive Mechanism for FL With Random Client Selection | 11(2), 1922-1933, 2024 | 10.1109/TNSE.2023.3334476 | [ABS] |
| 11 | FL marketplace | Designing FL Marketplaces: Incentives, Network Dynamics, and Decentralized Learning | 13, 8911-8928, 2026 | 10.1109/TNSE.2026.3682956 | [ABS] |

## 2. Headline gains in the abstract (Q1)

Three styles dominate.

Style A: per-dataset percentages or "up to" maxima.
- RABORN: "on MNIST, Fashion-MNIST, and CIFAR-10, RABORN achieves final accuracies that are respectively 2.94%, 5.94%, and 21.75% higher than baselines." (#4)
- RABORN: "RABORN reduces communication rounds by over 33%, 45%, and 74% compared to baselines" (#4)
- Carpe Diem: "Our proof-of-concept results demonstrate up to a 47.6% reduction in the total number of clients and up to a 300% improvement in convergence speed while achieving competitive test accuracy." (#1)

Style B: average gain over the strongest baseline (closest to the authors' option (a)).
- FAMuS: "it achieves 6.91% higher test accuracy, 27.34% lower cost, and 0.63% higher fairness on average than the best-performing baseline." (#2)

Style C: ranking or qualitative claims with no number.
- SFARL: "SFARL consistently achieves top-tier accuracy on MNIST, Fashion-MNIST, CIFAR-10, and CIFAR-100, while preserving the largest number of surviving clients and the lowest fairness metric among the compared methods." (#5)
- HadAGG: "HadAGG outperforms existing state-of-the-art (SOTA) Byzantine-robust aggregation methods under different attack scenarios." (#7)
- Carpe Diem: "R3T mitigates information asymmetry, increases cloud utility, and yields superior economic efficiency compared to conventional incentive mechanisms." (#1)
- Random selection: "Our simulation results verify the analysis and demonstrate the effectiveness of the proposed mechanism." (#10)
- Poisson Web3: "our incentive mechanism is feasible in blockchain with efficiency, robustness, and low overhead." (#9)
- FL marketplace: "showcasing improved global model accuracy, and equitable participation." (#11)

Observation: "best-performing baseline" as the comparator (FAMuS) is the strongest and cleanest average framing in the set; most others compare against "baselines" collectively.

## 3. Worst-case / robustness / coverage framing (Q2)

No paper in the set uses the words "worst case", "max-min", "lower bound" or "never worse than baseline" for an empirical result. (Carpe Diem uses "worst-case complexity" only for the algorithm, p9.) Robustness is framed in four looser ways:

- Coverage over all conditions: "In terms of both test accuracy and fairness, it can be observed that FAMuS outperforms all the baselines under all experiment conditions." (#2, results, [FT-pre])
- Consistency of rank: "in S2, FAMuS consistently achieves top2 ranks in terms of WMSFLN cost across the MNIST and CIFAR-10 datasets." (#2, results, [FT-pre]); "consistently achieves top-tier accuracy" (#5, abstract)
- Stability under stress, with baselines degrading: "FedSSV maintains stable prediction accuracy under both IID and non-IID data settings." and "it achieves 90% accuracy on Fashion MNIST (FMNIST) and 65% on CIFAR-10 under scaling attacks with 20% malicious clients, while baseline methods experience significant drops." (#6, abstract)
- "Even with" adversaries: "our proposed schemes can obtain high-precision models even with malicious clients" (#8, abstract)

The theoretical guarantees that are stated as guarantees are mechanism properties, not empirical worst cases: "The theoretical analysis demonstrates that SFARL upholds incentive compatibility, individual rationality, and fairness." (#5)

Implication: a worst-case statement relative to baselines is not unusual in spirit (coverage and consistency claims are accepted), but the explicit "worst-case" vocabulary is not seen in this TNSE sample. It reads as more rigorous than the norm, so it must be defined precisely (worst case over which settings, against which baseline).

## 4. Concessions where a baseline wins (Q3)

Concessions appear in the results body, not in the abstract. In the abstract the softening is lexical ("competitive", "top-tier").

- Carpe Diem, named winner on its axis: "The linear pricing method exhibits the lowest cloud utility but the highest client utility due to its fixed price per unit of client effort." (#1, p15)
- Carpe Diem, subordinate-clause concession: "although R3T exhibits slight accuracy fluctuations after CLPs, the overall test accuracy remains stable" (#1, p16)
- Carpe Diem, abstract hedge: "while achieving competitive test accuracy" (#1, abstract)
- FAMuS, gap shrinks / no visible difference: "However, the reduction of the time-averaged WMSFLN cost for FAMuS is slight compared to other approaches." and "it is difficult to distinguish the curves for FAMuS (V = 0.1, 50), NCF, and Random." (#2, results, [FT-pre])
- FAMuS, concession by rank plus cause for the baseline's win: "FAMuS consistently achieves top2 ranks" and "the best-performing baseline, NCF, which prioritizes minimizing cost with no regard to fairness." (#2, [FT-pre])
- ZK-RBFL, concession then reframe: "Mathivanan et al. (2024) [115] and Rasool et al. (2022) [116] reported comparatively higher accuracy than our approach; however, their methods rely solely on centralized learning, offering no privacy or security guarantees." (#3, [FT-pre])
- ZK-RBFL: "the accuracy is slightly lower compared to state-of-the-art architectures. Nevertheless, the proposed framework offers a favorable trade-off" (#3, [FT-pre])
- ZK-RBFL, limitation in conclusion: "While this work focuses on homogeneous data settings, future work will explore extending the proposed ZK-RBFL framework to heterogeneous data environments." (#3, [FT-pre])

Pattern: concede -> name the baseline -> give the reason it wins (its design objective) -> reframe on the axis the paper targets.

## 5. Variance and confidence intervals (Q4)

- None of the three full texts reports standard deviations, confidence intervals or error bars for results. Carpe Diem: no "standard deviation", "confidence" or "seeds" in the text. FAMuS: Table 1 single numbers, no plus-minus. ZK-RBFL: "standard deviation" appears only inside its reputation-score formula.
- No abstract in the set mentions runs, seeds, or intervals.
- [ABS] papers: cannot verify their tables; treat as unknown.

Implication: reporting means with spread across seeds/partitions exceeds the observed venue norm; it will not be expected by default, but it gives the authors room to state a worst-case claim credibly.

## 6. Recurring claim vocabulary (Q5)

- "outperforms" (#2, #3, #7; Carpe Diem "demonstrably outperforms", p14)
- "consistently" (#2 "consistently achieves top2 ranks", #3 "consistently achieved a higher success rate", #5)
- "superior" / "superiority" (#1 abstract and conclusion)
- "significant(ly)" without a test (#3 "significantly overperformed the Standard FL approach", #4 "significant advantages", #6 "significant drops")
- "achieves" + number (#2, #4, #6)
- "effectiveness" / "demonstrate the effectiveness" (#3, #6, #10, #11)
- "robust(ness)" as an adjective of the method (#6, #7, #9)
- "competitive", "comparable", "top-tier", "top2" as softeners (#1, #2, #3, #5)

## 7. Direct answer

(a) Highest average performance: consistent with the venue. FAMuS (#2) leads its abstract with exactly this, against "the best-performing baseline", and RABORN (#4) and Carpe Diem (#1) lead with numeric gains.

(b) Best worst-case performance relative to baselines: consistent in substance, uncommon in vocabulary. Accepted TNSE papers express the same idea as coverage ("under all experiment conditions"), rank consistency ("consistently achieves top2 ranks") or stability while baselines degrade ("while baseline methods experience significant drops"). None says "worst case" or "max-min" for an empirical result. Use the term only with an explicit definition, and pair it with a number.

(c) One explicit concession sentence: consistent. Carpe Diem, FAMuS and ZK-RBFL each name a baseline that wins on some axis and explain why. The norm places it in the results section; abstracts soften with "competitive" or a rank word instead of naming the winning baseline. A one-sentence concession in the abstract would be slightly more candid than the sample, not out of line.

## 8. Most transferable phrasing patterns

1. Average gain against the strongest named comparator. Source: "it achieves 6.91% higher test accuracy, 27.34% lower cost, and 0.63% higher fairness on average than the best-performing baseline." FAMuS, 10.1109/TNSE.2024.3508594 (abstract, verified against OpenAlex).
2. Coverage claim for the robustness half. Source: "FAMuS outperforms all the baselines under all experiment conditions." FAMuS, 10.1109/TNSE.2024.3508594 (results; arXiv v1 wording, final version unverified).
3. Rank-based concession when not first everywhere. Source: "in S2, FAMuS consistently achieves top2 ranks in terms of WMSFLN cost across the MNIST and CIFAR-10 datasets." FAMuS, 10.1109/TNSE.2024.3508594 (results; arXiv v1 wording).
4. Named-winner concession with cause. Source: "The linear pricing method exhibits the lowest cloud utility but the highest client utility due to its fixed price per unit of client effort." Carpe Diem, 10.1109/TNSE.2026.3717827 (p15, published version).
5. Stress result with baselines degrading, specific condition and number. Source: "it achieves 90% accuracy on Fashion MNIST (FMNIST) and 65% on CIFAR-10 under scaling attacks with 20% malicious clients, while baseline methods experience significant drops." FedSSV, 10.1109/TNSE.2026.3674950 (abstract via OpenAlex).

Optional sixth (concede then reframe on the target axis): "reported comparatively higher accuracy than our approach; however, their methods rely solely on centralized learning, offering no privacy or security guarantees." ZK-RBFL, 10.1109/TNSE.2026.3676154 (pre-accepted version; final wording unverified).

## 9. Unverified items and limits

- Eight of eleven papers read at abstract level only; their results-section concessions and variance reporting are unknown.
- FAMuS and ZK-RBFL quotes from the body come from pre-publication versions; abstracts were cross-checked (FAMuS identical; ZK-RBFL published abstract differs slightly from the preprint, only the published abstract is quoted in Section 2 sources).
- No arXiv or repository full text found for RABORN, SFARL, FedSSV, HadAGG, Bayesian BFL, Poisson Web3, Random selection, FL marketplace (Semantic Scholar externalIds and arXiv search, 2026-12-13).
- Sample is small (11) and skewed to mechanism-design papers; "no worst-case vocabulary" is an observation about this sample, not a venue rule.
