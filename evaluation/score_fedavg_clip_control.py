"""FedAvg+clip control: applies the criteria fixed in notes/fedavg_clip_control_plan_2026_12_19.md (before the runs)."""
import csv, os, sys
import numpy as np
from scipy.stats import wilcoxon
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = lambda *p: os.path.join(ROOT, "results", *p)
DS = ("cifar10", "fashionmnist"); missing = []

def acc(path):
    if not os.path.exists(path): missing.append(os.path.relpath(path, ROOT)); return np.array([np.nan, np.nan])
    a = np.load(path)["acc"] * 100
    if len(a) != 50: missing.append("INCOMPLETE " + os.path.relpath(path, ROOT)); return np.array([np.nan, np.nan])
    return np.array([a[-1], a[-5:].mean()])          # final round (primary), last five rounds (check)

def verdict(d):
    if np.isnan(d).any(): return "incomplete"
    if (abs(d) <= 2).sum() >= 3 and abs(d.mean()) <= 2: return "A1 clip explains it"
    if (d > 2).sum() >= 3 and d.mean() > 2: return "A2 score adds accuracy"
    if (d < -2).sum() >= 3 and d.mean() < -2: return "A3 score costs accuracy"
    return "A4 mixed"

for m in (3, 1):
    print("\nA. gradient scaling x10, m = %d; final / last-5 mean accuracy" % m)
    D = []
    for ds in DS:
        for s in (42, 789):
            f = lambda q, d="final_attacks": acc(R(d, "%s_seed%d_gradscale_m%d_%s.npz" % (ds, s, m, q)))
            c = {"FedAvg": f("fedavg"), "FedAvg+clip": f("fedavg_clip", "final_attacks_fedavg_clip"),
                 "FairPoC-noclip": f("fairpoc_noclip"), "FairPoC": f("fairpoc_clip")}
            D.append(c["FairPoC"] - c["FedAvg+clip"])
            print("  %-12s %4d  " % (ds, s) + "  ".join("%s %.1f/%.1f" % (k, *v) for k, v in c.items())
                  + "  | D %+.1f/%+.1f" % tuple(D[-1]))
    D = np.array(D); v = [verdict(D[:, j]) for j in (0, 1)]
    print("  mean D %+.2f / %+.2f; final: %s; last 5: %s; VERDICT%s: %s" % (*D.mean(0), *v,
          "" if m == 3 else " (does not decide)", v[0] if v[0] == v[1] else ("incomplete" if "incomplete" in v else "A4 mixed")))

print("\nB. clean, 8 held-out partitions, final accuracy")
clip, score = [], []
for ds in DS:
    for s in (9191, 9292, 9393, 9494):
        u = acc(R("confirm_fedavg_clip", "%s_seed%d_fedavg.npz" % (ds, s)))[0]
        c = acc(R("confirm_fedavg_clip", "%s_seed%d_fedavg_clip.npz" % (ds, s)))[0]
        p = acc(R("confirm_final_clip_dump", "%s_seed%d_ours_final_clip.npz" % (ds, s)))[0]
        with open(R("confirm_final", "%s_seed%d_ours_final.csv" % (ds, s))) as h: n = float(next(csv.DictReader(h))["final_acc"]) * 100
        clip.append(u - c); score.append(c - p)
        print("  %-12s %d  FedAvg %.2f  FedAvg+clip %.2f  FairPoC-noclip %.2f  FairPoC %.2f  | clip cost %+.2f  score cost %+.2f"
              % (ds, s, u, c, n, p, clip[-1], score[-1]))
clip, score = np.array(clip), np.array(score)
for nm, d in (("clip cost", clip), ("score cost", score)):
    print("  %-10s mean %+.2f  CIFAR-10 %+.2f  FashionMNIST %+.2f  range %+.2f..%+.2f  material (>1): %s"
          % (nm, d.mean(), d[:4].mean(), d[4:].mean(), d.min(), d.max(), "n/a" if np.isnan(d).any() else d.mean() > 1))
if not np.isnan(np.r_[clip, score]).any():
    p = np.array([wilcoxon(clip).pvalue, wilcoxon(score).pvalue]); o = np.argsort(p); h = np.empty(2)
    h[o[0]] = min(1, 2 * p[o[0]]); h[o[1]] = max(h[o[0]], p[o[1]])
    print("  Wilcoxon two-sided, Holm over 2: clip %.4f, score %.4f" % tuple(h))
if missing: print("\nMISSING %d:" % len(missing), *missing, sep="\n  "); sys.exit(1)
