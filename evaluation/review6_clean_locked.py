"""Every gt-dependent number of Section subsec:clean recomputed under the LOCKED gt (2026-12-15).

Locked family: gt_gamma = normalise(gamma n_i/max n + (1-gamma) H_i); gamma = 0.5 is the headline (locked)
definition, gamma in {0, 0.25, 0.75, 1} the robustness sweep. Same replay data and rules as review4
(results/signals_v2, 26 clean partitions). Reports, at gamma = 0.5: headroom range, kappa mean / worst per rule,
partitions below equal payment among those with headroom >= 0.07, FairPoC-fairer counts, Holm-corrected Wilcoxon
p-values (13 comparisons), proportionality error L1 and Spearman rank agreement of cumulative payment with gt;
and per gamma: kappa means and the worst kappa over all gammas.
"""
import sys, os, glob, re, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.stats import wilcoxon, spearmanr
with contextlib.redirect_stdout(io.StringIO()):          # review2 prints its own (old-gt) report on import
    from evaluation.review2_replays import W_of, comps, kappa, D
    from evaluation.replay_final import read
    from evaluation.score_reward_rules import jain

RULES = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CGSV", "GTG", "CFFL", "BLADE-FL", "FLTrust", "Krum",
         "DataSize", "NormProp", "NormOnly"]


def gt_g(vol, ent, g):
    x = g * vol / vol.max() + (1 - g) * ent
    return x / x.sum()


def holm(p):
    o = np.argsort(p); m = len(p); h = np.zeros(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * p[i])); h[i] = run
    return h


clean = []
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
    W = {k: np.nan_to_num(W_of(S, k, "%s_seed%s_none" % (ds, s), vol)) for k in RULES}
    clean.append((ds, s, vol, ent, W))

G = 0.5
hr = np.array([1 - jain(1 / gt_g(v, e, G)) for _, _, v, e, _ in clean])
print("26 clean partitions, LOCKED gt (gamma 0.5): headroom %.3f to %.3f; partitions with headroom >= 0.07: %d"
      % (hr.min(), hr.max(), (hr >= 0.07).sum()))
K = {k: np.array([kappa(W[k], gt_g(v, e, G)) for _, _, v, e, W in clean]) for k in RULES}
L1 = {k: np.array([np.abs(W[k].mean(0) / W[k].mean(0).sum() - gt_g(v, e, G)).sum() for _, _, v, e, W in clean])
      for k in RULES}
RA = {k: np.array([spearmanr(W[k].sum(0), gt_g(v, e, G)).correlation for _, _, v, e, W in clean]) for k in RULES}
eqL1 = np.mean([np.abs(1 / len(v) - gt_g(v, e, G)).sum() for _, _, v, e, _ in clean])
big = hr >= 0.07
print("\n%-12s %7s %7s %8s | %-18s | %-14s | %6s %6s" % ("rule", "mean", "median", "worst", "below EP (h>=.07)",
                                                         "FairPoC fairer", "L1", "rankAg"))
others = [k for k in RULES if k != "FairPoC"]
p = [1.0 if np.allclose(K["FairPoC"], K[k]) else wilcoxon(K["FairPoC"], K[k]).pvalue for k in others]
H = dict(zip(others, holm(np.array(p))))
pl = [1.0 if np.allclose(L1["FairPoC"], L1[k]) else wilcoxon(L1["FairPoC"], L1[k]).pvalue for k in others]
HL = dict(zip(others, holm(np.array(pl))))
for k in sorted(RULES, key=lambda r: -K[r].mean()):
    a = K[k]
    fair = "" if k == "FairPoC" else "%2d/26 Holm p=%.2g" % ((K["FairPoC"] > a).sum(), H[k])
    print("%-12s %+7.1f %+7.1f %+8.1f | %2d/%d (min %+6.1f)   | %-14s | %.3f %s %6.2f"
          % (k, a.mean(), np.median(a), a.min(), (a[big] < 0).sum(), big.sum(),
             a[big].min(), fair, L1[k].mean(), "" if k == "FairPoC" else "(p %.2g)" % HL[k], np.median(RA[k])))
print("Equal payment L1 %.3f" % eqL1)
for k in ("ShapFed", "FLARE"):
    d = K["FairPoC"] - K[k]
    print("FairPoC - %s: median diff %+.1f, mean diff %+.1f" % (k, np.median(d), d.mean()))
print("FairPoC below equal payment on partitions with headroom >= 0.07:",
      [(c[0], c[1], round(float(K["FairPoC"][i]), 1)) for i, c in enumerate(clean) if big[i] and K["FairPoC"][i] < 0])

print("\n== gamma sweep (locked family) : kappa mean per rule ==")
worst = {k: np.inf for k in RULES}
for g in (0.0, 0.25, 0.5, 0.75, 1.0):
    Kg = {k: np.array([kappa(W[k], gt_g(v, e, g)) for _, _, v, e, W in clean]) for k in RULES}
    for k in RULES: worst[k] = min(worst[k], Kg[k].min())
    top = sorted(RULES, key=lambda r: -Kg[r].mean())[:6]
    print("  gamma %.2f: " % g + ", ".join("%s %+.1f" % (k, Kg[k].mean()) for k in top)
          + " | FairPoC %+.1f (rank %d)" % (Kg["FairPoC"].mean(), sorted(RULES, key=lambda r: -Kg[r].mean()).index("FairPoC") + 1))
print("  worst kappa over all gammas and partitions: " + ", ".join("%s %+.1f" % (k, worst[k])
                                                                 for k in sorted(RULES, key=lambda r: -worst[r])))
