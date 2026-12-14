"""Verdict for notes/confirm_final_test_2026_12_12.md. Scores whichever cells exist."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import jain
D = "results/confirm_final"
cells = [(d, s) for s in (9191, 9292, 9393, 9494) for d in ("fashionmnist", "cifar10")]
def run(ds, s, m):
    f = os.path.join(D, "%s_seed%d_%s.csv" % (ds, s, m))
    if not os.path.exists(f): return None
    r = [x for x in csv.DictReader(open(f)) if x["method"] == m][0]
    return float(r["final_acc"]), float(r["mean_gt_fairness"])
T = []
print("%-16s %6s | %9s %9s | acc FairPoC / PoCL" % ("cell", "headr", "FairPoC", "PoCL"))
for ds, s in cells:
    gt = np.loadtxt(os.path.join(D, "gt_%s_seed%d.csv" % (ds, s)), delimiter=",", skiprows=1)[:, 0]
    c = jain(1 / gt); a, b = run(ds, s, "ours_final"), run(ds, s, "valscore")
    if not (a and b): print("%-16s pending" % ("%s/%d" % (ds[:5], s))); continue
    k = lambda f: 100 * (f - c) / (1 - c); T.append((k(a[1]), k(b[1])))
    print("%-16s %6.3f | %+8.1f%% %+8.1f%% | %.1f / %.1f" % ("%s/%d" % (ds[:5], s), 1 - c, k(a[1]), k(b[1]), 100 * a[0], 100 * b[0]))
if T:
    T = np.array(T); n = len(T)
    c1 = bool((T[:, 0] >= 0).all()); w = int((T[:, 0] > T[:, 1]).sum()); c2 = w >= 6
    c3 = bool(T[:, 0].mean() - T[:, 1].mean() >= 5); c4 = bool(T[:, 0].min() > T[:, 1].min())
    print("\nscored %d of 8 | mean %+.1f vs %+.1f | worst %+.1f vs %+.1f | wins %d" % (n, T[:, 0].mean(), T[:, 1].mean(), T[:, 0].min(), T[:, 1].min(), w))
    print("C1 %s | C2 %s | C3 %s | C4 %s%s" % (c1, c2, c3, c4, "" if n == 8 else "   (partial: not a verdict)"))
