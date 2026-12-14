# Exploratory only: does agreement between signals predict when scoring helps,
# and does a fixed (untuned) gate toward equal pay remove the negative cells?
import sys, os
sys.path.insert(0, r"C:\Users\Dspike\Documents\PhD\blockchain-fl-poc")
import numpy as np
from evaluation.score_reward_rules import load, jain
from fl.reward_rules import rewards, coverage
D = "results/fixes_cov"
CELLS = [(d, s) for d in ("cifar10",) for s in (42, 123, 456, 789, 1011, 3033)] + \
        [("fashionmnist", s) for s in (42, 123, 456, 789, 1011, 2024)]
rk = lambda x: np.argsort(np.argsort(x)).astype(float)
def sp(a, b):
    if a.std() < 1e-12 or b.std() < 1e-12: return 0.0
    return np.corrcoef(rk(a), rk(b))[0, 1]
rows = []
print("%-18s%7s%8s%9s%9s%9s%9s" % ("cell", "headrm", "agree", "legacy", "3share", "gate-leg", "gate-3sh"))
for ds, s in CELLS:
    f = os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s))
    if not os.path.exists(f): continue
    sig, _ = load(f)
    gt = np.loadtxt(os.path.join(D, "gt_%s_seed%d.csv" % (ds, s)), delimiter=",", skiprows=1)[:, 0]
    ceil = jain(1 / gt); n = len(gt)
    cov = coverage(sig, 10); v = sig["val_acc"]; g = sig["grad_norm"]
    T = v.shape[0]; lam = np.zeros(T)
    for t in range(T):
        a = sig["active"][t]
        lam[t] = max(0.0, (sp(v[t][a], g[t][a]) + sp(v[t][a], cov[t][a]) + sp(g[t][a], cov[t][a])) / 3)
    out = {}
    for name in ("legacy", "cov_three"):
        rw = rewards(name, sig, 10)
        fair = lambda R: (np.mean([jain((R[t] + 1e-12) / (gt + 1e-9)) for t in range(T)]) - ceil) / (1 - ceil)
        eq = sig["active"] / sig["active"].sum(1, keepdims=True)
        out[name] = fair(rw); out["g" + name] = fair(lam[:, None] * rw + (1 - lam[:, None]) * eq)
    rows.append((1 - ceil, lam.mean(), out["legacy"], out["cov_three"], out["glegacy"], out["gcov_three"]))
    print("%-18s%7.3f%8.2f" % ("%s/%d" % (ds[:5], s), 1 - ceil, lam.mean())
          + "".join("%+8.1f%%" % (100 * x) for x in rows[-1][2:]))
R = np.array(rows)
print("\nSpearman(agreement, captured): legacy %+.2f  3share %+.2f ; Spearman(agreement, headroom) %+.2f"
      % (sp(R[:, 1], R[:, 2]), sp(R[:, 1], R[:, 3]), sp(R[:, 1], R[:, 0])))
print("min / mean / #negative:")
for j, nm in enumerate(("legacy", "3share", "gate-leg", "gate-3sh")):
    c = R[:, 2 + j]; print("  %-9s %+7.1f %+7.1f   %d" % (nm, 100 * c.min(), 100 * c.mean(), (c < 0).sum()))
