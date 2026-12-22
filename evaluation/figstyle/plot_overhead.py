"""Draft in the style of TFFL (Rashid et al., TIFS 2025) Fig. 6: FairPoC overhead against the number of clients,
hatched grouped bars. (a) on-chain settlement gas per round (measured, Ganache); (b) off-chain scoring time per round
(measured end to end, 4 CPU threads, idle machine)."""
import sys, csv, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = sys.argv[1]
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                     "axes.labelweight": "bold", "axes.linewidth": 0.6, "axes.edgecolor": "#333333",
                     "pdf.fonttype": 42, "hatch.linewidth": 0.7})
G = {int(r["n"]): int(r["gas"]) for r in csv.DictReader(open(R + "/gas_final8_remainder/gas_final.csv"))
     if r["function"] == "submitAndSettle"}
T = list(csv.DictReader(open(R + "/recompute_cost_scaling/round_timing.csv")))
N = [10, 25, 50, 100, 200]; x = np.arange(len(N))
kw = dict(frameon=True, fancybox=False, edgecolor="#999999", framealpha=1.0, fontsize=6.8, loc="upper left",
          handlelength=1.8, handleheight=1.1, borderpad=0.35, labelspacing=0.25)
fig, ax = plt.subplots(1, 2, figsize=(3.5, 2.0))
ax[0].bar(x, [G[n] / 1e6 for n in N], 0.5, color="#b2182b", edgecolor="#4a0a12", hatch="xxx", lw=0.6,
          label="Settlement")
ax[0].set_ylabel("Gas (millions)", fontsize=7.8); ax[0].set_ylim(0, 7.5); ax[0].legend(**kw)
w = 0.36
for i, (ds, lab, c, ec, h) in enumerate([("cifar10", "ResNet-8, CIFAR-10", "#b2182b", "#4a0a12", "////"),
                                          ("fashionmnist", "CNN, FashionMNIST", "#f4a582", "#7a3a1a", "\\\\\\\\")]):
    y = [float(next(r["round_s"] for r in T if r["dataset"] == ds and int(r["n"]) == n)) for n in N]
    ax[1].bar(x + (i - 0.5) * w, y, w, color=c, edgecolor=ec, hatch=h, lw=0.6, label=lab)
ax[1].set_ylabel("Scoring Time per Round (s)", fontsize=7.4); ax[1].set_ylim(0, 900); ax[1].legend(**kw)
for a, name in zip(ax, ["(a) On-chain settlement", "(b) Off-chain scoring"]):
    a.set_xticks(x); a.set_xticklabels(N); a.grid(axis="y", lw=0.4, color="#e3e3e3"); a.set_axisbelow(True)
    a.set_xlabel("Number of Clients", fontsize=8, labelpad=1)
    a.text(0.5, -0.29, name, transform=a.transAxes, ha="center", va="top", fontsize=7.8, fontweight="bold")
fig.tight_layout(w_pad=0.9)
fig.savefig("fig_overhead.pdf", bbox_inches="tight", pad_inches=0.02)
fig.savefig("fig_overhead.png", dpi=250, bbox_inches="tight", pad_inches=0.02)
