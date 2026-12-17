"""Draft paper figures (fixed names, overwritten on rerun), final replay protocol (evaluation/replay_final.py):
results/plots/drafts/fig_attacks.{pdf,png}        rows = attacks; (a) per-round attacker earnings (3 methods),
                                                   (b) mean earnings, (c) honest-client fairness (all methods)
results/plots/drafts/fig_clean_fairness.{pdf,png} captured range on 26 clean partitions, one column per method."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluation.score_reward_rules import jain
from evaluation.replay_final import read, payments, flare_payments
from evaluation.baseline_cffl import cffl_payments

OUT = "results/plots/drafts"; os.makedirs(OUT, exist_ok=True)
FLARE_C = 0.001
# presentation style of Nguyen et al., TNSE 2026: sans-serif, bold axis labels, boxed axes with grid, framed legends,
# subcaptions under the panels
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 9,
                     "axes.titlesize": 9, "axes.labelsize": 9, "axes.labelweight": "bold",
                     "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "axes.linewidth": 0.7, "pdf.fonttype": 42, "mathtext.fontset": "dejavusans"})
GREY, INK = "#7a7974", "#2b2b2a"
# order on every axis; colour only for the three validated hues, identity always by axis label
METHODS = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CFFL", "CGSV", "GTG"]
LABEL = {"FairPoC": "FairPoC", "FairPoC-max": "FairPoC-\nmax", "FLARE": "FLARE", "PoCL": "PoCL", "CFFL": "CFFL",
         "ShapFed": "ShapFed", "CGSV": "CGSV", "GTG": "GTG-\nShapley"}
# one palette for every figure of the paper (validated with the dataviz validator: lightness, chroma, CVD, normal vision)
COL = {"FairPoC": "#2a78d6", "FairPoC-max": "#8fb8ea", "PoCL": "#eb6834", "FLARE": "#1baf7a", "ShapFed": "#8e6bbf",
       "GTG": "#b5a642", "CFFL": "#7a7974", "CGSV": "#4a4946"}
HATCH = {"FairPoC": "", "FairPoC-max": "..", "FLARE": "xx", "PoCL": "//", "CFFL": "\\\\",
         "ShapFed": "oo", "CGSV": "--", "GTG": "++"}
LINE = {"FairPoC": ("-", "o"), "PoCL": ("--", "s"), "FLARE": ("-.", "D")}

CUR_TAG = [None]   # tag of the run being scored; snapshot-based baselines are read from their caches
def weights(S, k):
    if k == "FLARE": return flare_payments(S, FLARE_C)
    if k == "CFFL": return cffl_payments(S)
    if k in ("ShapFed", "CGSV", "GTG", "PoCL"):
        pre = {"ShapFed": "shapfed", "CGSV": "cgsv", "GTG": "gtg", "PoCL": "pocltrue"}[k]
        return np.load(os.path.join("results/signals_v2", "%s_%s.npy" % (pre, CUR_TAG[0])))
    return payments(S, k)[0]

def kappa(W, gt, idx=None):
    g = gt if idx is None else gt[idx]; c = jain(1 / g)
    w = W if idx is None else W[:, idx]
    rows = [t for t in range(len(w)) if not np.isnan(w[t]).any()]   # GTG: rounds without allocation excluded
    return 100 * (np.mean([jain((w[t] + 1e-12) / g) for t in rows]) - c) / (1 - c)

def gt_for(ds, s):
    for d in ("results/signals_v2",):
        g = os.path.join(d, "gt_%s_seed%d.csv" % (ds, s))
        if os.path.exists(g): return np.loadtxt(g, delimiter=",", skiprows=1)[:, 0]

# ---------------- attack figure
ATT = [("gradscale", "Gradient scaling"), ("labelflip", "Label flipping"), ("freerider", "Free-riding")]
FLOOR = -60  # honest-fairness axis floor; values below are drawn clipped with their value printed
fig, ax = plt.subplots(3, 3, figsize=(7.16, 7.4), gridspec_kw={"width_ratios": [1.0, 1.25, 1.25]})
for i, (at, title) in enumerate(ATT):
    runs = []
    for f in sorted(glob.glob("results/signals_v2/signals_*_seed*_%s.csv" % at)):
        ds, sd = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f); gt = gt_for(ds, int(sd))
        CUR_TAG[0] = os.path.basename(f)[8:-4]
        H = np.arange(S["val_acc"].shape[1]) != A; n = S["val_acc"].shape[1]
        runs.append({k: (weights(S, k)[:, A] * n, kappa(weights(S, k), gt, H)) for k in METHODS})
    a0, a1, a2 = ax[i]
    for k in LINE:
        tr = np.mean([r[k][0] for r in runs], 0); x = np.arange(1, len(tr) + 1)
        a0.plot(x, tr, color=COL[k], ls=LINE[k][0], marker=LINE[k][1], ms=3, markevery=5, mfc="white", mew=0.9,
                lw=1.2, label=LABEL[k].replace("\n", ""))
    a0.axhline(1, color=GREY, lw=0.8, ls=(0, (4, 2)))
    if i != 1: a0.text(1.5, 1.03, "equal share", ha="left", va="bottom", fontsize=7.5, color=GREY)
    a0.set_xlim(1, len(tr)); a0.set_ylim(bottom=0)
    a0.set_ylabel("%s\n(%d runs)" % (title, len(runs)), fontweight="bold")
    for axx, j, ref, reflab in ((a1, 0, 1.0, "equal share"), (a2, 1, 0.0, "FedAVG")):
        vals = [np.array([np.nanmean(r[k][j]) if j == 0 else r[k][j] for r in runs]) for k in METHODS]
        mu = np.array([v.mean() for v in vals]); shown = mu if j == 0 else np.maximum(mu, FLOOR)
        axx.bar(range(len(METHODS)), shown, color=[COL[k] for k in METHODS], hatch=[HATCH[k] for k in METHODS],
                edgecolor="white", lw=0.6, width=0.72)
        for x_, (v, m_) in enumerate(zip(vals, mu)):
            lo, hi = (v.min(), v.max()) if j == 0 else (max(v.min(), FLOOR), max(v.max(), FLOOR))
            axx.plot([x_, x_], [lo, hi], color=INK, lw=0.8)
            txt = ("%.2fx" if j == 0 else "%+.0f") % m_
            if j == 1 and m_ < FLOOR:
                axx.text(x_, FLOOR + 3, txt, ha="center", va="bottom", fontsize=7, color=INK, rotation=90,
                         bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"))
            else: axx.text(x_, max(m_, hi, 0) + (0.04 if j == 0 else 2), txt, ha="center", va="bottom",
                           fontsize=7, color=INK, rotation=90)
        axx.axhline(ref, color=GREY, lw=0.8, ls=(0, (4, 2)))
        axx.set_xticks(range(len(METHODS))); axx.set_xticklabels([LABEL[k].replace("\n", "") for k in METHODS], fontsize=7.5, rotation=40, ha="right", rotation_mode="anchor")
        if j == 1: axx.set_ylim(FLOOR, 140)
        else: axx.set_ylim(0, max(2.0, max(v.max() for v in vals) * 1.45))
        axx.set_ylabel("Earnings (x share)" if j == 0 else "Honest fairness (%)")
    for axx in ax[i]: axx.grid(lw=0.3, alpha=0.6)
    a0.set_ylabel("%s\nEarnings (x share)" % title)
ax[2][0].set_xlabel("Training round")
h_, l_ = ax[0][0].get_legend_handles_labels()
fig.legend(h_, l_, loc="upper left", bbox_to_anchor=(0.06, 1.0), ncol=3, frameon=True, fancybox=False, edgecolor="0.6",
           fontsize=8)
fig.tight_layout(rect=(0, 0.035, 1, 0.965), w_pad=0.8, h_pad=1.0)
for k_, t_ in enumerate(["(a) Attacker earnings per round.", "(b) Mean attacker earnings.", "(c) Honest-client fairness."]):
    bb = ax[2][k_].get_position(); fig.text((bb.x0 + bb.x1) / 2, 0.005, t_, ha="center", va="bottom", fontsize=9,
                                            family="serif")
for e in ("pdf", "png"): fig.savefig(os.path.join(OUT, "fig_attacks." + e), dpi=200)
plt.close(fig)

# ---------------- clean figure: one column per method
seen, P = set(), []
for d in ("results/signals_v2",):
    for sg in sorted(glob.glob(os.path.join(d, "signals_*_none.csv"))):
        ds, sd = re.search(r"signals_(\w+?)_seed(\d+)_none", sg).groups(); sd = int(sd)
        g = os.path.join(d, "gt_%s_seed%d.csv" % (ds, sd))
        if (ds, sd) in seen or not os.path.exists(g): continue
        seen.add((ds, sd)); gt = np.loadtxt(g, delimiter=",", skiprows=1)[:, 0]; S, _ = read(sg)
        CUR_TAG[0] = os.path.basename(sg)[8:-4]
        P.append((ds, {k: kappa(weights(S, k), gt) for k in METHODS}))
LO = -125
fig, axx = plt.subplots(figsize=(7.16, 2.6))
rng = np.random.default_rng(0)
for x_, k in enumerate(METHODS):
    y = np.array([p[1][k] for p in P]); ds = [p[0] for p in P]
    jit = rng.uniform(-0.18, 0.18, len(y))
    for yy, jj, d_ in zip(y, jit, ds):
        mk = "o" if d_ == "cifar10" else "^"
        axx.scatter(x_ + jj, max(yy, LO + 3), s=10, marker=mk if yy > LO else "v", lw=0.7,
                    facecolor=COL[k] if k in ("FairPoC", "FairPoC-max") else "white",
                    edgecolor="#2a78d6" if k == "FairPoC-max" else COL[k], zorder=3)
    axx.plot([x_ - 0.28, x_ + 0.28], [np.median(y)] * 2, color=INK, lw=1.2, zorder=4)
    clipped = int((y < LO).sum())
    axx.text(x_, 103, "%+.1f" % y.mean(), ha="center", va="bottom", fontsize=6.5, color=INK)
    if clipped: axx.text(x_ + 0.3, LO + 2, "%d below" % clipped, ha="left", va="bottom", fontsize=5.5, color=GREY)
axx.axhline(0, color=GREY, lw=0.8, ls=(0, (4, 2)))
axx.text(len(METHODS) - 0.55, 1.5, "FedAVG", ha="right", va="bottom", fontsize=6, color=GREY)
axx.set_xticks(range(len(METHODS))); axx.set_xticklabels([LABEL[k] for k in METHODS], fontsize=6.5)
axx.set_ylim(LO, 115); axx.set_ylabel("Captured fairness range (%)")
axx.grid(lw=0.3, alpha=0.6)
axx.scatter([], [], s=10, marker="o", facecolor="white", edgecolor=INK, lw=0.7, label="CIFAR-10")
axx.scatter([], [], s=10, marker="^", facecolor="white", edgecolor=INK, lw=0.7, label="FashionMNIST")
axx.legend(loc="lower left", frameon=True, fancybox=False, edgecolor="0.6", fontsize=6, bbox_to_anchor=(0.0, 0.08))
fig.tight_layout()
for e in ("pdf", "png"): fig.savefig(os.path.join(OUT, "fig_clean_fairness." + e), dpi=200)
print("partitions", len(P), "| means:", {k: round(np.mean([p[1][k] for p in P]), 1) for k in METHODS})
