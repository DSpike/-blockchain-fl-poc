"""Shared figure style after TFFL (Rashid et al., IEEE TIFS 2025): Times, bold axis titles, faint grey grid, dark
saturated colours, one colour + line style + marker + hatch per method, square-cornered grey-framed legends, and bold
'(a) ...' subcaptions under the x-axis title."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                     "axes.labelsize": 8.5, "axes.labelweight": "bold", "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                     "axes.linewidth": 0.6, "axes.edgecolor": "#333333", "axes.axisbelow": True,
                     "pdf.fonttype": 42, "mathtext.fontset": "stix", "hatch.linewidth": 0.6})

# one entry per method, used by every figure: colour, line style, marker, hatch
STYLE = {
    "FairPoC":      ("#b2182b", "-",  "o", "////"),
    "FairPoC-max":  ("#e7868f", "--", "s", "\\\\\\\\"),
    "ShapFed":      ("#2e7d32", "-.", "s", "xxx"),
    "FLARE":        ("#5b2c8f", ":",  "^", "...."),
    "PoCL":         ("#e08214", "--", "v", "++"),
    "CFFL":         ("#616161", "-",  "D", "||||"),
    "CGSV":         ("#1f3b8a", "--", "P", "----"),
    "GTG-Shapley":  ("#8c6d1f", ":",  "X", "oo"),
    "Multi-Krum":   ("#1f3b8a", "-.", "D", None),
    "FedAvg":       ("#7a7a7a", ":",  "^", None),
    "FedAvg + clip": ("#222222", "-", "v", None),
}
EDGE = "#222222"
GRID = dict(lw=0.4, color="#e3e3e3")
LEG = dict(frameon=True, fancybox=False, edgecolor="#999999", framealpha=1.0, fontsize=6.8, borderpad=0.35,
           labelspacing=0.22, handlelength=2.4)


def subcaption(ax, text, y=-0.30, size=8):
    ax.text(0.5, y, text, transform=ax.transAxes, ha="center", va="top", fontsize=size, fontweight="bold")


def save(fig, out, name):
    import os
    for ext, kw in (("pdf", {}), ("png", {"dpi": 250})):
        fig.savefig(os.path.join(out, "%s.%s" % (name, ext)), bbox_inches="tight", pad_inches=0.02, **kw)
    plt.close(fig)
