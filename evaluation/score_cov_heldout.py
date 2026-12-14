"""Held-out verdict for the frozen coverage rule (cov_prod); see
notes/fixes_plan_2026_12_09.md. Scores whichever held-out clean cells exist."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import load, jain
from fl.reward_rules import rewards

D = "results/fixes_cov"
HELD = [("cifar10", 789), ("cifar10", 1011), ("cifar10", 3033),
        ("fashionmnist", 789), ("fashionmnist", 1011), ("fashionmnist", 2024)]
RULES = ("cov_prod", "legacy", "cov_shares", "cov_three", "shares")
print("%-18s%9s" % ("cell", "headroom") + "".join("%12s" % r for r in RULES))
win = below = n = 0
for ds, s in HELD:
    f = os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s))
    if not os.path.exists(f):
        print("%-18s  pending" % ("%s/%d" % (ds, s))); continue
    sig, _ = load(f)
    gt = np.loadtxt(os.path.join(D, "gt_%s_seed%d.csv" % (ds, s)),
                    delimiter=",", skiprows=1)[:, 0]
    ceil = jain(1 / gt); c = {}
    for k in RULES:
        rw = rewards(k, sig, 10)
        c[k] = (np.mean([jain((rw[t] + 1e-12) / (gt + 1e-9))
                         for t in range(rw.shape[0])]) - ceil) / (1 - ceil)
    n += 1; win += c["cov_prod"] > c["legacy"]; below += c["cov_prod"] < 0
    print("%-18s%9.3f" % ("%s/%d" % (ds, s), 1 - ceil)
          + "".join("%+11.1f%%" % (100 * c[k]) for k in RULES))
print("\ncov_prod beats legacy in %d of %d scored; below ceiling in %d" % (win, n, below))
