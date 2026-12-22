"""Review 2026-12-22: give FLARE and ShapFed the same median-norm update clip FairPoC uses, and replay them.

Same protocol as evaluation/plot_paper_v3.py (signals_v2 logs, score-only replay on fixed trajectories, kappa against
the locked ground truth at gamma = 0.5, worst over gamma in {0, .25, .5, .75, 1}).
  FLARE+clip:   FLARE (replay_final.flare_payments, c = 0.001 as in the paper) on norms clipped to the round median,
                min(raw_norm_i, med_t), so an inflated update registers at most the median norm.
  ShapFed+clip: ShapFed (baseline_shapfed, variant "paper") with each client's update scaled by
                min(1, med_t / raw_norm_i) before the weighted reference aggregate is formed. Cosines are scale-free,
                so the clip acts through the aggregate, exactly where the unclipped attacker dominates it.
The trajectories were produced by the logged rule, so the clip changes payment only, not training (as for every
replayed rule). Sanity: ShapFed recomputed without the clip must reproduce the cached shapfed_*.npy.
Writes results/clip_baselines_2026_12_22/{clean.csv, attacks.csv, summary.txt}."""
import sys, os, glob, re, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
import torch.nn.functional as F
from evaluation.score_reward_rules import jain
from evaluation.replay_final import read, payments, flare_payments
from evaluation.baseline_shapfed import LAST

torch.set_num_threads(4)
D = "results/signals_v2"; OUT = "results/clip_baselines_2026_12_22"; FLARE_C = 0.001
G = [0.0, 0.25, 0.5, 0.75, 1.0]
os.makedirs(OUT, exist_ok=True)


def kappa(W, gt, idx=None):
    g = gt if idx is None else gt[idx]; c = jain(1 / g); w = W if idx is None else W[:, idx]
    rows = [t for t in range(len(w)) if not np.isnan(w[t]).any()]
    return 100 * (np.mean([jain((w[t] + 1e-12) / g) for t in rows]) - c) / (1 - c)


def comps(ds, s):
    a = np.loadtxt(os.path.join(D, "gt_%s_seed%s.csv" % (ds, s)), delimiter=",", skiprows=1); return a[:, 1], a[:, 2]


def gt_of(vol, ent, g):
    # locked ground truth (2026-12-15), as evaluation/review6_clean_locked.gt_g
    x = g * vol / vol.max() + (1 - g) * ent; return x / x.sum()


def clip_factor(S):
    med = np.median(S["raw_norm"], 1, keepdims=True)
    return np.minimum(1.0, med / np.maximum(S["raw_norm"], 1e-12))


def flare_clip(S):
    S2 = dict(S); S2["raw_norm"] = S["raw_norm"] * clip_factor(S); return flare_payments(S2, FLARE_C)


def shapfed(model_dir, dataset, factors=None, mu=0.9):
    """baseline_shapfed.shapfed_payments(variant='paper'), with optional per-round, per-client update scaling."""
    wkey, bkey = LAST[dataset]
    files = sorted(glob.glob(os.path.join(model_dir, "r*.pt")))
    sv = None; weights = None; W = []
    for t, f in enumerate(files):
        snap = torch.load(f, map_location="cpu")
        G_ = [(-dd[wkey].float(), -dd[bkey].float()) for dd in snap["deltas"]]
        n = len(G_); C = G_[0][0].shape[0]
        if factors is not None:
            G_ = [(G_[i][0] * float(factors[t, i]), G_[i][1] * float(factors[t, i])) for i in range(n)]
        if weights is None: weights = np.ones(n) / n
        w = np.asarray(weights, dtype=np.float64); w = w / np.sum(w)
        aggW = sum(float(w[i]) * G_[i][0] for i in range(n)); aggB = sum(float(w[i]) * G_[i][1] for i in range(n))
        sim = torch.zeros((n, C))
        for c in range(C):
            w1 = F.normalize(torch.cat([aggW[c].view(-1), aggB[c].view(-1)]).view(1, -1), p=2)
            for i in range(n):
                w2 = F.normalize(torch.cat([G_[i][0][c].view(-1), G_[i][1][c].view(-1)]).view(1, -1), p=2)
                sim[i][c] = F.cosine_similarity(w1, w2).item()
        sv_t = torch.mean(sim, dim=1).numpy()
        sv = np.array(sv_t) if sv is None else mu * sv + (1 - mu) * sv_t
        gamma = (1.0 + sv) / 2.0; weights = gamma / gamma.sum(); W.append(weights.copy())
    return np.array(W)


