"""Restyled line/scatter figures, same data and computations as the installed versions:
  fig_tradeoff        evaluation/plot_tradeoff.py (values copied there from locked-gt result files)
  fig_coalition_live  evaluation/plot_coalition_live.py (results/final_attacks*, m3, seeds 42 and 789)
  fig_beta_final      evaluation/plot_beta_locked.py (results/review8_locked_rescore.txt beta table)
  fig_norm_vs_data    evaluation/plot_norm_vs_data.py (results/signals_v2, 26 clean partitions)
  fig_stability       evaluation/plot_stability_v2.py (results/stability_*alpha01.csv)
Usage: python restyle_lines.py REPO OUTDIR"""
import sys, os, re, glob
import numpy as np
REPO, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tffl_style import plt, STYLE, EDGE, GRID, LEG, subcaption, save
os.chdir(REPO); sys.path.insert(0, REPO)
RED = STYLE["FairPoC"][0]

# ---------------------------------------------------------------- trade-off
D = {"FairPoC": (25.7, [0.79, 0.73, 0.59, 0.60]), "FairPoC-max": (33.1, [1.33, 1.15, 0.80, 0.74]),
     "ShapFed": (18.3, [1.08, 1.50, 1.25, 1.04]), "FLARE": (29.8, [1.49, 1.44, 1.42, 1.28]),
     "PoCL": (-257.2, [0.0] * 4), "CFFL": (-79.4, [0.08, 0.06, 0.04, 0.08]), "CGSV": (-148.8, [0.03, 0.09, 0.67, 0.88]),
     "GTG-Shapley": (-338.9, [0.0] * 4),
     "Raw norm": (49.6, None, (2.42, 4.18)), "Clipped norm": (24.4, None, (1.12, 1.16)), "Data size": (17.2, None, (0.20, 1.21))}
SIMPLE = {"Raw norm": "#222222", "Clipped norm": "#555555", "Data size": "#888888"}
OFF = {"FairPoC": (7, 0), "FairPoC-max": (6, -2), "ShapFed": (-5, 6), "FLARE": (5, 7), "Raw norm": (-7, 0), "Data size": (-6, 0)}
HA = {"ShapFed": "right", "Raw norm": "right", "Data size": "right"}
LEADER = {"Clipped norm": (24.4, 2.15)}
XMIN, XOFF = -44, -38
OFFSCALE = {"CGSV": (-41.5, 0.88), "CFFL": (-39.0, 0.55), "PoCL": (-36.5, 0.25), "GTG-Shapley": (-34.0, -0.05)}
fig, ax = plt.subplots(figsize=(3.5, 2.7))
ax.fill_between([0, 56], -0.2, 1, color=RED, alpha=0.07, lw=0, zorder=0)
ax.axvline(0, color="#333333", lw=0.7, zorder=1); ax.axhline(1, color="#444444", lw=0.8, ls=(0, (3, 2)), zorder=1)
ax.axvspan(XMIN, XOFF + 6, color="0.93", lw=0, zorder=0)
for k, v in D.items():
    x = v[0]; lo, hi = (min(v[1]), max(v[1])) if v[1] is not None else v[2]
    off = k in OFFSCALE; xp = OFFSCALE[k][0] if off else x
    if k in SIMPLE:
        c = SIMPLE[k]; mk, face, ms = "s", "white", 5
    else:
        c, _, mk, _ = STYLE[k]; face = c; ms = 6.5 if k == "FairPoC" else 5
        if off: mk = "<"
    ax.plot([xp, xp], [lo, hi], color=c, lw=1.4, zorder=2, solid_capstyle="butt")
    ax.plot(xp, hi, mk, ms=ms, mfc=face, mec=c if k in SIMPLE else EDGE, mew=1.1 if k in SIMPLE else 0.5, zorder=3)
    if off:
        ax.annotate("%s (%.0f)" % (k, x), (xp, hi), xytext=(-29.5, OFFSCALE[k][1]), textcoords="data", fontsize=6.8,
                    ha="left", va="center", arrowprops=dict(arrowstyle="-", color="0.5", lw=0.5, shrinkA=1, shrinkB=3))
    elif k in LEADER:
        ax.annotate(k, (x, hi), xytext=LEADER[k], textcoords="data", fontsize=7.4, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-", color="0.5", lw=0.5, shrinkA=1, shrinkB=4))
    else:
        ax.annotate(k, (x, hi), xytext=OFF[k], textcoords="offset points", fontsize=7.4, ha=HA.get(k, "left"),
                    va="center", fontweight="bold" if k == "FairPoC" else "normal")
ax.text(XMIN + 1, 4.3, "off scale,\nclean value\nin brackets", fontsize=6.3, color="0.35", va="top")
ax.set_xlim(XMIN, 56); ax.set_ylim(-0.2, 4.5); ax.set_xticks([-25, 0, 25, 50])
ax.set_xlabel("Captured Fairness Range, Clean (%)")
ax.set_ylabel("Attacker Earnings, Worst Run\n(Equal Shares)", fontsize=8)
ax.text(1.5, -0.12, "fairer than equal payment,\nattack never pays", fontsize=6.6, color="#7f0f1e", va="bottom")
ax.grid(**GRID)
fig.tight_layout(pad=0.3); save(fig, OUT, "fig_tradeoff")

# ---------------------------------------------------------------- coalition live
M = [("fairpoc_clip", "FairPoC", RED, "-", "o", RED), ("fairpoc_noclip", "FairPoC, no clip", RED, "--", "s", "white"),
     ("krum", "Multi-Krum",) + STYLE["Multi-Krum"][:3] + ("white",),
     ("fedavg_clip", "FedAvg + clip",) + STYLE["FedAvg + clip"][:3] + ("white",),
     ("fedavg", "FedAvg",) + STYLE["FedAvg"][:3] + ("white",)]
fig, ax = plt.subplots(3, 1, figsize=(3.5, 4.8), gridspec_kw={"height_ratios": [1, 1, 0.66]})
final = {k: [] for k, *_ in M}
for a, (ds, name) in zip(ax, [("cifar10", "(a) CIFAR-10"), ("fashionmnist", "(b) FashionMNIST")]):
    for k, lab, c, ls, mk, fc in M:
        d = "final_attacks_fedavg_clip" if k == "fedavg_clip" else "final_attacks"
        A = [np.load("results/%s/%s_seed%d_gradscale_m3_%s.npz" % (d, ds, s, k))["acc"] for s in (42, 789)]
        mu = np.mean(A, 0); x = np.arange(1, len(mu) + 1)
        a.plot(x, mu, color=c, ls=ls, marker=mk, ms=3.6, markevery=5, mfc=fc, mec=c, mew=0.9, lw=1.1, label=lab)
        final[k] += ["%.1f" % (100 * v[-1]) for v in A]
    a.set_xlim(1, len(mu)); a.set_ylim(0, 1.0); a.set_yticks(np.arange(0, 1.01, 0.2)); a.grid(**GRID)
    a.set_ylabel("Test Accuracy"); a.set_xlabel("Number of Rounds", labelpad=1); subcaption(a, name, y=-0.30)
ax[2].axis("off")
t = ax[2].table(cellText=[[lab] + final[k] for k, lab, *_ in M],
                colLabels=["Final accuracy (%)", "CIFAR-10\nseed 42", "CIFAR-10\nseed 789", "F-MNIST\nseed 42", "F-MNIST\nseed 789"],
                colWidths=[0.28, 0.18, 0.18, 0.18, 0.18], cellLoc="center", bbox=[-0.1, -0.05, 1.1, 1.1])
t.auto_set_font_size(False); t.set_fontsize(6.6)
for (r, ci), cell in t.get_celld().items():
    cell.set_linewidth(0.4); cell.set_edgecolor("#777777"); cell.set_height(0.30 if r == 0 else 0.14)
    cell.get_text().set_fontfamily("Times New Roman")
    if r == 0: cell.set_facecolor("#ececec"); cell.get_text().set_fontweight("bold")
    if r == 1: cell.get_text().set_fontweight("bold")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.54, 1.0), **dict(LEG, fontsize=6.8))
