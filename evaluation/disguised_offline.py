"""Offline check (2026-12-16): what does each reward rule pay a disguised free-rider at honest update magnitude?
Attacks: noisemed (global + isotropic noise rescaled to the honest median norm) and replay (global + last global update
rescaled to the median norm); none (clean) as the reference. Trajectories: results/screen_scores/*.npz, one neutral
trajectory per run (uniform, median-clipped aggregation over all clients), so every rule is scored on identical
submissions. Rules computable from the logged signals (val_acc, update norm, partition sizes):
  FairPoC      0.7 val_acc + 0.3 min(norm, med)/med, zero rule any round, slash share < 0.3/n from round 2
  FairPoC-max  same pipeline with norm/max
  NormOnly     same pipeline with min(norm, med)/med only
  NormProp     pay ~ raw norm
  FLARE        evaluation.replay_final.flare_payments, c = 0.001 (as in review2_replays)
  AccProp      pay ~ val_acc, zero rule, clients below mean - 2 std withheld that round (PoCL-style filter)
  DataSize     pay ~ n_i (blind to the update)
Rules that need per-client gradients or server-side updates (ShapFed, CGSV, GTG, CFFL, FLTrust, Krum, BLADE-FL) are
not computable from these logs. Earnings are mean over rounds of attacker share x n; the same client's earnings on
the clean trajectory of the same partition are reported for reference.
Writes results/disguised_offline.txt (refuses to overwrite)."""
import os, sys, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.replay_final import flare_payments

D = "results/screen_scores"; OUT = "results/disguised_offline.txt"


def pipeline(raw, norm):
    T, n = raw.shape; bl = np.zeros(n, bool); W = np.zeros((T, n))
    for t in range(T):
        r = raw[t]; sh = r / (r.sum() + 1e-12)
        new = norm[t] < 0.01 * np.median(norm[t])
        if t >= 1: new |= sh < 0.3 / n
        bl |= new; paid = ~bl if (~bl).any() else np.ones(n, bool)
        w = r * paid; W[t] = w / (w.sum() + 1e-12)
    return W


def accprop(va, norm):
    T, n = va.shape; W = np.zeros((T, n))
    for t in range(T):
        r = np.where(norm[t] < 0.01 * np.median(norm[t]), 0.0, va[t])
        paid = r >= r.mean() - 2 * r.std()
        w = r * paid; W[t] = w / (w.sum() + 1e-12)
    return W


def rules(d):
    va, nm = d["val_acc"], d["norm"]; T, n = va.shape
    med = np.median(nm, 1, keepdims=True) + 1e-12; mx = nm.max(1, keepdims=True) + 1e-12
    cn = np.minimum(nm, med) / med
    return {"FairPoC": pipeline(0.7 * va + 0.3 * cn, nm),
            "FairPoC-max": pipeline(0.7 * va + 0.3 * nm / mx, nm),
            "NormOnly": pipeline(cn, nm),
            "NormProp": nm / nm.sum(1, keepdims=True),
            "FLARE": flare_payments({"raw_norm": nm}, 0.001),
            "AccProp": accprop(va, nm),
            "DataSize": np.tile(d["sizes"] / d["sizes"].sum(), (T, 1))}


def earn(W, a):
    return W[:, a].mean() * W.shape[1], int((W[:, a] * W.shape[1] > 1).sum())


if os.path.exists(OUT): sys.exit("refusing to overwrite " + OUT)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    print(__doc__)
    R = ["FairPoC", "FairPoC-max", "NormOnly", "NormProp", "FLARE", "AccProp", "DataSize"]
    for at in ("noisemed", "replay"):
        print("\n== %s: attacker earnings (x equal share) / rounds above equal share; clean same client in brackets ==" % at)
        print("%-24s" % "run" + "".join("%-20s" % k for k in R))
        for ds in ("cifar10", "fashionmnist"):
            for s in (42, 789):
                f = os.path.join(D, "%s_seed%d_%s.npz" % (ds, s, at)); c = os.path.join(D, "%s_seed%d_none.npz" % (ds, s))
                if not (os.path.exists(f) and os.path.exists(c)): print("%s s%d missing" % (ds, s)); continue
                d, dc = np.load(f), np.load(c); a = int(d["attackers"][0])
                Wa, Wc = rules(d), rules(dc); row = "%-24s" % ("%s s%d" % (ds, s))
                for k in R:
                    e, r = earn(Wa[k], a); ec, _ = earn(Wc[k], a)
                    row += "%-20s" % ("%.2f/%2d [%.2f]" % (e, r, ec))
                print(row)
open(OUT, "w").write(buf.getvalue()); print(buf.getvalue())
