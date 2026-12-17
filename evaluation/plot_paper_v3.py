"""Results figures in the presentation style of Nguyen et al., IEEE TNSE 2026 (Carpe Diem, Figs. 5, 10): rows of three
equal panels, solid bars with horizontal value labels, full grey grid, bold axis titles, serif subcaptions below.
Same data and protocol as evaluation/plot_draft_figures.py (signals_v2, replay_final, caches) and
evaluation/review2_replays.py (gamma sweep). Writes to paper_tifs/figs/:
  fig_clean_v3.pdf     (a) mean captured fairness, (b) worst partition, (c) worst over gamma in {0,.25,.5,.75,1}
  fig_attack_earn.pdf  attacker earnings (x equal share) under gradient scaling, label flipping, free-riding
  fig_attack_fair.pdf  honest-client fairness under the same three attacks"""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluation.score_reward_rules import jain
from evaluation.replay_final import read, payments, flare_payments
from evaluation.baseline_cffl import cffl_payments

D = "results/signals_v2"; OUT = "paper_tifs/figs"; FLARE_C = 0.001
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 8,
                     "axes.labelsize": 8.5, "axes.labelweight": "bold", "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                     "axes.linewidth": 0.8, "pdf.fonttype": 42, "axes.axisbelow": True})
M = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CFFL", "CGSV", "GTG"]
NAME = {"FairPoC": "FairPoC", "FairPoC-max": "FairPoC-max", "ShapFed": "ShapFed", "FLARE": "FLARE", "PoCL": "PoCL",
        "CFFL": "CFFL", "CGSV": "CGSV", "GTG": "GTG-Shapley"}
COL = {"FairPoC": "#2a78d6", "FairPoC-max": "#8fb8ea", "PoCL": "#eb6834", "FLARE": "#1baf7a", "ShapFed": "#8e6bbf",
       "GTG": "#b5a642", "CFFL": "#7a7974", "CGSV": "#4a4946"}
SUB = dict(ha="center", va="top", fontsize=9, family="serif")


def W_of(S, k, tag):
    if k == "FLARE": return flare_payments(S, FLARE_C)
    if k == "CFFL": return cffl_payments(S)
    if k in ("ShapFed", "CGSV", "GTG", "PoCL"):
        pre = {"ShapFed": "shapfed", "CGSV": "cgsv", "GTG": "gtg", "PoCL": "pocltrue"}[k]
        return np.load(os.path.join(D, "%s_%s.npy" % (pre, tag)))
    return payments(S, k)[0]


def kappa(W, gt, idx=None):
    g = gt if idx is None else gt[idx]; c = jain(1 / g); w = W if idx is None else W[:, idx]
    rows = [t for t in range(len(w)) if not np.isnan(w[t]).any()]
    return 100 * (np.mean([jain((w[t] + 1e-12) / g) for t in rows]) - c) / (1 - c)


def comps(ds, s):
    a = np.loadtxt(os.path.join(D, "gt_%s_seed%s.csv" % (ds, s)), delimiter=",", skiprows=1); return a[:, 1], a[:, 2]


def gt_of(vol, ent, g):
    x = g * vol + (1 - g) * ent; return x / x.sum()


def bars(ax, vals, ylabel, lo=None, hi=None, fmt="%.1f", ref=None, reflab=None):
    x = np.arange(len(M)); v = np.array([vals[k] for k in M])
    shown = v if lo is None else np.maximum(v, lo)
    ax.bar(x, shown, width=0.78, color=[COL[k] for k in M], edgecolor="black", linewidth=0.4, zorder=2)
    span = (hi if hi is not None else max(v.max(), 0)) - (lo if lo is not None else min(v.min(), 0))
    for xi, vi, si in zip(x, v, shown):
        if lo is not None and lo < 0 and vi < lo + 0.18 * span:
            ax.text(xi, lo + 0.03 * span, fmt % vi, ha="center", va="bottom", fontsize=6.3, color="white",
                    fontweight="bold", rotation=90, zorder=3)
        elif vi >= 0:
            ax.text(xi, vi + 0.012 * span, fmt % vi, ha="center", va="bottom", fontsize=6.3, zorder=3)
        else:
            ax.text(xi, vi - 0.012 * span, fmt % vi, ha="center", va="top", fontsize=6.3, zorder=3)
    if ref is not None:
        ax.axhline(ref, color="black", lw=0.8, ls="--", zorder=1)
    ax.axhline(0, color="black", lw=0.6, zorder=1)
    ax.set_xticks(x); ax.set_xticklabels([NAME[k] for k in M], rotation=45, ha="right", rotation_mode="anchor",
                                         fontsize=7)
    ax.set_xlim(-0.6, len(M) - 0.4)
    if lo is not None or hi is not None: ax.set_ylim(lo, hi)
    ax.set_ylabel(ylabel); ax.grid(color="0.75", lw=0.5)


