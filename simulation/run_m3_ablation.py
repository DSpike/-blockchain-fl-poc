"""
M3 ablation: separate the FairPoC reward rule from PoC-weighted aggregation.

In the "ours" method the PoC score is both the reward basis and the
aggregation weight, so the accuracy column of Tables II and III conflates
two claims: that PoC scoring allocates reward well, and that PoC-weighted
averaging trains a better model than uniform averaging. The "ours_uniagg"
arm keeps the reward rule and the Byzantine filter but averages the kept
clients uniformly, which holds aggregation fixed and varies only the reward
rule. The two arms should give the same GT-Fairness by construction up to
the different model trajectory; the question is what happens to accuracy.

The run also writes the per-round reward vectors and the gamma-independent
ground-truth components, which is what evaluation/gamma_sensitivity.py
needs for Mo3 (sensitivity of GT-Fairness to the mixing weight gamma).
No part of the paper's existing results is overwritten: everything lands
in results/m3_ablation/.

Smoke test first (about a minute on GPU, two arms, 3 rounds, one seed):
    python simulation/run_m3_ablation.py --datasets cifar10 --alphas 0.1 \
        --seeds 42 --rounds 3 --out results/m3_ablation_smoke

Full run (2 datasets x 4 alphas x 3 seeds x 2 arms, 50 rounds):
    python simulation/run_m3_ablation.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import argparse, copy, csv
import numpy as np

from simulation.run_comparison import run_comparison
from config import (NUM_CLIENTS, NUM_ROUNDS, LOCAL_EPOCHS,
                    LOCAL_BATCH_SIZE, LEARNING_RATE, ALPHA_ACC, BETA_DIV)

METHODS = ["ours", "ours_uniagg"]

BASE_CFG = {
    "num_clients":        NUM_CLIENTS,
    "num_rounds":         NUM_ROUNDS,
    "local_epochs":       LOCAL_EPOCHS,
    "local_batch_size":   LOCAL_BATCH_SIZE,
    "lr":                 LEARNING_RATE,
    "alpha_poc":          ALPHA_ACC,
    "beta_poc":           BETA_DIV,
    "byzantine_fraction": 0.0,
    "byzantine_attack":   "random",
}


def tag(a):
    return str(a).replace(".", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", nargs="+",
                    default=["cifar10", "fashionmnist"])
    ap.add_argument("--alphas", nargs="+", type=float,
                    default=[0.1, 0.5, 1.0, 10.0])
    ap.add_argument("--seeds", nargs="+", type=int, default=[42, 123, 456])
    ap.add_argument("--rounds", type=int, default=NUM_ROUNDS,
                    help="override num_rounds; use a small value to smoke test")
    ap.add_argument("--out", type=str, default="results/m3_ablation")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    summary = []

    for dataset in args.datasets:
        for alpha in args.alphas:
            per_seed = {m: {"acc": [], "fair": []} for m in METHODS}

            for seed in args.seeds:
                cfg = copy.deepcopy(BASE_CFG)
                cfg["alpha_dirichlet"] = alpha
                cfg["seed"]            = seed
                cfg["dataset"]         = dataset
                cfg["num_rounds"]      = args.rounds
                cfg["methods"]         = METHODS

                print("\n" + "#" * 70)
                print("#  M3 ablation | %s | alpha=%s | seed=%d" %
                      (dataset, alpha, seed))
                print("#" * 70, flush=True)

                trackers, final_acc, final_fair = run_comparison(
                    cfg, save_csv=False)

                stem = "%s_alpha%s_seed%d" % (dataset, tag(alpha), seed)
                rounds = trackers[METHODS[0]].rounds

                # per-round accuracy and fairness for both arms
                with open(os.path.join(args.out, stem + ".csv"),
                          "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["round"] + ["%s_acc" % m for m in METHODS] +
                               ["%s_fairness" % m for m in METHODS])
                    for i, rnd in enumerate(rounds):
                        w.writerow([rnd] +
                                   [trackers[m].accuracies[i] for m in METHODS] +
                                   [trackers[m].fairness[i] for m in METHODS])

                # per-round reward vectors, for the offline gamma sweep
                with open(os.path.join(args.out, "rewards_" + stem + ".csv"),
                          "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["method", "round"] +
                               ["client_%d" % i for i in range(cfg["num_clients"])])
                    for m in METHODS:
                        for i, rew in enumerate(trackers[m].reward_history):
                            w.writerow([m, rounds[i]] + list(rew))

                # ground truth and its gamma-independent components
                gt = trackers["_gt"]
                with open(os.path.join(args.out, "gt_" + stem + ".csv"),
                          "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["client", "data_quality_gt", "vol_frac", "entropy"])
                    for i in range(len(gt["gt"])):
                        w.writerow([i, gt["gt"][i], gt["vol_frac"][i],
                                    gt["entropy"][i]])

                for m in METHODS:
                    per_seed[m]["acc"].append(final_acc[m])
                    per_seed[m]["fair"].append(final_fair[m])

            for m in METHODS:
                a = np.array(per_seed[m]["acc"])
                fr = np.array(per_seed[m]["fair"])
                summary.append([dataset, alpha, m, a.mean(), a.std(),
                                fr.mean(), fr.std()])
                print("  %-12s %-12s alpha=%-5s acc %.4f+-%.4f  fair %.4f+-%.4f"
                      % (dataset, m, alpha, a.mean(), a.std(),
                         fr.mean(), fr.std()), flush=True)

    sum_path = os.path.join(args.out, "summary.csv")
    with open(sum_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "alpha", "method", "acc_mean", "acc_std",
                    "fair_mean", "fair_std"])
        w.writerows(summary)
    print("\nwrote " + sum_path)

    # the ablation's point, stated directly
    print("\nPoC-weighted vs. uniform aggregation (accuracy delta):")
    for dataset in args.datasets:
        for alpha in args.alphas:
            r = {x[2]: x for x in summary
                 if x[0] == dataset and x[1] == alpha}
            if len(r) == 2:
                d = r["ours"][3] - r["ours_uniagg"][3]
                print("  %-13s alpha=%-5s  ours %.4f  uniagg %.4f  delta %+.4f"
                      % (dataset, alpha, r["ours"][3],
                         r["ours_uniagg"][3], d))


if __name__ == "__main__":
    main()
