"""Locked-gt rescoring of every gt-dependent replay number in subsec:clean, subsec:ablation_beta and the supplement
(tab:l1, tab:clipc, fig:ablation_beta, fig_clean_v3, fig_attack_fair), 2026-12-16.
LOCKED gt family: gt_gamma = normalise(gamma n_i/max n + (1 - gamma) H_i), gamma = 0.5 headline.
Re-runs, with only gt_of swapped for the locked definition (source patched in memory, files untouched):
  evaluation/review3_replays.py   (M2 L1 / rank agreement / exact Shapley vs gt, M7 clip factor c)
  evaluation/plot_paper_v3.py     (figures -> FIGDIR, NOT paper_tifs/figs)
and a locked beta_p sweep (same protocol as evaluation/beta_sweep_final.py) with its figure -> FIGDIR.
Usage: python evaluation/review8_locked_rescore.py FIGDIR   (writes results/review8_locked_rescore.txt, no overwrite)"""
import sys, os, io, glob, re, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np

OUT = "results/review8_locked_rescore.txt"
if len(sys.argv) < 2: sys.exit(__doc__)
FIGDIR = sys.argv[1]; os.makedirs(FIGDIR, exist_ok=True)
if os.path.exists(OUT): sys.exit("refusing to overwrite " + OUT)


def gt_locked(vol, ent, g):
    x = g * vol / vol.max() + (1 - g) * ent
    return x / x.sum()


OLD_GT = "def gt_of(vol, ent, g):\n    x = g * vol + (1 - g) * ent; return x / x.sum()"
NEW_GT = "def gt_of(vol, ent, g):\n    x = g * vol / vol.max() + (1 - g) * ent; return x / x.sum()"

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    print(__doc__)
    with contextlib.redirect_stdout(io.StringIO()):
        import evaluation.review2_replays as r2
    r2.gt_of = gt_locked                                   # review3 does `from review2_replays import gt_of`

    print("\n################ review3_replays.py under the LOCKED gt ################")
    src = open("evaluation/review3_replays.py").read()
    exec(compile(src, "review3_replays_locked", "exec"), {"__name__": "__main__", "__file__": os.path.abspath("evaluation/review3_replays.py")})

    print("\n################ plot_paper_v3.py under the LOCKED gt (figures -> %s) ################" % FIGDIR)
    src = open("evaluation/plot_paper_v3.py").read()
    assert OLD_GT in src, "gt_of definition in plot_paper_v3.py changed"
    src = src.replace(OLD_GT, NEW_GT).replace('OUT = "paper_tifs/figs"', "OUT = %r" % FIGDIR)
    exec(compile(src, "plot_paper_v3_locked", "exec"), {"__name__": "__main__", "__file__": os.path.abspath("evaluation/plot_paper_v3.py")})

    print("\n################ beta_p sweep under the LOCKED gt ################")
    import evaluation.replay_final as rf
    from evaluation.score_reward_rules import jain
    BETAS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
    clean = []
    for f in sorted(glob.glob(r2.D + "/signals_*_none.csv")):
        ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = rf.read(f); vol, ent = r2.comps(ds, s)
        clean.append((S, gt_locked(vol, ent, 0.5), [gt_locked(vol, ent, g) for g in (0, .25, .5, .75, 1)]))
    atk = [rf.read(f) for f in sorted(glob.glob(r2.D + "/signals_*_gradscale.csv"))]
    hr = np.array([1 - jain(1 / g) for _, g, _ in clean]); big = hr >= 0.07
    orig = rf.scores; res = []
    for b in BETAS:
        def sc(S, rule, b=b):
            med = np.median(S["raw_norm"], 1, keepdims=True) + 1e-9
            return (1 - b) * S["val_acc"] + b * np.minimum(S["raw_norm"], med) / med
        rf.scores = sc
        k, kall = [], []
        for S, gt, gts in clean:
            W, _ = rf.payments(S, "FairPoC")
            k.append(r2.kappa(W, gt)); kall.append(min(r2.kappa(W, g) for g in gts))
        e = [rf.payments(S, "FairPoC")[0][:, A].mean() * S["val_acc"].shape[1] for S, A in atk]
        k = np.array(k); res.append((b, k.mean(), k.min(), min(kall), int((k[big] < 0).sum()), np.mean(e), np.max(e)))
    rf.scores = orig
    print("beta  clean mean  worst(.5)  worst-all  below0(h>=.07, of %d)  gradscale earn mean  max" % big.sum())
    for r in res: print("%.1f   %+7.1f   %+7.1f   %+7.1f    %2d                     %.2f            %.2f" % r)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 8, "pdf.fonttype": 42})
    fig, ax = plt.subplots(1, 2, figsize=(3.5, 1.6)); B = [r[0] for r in res]
    ax[0].plot(B, [r[1] for r in res], "-o", color="#2a78d6", ms=3, lw=1.2, label="mean")
    ax[0].plot(B, [r[2] for r in res], "--s", color="#2a78d6", ms=3, lw=1, mfc="white", label="worst")
    ax[0].axhline(0, color="#7a7974", lw=0.7, ls=(0, (4, 2)))
    ax[0].set_xlabel(r"$\beta_p$"); ax[0].set_ylabel("Captured range (%)"); ax[0].legend(frameon=False, fontsize=6)
    ax[0].set_title("(a) Clean, 26 partitions", fontsize=7, loc="left")
    ax[1].plot(B, [r[5] for r in res], "-o", color="#2a78d6", ms=3, lw=1.2, label="mean")
    ax[1].plot(B, [r[6] for r in res], "--s", color="#2a78d6", ms=3, lw=1, mfc="white", label="max")
    ax[1].axhline(1, color="#7a7974", lw=0.7, ls=(0, (4, 2)))
    ax[1].set_xlabel(r"$\beta_p$"); ax[1].set_ylabel("Attacker earnings (x)"); ax[1].legend(frameon=False, fontsize=6)
    ax[1].set_title("(b) Gradient scaling", fontsize=7, loc="left")
    for a in ax:
        a.axvline(0.3, color="#7a7974", lw=0.6, ls=":"); a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    for ext in ("pdf", "png"): fig.savefig(os.path.join(FIGDIR, "fig_beta_final." + ext), dpi=200)
open(OUT, "w").write(buf.getvalue()); print(buf.getvalue())
