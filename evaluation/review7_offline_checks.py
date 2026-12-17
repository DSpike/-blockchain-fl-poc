"""Three offline checks requested by the user (2026-12-16) in answer to the 2026-12-15 peer review, all under the
LOCKED gt family (gt_gamma = normalise(gamma n_i/max n + (1 - gamma) H_i), gamma = 0.5 headline, five gammas for the
worst case). No training: results/signals_v2 (26 clean partitions + 12 attack runs) and results/screen_scores.

A. Equal-pay mixing (review M7, last bullet): W_mix = (1 - lam) W_rule + lam / n for lam in 0..1. Does any mixed rule
   match FairPoC's mean kappa while having a worst case (over 26 partitions x 5 gammas) at least as good? Attacker pay
   under mixing is (1 - lam) e + lam equal shares, computed from each rule's measured gradscale earnings.
B. 2x2 separation ablation (review M5): score {AccOnly = ValAcc, Full = 0.7 ValAcc + 0.3 clipnorm} x
   {coupled = clients outside the round's 2-sigma filter on the score are paid 0 that round, separated = paid anyway};
   all four share FairPoC's slashing (zero rule any round, share < 0.3/n from round 2). Clean kappa and attacker pay.
C. Reviewer's multiplicative score (review rec. 1): s = clipnorm x max(ValAcc - 1/C, 0), C = 10, FairPoC pipeline.
   Clean kappa, the three logged attacks, and the disguised attacks (noisemed, replay, small-noise noisyfree) on the
   screening trajectories.
Writes results/review7_offline_checks.txt (refuses to overwrite)."""
import sys, os, glob, re, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    from evaluation.review2_replays import W_of, comps, kappa, D
    from evaluation.replay_final import read
    from evaluation.score_reward_rules import jain

OUT = "results/review7_offline_checks.txt"
GAMMAS = (0.0, 0.25, 0.5, 0.75, 1.0)
RULES = ["FairPoC", "FairPoC-max", "ShapFed", "FLARE", "PoCL", "CGSV", "GTG", "CFFL", "BLADE-FL", "FLTrust", "Krum",
         "DataSize", "NormProp", "NormOnly"]
# measured gradscale attacker earnings (x equal share), min-max over 4 live/replayed runs (results/review5_pareto.txt)
GS = {"FairPoC": (0.59, 0.79), "FairPoC-max": (0.74, 1.33), "ShapFed": (1.04, 1.50), "FLARE": (1.28, 1.49),
      "NormProp": (2.42, 4.18), "NormOnly": (1.12, 1.16)}


def gt_g(vol, ent, g):
    x = g * vol / vol.max() + (1 - g) * ent
    return x / x.sum()


def clipnorm(raw):
    med = np.median(raw, 1, keepdims=True) + 1e-9
    return np.minimum(raw, med) / med


def pipeline(score, raw, coupled=False):
    """FairPoC settlement on an arbitrary score; coupled=True also withholds the round's payment from clients
    below mean - 2 std of the score among non-slashed clients."""
    T, n = score.shape; bl = np.zeros(n, bool); W = np.zeros((T, n))
    for t in range(T):
        r = np.where(raw[t] < 0.01 * np.median(raw[t]), 0.0, score[t]); sh = r / (r.sum() + 1e-12)
        new = raw[t] < 0.01 * np.median(raw[t])
        if t >= 1: new |= sh < 0.3 / n
        bl |= new; paid = ~bl if (~bl).any() else np.ones(n, bool)
        if coupled:
            rr = r[paid]; keep = r >= rr.mean() - 2 * rr.std(); paid = paid & keep
            if not paid.any(): paid = ~bl
        w = r * paid; W[t] = w / (w.sum() + 1e-12)
    return W


def variants(S):
    va, raw = S["val_acc"], S["raw_norm"]; cn = clipnorm(raw); full = 0.7 * va + 0.3 * cn
    return {"Full/separated": pipeline(full, raw), "Full/coupled": pipeline(full, raw, True),
            "AccOnly/separated": pipeline(va, raw), "AccOnly/coupled": pipeline(va, raw, True),
            "Mult (review)": pipeline(cn * np.maximum(va - 0.1, 0), raw)}


def summary(Wlist, parts):
    """mean kappa at gamma 0.5, worst over partitions at 0.5, worst over partitions and all gammas."""
    k05 = np.array([kappa(W, gt_g(v, e, 0.5)) for W, (v, e) in zip(Wlist, parts)])
    kall = min(kappa(W, gt_g(v, e, g)) for W, (v, e) in zip(Wlist, parts) for g in GAMMAS)
    return k05.mean(), k05.min(), kall


