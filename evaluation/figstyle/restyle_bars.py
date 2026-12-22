"""Restyled bar figures (fig_clean_v3, fig_attack_earn, fig_attack_fair). Values are read from
results/review8_locked_rescore.txt, the locked-gt run that produced the installed figures (plot_paper_v3.py patched);
GTG-Shapley truncated rounds excluded there, as the paper states.
Usage: python restyle_bars.py REPO OUTDIR"""
import sys, os, re
import numpy as np
from tffl_style import plt, STYLE, EDGE, GRID, subcaption, save

REPO, OUT = sys.argv[1], sys.argv[2]
txt = open(os.path.join(REPO, "results/review8_locked_rescore.txt")).read()
ns = {"np": np}


def grab(prefix):
    m = re.search(r"^" + re.escape(prefix) + r" (\{.*?\})", txt, re.M); return eval(m.group(1), ns)


def grab2(prefix):
    m = re.search(r"^" + re.escape(prefix) + r" earn (\{.*?\}) honest (\{.*?\})\s*$", txt, re.M)
    return eval(m.group(1), ns), eval(m.group(2), ns)


M = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CFFL", "CGSV", "GTG"]
NAME = {k: k for k in M}; NAME["GTG"] = "GTG-Shapley"


def bars(ax, vals, ylabel, lo, hi, fmt, ref=None):
    x = np.arange(len(M)); v = np.array([float(vals[k]) for k in M]); shown = np.maximum(v, lo)
    for xi, k, s in zip(x, M, shown):
        c, _, _, h = STYLE[NAME[k]]
        ax.bar(xi, s, width=0.74, color=c, edgecolor=EDGE, hatch=h, linewidth=0.5, zorder=2)
    span = hi - lo
    for xi, vi in zip(x, v):
        if lo < 0 and vi < lo + 0.18 * span:
            ax.text(xi, lo + 0.03 * span, fmt % vi, ha="center", va="bottom", fontsize=6.6, color="black",
                    rotation=90, zorder=3, bbox=dict(boxstyle="square,pad=0.12", fc="white", ec="#555555", lw=0.4))
        elif vi >= 0:
            ax.text(xi, vi + 0.012 * span, fmt % vi, ha="center", va="bottom", fontsize=6.6, zorder=3)
        else:
            ax.text(xi, vi - 0.012 * span, fmt % vi, ha="center", va="top", fontsize=6.6, zorder=3)
    if ref is not None: ax.axhline(ref, color="#444444", lw=0.8, ls=(0, (3, 2)), zorder=1)
    ax.axhline(0, color="#333333", lw=0.6, zorder=1)
    ax.set_xticks(x); ax.set_xticklabels([NAME[k] for k in M], rotation=45, ha="right", rotation_mode="anchor", fontsize=7.4)
    ax.set_xlim(-0.6, len(M) - 0.4); ax.set_ylim(lo, hi); ax.set_ylabel(ylabel); ax.grid(**GRID)


def row(name, panels):
    fig, ax = plt.subplots(1, 3, figsize=(7.16, 2.7))
    for a, (vals, ylab, lo, hi, fmt, ref, sub) in zip(ax, panels):
        bars(a, vals, ylab, lo, hi, fmt, ref); subcaption(a, sub, y=-0.52, size=8.5)
    fig.tight_layout(w_pad=1.6); save(fig, OUT, name)


mean, worst, worst_g = grab("mean"), grab("worst"), grab("worst over gamma")
row("fig_clean_v3", [(mean, "Captured Range (%)", -120, 60, "%.1f", None, "(a) Mean over 26 partitions"),
                     (worst, "Captured Range (%)", -120, 60, "%.1f", None, "(b) Worst partition"),
                     (worst_g, "Captured Range (%)", -120, 60, "%.1f", None, r"(c) Worst over all $\gamma$")])
E, H = {}, {}
for at in ("gradscale", "labelflip", "freerider"): E[at], H[at] = grab2(at)
row("fig_attack_earn", [(E["gradscale"], "Earnings (Equal Shares)", 0, 1.8, "%.2f", 1.0, "(a) Gradient scaling"),
                        (E["labelflip"], "Earnings (Equal Shares)", 0, 1.8, "%.2f", 1.0, "(b) Label flipping"),
                        (E["freerider"], "Earnings (Equal Shares)", 0, 3.6, "%.2f", 1.0, "(c) Free-riding")])
row("fig_attack_fair", [(H["gradscale"], "Honest Fairness (%)", -120, 70, "%.1f", None, "(a) Gradient scaling"),
                        (H["labelflip"], "Honest Fairness (%)", -120, 70, "%.1f", None, "(b) Label flipping"),
                        (H["freerider"], "Honest Fairness (%)", -120, 70, "%.1f", None, "(c) Free-riding")])
print("clean mean", {k: float(v) for k, v in mean.items()})
