"""Earnings figure, TFFL style (Rashid et al., TIFS 2025, Figs. 4-5), two panels side by side.
Gradient-scaling attacker's cumulative earnings over live rounds, in equal shares: sum_{r<=t} n*W[r,att] / t
(mean over attackers for the coalition); mean of seeds 42 and 789; marked every five rounds.
Usage: python plot_earnings_rounds.py RESULTS OUTDIR"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tffl_style import plt, STYLE, GRID, LEG, subcaption, save
from matplotlib.lines import Line2D
R, OUT = sys.argv[1], sys.argv[2]
M = [("final_attacks", "m1", "fairpoc_clip", "FairPoC") + STYLE["FairPoC"][:3],
     ("final_attacks_baselines_live", "m1", "shapfed_live", "ShapFed") + STYLE["ShapFed"][:3],
     ("final_attacks_baselines_live", "m1", "flare_live", "FLARE") + STYLE["FLARE"][:3],
     ("final_attacks", "m3", "fairpoc_clip", "FairPoC", STYLE["FairPoC"][0], "--", "x")]
MS = {"o": 3.4, "s": 3.2, "^": 3.6, "x": 4.0}
T = [1] + list(range(5, 51, 5))
fig, ax = plt.subplots(1, 2, figsize=(3.5, 2.5), sharey=True)
for a, (ds, name) in zip(ax, [("cifar10", "(a) CIFAR-10"), ("fashionmnist", "(b) FashionMNIST")]):
    a.axhline(1.0, color="#444444", lw=0.8, ls=(0, (1, 1.5)), zorder=1)
    for d, m, k, lab, c, ls, mk in M:
        C = []
        for s in (42, 789):
            z = np.load("%s/%s/%s_seed%d_gradscale_%s_%s.npz" % (R, d, ds, s, m, k))
            W, att = z["W"], z["attackers"]; n = W.shape[1]
            e = n * W[:, att].mean(1); C.append(np.cumsum(e) / np.arange(1, len(e) + 1))
        a.plot(T, np.mean(C, 0)[np.array(T) - 1], color=c, ls=ls, marker=mk, ms=MS[mk], mew=0.9, lw=1.05, zorder=3)
    a.set_xlim(-1, 52); a.set_xticks([1, 10, 20, 30, 40, 50]); a.set_ylim(0.4, 1.8); a.set_yticks(np.arange(0.4, 1.81, 0.2))
    a.grid(**GRID); a.set_xlabel("Number of Rounds", labelpad=1); subcaption(a, name, y=-0.38, size=8)
ax[0].set_ylabel("Earnings (Equal Shares)", fontsize=7.8)
ax[1].text(50, 0.97, "Equal share", fontsize=6.6, color="#444444", ha="right", va="top")
one = [Line2D([], [], color=c, ls=ls, marker=mk, ms=MS[mk], mew=0.9, lw=1.05, label=l) for _, m, _, l, c, ls, mk in M if m == "m1"]
coal = [Line2D([], [], color=M[3][4], ls="--", marker="x", ms=MS["x"], mew=0.9, lw=1.05, label="FairPoC")]
kw = dict(LEG, fontsize=6.6, title_fontproperties={"weight": "bold", "size": 6.9}, handlelength=2.1, columnspacing=0.7, handletextpad=0.4)
l1 = fig.legend(handles=one, title="One attacker", ncol=3, loc="upper left", bbox_to_anchor=(0.0, 1.0), **kw)
fig.legend(handles=coal, title="Coalition", loc="upper right", bbox_to_anchor=(1.0, 1.0), **kw)
fig.tight_layout(w_pad=0.5, rect=(0, 0, 1, 0.84)); save(fig, OUT, "fig_earnings_rounds")
