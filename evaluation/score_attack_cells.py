"""Attack cells of results/fixes_cov: attacker reward share (x equal share and
relative to the same client in the clean run) under the deployed rule and
under pay-filtered, final accuracy, slashing, filter drops."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import csv
import numpy as np
from evaluation.score_reward_rules import load
from fl.reward_rules import rewards

D = "results/fixes_cov"
ATT = ("adaptive_median", "stale_median", "adaptive_graze", "stale_graze", "adaptive_mimic")
def shares(sig):
    black = np.cumsum(sig["slashed"], 0) > 0
    paid = dict(sig); paid["active"] = ~black
    n = sig["val_acc"].shape[1]
    return rewards("legacy", sig, 10).mean(0) * n, rewards("legacy", paid, 10).mean(0) * n
acc = lambda f: float(list(csv.DictReader(open(f.replace("signals_", "acc_"))))[-1]["acc"])
print("%-13s%-16s%7s | %8s%9s | %8s%9s | %8s%8s%8s" % ("cell", "attack", "acc", "dep x", "vs clean", "payf x", "vs clean", "atk drop", "atk slsh", "hon slsh"))
for ds in ("cifar10", "fashionmnist"):
    for s in (42, 789):
        f0 = os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s))
        sig0, _ = load(f0); d0, p0 = shares(sig0)
        print("%-13s%-16s%7.3f" % ("%s/%d" % (ds[:5], s), "none", acc(f0)))
        for a in ATT:
            f = os.path.join(D, "signals_%s_seed%d_%s.csv" % (ds, s, a))
            if not os.path.exists(f): print("%-13s%-16s missing" % ("", a)); continue
            sig, k = load(f); d, p = shares(sig)
            hon = sig["slashed"].sum() - sig["slashed"][:, k].sum()
            print("%-13s%-16s%7.3f | %8.2f%9.2f | %8.2f%9.2f | %7.0f%%%8d%8d" % ("", a, acc(f), d[k], d[k] / d0[k], p[k], p[k] / p0[k],
                  100 * (~sig["active"][:, k]).mean(), int(sig["slashed"][:, k].sum()), int(hon)))
