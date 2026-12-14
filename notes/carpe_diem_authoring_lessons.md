# Carpe Diem (R3T, IEEE TNSE 13, 2026): prose authoring lessons

Source: Nguyen, Hoang, Nguyen, Pham, "Carpe Diem: Critical Learning Period-Aware Contract-Based Incentives for Federated Learning", IEEE TNSE 13 (2026) 10863-10881. Local PDF in Documents\PhD\BlockFed. All 19 pages read as images.

Scope: prose only. Figures, tables, page layout, abstract arc and the baseline list are in `carpe_diem_presentation_lessons.md` and are not repeated here. Page numbers are PDF pages (p1 = journal page 10863). Quotes are verbatim and short; word and sentence counts are estimates from reading, not machine counts.

---

## 1. Section and subsection architecture

| Heading (in order) | Pages | Approx. length | Opening pattern | Closing pattern / handover |
|---|---|---|---|---|
| I. Introduction / A. Background and Motivations | p1-p2 | ~1.3 pages, 5 paragraphs | Textbook definition: "Federated learning (FL) is a privacy-preserving distributed machine learning (ML) paradigm" (p1) | Ends on the proposal and its blockchain layer: "R3T also integrates with blockchain smart contracts to decentralize incentive governance" (p2) |
| I-B. Contributions | p2-p3 | ~0.6 page | "The main contributions of this paper are as follows:" (p2) | Roadmap paragraph: "The remainder of this paper is organized as follows." (p3) |
| II. Related Work (section lead) | p3 | 3 sentences | Meta: "This section reviews relevant background and advances in CLPs" (p3) | "The comparison of prior research and this work is shown in Table I." (p3) |
| II-A. CLPs in Centralized ML and FL | p3-p4 | 4 paragraphs | Umbrella claim plus citation cluster: "A significant amount of research has examined CLPs" followed by 11 references (p3) | Gap paragraph opening "Despite these advancements, the majority of CLP-aware FL studies implicitly assume voluntary participation" (p3) |
| II-B. Incentive Mechanisms for FL | p4 | 4 paragraphs + gap + positioning | Umbrella claim plus 18 references: "Incentive mechanisms have been widely incorporated into FL" (p4) | Positioning: "To the best of our knowledge, R3T is the first CLP-aware incentive mechanism" (p4) |
| III. System Model / A. System Overview | p4-p5 | 2 paragraphs | Figure-anchored: "As depicted in Fig. 2, the R3T framework consists of three main components" (p4) | Explicit handover: "Details of the R3T's learning workflow are discussed in the following section." (p5) |
| III-B. Learning Workflow | p5 | 1 long paragraph | Purpose of design: "R3T is designed to perform model training, storage, and reward calculation and allocation in a fair and auditable manner" (p5) | Last numbered step, no summary (p5) |
| III-C. Time Frame, Client Type, Contract, and Strategy | p5-p6 | 5 run-in paragraphs a)-e) | Each run-in opens with the need, then the choice (see Sec. 5) | Ends on the client's incentive logic, no handover (p6) |
| III-D. Utilities | p6-p7 | 3 run-in paragraphs | Back-reference to an equation: "According to (1), R_k is dependent on e_k, t_k, and r_k" (p6) | Interpretive sentence: "with the same effort, each client can make different contributions and impacts on FL model performance at different training times" (p7) |
| III-E. R3T Blockchain Smart Contracts | p7 | 2 run-in paragraphs | Scope statement: "R3T employs blockchain as an accountability, integrity-verification, and reward-settlement layer" (p7) | Handover to IV: "Next, we analyze R3T under two information conditions over CLPs and non-CLPs." (p7) |
| IV. R3T: The Proposed Incentive Mechanism for CLPs / A. Problem Formulation | p7-p8 | ~1 page | Normative claim: "A feasible contract set ensures clients, who choose their true preference types, receive equitable rewards" (p7) | Interpretation of e_k* in words (p8) |
| IV-B. Complete Information Case | p8-p9 | ~1 page | Scenario plus caveat: "This serves as an ideal benchmark, but it may be infeasible in real-world applications" (p8) | Complexity: "Hence, the worst-case complexity is O(KT^K)." (p9) |
| IV-C. Incomplete Information Case | p9-p11 | ~2.5 pages | "We now introduce the contract game in an incomplete information setting." (p9) | Forward pointer to V-D and the isolation statement "so as to isolate the effect of the proposed CLP-aware incentive mechanism" (p11) |
| V. Experimental Results (section lead) | p11 | 2 sentences | Meta: "In this section, we conduct extensive experiments to analyze the feasibility and efficiency of R3T." (p11) | |
| V-A. Experiment Setup | p11-p12 | 4 run-in paragraphs a)-d) | "Without loss of generality, our experimental settings refer to the setups in [27], [73]." (p11) | Baseline bullets (p12) |
| V-B. Contract Feasibility | p12-p14 | 5 run-in paragraphs a)-e) | "We first examine the impacts of varying unit effort cost" (p12) | "which validates the IR constraint." (p14) |
| V-C. Contract Efficiency | p14-p15 | 2 run-in paragraphs | Figure-anchored: "Figs. 10 and 11 examine the efficiency of R3T with CTWT and linear pricing" (p14) | Causal: "This again stems from the strategic allocation of rewards" (p15) |
| V-D. Proof of Concept of R3T | p15-p16 | lead + 3 run-in paragraphs | "In Fig. 12, we introduce a proof of concept of R3T." (p15) | Benefit restatement: "the complementary benefits of tamper-evident records of training contributions" (p16) |
| VI. Conclusion | p16-p17 | 2 paragraphs, ~200 words | "In this work, we studied R3T, a time-aware contract-theoretic incentive framework for FL" (p16) | "we will consider the impacts of free-riding issues and adversarial behaviors" (p17) |

