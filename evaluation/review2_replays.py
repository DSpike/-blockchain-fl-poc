"""Second professor review (2026-12-14), items M5 and M6, by replay on results/signals_v2 (no training).
M5: two extra reward rules, a data-size rule (pay ~ n_i) and a norm-only rule (beta_p = 1, the FairPoC pipeline with
    alpha_p = 0; plus a raw-norm-proportional rule close to TFFL's Eq. 20), and kappa under gt with
    gamma in {0, 0.25, 0.5, 0.75, 1} (gt = gamma vol_frac + (1 - gamma) entropy, normalised).
M6: paired tests over the 26 clean partitions (Wilcoxon signed-rank and exact sign test, Holm-corrected over the
    comparisons made), medians and means of kappa.
Also attacker earnings (x equal share) for the new rules on the 12 attack runs.
Trajectories: simulation/run_fixes.py (legacy max-normalised FairPoC decides filter and slash, kept clients averaged
uniformly), identical for every rule. Writes results/review2_replays.txt via stdout redirect."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.stats import wilcoxon, binomtest
from evaluation.replay_final import read, payments, flare_payments, aggregator_payments
from evaluation.baseline_cffl import cffl_payments
from evaluation.score_reward_rules import jain
D = "results/signals_v2"; FLARE_C = 0.001


def comps(ds, s):
    a = np.loadtxt(os.path.join(D, "gt_%s_seed%s.csv" % (ds, s)), delimiter=",", skiprows=1)
    return a[:, 1], a[:, 2]          # vol_frac, entropy


def gt_of(vol, ent, g):
    x = g * vol + (1 - g) * ent; return x / x.sum()


def pipeline(S, raw):
    """FairPoC settlement (zero rule any round, threshold from round 2, pay all non-slashed by score) on scores raw."""
    T, n = raw.shape; bl = np.zeros(n, bool); W = np.zeros((T, n))
    for t in range(T):
        r = raw[t]; sh = r / (r.sum() + 1e-12)
        new = S["raw_norm"][t] < 0.01 * np.median(S["raw_norm"][t])
        if t >= 1: new |= sh < 0.3 / n
        bl |= new; paid = ~bl if (~bl).any() else np.ones(n, bool)
        w = r * paid; W[t] = w / (w.sum() + 1e-12)
    return W


def W_of(S, k, tag, vol):
    T, n = S["val_acc"].shape
    if k == "FLARE": return flare_payments(S, FLARE_C)
    if k == "CFFL": return cffl_payments(S)
    if k in ("BLADE-FL", "FLTrust", "Krum"): return aggregator_payments(S, k)
    if k in ("ShapFed", "CGSV", "GTG", "PoCL"):
        pre = {"ShapFed": "shapfed", "CGSV": "cgsv", "GTG": "gtg", "PoCL": "pocltrue"}[k]
        return np.load(os.path.join(D, "%s_%s.npy" % (pre, tag)))
    if k == "DataSize": return np.tile(vol / vol.sum(), (T, 1))
    if k == "NormOnly":
        med = np.median(S["raw_norm"], 1, keepdims=True) + 1e-9
        return pipeline(S, np.minimum(S["raw_norm"], med) / med)
    if k == "NormProp": return S["raw_norm"] / S["raw_norm"].sum(1, keepdims=True)
    return payments(S, k)[0]


def kappa(W, gt, idx=None):
    g = gt if idx is None else gt[idx]; c = jain(1 / g); w = W if idx is None else W[:, idx]
    rows = [t for t in range(len(w)) if not np.isnan(w[t]).any()]
    return 100 * (np.mean([jain((w[t] + 1e-12) / g) for t in rows]) - c) / (1 - c)


M = ["FairPoC", "ShapFed", "FLARE", "PoCL", "CGSV", "GTG", "CFFL", "BLADE-FL", "FLTrust", "Krum", "FairPoC-max",
     "DataSize", "NormOnly", "NormProp"]
G = [0.0, 0.25, 0.5, 0.75, 1.0]
runs = []
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
    tag = "%s_seed%s_none" % (ds, s); Ws = {k: W_of(S, k, tag, vol) for k in M}
    runs.append((ds, s, {g: {k: kappa(Ws[k], gt_of(vol, ent, g)) for k in M} for g in G},
                 {g: 1 - jain(1 / gt_of(vol, ent, g)) for g in G}))
print("clean partitions: %d" % len(runs))

print("\n== M5: kappa (%%) by gamma; mean / median / worst / partitions where FairPoC is fairer ==")
for g in G:
    hr = np.array([r[3][g] for r in runs])
    print("gamma=%.2f  headroom median %.3f (min %.3f)" % (g, np.median(hr), hr.min()))
    F = np.array([r[2][g]["FairPoC"] for r in runs])
    for k in M:
        v = np.array([r[2][g][k] for r in runs])
        print("   %-12s mean %+7.1f  median %+7.1f  worst %+8.1f  FairPoC fairer %2d/26" % (k, v.mean(), np.median(v), v.min(), (F > v).sum()))

print("\nworst kappa over all gamma and partitions:", {k: round(min(r[2][g][k] for r in runs for g in G), 1) for k in M})
print("\n== M6: paired tests at gamma = 0.5, FairPoC minus rule, Holm over the %d comparisons ==" % (len(M) - 1))
F = np.array([r[2][0.5]["FairPoC"] for r in runs]); res = []
for k in M[1:]:
    v = np.array([r[2][0.5][k] for r in runs]); d = F - v
    pw = wilcoxon(F, v).pvalue; ps = binomtest(int((d > 0).sum()), int((d != 0).sum()), 0.5).pvalue
    res.append([k, np.median(d), d.mean(), int((d > 0).sum()), pw, ps])
order = np.argsort([x[4] for x in res]); m = len(res); hw = [0.0] * m; run_max = 0
for rank, i in enumerate(order):
    run_max = max(run_max, min(1.0, (m - rank) * res[i][4])); hw[i] = run_max
order = np.argsort([x[5] for x in res]); hs = [0.0] * m; run_max = 0
for rank, i in enumerate(order):
    run_max = max(run_max, min(1.0, (m - rank) * res[i][5])); hs[i] = run_max
for i, (k, md, mn, w, pw, ps) in enumerate(res):
    print("   vs %-12s median diff %+7.1f  mean diff %+7.1f  FairPoC higher %2d/26  Wilcoxon p=%.2g (Holm %.2g)  sign p=%.2g (Holm %.2g)"
          % (k, md, mn, w, pw, hw[i], ps, hs[i]))

print("\n== new rules under attack: attacker earnings (x equal share) and honest kappa (gamma 0.5) ==")
for at in ("gradscale", "labelflip", "freerider"):
    for k in ("FairPoC", "DataSize", "NormOnly", "NormProp"):
        E, K = [], []
        for f in sorted(glob.glob(D + "/signals_*_%s.csv" % at)):
            ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f); vol, ent = comps(ds, s)
            W = W_of(S, k, "%s_seed%s_%s" % (ds, s, at), vol); H = np.arange(W.shape[1]) != A
            E.append(W[:, A].mean() * W.shape[1]); K.append(kappa(W, gt_of(vol, ent, 0.5), H))
        print("   %-10s %-9s earn %.2f-%.2f  honest kappa mean %+.1f" % (at, k, min(E), max(E), np.mean(K)))
