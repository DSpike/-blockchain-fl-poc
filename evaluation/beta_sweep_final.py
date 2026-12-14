"""beta_p sweep for the final FairPoC rule (replay_final protocol with beta varied).
Clean: mean/min captured range over 26 partitions. Attack: gradient-scaling attacker earnings."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import evaluation.replay_final as rf
from evaluation.score_reward_rules import jain
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

BETAS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
def with_beta(b):
    def sc(S, rule):
        med = np.median(S["raw_norm"], 1, keepdims=True) + 1e-9
        return (1 - b) * S["val_acc"] + b * np.minimum(S["raw_norm"], med) / med
    return sc
clean, seen = [], set()
for d in ("results/signals_v2",):
    for sg in sorted(glob.glob(d + "/signals_*_none.csv")):
        ds, s = re.search(r"signals_(\w+?)_seed(\d+)_none", sg).groups(); s = int(s)
        g = os.path.join(d, "gt_%s_seed%d.csv" % (ds, s))
        if (ds, s) in seen or not os.path.exists(g): continue
        seen.add((ds, s)); clean.append((rf.read(sg)[0], np.loadtxt(g, delimiter=",", skiprows=1)[:, 0]))
atk = [rf.read(f) for f in sorted(glob.glob("results/signals_v2/signals_*_gradscale.csv"))]
orig = rf.scores; res = []
for b in BETAS:
    rf.scores = with_beta(b)
    k = []
    for S, gt in clean:
        W, _ = rf.payments(S, "FairPoC"); c = jain(1 / gt)
        k.append(100 * (np.mean([jain((W[t] + 1e-12) / gt) for t in range(len(W))]) - c) / (1 - c))
    e = [rf.payments(S, "FairPoC")[0][:, A].mean() * S["val_acc"].shape[1] for S, A in atk]
    k = np.array(k); res.append((b, k.mean(), k.min(), int((k < 0).sum()), np.mean(e), np.max(e)))
rf.scores = orig
print("beta  clean mean  worst  below0(of26)  gradscale earn mean  max")
for r in res: print("%.1f   %+7.1f  %+7.1f   %2d            %.2f            %.2f" % r)
plt.rcParams.update({"font.family": "serif", "font.size": 8, "pdf.fonttype": 42})
fig, ax = plt.subplots(1, 2, figsize=(3.5, 1.6))
B = [r[0] for r in res]
ax[0].plot(B, [r[1] for r in res], "-o", color="#2a78d6", ms=3, lw=1.2, label="mean")
ax[0].plot(B, [r[2] for r in res], "--s", color="#2a78d6", ms=3, lw=1, mfc="white", label="worst")
ax[0].axhline(0, color="#7a7974", lw=0.7, ls=(0, (4, 2)))
ax[0].set_xlabel(r"$\beta_p$"); ax[0].set_ylabel("Captured range (%)"); ax[0].legend(frameon=False, fontsize=6)
ax[0].set_title("(a) Clean, 26 partitions", fontsize=7, loc="left")
ax[1].plot(B, [r[4] for r in res], "-o", color="#2a78d6", ms=3, lw=1.2, label="mean")
ax[1].plot(B, [r[5] for r in res], "--s", color="#2a78d6", ms=3, lw=1, mfc="white", label="max")
ax[1].axhline(1, color="#7a7974", lw=0.7, ls=(0, (4, 2)))
ax[1].set_xlabel(r"$\beta_p$"); ax[1].set_ylabel("Attacker earnings (x)"); ax[1].legend(frameon=False, fontsize=6)
ax[1].set_title("(b) Gradient scaling", fontsize=7, loc="left")
for a in ax:
    a.axvline(0.3, color="#7a7974", lw=0.6, ls=":"); a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
for e in ("pdf", "png"): fig.savefig("results/plots/drafts/fig_beta_final." + e, dpi=200)