Handover habits:
- One explicit bridge sentence at the end of a subsection when the next one depends on it: "Details of the R3T's learning workflow are discussed in the following section." (p5); "Next, we analyze R3T under two information conditions" (p7); mid-subsection, "Based on the analyses and proofs above, we now analyze monotonicity conditions in the non-CLPs." (p9).
- Forward and backward references are dense and precise: "defined later in Section IV-A" (p6), "which will be discussed more in Section V-B" (p9), "as per Theorem 1" (p13), "(cf. Theorem 1)" (p12).
- Results subsections do not end with a summary paragraph; the last run-in paragraph ends on a cause or a validated property.
- No separate Discussion or Limitations section.

## 2. Paragraph anatomy

Lengths (estimates):
- Introduction paragraphs: 6-12 sentences, about 150-250 words; the first (p1) is the longest.
- Related-work paragraphs: 5-10 sentences, 120-220 words.
- Method run-in paragraphs: 3-9 sentences, often broken by a display equation.
- Results run-in paragraphs: 5-9 sentences, 100-180 words.
- Conclusion paragraphs: 4 and 2 sentences.

Move sequences:
- Introduction paragraph (p1-p2): established practice -> "However" disruption -> evidence (biology, deep nets) -> admitted uncertainty. Example: "However, this setting is questioned by a recent finding in FL known as critical learning periods (CLPs)" (p1), and the honest close "The reason for the phenomenon is still unclear, but possible explanations include" (p1).
- Problem paragraph (p2): concession of prior merit -> limitation -> consequence chain ("Consequently", "in turn") -> gap sentence last. "Despite the promising merits of enhancing FL efficiency (e.g., accuracy and convergence rate), CLPs remain under-explored" (p1).
- Related-work paragraph (p3-p4): umbrella claim with citation cluster -> one sentence per paper ("Author et al. in [x] + past-tense verb") -> limitation sentence.
- Method run-in (p5-p6): need -> choice -> formal object -> interpretation. "To capture this heterogeneity in a tractable manner, we classify N clients into K ordered latent types." (p5)
- Results run-in (p12-p14): figure pointer and what varies -> trend -> "In other words" restatement -> "For example" number -> "This outcome occurs because" -> link to a theorem or lemma.

Topic sentences: nearly every paragraph's first sentence states its point, and in results the topic sentence is figure-first ("In Fig. 8, we examine the effect of the number of contract items", p13; "Fig. 6(a)-(b) show the effect of varying cloud budgets", p12).

Citations:
- Introduction: 1-4 references at the end of a clause, often inside "(e.g., [19], [21], [22], [23], [24], [25])" (p2). Typical paragraph carries 6-12 references.
- Related work: one large cluster on the opening sentence (11 in II-A, 18 in II-B, p3-p4), then one reference per sentence attached to the author name ("Achille et al. in [8]", "Sun et al. in [30]").
- Method: references justify a modelling choice at the point of use ("which has been shown to be an effective payment structure ... [66]", p6; "Without loss of generality, g(.) is defined as a concave function [22], [29], [72]", p7).
- Results: almost no citations; the text cites its own Theorem/Lemma/Assumption instead.