def row(fname, panels):
    fig, ax = plt.subplots(1, 3, figsize=(7.16, 2.35))
    for a, (vals, ylab, lo, hi, fmt, ref, reflab, sub) in zip(ax, panels):
        bars(a, vals, ylab, lo, hi, fmt, ref, reflab)
    fig.tight_layout(rect=(0, 0.08, 1, 1), w_pad=1.6)
    for a, p in zip(ax, panels):
        bb = a.get_position(); fig.text((bb.x0 + bb.x1) / 2, 0.055, p[-1], **SUB)
    fig.savefig(os.path.join(OUT, fname)); fig.savefig(os.path.join(OUT, fname.replace(".pdf", ".png")), dpi=220)
    plt.close(fig)


# ---------------- clean partitions
G = [0.0, 0.25, 0.5, 0.75, 1.0]; K = {g: {k: [] for k in M} for g in G}
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
    tag = "%s_seed%s_none" % (ds, s); Ws = {k: W_of(S, k, tag) for k in M}
    for g in G:
        for k in M: K[g][k].append(kappa(Ws[k], gt_of(vol, ent, g)))
mean = {k: np.mean(K[0.5][k]) for k in M}; worst = {k: np.min(K[0.5][k]) for k in M}
worst_g = {k: min(np.min(K[g][k]) for g in G) for k in M}
print("mean", {k: round(v, 1) for k, v in mean.items()}); print("worst", {k: round(v, 1) for k, v in worst.items()})
print("worst over gamma", {k: round(v, 1) for k, v in worst_g.items()})
row("fig_clean_v3.pdf", [
    (mean, "Captured fairness range (%)", -120, 60, "%.1f", None, None, "(a) Mean over 26 partitions."),
    (worst, "Captured fairness range (%)", -120, 60, "%.1f", None, None, "(b) Worst partition."),
    (worst_g, "Captured fairness range (%)", -120, 60, "%.1f", None, None, "(c) Worst over all $\\gamma$."),
])

# ---------------- attacks
ATT = [("gradscale", "Gradient scaling"), ("labelflip", "Label flipping"), ("freerider", "Free-riding")]
E, H = {}, {}
for at, _ in ATT:
    e = {k: [] for k in M}; h = {k: [] for k in M}
    for f in sorted(glob.glob(D + "/signals_*_%s.csv" % at)):
        ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f); vol, ent = comps(ds, s)
        n = S["val_acc"].shape[1]; Hm = np.arange(n) != A; tag = "%s_seed%s_%s" % (ds, s, at)
        for k in M:
            W = W_of(S, k, tag); e[k].append(np.nanmean(W[:, A]) * n); h[k].append(kappa(W, gt_of(vol, ent, 0.5), Hm))
    E[at] = {k: np.mean(v) for k, v in e.items()}; H[at] = {k: np.mean(v) for k, v in h.items()}
    print(at, "earn", {k: round(v, 2) for k, v in E[at].items()}, "honest", {k: round(v, 1) for k, v in H[at].items()})
row("fig_attack_earn.pdf", [
    (E["gradscale"], "Attacker earnings (x share)", 0, 1.8, "%.2f", 1.0, "equal share", "(a) Gradient scaling."),
    (E["labelflip"], "Attacker earnings (x share)", 0, 1.8, "%.2f", 1.0, "equal share", "(b) Label flipping."),
    (E["freerider"], "Attacker earnings (x share)", 0, 3.6, "%.2f", 1.0, "equal share", "(c) Free-riding."),
])
row("fig_attack_fair.pdf", [
    (H["gradscale"], "Honest-client fairness (%)", -120, 70, "%.1f", None, None, "(a) Gradient scaling."),
    (H["labelflip"], "Honest-client fairness (%)", -120, 70, "%.1f", None, None, "(b) Label flipping."),
    (H["freerider"], "Honest-client fairness (%)", -120, 70, "%.1f", None, None, "(c) Free-riding."),
])
