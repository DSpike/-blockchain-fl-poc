"""Simulated TNSE review (2026-12-14), replay-only items. Same trajectories and rules as review2_replays.py.
M2: proportionality error L1(mean payment share, gt) and Spearman rank agreement of cumulative payment with gt,
    paired Wilcoxon vs FairPoC with Holm; exact-Shapley agreement of a ValAcc-only rule and of gt itself.
M7: clip at c * median, c in {1, 1.25, 1.5, 2, 3}: clean kappa (mean / worst) and gradient-scaling attacker earnings.
M4: Assumption 1 from the logs: attacker ValAcc in the gradscale run against the same client's ValAcc in the clean
    run of the same partition, and against the honest mean in its own run.
Minor 3/5: honest kappa under label flipping and CGSV free-rider earnings, per rule.
Writes results/review3_replays.txt via stdout redirect."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.stats import wilcoxon, spearmanr
from evaluation.review2_replays import W_of, comps, gt_of, kappa, pipeline, D
from evaluation.replay_final import read

M = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CGSV", "GTG", "CFFL", "BLADE-FL", "FLTrust", "Krum"]


def holm(p):
    o = np.argsort(p); m = len(p); h = np.zeros(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * p[i])); h[i] = run
    return h


clean = []
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
    clean.append((ds, s, S, vol, ent, "%s_seed%s_none" % (ds, s)))
print("clean partitions: %d" % len(clean))

# ---------------- M2 ----------------
print("\n== M2: proportionality error L1(mean share, gt) [0 = exact, 2 = disjoint] and Spearman(cum. payment, gt), gamma 0.5 ==")
L1 = {k: [] for k in M}; RHO = {k: [] for k in M}; ZERO = {k: [] for k in M}
for ds, s, S, vol, ent, tag in clean:
    gt = gt_of(vol, ent, 0.5)
    for k in M:
        W = np.nan_to_num(W_of(S, k, tag, vol)); m = W.mean(0); m = m / m.sum()
        L1[k].append(np.abs(m - gt).sum()); RHO[k].append(spearmanr(W.sum(0), gt)[0])
        ZERO[k].append(np.mean(W < 1e-9))
pl = []; pr = []
for k in M[1:]:
    pl.append(wilcoxon(L1["FairPoC"], L1[k]).pvalue); pr.append(wilcoxon(RHO["FairPoC"], RHO[k]).pvalue)
hl = holm(np.array(pl)); hr = holm(np.array(pr))
for j, k in enumerate(M):
    a = np.array(L1[k]); b = np.array(RHO[k])
    extra = "" if k == "FairPoC" else "  | L1: FairPoC lower %2d/26 Holm p=%.2g | rho: FairPoC higher %2d/26 Holm p=%.2g" % (
        (np.array(L1["FairPoC"]) < a).sum(), hl[j - 1], (np.array(RHO["FairPoC"]) > b).sum(), hr[j - 1])
    print("  %-12s L1 mean %.3f median %.3f worst %.3f | rho median %+.2f mean %+.2f | zero-pay client-rounds %4.1f%%%s"
          % (k, a.mean(), np.median(a), a.max(), np.median(b), np.nanmean(b), 100 * np.mean(ZERO[k]), extra))
eq = [np.abs(np.ones(len(v)) / len(v) - gt_of(v, e, 0.5)).sum() for _, _, _, v, e, _ in clean]
print("  %-12s L1 mean %.3f median %.3f worst %.3f" % ("EqualPay", np.mean(eq), np.median(eq), np.max(eq)))
print("  L1 by gamma (mean): " + "; ".join(
    "g=%.2f " % g + ", ".join("%s %.3f" % (k, np.mean([np.abs((lambda W: W.mean(0) / W.mean(0).sum())(np.nan_to_num(W_of(S, k, tag, vol))) - gt_of(vol, ent, g)).sum()
                                                   for _, _, S, vol, ent, tag in clean])) for k in ("FairPoC", "ShapFed", "FLARE", "PoCL", "GTG"))
    for g in (0.0, 0.5, 1.0)))

print("\n== M2: exact Shapley (rounds 10, 30, 50 summed) ==")
gr, va, vol_r, ent_r = [], [], [], []
for f in sorted(glob.glob("results/exact_shapley/*.npz")):
    tag = os.path.basename(f)[:-4]; ds, s = re.match(r"(\w+?)_seed(\d+)_none", tag).groups()
    tot = np.load(f)["sv"].sum(0); S, _ = read("%s/signals_%s.csv" % (D, tag)); vol, ent = comps(ds, s)
    gr.append(spearmanr(tot, gt_of(vol, ent, 0.5))[0]); va.append(spearmanr(tot, S["val_acc"].sum(0))[0])
    vol_r.append(spearmanr(tot, vol)[0]); ent_r.append(spearmanr(tot, ent)[0])
print("  Shapley vs gt(0.5) median rho %+.2f; vs cumulative ValAcc %+.2f; vs n_i %+.2f; vs entropy %+.2f"
      % (np.median(gr), np.median(va), np.median(vol_r), np.median(ent_r)))

# ---------------- M7 ----------------
print("\n== M7: clip factor c (GradNorm = min(norm, c med)/(c med)); clean kappa and gradscale attacker earnings ==")


def score_c(S, c):
    cm = c * np.median(S["raw_norm"], 1, keepdims=True) + 1e-9
    return 0.7 * S["val_acc"] + 0.3 * np.minimum(S["raw_norm"], cm) / cm


atk = []
for f in sorted(glob.glob(D + "/signals_*_gradscale.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f); vol, ent = comps(ds, s); atk.append((S, A, vol, ent))
base = None
for c in (1.0, 1.25, 1.5, 2.0, 3.0, "max"):
    K = [];
    for ds, s, S, vol, ent, tag in clean:
        W = W_of(S, "FairPoC-max", tag, vol) if c == "max" else pipeline(S, score_c(S, c)); K.append(kappa(W, gt_of(vol, ent, 0.5)))
    K = np.array(K); base = K if c == 1.0 else base
    E = []; HK = []
    for S, A, vol, ent in atk:
        W = W_of(S, "FairPoC-max", "", vol) if c == "max" else pipeline(S, score_c(S, c))
        E.append(W[:, A].mean() * W.shape[1]); H = np.arange(W.shape[1]) != A; HK.append(kappa(W, gt_of(vol, ent, 0.5), H))
    p = wilcoxon(K, base).pvalue if c != 1.0 else float("nan")
    print("  c=%-5s clean kappa mean %+5.1f median %+5.1f worst %+6.1f  vs c=1 higher %2d/26 p=%.2g | GS earn %.2f-%.2f (mean %.2f) honest kappa %+.1f"
          % (c, K.mean(), np.median(K), K.min(), (K > base).sum(), p, min(E), max(E), np.mean(E), np.mean(HK)))

# ---------------- M4 ----------------
print("\n== M4 / Assumption 1: attacker ValAcc, gradscale run vs clean run of the same partition ==")
for f in sorted(glob.glob(D + "/signals_*_gradscale.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f)
    C, _ = read(D + "/signals_%s_seed%s_none.csv" % (ds, s)); T = min(len(S["val_acc"]), len(C["val_acc"]))
    g = S["val_acc"][:T, A]; h = C["val_acc"][:T, A]; hon = np.delete(S["val_acc"][:T], A, 1).mean(1)
    print("  %-13s seed %-4s attacker %d: mean ValAcc GS %.3f clean %.3f; GS <= clean in %2d/%d rounds; "
          "GS vs honest mean in own run %.3f vs %.3f (GS lower in %2d/%d rounds)"
          % (ds, s, A, g.mean(), h.mean(), (g <= h).sum(), T, g.mean(), hon.mean(), (g < hon).sum(), T))

# ---------------- minor 3 / 5 ----------------
print("\n== minor: per-run attacker earnings and honest kappa (gamma 0.5) ==")
for at in ("labelflip", "freerider", "gradscale"):
    for k in ("FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CGSV", "GTG", "CFFL"):
        E, K = [], []
        for f in sorted(glob.glob(D + "/signals_*_%s.csv" % at)):
            ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f); vol, ent = comps(ds, s)
            W = np.nan_to_num(W_of(S, k, "%s_seed%s_%s" % (ds, s, at), vol)); H = np.arange(W.shape[1]) != A
            E.append(W[:, A].mean() * W.shape[1]); K.append(kappa(W, gt_of(vol, ent, 0.5), H))
        print("  %-9s %-11s earn %s  honest kappa mean %+7.1f  runs %s" % (at, k, " ".join("%.2f" % e for e in E), np.mean(K), " ".join("%+.1f" % x for x in K)))
