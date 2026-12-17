"""Fig. stability, redrawn for print (second review): per-client update norm (divided by the round maximum, as logged)
and leave-one-out margin over the rounds, alpha_D = 0.1, CIFAR-10 and FashionMNIST, from results/stability_alpha01.csv
and results/stability_fashionmnist_alpha01.csv. Writes paper_tifs/figs/fig_stability.pdf (old PNG untouched)."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
plt.rcParams.update({"font.size": 7, "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "axes.labelweight": "bold", "axes.linewidth": 0.7, "pdf.fonttype": 42})
fig, ax = plt.subplots(2, 2, figsize=(3.5, 2.9))
for r, (f, name) in enumerate([("results/stability_alpha01.csv", "C10"),
                               ("results/stability_fashionmnist_alpha01.csv", "FM")]):
    d = pd.read_csv(f); cols = [c for c in d.columns if c.startswith("client_")]
    g = d[d.type == "grad_norm"]; l = d[d.type == "loo"]
    cmap = plt.get_cmap("Blues")
    for c, sh in zip(cols, np.linspace(0.45, 0.95, len(cols))):
        ax[r, 0].plot(g["round"], g[c], color=cmap(sh), lw=0.9)
        ax[r, 1].plot(l["round"], l[c], color=cmap(sh), lw=0.9, marker="o", ms=2)
    gl = g[g["round"].isin(l["round"])][cols].values; lv = l[cols].values
    rg = [spearmanr(gl[i], gl[i + 1])[0] for i in range(len(gl) - 1)]
    rl = [spearmanr(lv[i], lv[i + 1])[0] for i in range(len(lv) - 1)]
    ax[r, 0].set_title("%s norm, $\\rho$ %.2f to %.2f" % (name, min(rg), max(rg)), fontsize=6.5, pad=2)
    ax[r, 1].set_title("%s LOO, $\\rho$ %.2f to %.2f" % (name, min(rl), max(rl)), fontsize=6.5, pad=2)
    ax[r, 0].set_ylabel("norm / round max"); ax[r, 1].set_ylabel(r"LOO ($\Delta$ acc.)")
    ax[r, 1].axhline(0, color="k", lw=0.4)
for a in ax.flat:
    a.grid(alpha=0.25, lw=0.4); a.tick_params(width=0.5, length=2)
for a in ax[1]: a.set_xlabel("round")
fig.tight_layout(pad=0.3, w_pad=0.6, h_pad=0.6)
fig.savefig("paper_tifs/figs/fig_stability.pdf"); fig.savefig("paper_tifs/figs/fig_stability.png", dpi=200)
