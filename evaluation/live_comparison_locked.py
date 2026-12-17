"""Live comparison on the eight held-out partitions (seeds 9191-9494, CIFAR-10 and FashionMNIST) under the LOCKED gt
(gt_gamma = normalise(gamma n_i/max n + (1 - gamma) H_i), gamma = 0.5 headline, five gammas for the worst case).
Every rule trained live with its own aggregation; per-round payments W from --dump runs:
  FairPoC      results/confirm_final_clip_dump/<ds>_seed<s>_ours_final_clip.npz
  AccProp      results/confirm_accprop_dump/<ds>_seed<s>_valscore.npz
  FairPoC-max  results/confirm_m1_live/<ds>_seed<s>_ours_final_max_clip.npz
  ShapFed      results/confirm_m1_live/<ds>_seed<s>_shapfed_live.npz
  FLARE        results/confirm_m1_live/<ds>_seed<s>_flare_live.npz
gt components (vol_frac, entropy) from results/confirm_final_clip_dump/gt_<ds>_seed<s>.csv.
kappa = (mean_t Jain(W_t/gt) - Jain(1/gt)) / (1 - Jain(1/gt)), x100. Rounds a rule left unpaid (all-zero W_t) are
counted and scored as unpaid (Jain of an all-zero vector is set to 0, i.e. worse than any payment).
Reports per partition kappa and final accuracy, mean / worst, worst over five gammas, FairPoC wins, and Wilcoxon p
(N = 8: smallest attainable two-sided p is 0.0078, Holm over 4 comparisons). Writes results/live_comparison_locked.txt
only when all 40 runs are present (refuses to overwrite); otherwise prints a partial table."""
import os, sys
import numpy as np
from scipy.stats import wilcoxon

PARTS = [(ds, s) for s in (9191, 9292, 9393, 9494) for ds in ("fashionmnist", "cifar10")]
SRC = {"FairPoC": "results/confirm_final_clip_dump/%s_seed%d_ours_final_clip.npz",
       "AccProp": "results/confirm_accprop_dump/%s_seed%d_valscore.npz",
       "FairPoC-max": "results/confirm_m1_live/%s_seed%d_ours_final_max_clip.npz",
       "ShapFed": "results/confirm_m1_live/%s_seed%d_shapfed_live.npz",
       "FLARE": "results/confirm_m1_live/%s_seed%d_flare_live.npz"}
GAMMAS = (0.0, 0.25, 0.5, 0.75, 1.0)
OUT = "results/live_comparison_locked.txt"


def jain(x):
    s = (x ** 2).sum()
    return 0.0 if s == 0 else x.sum() ** 2 / (len(x) * s)


def gt_g(vol, ent, g):
    x = g * vol / vol.max() + (1 - g) * ent
    return x / x.sum()


def kappa(W, gt):
    gt = gt + 1e-12                      # the paper's epsilon (Section subsec:gt_fairness)
    c = jain(1 / gt)
    return 100 * (np.mean([jain(W[t] / gt) for t in range(len(W))]) - c) / (1 - c)


def holm(p):
    o = np.argsort(p); m = len(p); h = np.zeros(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * p[i])); h[i] = run
    return h


rows, missing = [], []
for ds, s in PARTS:
    a = np.loadtxt("results/confirm_final_clip_dump/gt_%s_seed%d.csv" % (ds, s), delimiter=",", skiprows=1)
    vol, ent = a[:, 1], a[:, 2]; gt = gt_g(vol, ent, 0.5); hr = 1 - jain(1 / gt)
    r = {"ds": ds, "s": s, "hr": hr}
    for k, p in SRC.items():
        f = p % (ds, s)
        if not os.path.exists(f): missing.append(f); continue
        d = np.load(f); W = d["W"]
        r[k] = (kappa(W, gt), min(kappa(W, gt_g(vol, ent, g)) for g in GAMMAS), 100 * d["acc"][-1],
                int((W.sum(1) == 0).sum()))
    rows.append(r)

lines = [__doc__, "%-6s %-5s %6s | " % ("data", "seed", "headr") +
         " | ".join("%-24s" % k for k in SRC) + "   (kappa / worst-all-gamma / final acc / unpaid rounds)"]
for r in rows:
    lines.append("%-6s %-5d %6.3f | " % (r["ds"][:6], r["s"], r["hr"]) + " | ".join(
        ("%+6.1f %+7.1f %5.1f %2d" % r[k]) if k in r else "%-24s" % "--" for k in SRC))
complete = not missing
K = {k: np.array([r[k][0] for r in rows if k in r]) for k in SRC}
for k in SRC:
    if len(K[k]):
        wa = min(r[k][1] for r in rows if k in r); acc = np.mean([r[k][2] for r in rows if k in r])
        lines.append("%-12s n=%d  kappa mean %+6.1f  worst %+7.1f  worst over gammas %+7.1f  below 0: %d  mean acc %.1f"
                     % (k, len(K[k]), K[k].mean(), K[k].min(), wa, (K[k] < 0).sum(), acc))
if complete:
    others = [k for k in SRC if k != "FairPoC"]
    p = np.array([wilcoxon(K["FairPoC"], K[k]).pvalue for k in others]); h = holm(p)
    for k, pi, hi in zip(others, p, h):
        d = K["FairPoC"] - K[k]
        lines.append("FairPoC vs %-12s wins %d/8  mean diff %+6.1f  median diff %+6.1f  Wilcoxon p=%.3f Holm %.3f"
                     % (k, (d > 0).sum(), d.mean(), np.median(d), pi, hi))
else:
    lines.append("INCOMPLETE: %d of 40 runs missing, e.g. %s" % (len(missing), missing[0]))
txt = "\n".join(lines); print(txt)
if complete:
    if os.path.exists(OUT): sys.exit("refusing to overwrite " + OUT)
    open(OUT, "w").write(txt + "\n")