## 3. Introduction rhetoric

Staging (I-A, p1-p2), five paragraphs:
1. Context: FL definition, then classical equal weighting of rounds, then the CLP finding with a biological anchor ("barn owls exposed to misaligned auditory and visual cues", p1) and its deep-learning counterpart.
2. Problem: CLPs are under-explored for incentives; prior CLP work assumes voluntary participation; "However, this is unrealistic in practice because clients, acting as rational, strategic, and benefit-driven agents, participate only when they receive adequate compensation" (p1-p2). Then the consequence chain (free-riding, quality loss, downstream harm). Gap 1 closes the paragraph: "they treat clients' efforts and their impacts on the global model performance on every training round equally and ignore the temporal factor" (p2).
3. Second obstacle: "Furthermore, the design of efficient incentives is hindered by information asymmetry between the FL clients and the cloud server." (p2). Gap 2: "A compounded challenge overlooked by prior works is that existing contract-theoretic incentive approaches ... fail to incorporate the temporal heterogeneity of CLPs" (p2).
4. Third obstacle (moral hazard) as a run-in opener: "There is also uncertainty regarding whether clients will exert the promised effort post-contract [31]:" (p2). Then the RQ bridge: "Motivated by the aforementioned research gaps and challenges, in this article, we aim to address the following research question (RQ)." (p2).
5. RQ in one sentence (~55 words), then the approach paragraph opening "To answer the RQ, and inspired by the spirit of carpe diem (i.e., seizing the right moment), we propose" (p2), with mechanism ("Leveraging contract theory, R3T effectively mitigates the information asymmetry issues", p2), outcome ("The resulting optimal contract induces clients to self-reveal their training capabilities", p2) and slogan ("By delivering the right reward at the right time, R3T attracts the highest-quality clients", p2).

Gap wording patterns: "remain under-explored, including a lack of" (p1); "they treat ... equally and ignore" (p2); "A compounded challenge overlooked by prior works is that" (p2); "fail to incorporate" (p2). Each gap sentence names what prior work does, then what it omits.

RQ pattern: "How can we design an incentive mechanism to attract ... while simultaneously mitigating ..., given the crucial role of CLPs ...?" (p2). Structure: How can we design X to achieve A, while B, given C. It is one sentence and doubles as the problem statement for Section IV.

Contributions (p2-p3): four bullets, each a short label then 2-4 sentences.
- Verbs: "We develop" (twice), "We conduct simulations to verify", "We implement a proof of concept of R3T and demonstrate". Plain first-person action verbs, no "novel".
- Priority claim sits inside the first bullet: "the first to explicitly integrate CLPs into FL incentive design" (p2).
- The evidence bullets state what was compared against: "compared with conventional incentive mechanism benchmarks, including linear pricing and conventional contract theory-based methods" (p3), and one carries a number: "R3T can boost convergence speed by up to 300% while achieving competitive final FL model accuracies" (p3).
- Bullets carry no section pointers; the roadmap does that job separately.

Roadmap (p3), two sentences: "Section II reviews the related work, followed by the system model in Section III." and "Section VI concludes this paper."

## 4. Related work

Grouping: two subsections by research line (CLPs; incentive mechanisms), matching the two halves of the title, plus a blockchain paragraph inside II-B. Within each, order is chronological and from centralized to federated: "In centralized deep learning, Achille et al. in [8]" then "Parallel findings have been reported in FL." (p3). Within II-B, by technique: game-theoretic ("A dominant line of work adopts game-theoretic formulations", p4), contract-theoretic ("To handle incomplete information, contract-theoretic designs exploit the self-revelation principle [31].", p4), blockchain ("In order to improve transparency and reduce centralization-induced disputes, blockchain has also been integrated with FL", p4).

Linking verbs between papers: "Complementing this empirical evidence" (p3), "More recently" (p3), "Building on these foundations, subsequent studies" (p3), "further improved" (p4), "Under the same information conditions" (p4).

