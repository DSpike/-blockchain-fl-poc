"""Score every reward rule on the signals logged by simulation/run_fixes.py.

For each run: round-averaged GT-Fairness of each rule, the fraction of the
attainable range it captures (against that partition's own ceiling), and, for
attack runs, the attacker's reward share relative to an equal share and to
the same client's share in the clean run.

    python evaluation/score_reward_rules.py results/fixes
"""
import sys, os, csv, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from fl.reward_rules import RULES, NEEDS_PROFILE, rewards

N_CLASSES = {"cifar10": 10, "fashionmnist": 10}


def jain(x):
    return x.sum() ** 2 / (len(x) * (x ** 2).sum() + 1e-9)


def load(path):
    R = list(csv.DictReader(open(path)))
    T = max(int(r["round"]) for r in R)
    n = max(int(r["client"]) for r in R) + 1
    sig = {k: np.zeros((T, n)) for k in
           ("val_acc", "grad_norm", "loo", "legacy_score", "active", "slashed")}
    atk = None
    C = sum(1 for k in R[0] if k.startswith("ph"))
    if C:
        sig["pred_hist"] = np.zeros((T, n, C))
        sig["recall"] = np.zeros((T, n, C))
    scalar = [k for k in sig if k not in ("pred_hist", "recall")]
    for r in R:
        t, i = int(r["round"]) - 1, int(r["client"])
        for k in scalar:
            sig[k][t, i] = float(r[k])
        for c in range(C):
            sig["pred_hist"][t, i, c] = float(r["ph%d" % c])
            sig["recall"][t, i, c] = float(r["rc%d" % c])
        if r["is_attacker"] == "1":
            atk = i
    sig["active"] = sig["active"] > 0.5
    return sig, atk


def main(d):
    out = []
    files = sorted(glob.glob(os.path.join(d, "signals_*.csv")))
    clean_share = {}
    parsed = []
    for f in files:
        m = re.match(r"signals_(cifar10|fashionmnist)_seed(\d+)_(.+)\.csv",
                     os.path.basename(f))
        parsed.append((m.group(3) != "none", f, m.group(1), int(m.group(2)),
                       m.group(3)))
    for _, f, ds, seed, attack in sorted(parsed):      # clean runs first
        sig, atk = load(f)
        gt = np.loadtxt(os.path.join(d, "gt_%s_seed%d.csv" % (ds, seed)),
                        delimiter=",", skiprows=1)[:, 0]
        ceil = jain(1.0 / gt)
        acc = [float(r["acc"]) for r in csv.DictReader(
            open(f.replace("signals_", "acc_")))]
        n = len(gt)
        for rule in RULES:
            if rule in NEEDS_PROFILE and "pred_hist" not in sig:
                continue
            rw = rewards(rule, sig, N_CLASSES[ds])
            fair = np.mean([jain((rw[t] + 1e-12) / (gt + 1e-9))
                            for t in range(rw.shape[0])])
            share = rw.mean(0) * n
            row = {"dataset": ds, "seed": seed, "attack": attack, "rule": rule,
                   "rounds": rw.shape[0], "final_acc": acc[-1],
                   "ceiling": ceil, "headroom": 1 - ceil, "gt_fairness": fair,
                   "captured": (fair - ceil) / (1 - ceil),
                   "honest_slashed": int(sig["slashed"].sum()
                                         - (sig["slashed"][:, atk].sum()
                                            if atk is not None else 0)),
                   "attacker_share_x": "", "attacker_vs_clean": "",
                   "attacker_slashed": ""}
            if attack == "none":
                clean_share[(ds, seed, rule)] = share
            else:
                a = atk if atk is not None else 0
                row["attacker_share_x"] = share[a]
                row["attacker_slashed"] = int(sig["slashed"][:, a].sum())
                c = clean_share.get((ds, seed, rule))
                if c is not None and c[a] > 1e-9:
                    row["attacker_vs_clean"] = share[a] / c[a]
            out.append(row)
    if not out:
        sys.exit("no signals_*.csv in " + d)
    path = os.path.join(d, "rule_scores.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    f4 = lambda v: "%.3f" % v if v != "" else "  -  "
    print("%-12s %4s %-15s %-7s %6s %7s %8s %8s %8s %8s" % (
        "dataset", "seed", "attack", "rule", "acc", "ceiling", "fairness",
        "captured", "atk x", "vs clean"))
    for r in out:
        print("%-12s %4d %-15s %-7s %6.2f %7.3f %8.3f %+7.1f%% %8s %8s" % (
            r["dataset"], r["seed"], r["attack"], r["rule"],
            100 * r["final_acc"], r["ceiling"], r["gt_fairness"],
            100 * r["captured"], f4(r["attacker_share_x"]),
            f4(r["attacker_vs_clean"])))
    print("written: " + path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/fixes")
