"""Option B for Fig. 4, after Carpe Diem Fig. 10(b)-(c): two bar panels sharing the rule names,
(a) clean fairness, (b) the attacker's worst-run earnings, values printed on the bars.
Same values as restyle_lines.py. Usage: python plot_tradeoff_bars.py FIGSTYLE_DIR OUTDIR"""
import sys, os
sys.path.insert(0, sys.argv[1]); OUT = os.path.abspath(sys.argv[2])
from tffl_style import plt, STYLE, EDGE, GRID, save
import matplotlib.patheffects as pe
HALO = [pe.withStroke(linewidth=2.2, foreground="white")]

D = {"FairPoC": (25.7, [0.79, 0.73, 0.59, 0.60]), "FairPoC-max": (33.1, [1.33, 1.15, 0.80, 0.74]),
     "ShapFed": (18.3, [1.08, 1.50, 1.25, 1.04]), "FLARE": (29.8, [1.49, 1.44, 1.42, 1.28]),
     "CGSV": (-148.8, [0.03, 0.09, 0.67, 0.88]), "CFFL": (-79.4, [0.08, 0.06, 0.04, 0.08]),
     "PoCL": (-257.2, [0.0] * 4), "GTG-Shapley": (-338.9, [0.0] * 4),
     "Raw norm": (49.6, [4.18]), "Clipped norm": (24.4, [1.16]), "Data size": (17.2, [1.21])}
ORDER = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "CGSV", "CFFL", "PoCL", "GTG-Shapley",
         None, "Raw norm", "Clipped norm", "Data size"]          # None = gap before the simple rules
SIMPLE = {"Raw norm", "Clipped norm", "Data size"}
RED = STYLE["FairPoC"][0]; GOOD = "#fbe9ea"
XMIN = -60                                                     # clean bars below this are cut, value printed

rows = [k for k in ORDER]; y = {k: len(rows) - 1 - i for i, k in enumerate(rows) if k}
fig, (a, b) = plt.subplots(1, 2, sharey=True, figsize=(3.5, 2.75), gridspec_kw={"width_ratios": [1.15, 1]})


def bar(ax, k, v, lo):
    c, _, _, h = STYLE[k] if k not in SIMPLE else ("#9e9e9e", None, None, "")
    ax.barh(y[k], max(v, lo) if v < 0 else v, height=0.68, color="white" if k in SIMPLE else c,
            edgecolor="#555555" if k in SIMPLE else EDGE, lw=0.5, hatch=h if k not in SIMPLE else "////", zorder=3)


for k in y:
    clean, earn = D[k][0], max(D[k][1])
    bar(a, k, clean, XMIN)
    cut = clean < XMIN
    if cut:   # cut bar: break mark and true value inside
        a.plot([XMIN + 1.5, XMIN + 4.5], [y[k] - 0.36, y[k] + 0.36], color="white", lw=2.2, zorder=4)
        a.text(XMIN + 10, y[k], "%.0f" % clean, va="center", ha="left", fontsize=6.2, zorder=5,
               bbox=dict(boxstyle="square,pad=0.12", fc="white", ec="none"))
    elif clean < 0:
        a.text(clean - 1.5, y[k], "%.0f" % clean, va="center", ha="right", fontsize=6.2, zorder=5)
    else:
        a.text(clean + 2.2, y[k], "%.0f" % clean, va="center", ha="left", fontsize=6.2, zorder=5)
    bar(b, k, earn, 0)
    b.text(earn + 0.09, y[k], "%.2f" % earn, va="center", ha="left", fontsize=6.2, zorder=5, path_effects=HALO)

a.axvspan(0, 70, color=GOOD, lw=0, zorder=0); b.axvspan(0, 1, color=GOOD, lw=0, zorder=0)
a.axvline(0, color="#444444", lw=0.8, ls=(0, (3, 2)), zorder=2)
b.axvline(1, color="#444444", lw=0.8, ls=(0, (3, 2)), zorder=2)
a.set_xlim(XMIN, 66); a.set_xticks([-50, -25, 0, 25, 50])
b.set_xlim(0, 4.9); b.set_xticks([0, 1, 2, 3, 4])
a.set_ylim(-0.6, len(rows) - 0.4)
a.set_yticks([y[k] for k in y]); a.set_yticklabels([k for k in y], fontsize=7.2)
for t in a.get_yticklabels():
    if t.get_text() == "FairPoC": t.set_fontweight("bold"); t.set_color(RED)
    if t.get_text() in SIMPLE: t.set_color("#555555")
a.tick_params(axis="y", length=0); b.tick_params(axis="y", length=0)
# FairPoC row band
for ax in (a, b):
    ax.axhspan(y["FairPoC"] - 0.5, y["FairPoC"] + 0.5, color="#f6d5d8", lw=0, zorder=1)
GAP = y["Raw norm"] + 1
a.text(-56, GAP, "Simple rules", fontsize=5.8, color="#555555", style="italic", va="center")
a.set_xlabel("Captured Range (%)", labelpad=1); b.set_xlabel("Equal Shares", labelpad=1)
for ax, s in ((a, "(a) Clean fairness"), (b, "(b) Attacker earnings, worst run")):
    ax.text(0.5, -0.2, s, transform=ax.transAxes, ha="center", va="top", fontsize=7.6, fontweight="bold")
fig.tight_layout(w_pad=0.5)
save(fig, OUT, "fig_tradeoff_bars")
print("ok")
