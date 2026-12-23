# How published papers narrate the experimental setup (2026-12-23)

Sources: TFFL (Rashid et al., TIFS 2025) VI-A; TAFL (Rashid et al., TIFS 2026) VII-A; Carpe Diem / R3T
(Nguyen et al., TNSE 2026) V and V-A; Xu et al., TNSM 2026, V; Geimer et al., IJCNN 2025 ("Volatility of
Shapley-based contribution metrics") IV-A.

## Verbatim patterns

1. Section opens with a purpose sentence.
   - Carpe Diem: "In this section, we conduct extensive experiments to analyze the feasibility and efficiency of R3T."
   - Xu (TNSM): "We will first validate the effectiveness of incentive to participants, then show the advantage of
     the long-term contract from the perspective of reputation, and finally the profit of the model owner".
2. Fronted purpose clause before each design choice ("To X, we Y").
   - TFFL: "To simulate real-world data distribution, we conducted experiments under Non-IID settings".
   - Carpe Diem: "To simulate statistical heterogeneity, both the number of samples and the label distribution across
     clients are unbalanced by sampling p ~ Dir(alpha)"; "To validate both contract feasibility and contract
     efficiency, we consider 25 training rounds".
   - TAFL: "To evaluate TAFL under diverse adversarial behaviors, we consider five attack classes".
3. Precedent cited for a choice.
   - Geimer: "Following [27], we use a Dirichlet distribution-based size split"; "four of the most common tasks in
     the Federated Learning literature"; "These models are standard in the Federated Learning literature and their
     performance is adequate."
   - Carpe Diem: "Without loss of generality, our experimental settings refer to the setups in [27], [73]."
   - Xu: "The MNIST dataset ... which is widely applied in FL."
4. Parameter values translated into meaning.
   - Carpe Diem: "Smaller values of alpha correspond to greater data skewness."
   - TAFL: "For N = 20, ratios of 0.1, 0.2, and 0.3 correspond to 2, 4, and 6 designated adversarial clients".
   - Geimer: "alpha = 1 for heavily non-IID data, alpha = 10 for slightly non-IID data, and alpha = 100 for an almost
     uniform distribution".
5. Scope limits stated as the reason for a choice, not as a "caveat".
   - Geimer: "Since the focus of our work is not on model architecture, we deploy a straightforward convolutional
     neural network on all tasks, without hyperparameter fine-tuning."; "Performance metrics of strategies ... are not
     the primary focus of this paper. We therefore employ out-of-the-box hyperparameters in all strategies."
6. Baselines: one sentence, grouped, purpose at the end; inclusion criterion stated.
   - TAFL: "We compare TAFL against classical FL methods (FedAvg, Krum, Median), recent trust-aware defenses (...),
     and state-of-the-art poisoning and backdoor defenses (...) to benchmark robustness, detection accuracy, and
     fairness across adversarial scenarios."
   - Geimer: "We employ a collection of 8 different aggregation strategies, which have all been widely adopted across
     their respective application domains. Although aggregation strategies that do not have the same objective
     function as FEDAVG have been proposed [28], we do not include any of them in our analysis."
   - Carpe Diem: each benchmark is defined by what it lacks relative to the proposed method ("Time property is not
     considered ..., that is, t is excluded from the contract item").
7. Table delegated in one short sentence.
   - Carpe Diem: "Unless otherwise stated, key parameter settings are summarized in Table II."
   - TAFL: "Full hyperparameters are in Table V."
8. Closing scale sentence.
   - Geimer: "As we used 4 different datasets and three Dirichlet splitting values, the experiments included 12
     different use cases. With 70 seeds ... our experiments encompass more than 20.000 full Federated Learning runs."
   - TAFL: "Tables VII and VIII report mean and standard deviation over three independent runs with different random
     seeds; within each run, all methods use matched data partitions".
9. Platform in one or two plain sentences (TFFL first sentence; Carpe Diem b); Geimer 4)).
10. Mechanics: full sentences only, no fragments; "We + verb" or passive with the object as subject; one fact
    category per sentence; dataset sizes in parentheses after the name.

## Defects found in our VIII-A against these patterns

- No purpose sentence under \section{Experiments}.
- Dataset lines are verbless fragments with italic run-in names.
- No precedent cited for n = 10, T = 50, or the models; models not described.
- Baseline semicolon chain; no inclusion criterion.
- "Two caveats bound the baseline comparison." is a meta-sentence, and the list has "Second" with no "First".
- Tuning caveat framed as a concession rather than as the reason for a choice.
- No closing scale sentence (total runs).