Criticism: collective, not paper-by-paper. Individual papers are summarised neutrally with what they did; the limitation is stated once for the group. Tone is mild and structural:
- "However, many of these formulations rely on simplified information assumptions and do not explicitly model server-client information asymmetries" (p4).
- "Despite these advancements, the majority of CLP-aware FL studies implicitly assume voluntary participation and largely overlook costs" (p3).
- Verbs: "rely on simplified", "do not explicitly model", "implicitly assume", "overlook", "do not yet address". The hedge "do not yet" frames the gap as unfinished work, not error.

Positioning (p4): a two-sentence block. The final gap sentence ("none of these works considers the presence of CLPs ... nor do they analyze how information asymmetries ... interact with CLPs", p4) is followed by "To the best of our knowledge, R3T is the first CLP-aware incentive mechanism that jointly accounts for client joining time and contribution effort" (p4) and a one-line capability claim.

## 5. Method and system-model prose

Motivating a design choice (need -> choice -> property -> rejected alternative):
- Need first: "To motivate clients to join early, share resources, and conduct training, the cloud must offer transparent and fair contribution-reward bundles" (p5).
- Choice justified by a cited precedent: salary-plus-bonus "has been shown as an effective payment structure" [66] (p6); "inspired by the demand-price relationships in [68], we propose a function h(t_k)" (p6).
- Property, then alternatives: "The logarithmic form is chosen to provide a tractable CLP-aware incentive schedule." (p6), followed by "Compared with linear and exponential schedules" and "In contrast, a learned schedule may require additional training and validation data" (p6).
- Interpretation of a latent variable in plain words: "The type parameter theta_k is interpreted as an effective training capability index" (p5).
- Grounding a cost assumption with a real-world figure: "training GPT-3 with 45TB of compressed plaintext ... costs more than $2 million" (p7).
- Anticipating a reviewer: "We also note that the main contract-theoretic results derived in the preceding sections do not rely on the strict concavity of g(.)" (p11).

Declaring assumptions, three registers:
- Footnotes for operational simplifications: "We assume that clients are truthful in reporting their updates to the cloud." (fn 3, p5); "To avoid the straggler effect, we employ a synchronous learning update scheme" (fn 4, p5); fn 9 drops mining rewards as constant (p8).
- Named, numbered assumption in the formal section: "Assumption 1 (Rationality): Each client is willing to join and contribute its effort" (p8).
- Inline scoping: "Under privacy constraints, the cloud does not directly observe the raw attributes underlying theta_k" (p5); threat-model scope "rather than as a general-purpose defense against all FL security threats" (p7) and "Active FL attacks [33] ... are outside the main scope of this work" (p7).

Equation lead-ins (the equation is part of the sentence, punctuated):
- "and is given as follows:" (p6, Eq. 1); "and is presented as follows:" (p6, Eq. 2)
- "the batch-loss change is approximated by the first-order Taylor expansion as:" (p6)
- "Accordingly, we define the round-t FGN by:" (p6); "Then, round t is identified as belonging to the CLPs if:" (p6)
- "The optimal contract design can be rewritten by" (p8); "In (18b), by replacing ..., we have" (p9)

Equation follow-ups:
- Symbol glossing with "where": "where r_k is the basic salary and B_k is the bonus" (p6).
- Reading the equation in words: "From (2) and (12), we can see that the optimal effort of each type-k client is greater than zero and independent of r_k" (p8), then "In other words, if a client is willing to join early and has strong system capabilities, it has a higher chance of receiving more bonuses and rewards." (p8).
- Post-theorem gloss: "It is important to note that a larger h(t_k) means a smaller t_k" (p8).

Definitions, theorems, remarks:
- Every formal object has a parenthetical name: "Constraint 1 (Individual Rationality):", "Lemma 3 (Simplify the IR constraints):", "Definition 1 (Conditions for constraints):" (p8-p9).
- Intuition inside the statement before the mathematics: Lemma 1 begins "The higher-type client should receive a higher reward R when they join the training process early and contribute more effort." then "Otherwise, all clients would opt for higher-type contract items" (p9).
- Theorem 1 states the result and its meaning in one sentence: "that is the client's utility is zero" (p8). Its proof is in words: "A rational cloud server aims to exploit contributions" (p8).
- Proof openers: "According to the IC constraints in (9), we have" (p9); "We consider three client types where" (p10); "By iterating these steps, we can obtain" (p10). Closer: "This completes the proof." throughout.
- After a lemma, a one-sentence translation: Lemma 3 "indicates that this type-1 client gains or loses nothing in participating in training" (p9).
- Remarks give the practitioner reading: "In non-CLPs, the impact of the client's contribution is less significant compared to CLPs." (Remark 1, p11); "R3T mitigates information asymmetry between clients and the cloud via a self-revelation mechanism." (Remark 2, p11).
- Complexity and its defence in prose: "we further note that a moderate value of K is usually sufficient" (p11).

