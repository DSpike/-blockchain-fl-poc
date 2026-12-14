"""Rule exploration on DEVELOPMENT partitions only (seeds 42, 123, 456).

Held-out cells are never read here: the file list is built from DEV_SEEDS.
"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import load, jain

D = "results/fixes"
DEV_SEEDS = (42, 123, 456)
C = 10
share = lambda x: x / (x.sum(1, keepdims=True) + 1e-12)


def fam(sig):
    v, g = sig["val_acc"], sig["grad_norm"]
    gain = np.maximum(v - 1.0 / C, 0)
    R = {"legacy": 0.7 * v + 0.3 * g, "valacc": v, "gain": gain,
         "gradnorm": g, "prod": gain * g}
    for w in (0.3, 0.5, 0.7):
        R["shares w=%.1f" % w] = w * share(gain) + (1 - w) * share(g)
        R["shares-v w=%.1f" % w] = w * share(v) + (1 - w) * share(g)
    for p in (0.5, 1.5, 2.0, 3.0):
        R["legacy^%.1f" % p] = (0.7 * v + 0.3 * g) ** p
        R["gain^%.1f" % p] = gain ** p
    R["sqrt(gain*g)"] = np.sqrt(gain * g)
    return R


def fairness(raw, sig, gt):
    raw = raw * sig["active"]
    out = []
    for t in range(raw.shape[0]):
        s = raw[t].sum()
        r = raw[t] / s if s > 1e-12 else sig["active"][t] / sig["active"][t].sum()
        out.append(jain((r + 1e-12) / (gt + 1e-9)))
    return float(np.mean(out))


cells, table = [], {}
for ds in ("cifar10", "fashionmnist"):
    for s in DEV_SEEDS:
        f = os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s))
        if not os.path.exists(f):
            continue
        sig, _ = load(f)
        gt = np.loadtxt(os.path.join(D, "gt_%s_seed%d.csv" % (ds, s)),
                        delimiter=",", skiprows=1)[:, 0]
        ceil = jain(1 / gt)
        cells.append("%s/%d" % (ds[:5], s))
        for k, raw in fam(sig).items():
            table.setdefault(k, []).append(
                (fairness(raw, sig, gt) - ceil) / (1 - ceil))
        if "-v" in sys.argv:
            v, g = sig["val_acc"].mean(0), sig["grad_norm"].mean(0)
            print("\n%s seed %d  ceiling %.3f" % (ds, s, ceil))
            print("  gt share  ", np.round(gt / gt.sum(), 3))
            print("  ValAcc    ", np.round(v, 3))
            print("  GradNorm  ", np.round(g, 3))
print("\ncaptured fraction of attainable range (%), development cells only")
print("%-18s" % "rule" + "".join("%13s" % c for c in cells) + "%9s%9s" % ("mean", "min"))
for k, v in sorted(table.items(), key=lambda kv: -min(kv[1])):
    print("%-18s" % k + "".join("%+12.1f%%" % (100 * x) for x in v)
          + "%+8.1f%+9.1f" % (100 * np.mean(v), 100 * min(v)))
