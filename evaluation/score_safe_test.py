"""Verdict for notes/safe_rule_test_2026_12_11.md. Scores whichever cells exist."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import load, jain
from fl.reward_rules import rewards

D = "results/safe_test"
CELLS = [(d, s) for s in (1111, 2222, 3333, 4444) for d in ("fashionmnist", "cifar10")]
def true_run(ds, s, m):
    f = os.path.join(D, "%s_seed%d_%s.csv" % (ds, s, m))
    if not os.path.exists(f): return None
    r = [x for x in csv.DictReader(open(f)) if x["method"] == m][0]
    return float(r["final_acc"]), float(r["mean_gt_fairness"])
print("%-18s%6s |%9s%9s |%9s%9s%9s | %s" % ("cell", "headr", "ours_pf", "PoCL", "off:corr", "off:PoCL", "off:depl", "acc pf/PoCL/FedAVG"))
T = []
for ds, s in CELLS:
    tag = "%s/%d" % (ds[:5], s)
    g = os.path.join(D, "gt_%s_seed%d.csv" % (ds, s))
    sg = os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s))
    pf, po, fa = true_run(ds, s, "ours_pf"), true_run(ds, s, "valscore"), true_run(ds, s, "fedavg")
    if not (os.path.exists(sg) and pf and po):
        print("%-18s pending" % tag); continue
    gt = np.loadtxt(g, delimiter=",", skiprows=1)[:, 0]; ceil = jain(1 / gt)
    cap = lambda f: (f - ceil) / (1 - ceil)
    sig, _ = load(sg); R = sig["val_acc"].shape[0]
    off = lambda rule, sg_: cap(np.mean([jain((rw[t] + 1e-12) / (gt + 1e-9)) for rw in [rewards(rule, sg_, 10)] for t in range(R)]))
    allp = dict(sig); allp["active"] = ~(np.cumsum(sig["slashed"], 0) > 0)
    row = [1 - ceil, cap(pf[1]), cap(po[1]), off("legacy", allp), off("valacc", allp), off("legacy", sig)]
    T.append(row)
    print("%-18s%6.3f |%+8.1f%%%+8.1f%% |%+8.1f%%%+8.1f%%%+8.1f%% | %.1f / %.1f / %s" % ((tag,) + tuple([row[0]] + [100 * x for x in row[1:]])
          + (100 * pf[0], 100 * po[0], ("%.1f" % (100 * fa[0])) if fa else "-")))
if T:
    T = np.array(T); n = len(T)
    s1 = bool(np.all((T[:, 1] >= 0) | (T[:, 0] < 0.07)))
    wins = int((T[:, 1] > T[:, 2]).sum()); s2 = wins >= 6
    s3 = bool(T[:, 1].mean() - T[:, 2].mean() >= 0.05 and T[:, 3].mean() > T[:, 4].mean())
    s4 = bool(T[:, 1].min() > T[:, 2].min() and T[:, 3].min() > T[:, 4].min())
    print("\nscored %d of 8" % n)
    print("mean   ours_pf %+.1f  PoCL %+.1f | offline corrected %+.1f  PoCL rule %+.1f" % tuple(100 * T[:, j].mean() for j in (1, 2, 3, 4)))
    print("worst  ours_pf %+.1f  PoCL %+.1f | offline corrected %+.1f  PoCL rule %+.1f" % tuple(100 * T[:, j].min() for j in (1, 2, 3, 4)))
    print("wins vs PoCL as implemented %d/%d | offline corrected vs PoCL rule %d/%d" % (wins, n, int((T[:, 3] > T[:, 4]).sum()), n))
    print("S1 %s | S2 %s | S3 %s | S4 %s%s" % (s1, s2, s3, s4, "" if n == 8 else "   (partial: not a verdict)"))
