"""Second review M5: rank agreement of each rule's cumulative payment with exact Shapley values (rounds 10, 30, 50,
summed) on the 26 clean partitions; also the Shapley total's own agreement with gt."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.stats import spearmanr, wilcoxon
from evaluation.review2_replays import W_of, comps, M, D
from evaluation.replay_final import read
R = {k: [] for k in M}; gtr = []; r50 = []
for f in sorted(glob.glob("results/exact_shapley/*.npz")):
    tag = os.path.basename(f)[:-4]; ds, s = re.match(r"(\w+?)_seed(\d+)_none", tag).groups()
    z = np.load(f); sv = z["sv"]; tot = sv.sum(0); r50.append(z["util"][2][-1] - z["util"][2][0])
    S, _ = read("%s/signals_%s.csv" % (D, tag)); vol, ent = comps(ds, s); gt = 0.5 * vol + 0.5 * ent
    gtr.append(spearmanr(tot, gt)[0])
    for k in M:
        W = W_of(S, k, tag, vol); W = np.nan_to_num(W); R[k].append(spearmanr(W.sum(0), tot)[0])
print("partitions %d | round-50 total value v(N)-v(0): median %+.4f, negative in %d" % (len(r50), np.median(r50), sum(x < 0 for x in r50)))
print("Shapley total vs gt: median rho %+.2f" % np.median(gtr))
F = np.array(R["FairPoC"])
for k in M:
    v = np.array(R[k]); p = wilcoxon(F, v).pvalue if k != "FairPoC" else float("nan")
    print("  %-12s median rho %+.2f  mean %+.2f  FairPoC higher %2d/26  Wilcoxon p=%.2g" % (k, np.median(v), np.nanmean(v), (F > v).sum(), p))
