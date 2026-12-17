"""Second review M4: what the update norm tracks. Per client and clean partition (26), the update norm relative to the
round median, averaged over rounds, against the client's data share n_i/N and its normalised class entropy H_i.
Writes paper_tifs/figs/fig_norm_vs_data.pdf."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
from evaluation.replay_final import read
D = "results/signals_v2"; P = {"cifar10": [], "fashionmnist": []}
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f)
    a = np.loadtxt("%s/gt_%s_seed%s.csv" % (D, ds, s), delimiter=",", skiprows=1)
    rn = (S["raw_norm"] / np.median(S["raw_norm"], 1, keepdims=True)).mean(0)
    P[ds] += list(zip(a[:, 1], a[:, 2], rn))
plt.rcParams.update({"font.size": 7, "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "axes.labelweight": "bold", "axes.linewidth": 0.7, "pdf.fonttype": 42})
fig, ax = plt.subplots(1, 2, figsize=(3.5, 1.7), sharey=True)
sty = {"cifar10": dict(marker="o", facecolors="none", edgecolors="#222222", label="CIFAR-10"),
       "fashionmnist": dict(marker="^", facecolors="#9a9a9a", edgecolors="none", label="FashionMNIST")}
for ds, pts in P.items():
    p = np.array(pts)
    for j, xl in enumerate(["data share $n_i/N$", "class entropy $H_i$"]):
        ax[j].scatter(p[:, j], p[:, 2], s=7, linewidths=0.6, **sty[ds]); ax[j].set_xlabel(xl)
allp = np.array(P["cifar10"] + P["fashionmnist"])
for j in range(2):
    r = spearmanr(allp[:, j], allp[:, 2])[0]
    ax[j].text(0.04, 0.93, r"$\rho = %.2f$" % r, transform=ax[j].transAxes, va="top")
    ax[j].grid(alpha=0.25, linewidth=0.4); ax[j].tick_params(width=0.5, length=2)
ax[0].set_ylabel("norm / round median")
ax[0].legend(frameon=False, fontsize=6, loc="lower right", handletextpad=0.2)
fig.tight_layout(pad=0.3); fig.savefig("paper_tifs/figs/fig_norm_vs_data.pdf"); fig.savefig("paper_tifs/figs/fig_norm_vs_data.png", dpi=200)
print("pooled rho n %.2f H %.2f, points %d" % (spearmanr(allp[:, 0], allp[:, 2])[0], spearmanr(allp[:, 1], allp[:, 2])[0], len(allp)))