## 6. Results prose

Purpose sentence per experiment: section-level ones are "We first examine the impacts of varying unit effort cost delta and cloud budget P" (p12) and "Figs. 10 and 11 examine the efficiency of R3T with CTWT and linear pricing with the same cloud budget P = 60" (p14), each followed by the fixed conditions ("In this comparison, we assume that CLPs span from t = 1 to t = 10", p14). Paragraph-level ones are figure-first, describing what varies rather than why.

Setup sentences: "Without loss of generality, our experimental settings refer to the setups in [27], [73]." (p11); "Unless otherwise stated, key parameter settings are summarized in Table II." (p12).

Stating numbers:
- Paired sets with "corresponding to": "{9.60, 3.20, 1.92} corresponding to delta = {0.2, 0.6, 1}" (p12).
- "vs." pairs inside "e.g." parentheses: "(e.g., 232.28 vs. 211.13, 5.96 vs. 1.01, and 119.21 vs. 18.47 ...)" (p12).
- "respectively" for two comparators: "up to approximately 7.2% and 23.1% over CTWT-IIC and linear pricing methods, respectively, in the IIC" (p14).
- Absolute-against-absolute for speed: "in just 20 rounds, compared with approximately 61 rounds for CFL" (p16).
- Ranges and multiples in the summary sentence: "a 2-3x training speedup" and "by 5.2%-47.6%" (p16).

Baseline comparison verbs: "outperforms" ("R3T demonstrably outperforms other methods", p14), "surpassing CFL in improving convergence rate" (p16), "achieves cloud utility gains of up to" (p14), "allocates approximately 20% and 96% less total reward" (p15).

Unfavourable results:
- Named concession to a baseline on its winning axis: "The linear pricing method exhibits the lowest cloud utility but the highest client utility due to its fixed price per unit of client effort." (p15). This is the cleanest concession in the paper.
- Subordinate-clause concession then reframe: "Although the cloud utility of R3T shows a gradual decrease ... R3T's total cloud utility still achieves higher results" (p14); "although R3T exhibits slight accuracy fluctuations after CLPs, the overall test accuracy remains stable" (p16).
- No-difference result stated flatly: "for alpha = 0.7 in both datasets, both R3T and CFL maintain stable test accuracies after convergence" (p16).
- Counter-intuitive result explained by theory: "Especially at low budgets ... the total cloud utility under IIC exceeds that under CIC. This is supported by Assumption 1" (p12).
- Costs of a design knob as a list: "However, increasing K also introduces important trade-offs." then First/Finally inside the paragraph (p14).
- Scoping a claim to the like-for-like setting ("in the IIC", p14) without discussing the cross-setting inversion visible in Fig. 10(b) (already noted in the presentation study).

Cause attribution (vocabulary):
- "This outcome occurs because the cloud server has complete knowledge" (p13)
- "This improvement is attributed to its strategy of attracting the highest-quality clients" (p16)
- "This again stems from the strategic allocation of rewards" (p15)
- "This efficiency stems from the architectural design" (p16)
- "due to its fixed price per unit of client effort" (p15); "due to a limited budget" (p13)
- Hedges: "approximately", "roughly", "tends to", "generally stable", "up to", "may". "mainly" appears in the Introduction ("mainly contribute to the overall performance", p2) rather than in results.
- Causes are tied to the paper's own theory: "as per Theorem 1" (p13), "These results validate the monotonicity conditions, which are detailed in Lemma 1 and Lemma 5, and Remark 1." (p13).

How results paragraphs and subsections close:
- With the validated property: "which validates the IR constraint." (p14).
- With a plain takeaway: "As can be seen from the figures, higher-type clients contribute more effort and, consequently, receive higher rewards." (p13).
- With a slogan: "This highlights the importance of providing the right reward at the right time." (p15).
- With a one-sentence synthesis of numbers: "These observations demonstrate that attracting high-quality clients to join early yields a 2-3x training speedup" (p16).
- Overhead paragraph closes on benefits: "Consequently, the incremental overhead remains negligible, while R3T yields the complementary benefits" (p16).

