"""Offline checks for a zero-update slash rule (slash if raw update norm < eps * round median).
1) Honest clients: smallest ratio raw_norm / round median over every logged run (clean + attack).
2) Late-start free-rider: replay FairPoC (mc+pf) and PoCL on the free-rider logs with the attack
   treated as starting at round k (rounds < k dropped), with and without the zero-update rule."""
import sys, os, csv, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import jain

def read(path):
    R = list(csv.DictReader(open(path)))
    T = max(int(r["round"]) for r in R); n = max(int(r["client"]) for r in R) + 1
    S = {k: np.zeros((T, n)) for k in ("val_acc", "grad_norm", "raw_norm")}; A = None
    for r in R:
        t, i = int(r["round"]) - 1, int(r["client"])
        for k in S: S[k][t, i] = float(r[k])
        if r["is_attacker"] == "1": A = i
    return S, A

# 1) honest clients
lo, where = 9.0, None
files = [f for d in ("results/safe_test", "results/fixes_filter", "results/fixes_cov", "results/fixes", "results/attack_signals")
         for f in glob.glob(os.path.join(d, "signals_*.csv"))]
for f in files:
    S, A = read(f); med = np.median(S["raw_norm"], 1, keepdims=True)
    r = S["raw_norm"] / med
    if A is not None: r[:, A] = np.inf
    if r.min() < lo: lo, where = r.min(), (os.path.basename(f), int(np.unravel_index(r.argmin(), r.shape)[0]) + 1)
print("runs checked: %d | smallest honest raw_norm/median: %.3f (%s, round %d)" % (len(files), lo, *where))

# 2) late-start free-rider replay
def replay(raw, norm, pay_filtered, eps):
    T, n = raw.shape; bl = np.zeros(n, bool); W = np.zeros((T, n))
    for t in range(T):
        r = raw[t]; s = r / (r.sum() + 1e-9); keep = r >= r.mean() - 2 * r.std()
        zero = norm[t] < eps * np.median(norm[t]) if eps > 0 else np.zeros(n, bool)
        bl |= ((s < 0.3 / n) | zero) & ~bl
        paid = ~bl if pay_filtered else (keep & ~bl)
        if not paid.any(): paid = ~bl
        w = s * paid; W[t] = w / (w.sum() + 1e-12)
    return W, bl
print("\nlate-start free-rider: attacker earnings (x fair share)")
print("%-24s %5s | %8s %10s %8s" % ("run", "start", "FairPoC", "FairPoC+0", "PoCL"))
for f in sorted(glob.glob("results/attack_signals/signals_*_freerider.csv")):
    S, A = read(f)
    for k in (1, 5, 10):
        sl = slice(k - 1, None); va, rn = S["val_acc"][sl], S["raw_norm"][sl]
        med = np.median(rn, 1, keepdims=True) + 1e-9
        mc = 0.7 * va + 0.3 * np.minimum(rn, med) / med
        n = va.shape[1]
        e1 = replay(mc, rn, True, 0)[0][:, A].mean() * n
        e2 = replay(mc, rn, True, 0.01)[0][:, A].mean() * n
        e3 = replay(va, rn, False, 0)[0][:, A].mean() * n
        print("%-24s %5d | %7.2fx %9.2fx %7.2fx" % (re.sub(r"signals_|_freerider.csv", "", os.path.basename(f)), k, e1, e2, e3))
