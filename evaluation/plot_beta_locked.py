"""fig_beta_final under the LOCKED gt, with the worst case over all five gamma added to panel (a).
Reads the beta table printed by evaluation/review8_locked_rescore.py (results/review8_locked_rescore.txt).
Usage: python evaluation/plot_beta_locked.py OUTDIR"""
import sys, os, re
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

txt = open("results/review8_locked_rescore.txt").read().split("beta_p sweep under the LOCKED gt")[1]
rows = [list(map(float, m.groups())) for m in re.finditer(
    r"^(\d\.\d)\s+([+-][\d.]+)\s+([+-][\d.]+)\s+([+-][\d.]+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)", txt, re.M)]
assert len(rows) == 6, rows
B = [r[0] for r in rows]
plt.rcParams.update({"font.family": "serif", "font.size": 8, "pdf.fonttype": 42})
fig, ax = plt.subplots(1, 2, figsize=(3.5, 1.7))
ax[0].plot(B, [r[1] for r in rows], "-o", color="#2a78d6", ms=3, lw=1.2, label="mean")
ax[0].plot(B, [r[2] for r in rows], "--s", color="#2a78d6", ms=3, lw=1, mfc="white", label="worst")
ax[0].plot(B, [r[3] for r in rows], ":^", color="#eb6834", ms=3, lw=1, mfc="white", label=r"worst, all $\gamma$")
ax[0].axhline(0, color="#7a7974", lw=0.7, ls=(0, (4, 2)))
ax[0].set_ylim(-170, 45)
ax[0].set_xlabel(r"$\beta_p$"); ax[0].set_ylabel("Captured range (%)"); ax[0].legend(frameon=False, fontsize=5.5, loc="lower right")
ax[0].set_title("(a) Clean, 26 partitions", fontsize=7, loc="left")
ax[1].plot(B, [r[5] for r in rows], "-o", color="#2a78d6", ms=3, lw=1.2, label="mean")
ax[1].plot(B, [r[6] for r in rows], "--s", color="#2a78d6", ms=3, lw=1, mfc="white", label="max")
ax[1].axhline(1, color="#7a7974", lw=0.7, ls=(0, (4, 2)))
ax[1].set_xlabel(r"$\beta_p$"); ax[1].set_ylabel("Attacker earnings (x)"); ax[1].legend(frameon=False, fontsize=6)
ax[1].set_title("(b) Gradient scaling", fontsize=7, loc="left")
for a in ax:
    a.axvline(0.3, color="#7a7974", lw=0.6, ls=":"); a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
for ext in ("pdf", "png"): fig.savefig(os.path.join(sys.argv[1], "fig_beta_final." + ext), dpi=200)
print(rows)
