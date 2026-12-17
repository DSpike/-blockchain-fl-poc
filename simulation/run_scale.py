"""Client-scale experiment: does FairPoC capture the headroom that opens up
at larger federations?

GT-Fairness is Jain's index of reward/gt, so the ceiling attainable by a
uniform allocation is J(1/gt), computable from the partition alone. At
n=10 on CIFAR-10 (alpha_D=0.1) that ceiling is 0.904, leaving only 0.096
of room, of which FairPoC captures 0.063. At n=50 the ceiling falls to
0.343, so 0.657 becomes available. This run measures how much of it any
method actually takes.

n=100 is deliberately not offered: at alpha_D=0.1 the partition leaves a
client with no data, which makes gt_i undefined.

Usage:
    python simulation/run_scale.py --clients 50 --alpha 0.1 --seed 42 \
        --methods fedavg,ours --out results/scale50/a01_seed42.csv
"""
import sys, os, csv, copy, time, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import numpy as np
from simulation.run_comparison import run_comparison
from config import (NUM_ROUNDS, LOCAL_EPOCHS, LOCAL_BATCH_SIZE,
                    LEARNING_RATE, ALPHA_ACC, BETA_DIV)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clients", type=int, default=50)
    ap.add_argument("--alpha", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--methods", default="fedavg,ours")
    ap.add_argument("--rounds", type=int, default=None, help="smoke tests only")
    ap.add_argument("--workers", type=int, default=0,
                    help="DataLoader workers per client; 0 avoids Windows "
                         "spawn exhaustion at large n")
    ap.add_argument("--dataset", default="cifar10",
                    choices=["cifar10", "fashionmnist"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--dump", default=None,
                    help="optional .npz path with {method}: per-round payments, accuracy and gt")
    a = ap.parse_args()

    methods = [m for m in a.methods.split(",") if m.strip()]
    cfg = {
        "num_clients":        a.clients,
        "num_rounds":         a.rounds or NUM_ROUNDS,
        "local_epochs":       LOCAL_EPOCHS,
        "local_batch_size":   LOCAL_BATCH_SIZE,
        "lr":                 LEARNING_RATE,
        "alpha_poc":          ALPHA_ACC,
        "beta_poc":           BETA_DIV,
        "byzantine_fraction": 0.0,
        "byzantine_attack":   "random",
        "seed":               a.seed,
        "dataset":            a.dataset,
        "methods":            methods,
        "alpha_dirichlet":    a.alpha,
        "num_workers":        a.workers,
    }
    if a.dump:
        cfg["dump_rewards"] = a.dump

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    print("dataset=%s clients=%d alpha=%s seed=%d methods=%s workers=%d rounds=%d"
          % (a.dataset, a.clients, a.alpha, a.seed, methods, a.workers,
             cfg["num_rounds"]), flush=True)

    t0 = time.time()
    trackers, final_acc, final_fair = run_comparison(cfg, save_csv=False)
    elapsed = time.time() - t0

    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n_clients", "alpha_D", "seed", "method",
                    "final_acc", "mean_gt_fairness", "wall_s"])
        for m in methods:
            w.writerow([a.clients, a.alpha, a.seed, m,
                        final_acc[m], final_fair[m], round(elapsed, 1)])

    print("%.1fs total (%.1fs/round)" % (elapsed, elapsed / cfg["num_rounds"]))
    for m in methods:
        print("  %-10s acc=%.2f%%  GT-fair=%.4f"
              % (m, final_acc[m] * 100, final_fair[m]), flush=True)
    print("saved " + a.out)


if __name__ == "__main__":
    main()