fig.tight_layout(h_pad=1.9, rect=(0, 0, 1, 0.955)); save(fig, OUT, "fig_coalition_live")

# ---------------------------------------------------------------- beta ablation
txt = open("results/review8_locked_rescore.txt").read().split("beta_p sweep under the LOCKED gt")[1]
rows = [list(map(float, m.groups())) for m in re.finditer(
    r"^(\d\.\d)\s+([+-][\d.]+)\s+([+-][\d.]+)\s+([+-][\d.]+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)", txt, re.M)]
assert len(rows) == 6
B = [r[0] for r in rows]; NAVY = STYLE["CGSV"][0]
fig, ax = plt.subplots(1, 2, figsize=(3.5, 2.0))
ax[0].plot(B, [r[1] for r in rows], "-o", color=RED, ms=3.4, lw=1.1, label="Mean")
ax[0].plot(B, [r[2] for r in rows], "--s", color=RED, ms=3.4, lw=1.1, mfc="white", label="Worst")
ax[0].plot(B, [r[3] for r in rows], ":^", color=NAVY, ms=3.6, lw=1.1, mfc="white", label=r"Worst, all $\gamma$")
ax[0].axhline(0, color="#444444", lw=0.7, ls=(0, (3, 2))); ax[0].set_ylim(-170, 45)
ax[0].set_ylabel("Captured Range (%)"); ax[0].legend(loc="lower right", **dict(LEG, fontsize=6.2, handlelength=2.2))
ax[1].plot(B, [r[5] for r in rows], "-o", color=RED, ms=3.4, lw=1.1, label="Mean")
ax[1].plot(B, [r[6] for r in rows], "--s", color=RED, ms=3.4, lw=1.1, mfc="white", label="Max")
ax[1].axhline(1, color="#444444", lw=0.7, ls=(0, (3, 2))); ax[1].set_ylim(0, 1.1)
ax[1].set_ylabel("Earnings (Equal Shares)", fontsize=8)
ax[1].legend(loc="lower right", **dict(LEG, fontsize=6.2, handlelength=2.2))
for a, sub in zip(ax, ["(a) Clean, 26 partitions", "(b) Gradient scaling"]):
    a.axvline(0.3, color="#888888", lw=0.6, ls=":"); a.grid(**GRID); a.set_xticks(B)
    a.set_xlabel(r"$\beta_p$", labelpad=1); subcaption(a, sub, y=-0.32, size=7.8)
