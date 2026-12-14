"""Select the coverage rule on DEVELOPMENT partitions only (seeds 42, 123, 456).

Only the five rules declared in notes/fixes_plan_2026_12_09.md are candidates;
legacy is printed for reference. Held-out cells are never read: the file list
is built from DEV_SEEDS. Selection: best worst-case captured fraction.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import load, jain
from fl.reward_rules import rewards

D = "results/fixes_cov"
DEV_SEEDS = (42, 123, 456)
CAND = ("cov", "cov_mirror", "cov_shares", "cov_prod", "cov_three")
REF = ("legacy", "shares")

cells, table = [], {}
for ds in ("cifar10", "fashionmnist"):
    for s in DEV_SEEDS:
        sig, _ = load(os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s)))
        gt = np.loadtxt(os.path.join(D, "gt_%s_seed%d.csv" % (ds, s)),
                        delimiter=",", skiprows=1)[:, 0]
        ceil = jain(1 / gt)
        cells.append("%s/%d" % (ds[:5], s))
        for k in CAND + REF:
            rw = rewards(k, sig, 10)
            fair = np.mean([jain((rw[t] + 1e-12) / (gt + 1e-9))
                            for t in range(rw.shape[0])])
            table.setdefault(k, []).append((fair - ceil) / (1 - ceil))
        if "-v" in sys.argv:
            from fl.reward_rules import coverage
            cov = coverage(sig, 10).mean(0)
            rho = np.corrcoef(np.argsort(np.argsort(cov)),
                              np.argsort(np.argsort(gt)))[0, 1]
            print("%s/%d ceiling %.3f  Spearman(coverage, gt) %+.2f"
                  % (ds, s, ceil, rho))
print("\ncaptured fraction (%), development cells only")
print("%-12s" % "rule" + "".join("%12s" % c for c in cells) + "%8s%8s%6s" % ("mean", "min", ">leg"))
leg = table["legacy"]
for k in sorted(CAND, key=lambda k: -min(table[k])) + list(REF):
    v = table[k]
    print("%-12s" % k + "".join("%+11.1f%%" % (100 * x) for x in v)
          + "%+8.1f%+8.1f%4d/6" % (100 * np.mean(v), 100 * min(v),
                                   sum(a > b for a, b in zip(v, leg))))
