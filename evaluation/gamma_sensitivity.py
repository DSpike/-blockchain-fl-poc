"""
Mo3: sensitivity of GT-Fairness to the mixing weight gamma.

Eq. 6 defines the contribution ground truth as

    gt_i = gamma * (n_i / sum_j n_j) + (1 - gamma) * H_i,  gamma = 0.5

and a reviewer will reasonably ask whether the conclusions survive a
different gamma. They do not depend on new training: GT-Fairness is
Jain's index of reward/gt ratios, the reward vectors are fixed by the run,
and gt(gamma) is a linear mix of two quantities that depend only on the
data partition. So given the per-round reward vectors and the two
components, every gamma can be evaluated offline.

FedAVG is included without being re-run. In run_method it keeps every
client and sets weights = 1/n, so its reward vector is exactly uniform in
every round regardless of training. Checked against results/gt_alpha01.csv
and results/comparison_alpha01.csv: the analytic value reproduces the
logged fedavg_fairness to nine decimals (0.904420829), and the logged
series is constant across rounds. FedAVG matters here because it is the
comparator the abstract names, so without it the sweep would only show
whether FairPoC's own number moves with gamma, not whether the comparative
conclusion survives.

This script therefore needs a run of simulation/run_m3_ablation.py (which
writes rewards_*.csv and gt_*.csv) and no GPU of its own.

    python evaluation/gamma_sensitivity.py
    python evaluation/gamma_sensitivity.py --dir results/m3_ablation_smoke
"""

import argparse, csv, glob, os, re, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from evaluation.metrics import fairness_index

GAMMAS = [0.0, 0.25, 0.5, 0.75, 1.0]
STEM = re.compile(r"rewards_(?P<ds>[a-z0-9]+)_alpha(?P<a>[0-9]+)_seed(?P<s>\d+)\.csv$")


def read_gt(path):
    rows = list(csv.DictReader(open(path)))
    return (np.array([float(r["vol_frac"]) for r in rows]),
            np.array([float(r["entropy"]) for r in rows]))


def read_rewards(path):
    """method -> list of per-round reward vectors."""
    out = {}
    for r in csv.DictReader(open(path)):
        cols = [k for k in r if k.startswith("client_")]
        cols.sort(key=lambda k: int(k.split("_")[1]))
        out.setdefault(r["method"], []).append(
            np.array([float(r[c]) for c in cols]))
    return out


def gt_for(vol, ent, gamma):
    gt = gamma * vol + (1.0 - gamma) * ent
    return gt / gt.sum()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="results/m3_ablation")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(args.dir, "rewards_*.csv")))
    if not files:
        sys.exit("no rewards_*.csv in %s; run simulation/run_m3_ablation.py "
                 "first" % args.dir)

    # (dataset, alpha, method, gamma) -> list of per-seed averaged fairness
    acc = {}
    for rp in files:
        m = STEM.search(os.path.basename(rp))
        if not m:
            print("  skipping unrecognised name: " + os.path.basename(rp))
            continue
        ds, a, seed = m.group("ds"), m.group("a"), m.group("s")
        gp = os.path.join(args.dir, "gt_%s_alpha%s_seed%s.csv" % (ds, a, seed))
        if not os.path.exists(gp):
            print("  missing " + os.path.basename(gp) + ", skipping")
            continue

        vol, ent = read_gt(gp)
        rewards = read_rewards(rp)

        # FedAVG derived rather than re-run: uniform reward every round
        n_clients = len(vol)
        n_rounds = len(next(iter(rewards.values())))
        rewards["fedavg"] = [np.ones(n_clients) / n_clients] * n_rounds

        for method, series in rewards.items():
            for g in GAMMAS:
                gt = gt_for(vol, ent, g)
                # same call as the live metric, including its epsilon
                vals = [fairness_index(gt, r + 1e-12) for r in series]
                acc.setdefault((ds, a, method, g), []).append(float(np.mean(vals)))

    rows = []
    for (ds, a, method, g), vals in sorted(acc.items()):
        v = np.array(vals)
        rows.append([ds, a, method, g, v.mean(), v.std(), len(v)])

    out = args.out or os.path.join(args.dir, "gamma_sensitivity.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "alpha_tag", "method", "gamma",
                    "fair_mean", "fair_std", "n_seeds"])
        w.writerows(rows)
    print("wrote " + out)

    # the reviewer's question: does the conclusion move with gamma?
    print("\nGT-Fairness vs. gamma (mean over seeds):")
    hdr = "  %-13s %-6s %-12s" % ("dataset", "alpha", "method")
    print(hdr + "".join("  g=%-5s" % g for g in GAMMAS) + "   spread")
    keys = sorted({(r[0], r[1], r[2]) for r in rows})
    for ds, a, method in keys:
        vals = [next((r[4] for r in rows
                      if (r[0], r[1], r[2], r[3]) == (ds, a, method, g)), None)
                for g in GAMMAS]
        if any(v is None for v in vals):
            continue
        print("  %-13s %-6s %-12s" % (ds, a, method) +
              "".join("  %.3f " % v for v in vals) +
              "   %.3f" % (max(vals) - min(vals)))


if __name__ == "__main__":
    main()