## 7. Conclusion and future work

- Paragraph 1 (p16-p17), four sentences, past tense, no numbers: what was studied ("In this work, we studied R3T"), what motivated and was modelled ("Motivated by the pivotal role of CLPs ... we modeled how clients' private time and system capabilities, effort, and joining time jointly shape the cloud utility"), what was derived ("Building on this characterization, we derived a temporally integrated optimal contract"), what the results show ("Simulation and proof-of-concept experimental results demonstrate the superiority of R3T").
- Paragraph 2 (p17), two sentences: "In future work, we will consider the impacts of free-riding issues and adversarial behaviors" and "Besides, it would be interesting to evaluate the efficiency and scalability of R3T across different blockchain platforms".
- No explicit limitations paragraph. The limitations are implicit: future work names the out-of-scope attacks from p7, and the single-cloud dependence.

## 8. Voice and register

- Subject choice (rough impression, not a count): the system name is the most frequent agent ("R3T achieves", "R3T ensures", "R3T incurs"), then "we" for authorial actions ("We denote", "We first examine", "we propose"), then passive for definitions and settings ("is defined as", "are recorded", "is employed"). "The authors" never appears; "this article" and "this paper" appear in the Introduction (p2-p3).
- Tense by section: Introduction present and present perfect ("has been widely incorporated"); related work past for individual papers ("empirically linked", "studied", "proposed") and present perfect for the field; method present; results present, with occasional present perfect ("have shown decreasing trends", p12); conclusion past ("we studied", "we derived") with present for the results claim; future work future ("we will consider").
- Sentence length: shortest about 7 words ("Parallel findings have been reported in FL.", p3); typical 20-30 words; longest 50-60 words (the RQ, p2; the conclusion's results sentence, p17).
- Signature connectives: "Specifically," "Besides," "Furthermore," "Moreover," "Additionally," "Consequently," "Accordingly," "In other words," "As such," "Thus," "Hence," "Particularly," "Conversely,".
- Parenthetical apparatus: very heavy use of "(e.g., ...)", "(i.e., ...)" and "(cf. Fig. 1(a))" in nearly every paragraph.
- Spelling: American ("behavior", "modeled", "decentralize", "organized", "summarized", "utilizing"). Only the bios use British ("honoured", p19).
- Slogan repetition: "right reward at the right time" appears in the abstract, Introduction, II-B gap, results and conclusion (p1, p2, p4, p15, p17).

Formulaic or weak phrases a careful author should not copy:
- Meta openers: "This section reviews" (p3), "In this section, we conduct extensive experiments" (p11).
- Inflated evaluatives: "extensive experiments", "prominent benchmark datasets" (p11), "demonstrably outperforms" (p14), "the superiority of R3T" (p17), "is huge enough" (p13), "significant increase" without a test (p16).
- Stock phrases: "Without loss of generality" used for a setup choice (p11), "It is important to note that" (p8), "Despite the promising merits of" (p1), "Motivated by the aforementioned research gaps and challenges" (p2), "pivotal role" (p16), "it would be interesting to" (p17).
- Sentence-initial "Besides," as a general connective (p6, p17) reads non-idiomatic in formal British English; prefer "In addition," or restructure.
- Slips that survived review: "the R3T's" (p5), missing spaces in "375in CIC" and "232.28vs." (p12), a hyphen used as a dash (p15), an em dash in the Introduction (p2).

## 9. How to author FairPoC this way

Each rule cites the Carpe Diem page it is drawn from; where the paper's habit conflicts with the house style, the adapted rule is given.

1. Open the Introduction with a one-sentence definition of the setting, then disrupt it with "However" and a finding (p1). For FairPoC: what FL contribution scoring assumes, then the evidence that ground-truth contribution and paid share diverge.
2. Build the problem as a consequence chain ending in the gap sentence: concede prior merit, state the unrealistic assumption, give the consequence, close with what prior work does and what it omits (p1-p2). Adapted: Carpe Diem sets gaps in italics; write them in roman type and give them weight by placing them as the last sentence of the paragraph.
3. Stage two or three obstacles in separate paragraphs, each opening with its obstacle as subject ("Furthermore, the design of efficient incentives is hindered by information asymmetry", p2). For FairPoC: scoring accuracy, attacker earnings, on-chain cost.
4. State one research question in a single sentence of the form "How can X achieve A while B, given C?" (p2). Adapted: no italics, no "RQ:" label inside running text if the house style forbids it; the sentence itself is enough. Drop the bridge "Motivated by the aforementioned research gaps" (p2) and let the RQ follow the last gap directly.
5. Follow the RQ with an approach paragraph of mechanism, outcome and payoff, one sentence each (p2). Use the method name as subject only after it has been introduced.
6. Write contributions as short-label bullets with "We develop / We derive / We evaluate / We implement" and 2-4 sentences each, two design and two evidence, one with a headline number (p2-p3). Adapted: add a section pointer to each bullet, which Carpe Diem omits, and scale any "first" claim to what the novelty scan supports.
7. Roadmap: Carpe Diem uses two sentences (p3). If the house style's ban on announcing sentences applies, omit it and rely on the section pointers in rule 6; if kept, use one sentence.
8. In related work, open each subsection with an umbrella claim carrying the citation cluster, then one sentence per paper of the form "Author et al. [x] + past-tense verb + what they did" (p3-p4). Criticise the group once with "rely on", "do not explicitly model", "implicitly assume" (p3-p4), not each paper.
9. End related work with the gap stated as what "none of these works" addresses, then one positioning sentence (p4). Adapted: replace "To the best of our knowledge, X is the first" with a capability statement that is checkable against the comparison table, unless the priority claim is verified.
10. Do not open sections with "This section reviews" or "In this section, we conduct" (p3, p11). Adapted: open with the content claim, as Carpe Diem itself does in III-A ("As depicted in Fig. 2, the R3T framework consists of three main components", p4) and IV-A (p7).
11. Motivate every modelling choice in the order need -> choice -> property -> rejected alternative (p5-p6). For FairPoC's scoring rule: why a ground-truth reference is needed, why this score, what property it guarantees, why not Shapley or a learned score.
12. Declare assumptions at three levels: operational ones in a footnote or a short clause (p5), formal ones as a named "Assumption 1 (...)" (p8), and scope as a threat-model paragraph naming what is out of scope (p7). Name each excluded attack explicitly, as "Active FL attacks [33], such as model poisoning ... are outside the main scope" does.
13. Make every equation part of a sentence: lead in with "is given by", "we define ... as", "is identified as ... if"; follow with "where" for symbols and an "In other words," reading for the result (p6, p8).
14. Give every formal result a parenthetical name, put the intuition in the first sentence of the statement, and follow with one plain-language sentence or a Remark on what it means in deployment (p8-p11). Write short proofs in words where possible (Theorem 1, p8).
15. In results, open each paragraph figure-first with what varies, then trend, then one "For example" number, then the cause (p12-p13). Adapted: also state the purpose in one clause so the reader knows which question the figure answers.
16. Attribute causes with "because", "stems from", "is attributed to", "due to" and point to your own theorem ("as per Theorem 1", p13). Adapted: claims only as strong as the evidence; where several seeds or partitions exist, attach the spread, which Carpe Diem never reports.
17. Concede on the named axis in one plain sentence, as "The linear pricing method exhibits the lowest cloud utility but the highest client utility due to its fixed price" (p15) does. For FairPoC: "At 50 clients, PoCL achieves higher fairness than FairPoC" plus the ceiling-diagnostic cause. Do not leave visible inversions unremarked (Fig. 10(b), p15).
18. Report numbers as paired comparisons with the comparator named: "X vs. Y", "A% and B% over M1 and M2, respectively", "in N rounds, compared with approximately M rounds for baseline" (p12, p14, p16). Avoid "superiority", "demonstrably", "extensive", "prominent" (p11, p14, p17).
19. Close each results subsection with the property it validates or a single synthesis sentence ("which validates the IR constraint", p14). Adapted: no closing First/Second/Third recap paragraph; the in-paragraph trade-off list on p14 is acceptable only for enumerating costs, not for summarising.
20. Conclusion: one past-tense paragraph (studied, modelled, derived, results show) and one future-work paragraph (p16-p17). Adapted: British spelling ("modelled", "behaviour", "decentralised"), add one sentence that names the main limitation directly rather than leaving it implicit in future work, and avoid "it would be interesting to".
