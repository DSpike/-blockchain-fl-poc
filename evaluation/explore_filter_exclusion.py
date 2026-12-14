# Exploratory: how much of the below-ceiling loss is the 2-sigma filter
# zeroing an honest client's reward, rather than the reward weights?
import sys, os
sys.path.insert(0, r"C:\Users\Dspike\Documents\PhD\blockchain-fl-poc")
import numpy as np
from evaluation.score_reward_rules import load, jain
from fl.reward_rules import rewards, coverage
D = "results/fixes_cov"
CELLS = [("cifar10", s) for s in (42, 123, 456, 789, 1011, 3033)] + \
        [("fashionmnist", s) for s in (42, 123, 456, 789, 1011, 2024)]
print("%-12s%8s%9s%9s%10s%10s%10s%10s" % ("cell", "headrm", "dropped", "rounds", "legacy", "leg-all", "cov3-all", "covprod-all"))
acc = []
for ds, s in CELLS:
    f = os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s))
    if not os.path.exists(f): continue
    sig, _ = load(f)
    gt = np.loadtxt(os.path.join(D, "gt_%s_seed%d.csv" % (ds, s)), delimiter=",", skiprows=1)[:, 0]
    ceil = jain(1 / gt); T, n = sig["val_acc"].shape
    cap = lambda R: (np.mean([jain((R[t] + 1e-12) / (gt + 1e-9)) for t in range(T)]) - ceil) / (1 - ceil)
    act = sig["active"]
    allsig = dict(sig); allsig["active"] = np.ones_like(act, dtype=bool)
    row = [cap(rewards("legacy", sig, 10))] + [cap(rewards(r, allsig, 10)) for r in ("legacy", "cov_three", "cov_prod")]
    acc.append(row)
    print("%-12s%8.3f%9.2f%8.0f%%" % ("%s/%d" % (ds[:5], s), 1 - ceil, (~act).sum() / T, 100 * ((~act).any(1)).mean())
          + "".join("%+9.1f%%" % (100 * x) for x in row))
A = np.array(acc)
print("\nmin / mean / #negative")
for j, nm in enumerate(("legacy", "leg-all", "cov3-all", "covprod-all")):
    print("  %-12s %+7.1f %+7.1f   %d" % (nm, 100 * A[:, j].min(), 100 * A[:, j].mean(), (A[:, j] < 0).sum()))
