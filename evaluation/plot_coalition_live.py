"""Coalition gradient scaling (m = 3, x10), live, final rule with and without update clipping, Multi-Krum, FedAVG:
test accuracy over rounds (mean of seeds 42 and 789) with an inset table of final accuracy per seed, in the
presentation style of Fig. 13 of Nguyen et al., TNSE 2026. Writes paper_tifs/figs/fig_coalition_live.pdf."""
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 7.5,
                     "axes.labelweight": "bold", "axes.linewidth": 0.7, "pdf.fonttype": 42})
M = [("fairpoc_clip", "FairPoC", "#2a78d6", "-", "o"), ("fairpoc_noclip", "FairPoC, no clip", "#2a78d6", "--", "s"),
     ("krum", "Multi-Krum", "#c0392b", "-.", "D"), ("fedavg", "FedAVG", "#7a7974", ":", "^")]
fig, ax = plt.subplots(2, 1, figsize=(3.5, 4.3))
for a, (ds, name) in zip(ax, [("cifar10", "CIFAR-10"), ("fashionmnist", "FashionMNIST")]):
    rows = []
    for k, lab, c, ls, mk in M:
        A = [np.load("results/final_attacks/%s_seed%d_gradscale_m3_%s.npz" % (ds, s, k))["acc"] for s in (42, 789)]
        mu = np.mean(A, 0); x = np.arange(1, len(mu) + 1)
        a.plot(x, mu, color=c, ls=ls, marker=mk, ms=3, markevery=5, mfc="white", mew=0.8, lw=1.1, label=lab)
        rows.append([lab] + ["%.1f" % (100 * v[-1]) for v in A])
    a.set_xlim(1, len(mu)); a.set_ylim(0, 1.0 if ds == "fashionmnist" else 0.85)
    a.set_ylabel("Test accuracy"); a.grid(lw=0.3, alpha=0.6)
    t = a.table(cellText=[r[1:] for r in rows], rowLabels=[r[0] for r in rows], colLabels=["seed 42", "seed 789"],
                cellLoc="center", bbox=[0.62, 0.31, 0.36, 0.30] if ds == "cifar10" else [0.62, 0.05, 0.36, 0.30])
    t.set_zorder(10)
    t.auto_set_font_size(False); t.set_fontsize(5.5)
    for (r, cidx), cell in t.get_celld().items():
        cell.set_linewidth(0.4); cell.set_facecolor("white")
        if r == 1: cell.get_text().set_color("#c0392b"); cell.get_text().set_fontweight("bold")
        if r == 0: cell.set_facecolor("#e8e8e8")
    a.text(0.5, -0.2 if ds == "cifar10" else -0.27, "(%s) %s." % ("a" if ds == "cifar10" else "b", name),
           transform=a.transAxes, ha="center", va="top", fontsize=8, family="serif")
ax[1].set_xlabel("Training round")
ax[0].legend(loc="upper left", frameon=True, fancybox=False, edgecolor="0.6", fontsize=6, ncol=2)
fig.tight_layout(h_pad=2.2)
fig.savefig("paper_tifs/figs/fig_coalition_live.pdf"); fig.savefig("paper_tifs/figs/fig_coalition_live.png", dpi=220)