if os.path.exists(OUT): sys.exit("refusing to overwrite " + OUT)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    print(__doc__)
    clean, parts, Vc = [], [], []
    for f in sorted(glob.glob(D + "/signals_*_none.csv")):
        ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
        clean.append({k: np.nan_to_num(W_of(S, k, "%s_seed%s_none" % (ds, s), vol)) for k in RULES})
        parts.append((vol, ent)); Vc.append(variants(S))
    n_part = len(clean)
    # sanity: Full/separated must reproduce the paper's FairPoC replay
    dev = max(np.abs(Vc[i]["Full/separated"] - clean[i]["FairPoC"]).max() for i in range(n_part))
    print("sanity: max |Full/separated - FairPoC replay| over %d partitions = %.2e" % (n_part, dev))

    # ---------------- A ----------------
    print("\n== A. Equal-pay mixing: kappa mean (gamma .5) / worst (gamma .5) / worst (all gammas) ==")
    base = {k: summary([c[k] for c in clean], parts) for k in RULES}
    F = base["FairPoC"]
    print("FairPoC unmixed: mean %+.1f  worst %+.1f  worst-all %+.1f" % F)
    lams = np.round(np.arange(0, 1.0001, 0.05), 2)
    for k in RULES:
        rows = []
        for lam in lams:
            Wl = [(1 - lam) * c[k] + lam / c[k].shape[1] for c in clean]
            rows.append((lam,) + summary(Wl, parts))
        dom = [r for r in rows if r[1] >= F[0] and r[3] >= F[2]]
        best = max(rows, key=lambda r: (r[1] >= F[0], r[3]))
        ok = [r for r in rows if r[1] >= F[0]]
        line = "%-12s unmixed mean %+6.1f worst-all %+8.1f |" % (k, base[k][0], base[k][2])
        if ok:
            r = max(ok, key=lambda r: r[3])
            line += " best worst-all at mean>=FairPoC: lam %.2f mean %+6.1f worst-all %+7.1f" % (r[0], r[1], r[3])
        else:
            line += " no lam reaches FairPoC's mean"
        line += " | dominates FairPoC on clean: %s" % ("YES lam " + ",".join("%.2f" % r[0] for r in dom) if dom else "no")
        if k in GS and dom:
            lo, hi = GS[k]; lam = dom[0][0]
            line += " | gradscale pay at lam %.2f: %.2f-%.2f" % (lam, (1 - lam) * lo + lam, (1 - lam) * hi + lam)
        print(line)
    print("FairPoC mixed with equal pay, for reference:")
    for lam in (0.1, 0.2, 0.3):
        Wl = [(1 - lam) * c["FairPoC"] + lam / c["FairPoC"].shape[1] for c in clean]
        print("   lam %.1f: mean %+.1f  worst %+.1f  worst-all %+.1f" % ((lam,) + summary(Wl, parts)))

    # ---------------- B + C on clean ----------------
    print("\n== B/C. Clean partitions (26): kappa mean / worst at gamma .5 / worst over all gammas ==")
    for v in Vc[0]:
        print("   %-18s mean %+6.1f  worst %+7.1f  worst-all %+8.1f" % ((v,) + summary([x[v] for x in Vc], parts)))

    # ---------------- B + C under attack ----------------
    print("\n== B/C. Logged attack runs: attacker earnings (x equal share), min-max over 4 runs; honest kappa mean ==")
    for at in ("gradscale", "labelflip", "freerider"):
        res = {}
        for f in sorted(glob.glob(D + "/signals_*_%s.csv" % at)):
            ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f); vol, ent = comps(ds, s)
            V = variants(S); H = np.arange(S["val_acc"].shape[1]) != A; gt = gt_g(vol, ent, 0.5)
            for k, W in V.items():
                res.setdefault(k, []).append((W[:, A].mean() * W.shape[1], kappa(W, gt, H)))
        for k, r in res.items():
            e = [x[0] for x in r]; kh = [x[1] for x in r]
            print("   %-10s %-18s earn %.2f-%.2f  honest kappa %+.1f" % (at, k, min(e), max(e), np.mean(kh)))

    print("\n== C. Disguised attacks on the screening trajectories (results/screen_scores): attacker earnings ==")
    for at in ("noisyfree", "noisemed", "replay"):
        for k in ("Full/separated", "Mult (review)"):
            e = []
            for ds in ("cifar10", "fashionmnist"):
                for s in (42, 789):
                    p = "results/screen_scores/%s_seed%d_%s.npz" % (ds, s, at)
                    if not os.path.exists(p): continue
                    d = np.load(p); a = int(d["attackers"][0])
                    S = {"val_acc": d["val_acc"], "raw_norm": d["norm"]}; W = variants(S)[k]
                    e.append(W[:, a].mean() * W.shape[1])
            print("   %-10s %-16s earn %s" % (at, k, " ".join("%.2f" % x for x in e)))
open(OUT, "w").write(buf.getvalue()); print(buf.getvalue())
