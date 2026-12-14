"""Offline: median-clip GradNorm + pay-filtered vs max-norm + pay-filtered vs PoCL rule,
on every clean signal-logged partition. Same replay conventions as score_safe_test.py."""
import sys, os, csv, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import load, jain
from fl.reward_rules import rewards

seen, rows = set(), []
for d in ("results/safe_test", "results/fixes_filter", "results/fixes_cov", "results/fixes"):
    for sg in sorted(glob.glob(os.path.join(d, "signals_*_none.csv"))):
        m = re.search(r"signals_(\w+?)_seed(\d+)_none", sg); ds, s = m.group(1), int(m.group(2))
        if (ds, s) in seen: continue
        g = os.path.join(d, "gt_%s_seed%d.csv" % (ds, s))
        if not os.path.exists(g): continue
        seen.add((ds, s))
        gt = np.loadtxt(g, delimiter=",", skiprows=1)[:, 0]; ceil = jain(1 / gt)
        sig, _ = load(sg); T, n = sig["val_acc"].shape
        raw = np.zeros((T, n))
        for r in csv.DictReader(open(sg)):
            raw[int(r["round"]) - 1, int(r["client"])] = float(r["raw_norm"])
        med = np.median(raw, axis=1, keepdims=True) + 1e-9
        paid = ~(np.cumsum(sig["slashed"], 0) > 0)
        cap = lambda rw: (np.mean([jain((rw[t] * paid[t] + 1e-12) / (gt + 1e-9)) for t in range(T)]) - ceil) / (1 - ceil)
        mx = 0.7 * sig["val_acc"] + 0.3 * sig["grad_norm"]
        mc = 0.7 * sig["val_acc"] + 0.3 * np.minimum(raw, med) / med
        allp = dict(sig); allp["active"] = paid
        rows.append((ds, s, 1 - ceil, cap(mx), cap(mc), cap(rewards("valacc", allp, 10))))
print("%-13s%6s%7s | %8s %8s %8s" % ("data", "seed", "headr", "max+pf", "mc+pf", "PoCLrule"))
for r in sorted(rows):
    print("%-13s%6d%7.3f | %+7.1f%% %+7.1f%% %+7.1f%%" % (r[0], r[1], r[2], 100*r[3], 100*r[4], 100*r[5]))
A = np.array([r[2:] for r in rows])
print("\nN=%d  mean max+pf %+.1f  mc+pf %+.1f  PoCL %+.1f" % (len(A), *(100*A[:, 1:].mean(0))))
print("worst        %+.1f        %+.1f        %+.1f" % tuple(100*A[:, 1:].min(0)))
print("below ceiling (headroom>=0.07): max %d  mc %d  PoCL %d" % tuple(int(((A[:, j] < 0) & (A[:, 0] >= .07)).sum()) for j in (1, 2, 3)))
print("mc+pf beats PoCL %d/%d ; mc+pf >= max+pf %d/%d" % ((A[:, 2] > A[:, 3]).sum(), len(A), (A[:, 2] >= A[:, 1]).sum(), len(A)))
