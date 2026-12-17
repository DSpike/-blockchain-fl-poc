"""Scoped-method-paper check (2026-12-15): is FairPoC non-dominated on fairness vs attacker pay, under the LOCKED
balanced ground truth gt = normalise(0.5 n_i/max n + 0.5 H_i) (fl.contribution.compute_data_quality_gt_balanced)?

Same replay data, rules and helpers as review2/review3/review4 (results/signals_v2, old trajectories):
  clean  : 26 partitions, kappa of every rule against the locked gt
  attacks: gradscale (S=10), labelflip, freerider on partitions 42 and 789 of both datasets (one attacker):
           attacker earnings (mean share x n over rounds) and honest kappa against the honest clients' locked gt.
Attacker earnings do not depend on gt. Writes to stdout (redirect to results/review5_pareto.txt).
"""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.review2_replays import W_of, comps, kappa, D
from evaluation.replay_final import read

RULES = ["FairPoC", "FairPoC-max", "FLARE", "ShapFed", "CGSV", "GTG", "PoCL", "CFFL", "BLADE-FL", "FLTrust", "Krum",
         "DataSize", "NormProp", "NormOnly"]


def gt_locked(vol, ent):
    x = 0.5 * vol / vol.max() + 0.5 * ent
    return x / x.sum()


def safe_W(S, k, tag, vol):
    try:
        return np.nan_to_num(W_of(S, k, tag, vol))
    except (FileNotFoundError, OSError):
        return None


clean = {k: [] for k in RULES}
for f in sorted(glob.glob(D + "/signals_*_none.csv")):
    ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, _ = read(f); vol, ent = comps(ds, s)
    gt = gt_locked(vol, ent)
    for k in RULES:
        W = safe_W(S, k, "%s_seed%s_none" % (ds, s), vol)
        if W is not None: clean[k].append(kappa(W, gt))

att = {}
for at in ("gradscale", "labelflip", "freerider"):
    for k in RULES:
        E, K = [], []
        for f in sorted(glob.glob(D + "/signals_*_%s.csv" % at)):
            ds, s = re.search(r"signals_(\w+?)_seed(\d+)_", f).groups(); S, A = read(f); vol, ent = comps(ds, s)
            W = safe_W(S, k, "%s_seed%s_%s" % (ds, s, at), vol)
            if W is None: continue
            H = np.arange(W.shape[1]) != A
            E.append(W[:, A].mean() * W.shape[1]); K.append(kappa(W, gt_locked(vol, ent), H))
        att[(at, k)] = (E, K)

print("Locked gt: normalise(0.5 n/max n + 0.5 H). Clean: %d partitions. Attack runs per attack: %d"
      % (len(clean["FairPoC"]), len(att[("gradscale", "FairPoC")][0])))
print("\n%-12s %14s | %-22s %-22s %-22s" % ("rule", "clean kappa", "gradscale earn (hon.k)", "labelflip earn (hon.k)",
                                           "freerider earn (hon.k)"))
for k in sorted(RULES, key=lambda r: -np.mean(clean[r]) if clean[r] else 1e9):
    c = clean[k]
    row = "%-12s %+6.1f (n=%2d) |" % (k, np.mean(c), len(c)) if c else "%-12s %14s |" % (k, "n/a")
    for at in ("gradscale", "labelflip", "freerider"):
        E, K = att[(at, k)]
        row += (" %.2f-%.2f (%+6.1f)    " % (min(E), max(E), np.mean(K))) if E else " %-22s" % "n/a"
    print(row)

print("\nNon-dominance of FairPoC: a rule dominates FairPoC if it has clean kappa >= FairPoC's AND pays every attacker"
      " no more (max earnings over the 4 runs) under all three attacks.")
fk = np.mean(clean["FairPoC"])
fe = {at: max(att[(at, "FairPoC")][0]) for at in ("gradscale", "labelflip", "freerider")}
for k in RULES:
    if k == "FairPoC" or not clean[k]: continue
    ok = all(att[(at, k)][0] for at in fe)
    if not ok: continue
    dom = np.mean(clean[k]) >= fk and all(max(att[(at, k)][0]) <= fe[at] for at in fe)
    worse_on = [at for at in fe if max(att[(at, k)][0]) > fe[at]]
    print("  %-12s clean %+6.1f vs %+6.1f | pays more than FairPoC under: %-32s | dominates: %s"
          % (k, np.mean(clean[k]), fk, ", ".join(worse_on) or "none", dom))
