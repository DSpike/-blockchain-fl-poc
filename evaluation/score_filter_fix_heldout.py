"""Held-out test of the filter-exclusion correction (pay-filtered); criterion
in notes/fixes_plan_2026_12_09.md. Scores whichever cells exist."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from evaluation.score_reward_rules import load, jain
from fl.reward_rules import rewards

D = sys.argv[1] if len(sys.argv) > 1 else "results/fixes_filter"
CELLS = [("cifar10", 5055), ("cifar10", 6066), ("fashionmnist", 5055),
         ("fashionmnist", 6066), ("fashionmnist", 7077), ("fashionmnist", 8088)]
print("%-19s%9s%10s%10s%13s" % ("cell", "headroom", "drop rds", "deployed", "pay-filtered"))
p1 = p2 = p3 = True; trig = n = 0
for ds, s in CELLS:
    f = os.path.join(D, "signals_%s_seed%d_none.csv" % (ds, s))
    tag = "%s/%d" % (ds, s)
    if not os.path.exists(f):
        print("%-19s  pending" % tag); continue
    sig, _ = load(f)
    gt = np.loadtxt(os.path.join(D, "gt_%s_seed%d.csv" % (ds, s)),
                    delimiter=",", skiprows=1)[:, 0]
    ceil = jain(1 / gt); T = sig["val_acc"].shape[0]
    cap = lambda R: (np.mean([jain((R[t] + 1e-12) / (gt + 1e-9))
                              for t in range(T)]) - ceil) / (1 - ceil)
    black = np.cumsum(sig["slashed"], 0) > 0          # slashed this round or earlier
    paid = dict(sig); paid["active"] = ~black
    dep, fix = cap(rewards("legacy", sig, 10)), cap(rewards("legacy", paid, 10))
    drop = ((~sig["active"]) & ~black).any(1).mean()
    n += 1
    p1 &= fix >= dep - 0.01
    p2 &= (fix >= 0) or (1 - ceil < 0.06)
    if drop >= 0.10:
        trig += 1; p3 &= fix >= dep + 0.05
    print("%-19s%9.3f%9.0f%%%+9.1f%%%+12.1f%%" % (tag, 1 - ceil, 100 * drop, 100 * dep, 100 * fix))
print("\nscored %d of 6 | P1 %s | P2 %s | P3 %s (%d triggering cells)"
      % (n, p1, p2, p3 if trig else "untested", trig))
