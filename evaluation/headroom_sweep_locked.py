"""Headroom sweep (paper Table tab:headroom) recomputed under the LOCKED balanced ground truth (2026-12-15).

For each dataset in {cifar10, fashionmnist, svhn, cifar100}, alpha in {0.1, 0.5, 1, 10}, n in {10, 50} and partition
seed 1..50, draw the Dirichlet partition exactly as the loaders do (data.cifar10_loader.dirichlet_partition) and
compute J* = Jain(1/gt) and headroom 1 - J* for
  gt_orig   = normalise(0.5 n_i/sum n + 0.5 H_i)      (paper so far)
  gt_locked = normalise(0.5 n_i/max n + 0.5 H_i)      (fl.contribution.compute_data_quality_gt_balanced)
Validation: gt_orig must reproduce results/ceiling_sweep_v2/ceiling_sweep.csv (J_ceiling, 6 decimals) row by row.
A partition with an empty client is degenerate (H undefined), as in the original sweep.
Output: results/headroom_locked/headroom_sweep.csv and a summary table on stdout.
"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from torchvision import datasets
from data.cifar10_loader import dirichlet_partition

ROOT = "./data/cache"
OUT = "results/headroom_locked"


def targets_of(ds):
    if ds == "cifar10": return np.array(datasets.CIFAR10(ROOT, train=True, download=False).targets)
    if ds == "cifar100": return np.array(datasets.CIFAR100(ROOT, train=True, download=False).targets)
    if ds == "fashionmnist": return np.array(datasets.FashionMNIST(ROOT, train=True, download=False).targets)
    if ds == "svhn": return np.array(datasets.SVHN(ROOT, split="train", download=False).labels)
    raise ValueError(ds)


def jain(x): return x.sum() ** 2 / (len(x) * (x ** 2).sum())


def main():
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, "headroom_sweep.csv")
    if os.path.exists(out): sys.exit("refusing to overwrite " + out)
    ref = {}
    with open("results/ceiling_sweep_v2/ceiling_sweep.csv") as f:
        for r in csv.DictReader(f):
            ref[(r["dataset"], float(r["alpha"]), int(r["n"]), int(r["partition_seed"]))] = r
    rows, mism = [], 0
    for ds in ("cifar10", "fashionmnist", "svhn", "cifar100"):
        y = targets_of(ds); C = len(np.unique(y))
        class Dummy: targets = y
        for n in (10, 50):
            for a in (0.1, 0.5, 1.0, 10.0):
                for s in range(1, 51):
                    parts = dirichlet_partition(Dummy, n, a, seed=s)
                    sizes = np.array([len(p) for p in parts], float)
                    if (sizes == 0).any():
                        rows.append([ds, a, n, s, "", "", "", "", 1]); continue
                    H = np.array([(lambda p: -(p[p > 0] * np.log(p[p > 0])).sum() / np.log(C))(
                        np.bincount(y[np.array(p)], minlength=C) / len(p)) for p in parts])
                    go = 0.5 * sizes / sizes.sum() + 0.5 * H; go /= go.sum()
                    gl = 0.5 * sizes / sizes.max() + 0.5 * H; gl /= gl.sum()
                    jo, jl = jain(1 / go), jain(1 / gl)
                    r = ref.get((ds, a, n, s))
                    if r is not None and r["J_ceiling"] and abs(float(r["J_ceiling"]) - jo) > 2e-6: mism += 1
                    rows.append([ds, a, n, s, "%.6f" % jo, "%.6f" % (1 - jo), "%.6f" % jl, "%.6f" % (1 - jl), 0])
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "alpha", "n", "partition_seed", "J_orig", "headroom_orig", "J_locked",
                    "headroom_locked", "degenerate"])
        w.writerows(rows)
    print("validation: %d of %d non-degenerate rows differ from ceiling_sweep.csv (J_orig vs J_ceiling)"
          % (mism, sum(1 for r in rows if not r[-1])))
    print("\n%-13s %5s %3s | %-36s | %-36s" % ("dataset", "alpha", "n", "ORIGINAL gt: mean, range, P[<0.05], degen",
                                              "LOCKED gt: mean, range, P[<0.05]"))
    for ds in ("cifar10", "fashionmnist", "svhn", "cifar100"):
        for n in (10, 50):
            for a in (0.1, 0.5, 1.0, 10.0):
                R = [r for r in rows if r[0] == ds and r[1] == a and r[2] == n and not r[-1]]
                ho = np.array([float(r[5]) for r in R]); hl = np.array([float(r[7]) for r in R])
                dg = 50 - len(R)
                print("%-13s %5g %3d | %.4f  %.3f to %.3f  %3.0f%%  %d   | %.4f  %.3f to %.3f  %3.0f%%"
                      % (ds, a, n, ho.mean(), ho.min(), ho.max(), 100 * (ho < 0.05).mean(), dg,
                         hl.mean(), hl.min(), hl.max(), 100 * (hl < 0.05).mean()))


if __name__ == "__main__":
    main()
