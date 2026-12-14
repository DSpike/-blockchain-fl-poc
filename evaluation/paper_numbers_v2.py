"""Every replay number cited in the paper, from results/signals_v2 (one data source)."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.replay_final import read, payments, flare_payments, aggregator_payments
from evaluation.baseline_cffl import cffl_payments
from evaluation.score_reward_rules import jain
D = "results/signals_v2"
M = ["FairPoC", "PoCL-nofilter", "FLARE", "CFFL", "BLADE-FL", "FLTrust", "Krum", "FairPoC-max"]
def W_of(S, k, c=0.001):
    if k == "FLARE": return flare_payments(S, c)
    if k == "CFFL": return cffl_payments(S)
    if k in ("BLADE-FL", "FLTrust", "Krum"): return aggregator_payments(S, k)
    return payments(S, k)[0]
def kap(W, gt, idx=None):
    g = gt if idx is None else gt[idx]; w = W if idx is None else W[:, idx]; c = jain(1 / g)
    return 100 * (np.mean([jain((w[t] + 1e-12) / g) for t in range(len(w))]) - c) / (1 - c)
gtf = lambda ds, s: np.loadtxt(os.path.join(D, "gt_%s_seed%s.csv" % (ds, s)), delimiter=",", skiprows=1)[:, 0]
rows, tags, names, coll = [], [], [], 0
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); gt = gtf(ds, s)
    rows.append([1 - jain(1 / gt)] + [kap(W_of(S, k), gt) for k in M]); tags.append(ds); names.append("%s %s" % (ds, s))
    coll += int((cffl_payments(S)[-1] > 0).sum() == 1)
A = np.array(rows); m = A[:, 0] >= .07; tags = np.array(tags)
print("CLEAN n=%d (C10 %d FM %d), headroom range %.3f-%.3f, >=0.07: %d" % (len(A), (tags == "cifar10").sum(), (tags == "fashionmnist").sum(), A[:, 0].min(), A[:, 0].max(), m.sum()))
for j, k in enumerate(M, 1):
    print("  %-13s mean %+6.1f worst %+7.1f (%s) below %d/%d | FairPoC fairer %d/26 | C10 %+6.1f FM %+6.1f" % (k, A[:, j].mean(), A[:, j].min(), names[int(A[:, j].argmin())], (A[m, j] < 0).sum(), m.sum(), (A[:, 1] > A[:, j]).sum(), A[tags == "cifar10", j].mean(), A[tags == "fashionmnist", j].mean()))
print("  PoCL wins on:", [names[i] for i in range(26) if A[i, 2] > A[i, 1]])
print("  CFFL collapsed to one client: %d/26" % coll)
for c in (0.001, 0.01, 0.1, 1.0):
    v = []
    for f in sorted(glob.glob(D + "/signals_*_none.csv")):
        ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); v.append(kap(flare_payments(S, c), gtf(ds, s)))
    v = np.array(v); print("  FLARE c=%g mean %+.1f worst %+.1f below %d/22" % (c, v.mean(), v.min(), (v[m] < 0).sum()))
for at in ("gradscale", "labelflip", "freerider"):
    E = {k: [] for k in M}; K = {k: [] for k in M}
    for f in sorted(glob.glob(D + "/signals_*_%s.csv" % at)):
        ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A_ = read(f); gt = gtf(ds, s); H = np.arange(10) != A_
        for k in M:
            W = W_of(S, k); E[k].append(W[:, A_].mean() * 10); K[k].append(kap(W, gt, H))
    print("ATTACK", at)
    for k in M:
        print("  %-13s earn %.2f-%.2f (mean %.2f) honest mean %+6.1f [%s] FairPoC honest better %d/4" % (k, min(E[k]), max(E[k]), np.mean(E[k]), np.mean(K[k]), " ".join("%+.1f" % x for x in K[k]), sum(a > b for a, b in zip(K["FairPoC"], K[k]))))
# late-start free-rider
print("LATE-START free-rider (rounds < k dropped):")
for f in sorted(glob.glob(D + "/signals_*_freerider.csv")):
    S, A_ = read(f); out = []
    for k0 in (5, 10):
        Sk = {kk: v[k0 - 1:] for kk, v in S.items()}
        sc = 0.7 * Sk["val_acc"] + 0.3 * np.minimum(Sk["raw_norm"], np.median(Sk["raw_norm"], 1, keepdims=True)) / (np.median(Sk["raw_norm"], 1, keepdims=True) + 1e-9)
        out.append("k=%d FairPoC %.2f PoCL %.2f" % (k0, payments(Sk, "FairPoC")[0][:, A_].mean() * 10, payments(Sk, "PoCL-nofilter")[0][:, A_].mean() * 10))
    print("  ", os.path.basename(f), "|", " | ".join(out))