def rules(S, ds, tag):
    md = os.path.join(D, "models_" + tag)
    cached = np.load(os.path.join(D, "shapfed_%s.npy" % tag))
    sf = shapfed(md, ds)
    err = float(np.abs(sf - cached).max()) if sf.shape == cached.shape else float("inf")
    return {"FairPoC": payments(S, "FairPoC")[0], "FLARE": flare_payments(S, FLARE_C), "FLARE+clip": flare_clip(S),
            "ShapFed": cached, "ShapFed+clip": shapfed(md, ds, clip_factor(S))}, err


M = ["FairPoC", "FLARE", "FLARE+clip", "ShapFed", "ShapFed+clip"]
log = open(os.path.join(OUT, "summary.txt"), "w")
def out(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()

# ---------------- clean
K = {g: {k: [] for k in M} for g in G}; names = []; maxerr = 0.0
with open(os.path.join(OUT, "clean.csv"), "w", newline="") as fc:
    wc = csv.writer(fc); wc.writerow(["partition", "gamma"] + M)
    for f in sorted(glob.glob(D + "/signals_*_none.csv")):
        ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
        tag = "%s_seed%s_none" % (ds, s); Ws, err = rules(S, ds, tag); maxerr = max(maxerr, err); names.append(tag)
        for g in G:
            v = {k: kappa(Ws[k], gt_of(vol, ent, g)) for k in M}
            for k in M: K[g][k].append(v[k])
            wc.writerow([tag, g] + ["%.3f" % v[k] for k in M])
        out("clean %-28s FairPoC %+6.1f FLARE %+6.1f FLARE+clip %+6.1f ShapFed %+6.1f ShapFed+clip %+6.1f" %
            ((tag,) + tuple(K[0.5][k][-1] for k in M)))
out("sanity: max |ShapFed recomputed - cached| over clean runs = %.2e" % maxerr)
A = {k: np.array(K[0.5][k]) for k in M}
for k in M:
    wg = min(np.min(K[g][k]) for g in G)
    out("CLEAN %-13s mean %+6.1f worst %+7.1f worst-over-gamma %+7.1f | fairer than FairPoC on %2d/26" %
        (k, A[k].mean(), A[k].min(), wg, (A[k] > A["FairPoC"]).sum()))

# ---------------- attacks
ATT = ["gradscale", "labelflip", "freerider"]
with open(os.path.join(OUT, "attacks.csv"), "w", newline="") as fa:
    wa = csv.writer(fa); wa.writerow(["run", "attack", "rule", "attacker_equal_shares", "honest_kappa"])
    for at in ATT:
        e = {k: [] for k in M}; h = {k: [] for k in M}
        for f in sorted(glob.glob(D + "/signals_*_%s.csv" % at)):
            ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A_ = read(f); vol, ent = comps(ds, s)
            n = S["val_acc"].shape[1]; Hm = np.arange(n) != A_; tag = "%s_seed%s_%s" % (ds, s, at)
            Ws, err = rules(S, ds, tag); maxerr = max(maxerr, err)
            for k in M:
                ea = float(np.nanmean(Ws[k][:, A_]) * n); hk = kappa(Ws[k], gt_of(vol, ent, 0.5), Hm)
                e[k].append(ea); h[k].append(hk); wa.writerow([tag, at, k, "%.4f" % ea, "%.3f" % hk])
        for k in M:
            out("ATTACK %-9s %-13s attacker min %.2f max %.2f mean %.2f | honest kappa mean %+6.1f" %
                (at, k, min(e[k]), max(e[k]), np.mean(e[k]), np.mean(h[k])))
out("sanity: max |ShapFed recomputed - cached| over all runs = %.2e" % maxerr)
log.close()
