"""Offline evaluation of candidate FairPoC scores on the screening runs (results/screen_scores/*.npz).

Candidates (per round, per client):
  CUR        0.7 val_acc + 0.3 min(norm, med)/med                  (current rule)
  P_<x>      min(x+, m)/m, m = median of the positive x values     (x = align, loo_acc, loo_loss)
  H_<x>      0.7 P_<x> + 0.3 min(norm, med)/med
Every candidate keeps the zero-update rule (norm < 0.01 median -> s = 0 -> slash).
Slashing variants:
  round  current rule: slash if s = 0 or (round >= 2 and s_i < tau_s mean(s)), permanent
  cum    slash if zero-update, or (round >= R0 and running mean of s_i < tau_s x mean running mean), permanent
Payment per round proportional to s over non-slashed clients. Fairness F = mean over rounds of Jain(pay / gt), gt = LOCKED balanced gt (default) or original;
kappa = (F - J(1/gt)) / (1 - J(1/gt)). Attacker pay = mean over rounds of share x n.
Usage: python evaluation/screen_scores_eval.py [--dir results/screen_scores] [--r0 5]
"""
import argparse, glob, os, re
import numpy as np

TAU = 0.3


def jain(x):
    return x.sum() ** 2 / (len(x) * (x ** 2).sum() + 1e-12)


def clipnorm(norm):
    med = np.median(norm, axis=1, keepdims=True) + 1e-12
    return np.minimum(norm, med) / med


def pclip(x):
    out = np.zeros_like(x)
    for t in range(len(x)):
        pos = x[t][x[t] > 0]
        if len(pos): out[t] = np.minimum(np.maximum(x[t], 0), np.median(pos)) / np.median(pos)
    return out


def candidates(d):
    cn = clipnorm(d["norm"])
    C = {"CUR": 0.7 * d["val_acc"] + 0.3 * cn}
    for x in ("align", "loo_acc", "loo_loss"):
        p = pclip(d[x]); C["P_" + x] = p; C["H_" + x] = 0.7 * p + 0.3 * cn
    zero = d["norm"] < 0.01 * np.median(d["norm"], axis=1, keepdims=True)
    for k in C: C[k] = np.where(zero, 0.0, C[k])
    return C, zero


def pay(S, zero, variant, r0):
    T, n = S.shape; sl = np.zeros(n, bool); P = np.zeros((T, n)); first = np.full(n, -1)
    run = np.zeros(n)
    for t in range(T):
        run += S[t]; avg = run / (t + 1)
        new = zero[t].copy()
        if variant == "round":
            new |= (S[t] == 0) | ((S[t] < TAU * S[t].mean()) if t >= 1 else False)
        else:
            new |= (avg < TAU * avg.mean()) if t + 1 >= r0 else False
        first[new & ~sl] = t + 1; sl |= new
        paid = ~sl if (~sl).any() else np.ones(n, bool)
        p = np.where(paid, S[t], 0.0)
        P[t] = p / p.sum() if p.sum() > 0 else paid / paid.sum()
    return P, first


_COMP = {}


def balanced_gt(ds, seed, gt_saved, n):
    """Rebuild the partition (deterministic in partition_seed), check it reproduces the saved original gt, and return
    the LOCKED balanced gt: 0.5 n_i/max n + 0.5 H_i, normalised (fl.contribution.compute_data_quality_gt_balanced)."""
    key = (ds, int(seed))
    if key not in _COMP:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import simulation.run_adversarial as adv
        from config import LOCAL_BATCH_SIZE
        from fl.contribution import compute_data_quality_gt, compute_data_quality_gt_balanced
        if ds == "cifar10": from data.cifar10_loader import build_client_loaders
        else: from data.fashionmnist_loader import build_client_loaders
        _, _, parts, _, targets = build_client_loaders(alpha=adv.ALPHA_D, num_clients=n, batch_size=LOCAL_BATCH_SIZE,
                                                       partition_seed=int(seed), num_workers=0)
        C = len(np.unique(targets))
        old = compute_data_quality_gt(parts, targets, num_classes=C, gamma=0.5)
        assert np.allclose(old, gt_saved, atol=1e-10), "partition rebuild does not reproduce saved gt: %s %s" % key
        _COMP[key] = compute_data_quality_gt_balanced(parts, targets, num_classes=C, gamma=0.5)
    return _COMP[key]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", default="results/screen_scores")
    ap.add_argument("--r0", type=int, default=5)
    ap.add_argument("--gt", default="balanced", choices=["balanced", "orig"]); a = ap.parse_args()
    print("ground truth: %s" % a.gt)
    rows = {}
    for f in sorted(glob.glob(os.path.join(a.dir, "*.npz"))):
        ds, seed, attack = re.match(r"(\w+?)_seed(\d+)_(\w+)\.npz", os.path.basename(f)).groups()
        d = dict(np.load(f)); n = d["norm"].shape[1]; atk = list(d["attackers"])
        gt = d["gt"] if a.gt == "orig" else balanced_gt(ds, seed, d["gt"], n)
        C, zero = candidates(d)
        Ju = jain(1.0 / gt)
        for name, S in C.items():
            for v in ("round", "cum"):
                P, first = pay(S, zero, v, a.r0)
                honest = [i for i in range(n) if i not in atk]
                r = dict(att=(P[:, atk].mean() * n) if atk else np.nan,
                         att_slash=first[atk[0]] if atk else -1,
                         hon_slashed=int((first[honest] > 0).sum()),
                         kappa=100 * (np.mean([jain(P[t] / gt) for t in range(len(P))]) - Ju) / (1 - Ju))
                rows[(name, v, attack, ds, seed)] = r
    names = sorted({k[0] for k in rows}, key=lambda s: (s != "CUR", s)); attacks = sorted({k[2] for k in rows})
    for v in ("round", "cum"):
        print("\n=== slashing variant: %s ===" % v)
        for att in attacks:
            print("-- attack %s  (per run: %s)" % (att, " | ".join(sorted({"%s/%s" % (k[3][:3], k[4]) for k in rows
                                                                          if k[2] == att}))))
            for nm in names:
                rs = [rows[k] for k in sorted(rows) if k[0] == nm and k[1] == v and k[2] == att]
                if att == "none":
                    print("   %-11s kappa %s  honest slashed %s" % (nm, " ".join("%6.1f" % r["kappa"] for r in rs),
                                                                 " ".join("%d" % r["hon_slashed"] for r in rs)))
                else:
                    print("   %-11s attacker pay %s  slashed@ %s  honest slashed %s  kappa %s" % (
                        nm, " ".join("%5.2f" % r["att"] for r in rs), " ".join("%3d" % r["att_slash"] for r in rs),
                        " ".join("%d" % r["hon_slashed"] for r in rs), " ".join("%6.1f" % r["kappa"] for r in rs)))


if __name__ == "__main__":
    main()
