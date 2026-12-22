"""Coalition gradient scaling (m = 3, x10), live, final rule with and without update clipping, Multi-Krum, FedAvg with and without the same clip:
test accuracy over rounds (mean of seeds 42 and 789) with a table of final accuracy per seed
below the panels. Writes paper_tifs/figs/fig_coalition_live.pdf."""
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 7.5,
                     "axes.labelweight": "bold", "axes.linewidth": 0.7, "pdf.fonttype": 42})
M = [("fairpoc_clip", "FairPoC", "#2a78d6", "-", "o"), ("fairpoc_noclip", "FairPoC, no clip", "#2a78d6", "--", "s"),
     ("krum", "Multi-Krum", "#c0392b", "-.", "D"), ("fedavg_clip", "FedAvg + clip", "#c77700", "-", "v"), ("fedavg", "FedAvg", "#7a7974", ":", "^")]
fig, ax = plt.subplots(3, 1, figsize=(3.5, 4.5), gridspec_kw={"height_ratios": [1, 1, 0.62]})
final = {k: [] for k, *_ in M}
for a, (ds, name) in zip(ax, [("cifar10", "(a) CIFAR-10"), ("fashionmnist", "(b) FashionMNIST")]):
    for k, lab, c, ls, mk in M:
        d = "final_attacks_fedavg_clip" if k == "fedavg_clip" else "final_attacks"
        A = [np.load("results/%s/%s_seed%d_gradscale_m3_%s.npz" % (d, ds, s, k))["acc"] for s in (42, 789)]
        mu = np.mean(A, 0); x = np.arange(1, len(mu) + 1)
        a.plot(x, mu, color=c, ls=ls, marker=mk, ms=3, markevery=5, mfc="white", mew=0.8, lw=1.1, label=lab)
        final[k] += ["%.1f" % (100 * v[-1]) for v in A]
    a.set_xlim(1, len(mu)); a.set_ylim(0, 1.0); a.set_yticks(np.arange(0, 1.01, 0.2))
    a.set_ylabel("Test accuracy"); a.grid(lw=0.3, alpha=0.6)
    a.set_xlabel("Training round", labelpad=1)
    a.set_title(name, fontsize=7.5, pad=3)
ax[2].axis("off")
t = ax[2].table(cellText=[[lab] + final[k] for k, lab, *_ in M],
                colLabels=["Final accuracy (%)", "CIFAR-10\nseed 42", "CIFAR-10\nseed 789", "F-MNIST\nseed 42", "F-MNIST\nseed 789"],
                colWidths=[0.28, 0.18, 0.18, 0.18, 0.18], cellLoc="center", bbox=[-0.1, -0.05, 1.1, 1.12])
t.auto_set_font_size(False); t.set_fontsize(6)
for (r, cidx), cell in t.get_celld().items():
    cell.set_linewidth(0.4); cell.set_height(0.34 if r == 0 else 0.16)
    if r == 0: cell.set_facecolor("#e8e8e8")
    if r == 1: cell.get_text().set_fontweight("bold")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", frameon=False, fontsize=6.5, ncol=3, bbox_to_anchor=(0.54, 1.0))
fig.tight_layout(h_pad=0.8, rect=(0, 0, 1, 0.935))
fig.savefig("paper_tifs/figs/fig_coalition_live.pdf"); fig.savefig("paper_tifs/figs/fig_coalition_live.png", dpi=220)
