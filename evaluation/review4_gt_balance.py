"""Third (critical) review, 2026-12-15, item M3: the ground truth gt = gamma*vol_frac + (1-gamma)*entropy is not
balanced, because vol_frac sums to 1 (mean 1/n) while entropy lies in [0, 1] (mean ~0.4), so at gamma = 0.5
entropy supplies ~80% of gt. This script rescores every rule on the 26 clean replay partitions (results/signals_v2,
same trajectories and rules as review2/review3) under balanced ground truths, without retraining:
  G_orig    : current definition, gamma = 0.5 (paper)
  G_max     : volume as n_i / max_j n_j, entropy in [0, 1], gamma = 0.5
  G_mean    : each term divided by its own mean over clients (both average 1), gamma = 0.5
  G_mean(g) : the same, gamma in {0, 0.25, 0.75, 1}
  G_vol     : volume only (gamma = 1)
Reports kappa mean / median / worst, FairPoC wins and Holm-corrected Wilcoxon p, the L1 proportionality error and
the headroom 1 - J(1/gt). Writes results/review4_gt_balance.txt via stdout redirect."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.stats import wilcoxon
from evaluation.review2_replays import W_of, comps, kappa, D
from evaluation.replay_final import read
from evaluation.score_reward_rules import jain

RULES = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CGSV", "GTG", "CFFL", "BLADE-FL", "FLTrust", "Krum",
         "DataSize", "NormProp", "NormOnly"]


def holm(p):
    o = np.argsort(p); m = len(p); h = np.zeros(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * p[i])); h[i] = run
    return h


def norm(x): return x / x.sum()


def G(vol, ent, kind, g=0.5):
    if kind == "orig": return norm(g * vol + (1 - g) * ent)
    if kind == "max": return norm(g * vol / vol.max() + (1 - g) * ent)
    if kind == "mean": return norm(g * vol / vol.mean() + (1 - g) * ent / max(ent.mean(), 1e-12))
    raise ValueError(kind)


clean = []
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
    tag = "%s_seed%s_none" % (ds, s)
    W = {k: np.nan_to_num(W_of(S, k, tag, vol)) for k in RULES}
    clean.append((ds, s, vol, ent, W))
print("clean partitions: %d" % len(clean))

print("\n== Share of gt contributed by entropy (mean over clients), and the gamma at which the two terms balance ==")
sh = [0.5 * e.mean() / (0.5 * v.mean() + 0.5 * e.mean()) for _, _, v, e, _ in clean]
gb = [e.mean() / (v.mean() + e.mean()) for _, _, v, e, _ in clean]
print("  entropy share at gamma 0.5: mean %.2f, range %.2f-%.2f | balancing gamma: mean %.2f, range %.2f-%.2f"
      % (np.mean(sh), min(sh), max(sh), np.mean(gb), min(gb), max(gb)))

SETS = [("G_orig  (paper, g=0.5)", "orig", 0.5), ("G_max   (n/max n, g=0.5)", "max", 0.5),
        ("G_mean  (mean-normalised, g=0.5)", "mean", 0.5), ("G_mean  g=0.25", "mean", 0.25),
        ("G_mean  g=0.75", "mean", 0.75), ("G_vol   (volume only)", "orig", 1.0), ("G_ent   (entropy only)", "orig", 0.0)]

for name, kind, g in SETS:
    K = {k: [] for k in RULES}; L1 = {k: [] for k in RULES}; hr = []
    for ds, s, vol, ent, W in clean:
        gt = G(vol, ent, kind, g); hr.append(1 - jain(1 / gt))
        for k in RULES:
            K[k].append(kappa(W[k], gt))
            m = W[k].mean(0); L1[k].append(np.abs(m / m.sum() - gt).sum())
    eqL1 = np.mean([np.abs(np.ones(len(v)) / len(v) - G(v, e, kind, g)).sum() for _, _, v, e, _ in clean])
    others = [k for k in RULES if k != "FairPoC"]
    p = []
    for k in others:
        d = np.array(K["FairPoC"]) - np.array(K[k])
        p.append(1.0 if np.allclose(d, 0) else wilcoxon(K["FairPoC"], K[k]).pvalue)
    h = dict(zip(others, holm(np.array(p))))
    print("\n== %s | headroom 1-J(1/gt): mean %.3f median %.3f min %.3f max %.3f | EqualPay L1 %.3f =="
          % (name, np.mean(hr), np.median(hr), min(hr), max(hr), eqL1))
    order = sorted(RULES, key=lambda k: -np.mean(K[k]))
    for k in order:
        a = np.array(K[k]); extra = ""
        if k != "FairPoC":
            extra = " | FairPoC higher %2d/26, Holm p=%.2g" % ((np.array(K["FairPoC"]) > a).sum(), h[k])
        print("  %-12s kappa mean %+7.1f median %+7.1f worst %+8.1f | L1 mean %.3f%s"
              % (k, a.mean(), np.median(a), a.min(), np.mean(L1[k]), extra))
