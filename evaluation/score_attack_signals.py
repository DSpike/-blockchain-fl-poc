"""Offline replay of payment rules on simple-attack runs (results/attack_signals).
Per rule: attacker earnings relative to a fair 1/n share, honest-client fairness
(headroom captured among honest clients), attacker slashed or not.
Rules: max/mc = GradNorm max-normalised / median-clipped; dep = filtered clients
paid 0 (deployed); pf = filtered clients paid by score (correction); PoCL = ValAcc,
own 2-sigma filter, paid 0 if filtered (as specified) or paid (corrected)."""
import sys, os, csv, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import jain

D = sys.argv[1] if len(sys.argv) > 1 else "results/attack_signals"

def read(path):
    R = list(csv.DictReader(open(path)))
    T = max(int(r["round"]) for r in R); n = max(int(r["client"]) for r in R) + 1
    S = {k: np.zeros((T, n)) for k in ("val_acc", "grad_norm", "raw_norm", "active", "slashed")}
    A = None
    for r in R:
        t, i = int(r["round"]) - 1, int(r["client"])
        for k in S: S[k][t, i] = float(r[k])
        if r["is_attacker"] == "1": A = i
    return S, A

def replay(raw, pay_filtered):
    T, n = raw.shape; bl = np.zeros(n, bool); W = np.zeros((T, n)); slashed_any = np.zeros(n, bool)
    for t in range(T):
        r = raw[t]; s = r / (r.sum() + 1e-9)
        keep = r >= r.mean() - 2 * r.std()
        sl = (s < 0.3 / n) & ~bl; bl |= sl; slashed_any |= sl
        paid = ~bl if pay_filtered else (keep & ~bl)
        if not paid.any(): paid = ~bl
        w = s * paid; W[t] = w / (w.sum() + 1e-12)
    return W, slashed_any

def find_gt(ds, s):
    for d in (D, "results/fixes_cov", "results/fixes"):
        g = os.path.join(d, "gt_%s_seed%d.csv" % (ds, s))
        if os.path.exists(g): return np.loadtxt(g, delimiter=",", skiprows=1)[:, 0]

rows = []
for f in sorted(glob.glob(os.path.join(D, "signals_*_seed*_*.csv"))):
    m = re.search(r"signals_(\w+?)_seed(\d+)_(\w+)\.csv", f); ds, s, at = m.group(1), int(m.group(2)), m.group(3)
    if at == "none": continue
    S, A = read(f); gt = find_gt(ds, s); T, n = S["val_acc"].shape
    H = np.arange(n) != A; ceil = jain(1 / gt[H])
    med = np.median(S["raw_norm"], axis=1, keepdims=True) + 1e-9
    gmc = np.minimum(S["raw_norm"], med) / med
    rules = {"max+dep": (0.7 * S["val_acc"] + 0.3 * S["grad_norm"], False),
             "max+pf":  (0.7 * S["val_acc"] + 0.3 * S["grad_norm"], True),
             "mc+dep":  (0.7 * S["val_acc"] + 0.3 * gmc, False),
             "mc+pf":   (0.7 * S["val_acc"] + 0.3 * gmc, True),
             "PoCL":    (S["val_acc"], False),
             "PoCL+pf": (S["val_acc"], True)}
    # validation: deployed max replay must reproduce the logged slashing
    _, sl = replay(rules["max+dep"][0], False)
    ok = bool((sl == (S["slashed"].sum(0) > 0)).all())
    for name, (raw, pf) in rules.items():
        W, sl = replay(raw, pf)
        atk = W[:, A].mean() * n
        fair = np.mean([jain((W[t, H] + 1e-12) / gt[H]) for t in range(T)])
        rows.append((at, ds, s, name, atk, (fair - ceil) / (1 - ceil), bool(sl[A]), ok,
                     S["active"][:, A].mean()))
print("%-9s %-12s %5s %-8s | %8s %9s %7s | logged: atk in agg" % ("attack", "data", "seed", "rule", "atk x", "honest cap", "slashed"))
for r in rows:
    print("%-9s %-12s %5d %-8s | %7.2fx %+8.1f%% %7s | %.2f%s" % (r[0], r[1], r[2], r[3], r[4], 100 * r[5], r[6], r[8], "" if r[7] else "  (SLASH REPLAY MISMATCH)"))