fig.tight_layout(w_pad=0.8); save(fig, OUT, "fig_beta_final")

# ---------------------------------------------------------------- norm vs data
from scipy.stats import spearmanr
from evaluation.replay_final import read
DD = "results/signals_v2"; P = {"cifar10": [], "fashionmnist": []}
for f in sorted(glob.glob(DD + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f)
    a = np.loadtxt("%s/gt_%s_seed%s.csv" % (DD, ds, s), delimiter=",", skiprows=1)
    rn = (S["raw_norm"] / np.median(S["raw_norm"], 1, keepdims=True)).mean(0)
    P[ds] += list(zip(a[:, 1], a[:, 2], rn))
fig, ax = plt.subplots(1, 2, figsize=(3.5, 1.95), sharey=True)
sty = {"cifar10": dict(marker="o", facecolors="none", edgecolors=RED, label="CIFAR-10"),
       "fashionmnist": dict(marker="^", facecolors=NAVY, edgecolors="none", label="FashionMNIST")}
for ds, pts in P.items():
    p = np.array(pts)
    for j in range(2): ax[j].scatter(p[:, j], p[:, 2], s=8, linewidths=0.7, **sty[ds])
allp = np.array(P["cifar10"] + P["fashionmnist"])
for j, (xl, sub) in enumerate([("Data Share $n_i/N$", "(a) Data share"), ("Class Entropy $H_i$", "(b) Class entropy")]):
    r = spearmanr(allp[:, j], allp[:, 2])[0]
    ax[j].text(0.04, 0.94, r"$\rho = %.2f$" % r, transform=ax[j].transAxes, va="top", fontsize=7.4)
    ax[j].grid(**GRID); ax[j].set_xlabel(xl, labelpad=1); subcaption(ax[j], sub, y=-0.34, size=7.8)
ax[0].set_ylabel("Norm / Round Median")
ax[0].legend(loc="lower right", **dict(LEG, fontsize=6.2, handlelength=1.0, handletextpad=0.3))
fig.tight_layout(w_pad=0.6); save(fig, OUT, "fig_norm_vs_data")
print("norm_vs_data pooled rho n %.2f H %.2f, points %d" % (spearmanr(allp[:, 0], allp[:, 2])[0],
                                                           spearmanr(allp[:, 1], allp[:, 2])[0], len(allp)))

# ---------------------------------------------------------------- stability
import pandas as pd
fig, ax = plt.subplots(2, 2, figsize=(3.5, 3.3))
cmap = plt.get_cmap("Reds")
for r, (f, name) in enumerate([("results/stability_alpha01.csv", "CIFAR-10"),
                               ("results/stability_fashionmnist_alpha01.csv", "FashionMNIST")]):
    d = pd.read_csv(f); cols = [c for c in d.columns if c.startswith("client_")]
    g = d[d.type == "grad_norm"]; l = d[d.type == "loo"]
    for c, sh in zip(cols, np.linspace(0.45, 0.95, len(cols))):
        ax[r, 0].plot(g["round"], g[c], color=cmap(sh), lw=0.9)
        ax[r, 1].plot(l["round"], l[c], color=cmap(sh), lw=0.9, marker="o", ms=2)
    gl = g[g["round"].isin(l["round"])][cols].values; lv = l[cols].values
    rg = [spearmanr(gl[i], gl[i + 1])[0] for i in range(len(gl) - 1)]
    rl = [spearmanr(lv[i], lv[i + 1])[0] for i in range(len(lv) - 1)]
    ax[r, 0].set_title(r"%s norm, $\rho$ %.2f to %.2f" % (name, min(rg), max(rg)), fontsize=7.2, pad=2, fontweight="bold")
    ax[r, 1].set_title(r"%s LOO, $\rho$ %.2f to %.2f" % (name, min(rl), max(rl)), fontsize=7.2, pad=2, fontweight="bold")
    ax[r, 0].set_ylabel("Norm / Round Max", fontsize=7.8); ax[r, 1].set_ylabel(r"LOO ($\Delta$ Acc.)", fontsize=7.8)
    ax[r, 1].axhline(0, color="#333333", lw=0.5)
for a in ax.flat: a.grid(**GRID)
for a in ax[1]: a.set_xlabel("Number of Rounds", labelpad=1)
fig.tight_layout(pad=0.3, w_pad=0.6, h_pad=0.8); save(fig, OUT, "fig_stability")
print("done")
