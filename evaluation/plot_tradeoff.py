"""Trade-off figure: clean-partition fairness against what a gradient-scaling attacker earns, one point per rule.

Values are copied from result files produced under the LOCKED ground truth (gamma = 0.5), 26 clean partitions and the
four logged gradient-scaling runs, all replays on logged trajectories:
  mean clean kappa        results/review6_clean_locked.txt (table "rule mean median worst");
                          GTG-Shapley: -338.9 from plot_paper_v3.py, truncated rounds excluded as the paper states (review6 counts
                          them as zero payment, which gave -348.6)
  attacker earnings       results/review8_locked_rescore.txt ("gradscale <rule> earn ..." lines) for the incentive
                          rules; results/review5_pareto.txt lines 99-101 for NormProp, NormOnly, DataSize
Marker = highest earnings over the four runs (the attacker's best case); vertical bar = lowest to highest.
x axis is linear; PoCL, CGSV, GTG-Shapley and CFFL lie far below zero and are drawn off scale at the left edge,
with their clean value printed beside them.
Usage: python evaluation/plot_tradeoff.py OUTDIR   (writes OUTDIR/fig_tradeoff.pdf and .png; never into paper_tifs)
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 8,
                     "axes.labelsize": 8.5, "axes.labelweight": "bold", "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                     "axes.linewidth": 0.8, "pdf.fonttype": 42, "axes.axisbelow": True})
COL = {"FairPoC": "#2a78d6", "FairPoC-max": "#8fb8ea", "PoCL": "#eb6834", "FLARE": "#1baf7a", "ShapFed": "#8e6bbf",
       "GTG-Shapley": "#b5a642", "CFFL": "#7a7974", "CGSV": "#4a4946",
       "Raw norm": "#c0392b", "Clipped norm": "#d98880", "Data size": "#a04000"}
# name: (mean clean kappa %, earnings run values)
D = {
    "FairPoC":      (25.7,   [0.79, 0.73, 0.59, 0.60]),
    "FairPoC-max":  (33.1,   [1.33, 1.15, 0.80, 0.74]),
    "ShapFed":      (18.3,   [1.08, 1.50, 1.25, 1.04]),
    "FLARE":        (29.8,   [1.49, 1.44, 1.42, 1.28]),
    "PoCL":         (-257.2, [0.00, 0.00, 0.00, 0.00]),
    "CFFL":         (-79.4,  [0.08, 0.06, 0.04, 0.08]),
    "CGSV":         (-148.8, [0.03, 0.09, 0.67, 0.88]),
    "GTG-Shapley":  (-338.9, [0.00, 0.00, 0.00, 0.00]),
    "Raw norm":     (49.6,   None, (2.42, 4.18)),
    "Clipped norm": (24.4,   None, (1.12, 1.16)),
    "Data size":    (17.2,   None, (0.20, 1.21)),
}
SIMPLE = {"Raw norm", "Clipped norm", "Data size"}
OFF = {"FairPoC": (7, 0), "FairPoC-max": (6, -2), "ShapFed": (-5, 6), "FLARE": (5, 7), "Raw norm": (-7, 0),
       "Data size": (-6, 0)}
HA = {"ShapFed": "right", "Raw norm": "right", "Data size": "right"}
LEADER = {"Clipped norm": (24.4, 2.15)}   # label placed away from the cluster, with a leader line
XMIN, XOFF = -44, -38          # x-axis lower limit; rules below XMIN are drawn off scale at XOFF
# off-scale column: marker x, label y (data units)
OFFSCALE = {"CGSV": (-41.5, 0.88), "CFFL": (-39.0, 0.55), "PoCL": (-36.5, 0.25), "GTG-Shapley": (-34.0, -0.05)}


def main(out):
    os.makedirs(out, exist_ok=True)
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    ax.fill_between([0, 56], -0.2, 1, color="#2a78d6", alpha=0.08, lw=0, zorder=0)
    ax.axvline(0, color="black", lw=0.7, zorder=1)
    ax.axhline(1, color="black", lw=0.7, ls="--", zorder=1)
    ax.axvspan(XMIN, XOFF + 6, color="0.93", lw=0, zorder=0)
    for k, v in D.items():
        x = v[0]
        lo, hi = (min(v[1]), max(v[1])) if v[1] is not None else v[2]
        off = k in OFFSCALE
        xp = OFFSCALE[k][0] if off else x
        mk = "D" if k == "FairPoC" else ("<" if off else ("s" if k in SIMPLE else "o"))
        face = "white" if k in SIMPLE else COL[k]
        ax.plot([xp, xp], [lo, hi], color=COL[k], lw=1.4, zorder=2, solid_capstyle="butt")
        ax.plot(xp, hi, mk, ms=6.5 if k == "FairPoC" else 5, mfc=face, mec=COL[k] if k in SIMPLE else "black",
                mew=1.1 if k in SIMPLE else 0.5, zorder=3)
        if off:
            ax.annotate("%s (%.0f)" % (k, x), (xp, hi), xytext=(-29.5, OFFSCALE[k][1]), textcoords="data",
                        fontsize=6.3, ha="left", va="center",
                        arrowprops=dict(arrowstyle="-", color="0.5", lw=0.5, shrinkA=1, shrinkB=3))
        elif k in LEADER:
            ax.annotate(k, (x, hi), xytext=LEADER[k], textcoords="data", fontsize=7, ha="center", va="center",
                        arrowprops=dict(arrowstyle="-", color="0.5", lw=0.5, shrinkA=1, shrinkB=4))
        else:
            ax.annotate(k, (x, hi), xytext=OFF[k], textcoords="offset points", fontsize=7,
                        ha=HA.get(k, "left"), va="center", fontweight="bold" if k == "FairPoC" else "normal")
    ax.text(XMIN + 1, 4.3, "off scale,\nclean value\nin brackets", fontsize=5.8, color="0.35", va="top")
    ax.set_xlim(XMIN, 56); ax.set_ylim(-0.2, 4.5)
    ax.set_xticks([-25, 0, 25, 50])
    ax.set_xlabel("Captured fairness range, clean (%)")
    ax.set_ylabel("Attacker earnings, worst run\n(equal shares)", fontsize=7.8)
    ax.text(1.5, -0.12, "fairer than equal payment,\nattack never pays", fontsize=6.2, color="#1f4e8c", va="bottom")
    ax.grid(color="0.85", lw=0.5)
    fig.tight_layout(pad=0.3)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out, "fig_tradeoff." + ext), dpi=300)
    print("wrote", out)


if __name__ == "__main__":
    out = sys.argv[1]
    if os.path.abspath(out).startswith(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "paper_tifs"))):
        sys.exit("refusing to write into paper_tifs; install after approval")
    main(out)
