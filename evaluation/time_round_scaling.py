"""Off-chain scoring cost of one FairPoC round against the number of clients, measured end to end.
A validator (or the aggregator) re-scores a round: for each client one forward pass of its model over the
2,000-sample validation set (ValAcc) and one update norm, then the round median and the scores of Eq. (1).
Random inputs and weights of the true shapes (weights do not affect the timing); clients are processed one
after another, as a validator holding one model at a time would. CPU, 4 threads, idle machine.
Extends time_recompute.py (per-client median only). Writes results/recompute_cost_scaling/round_timing.csv."""
import sys, os, time, platform, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch, numpy as np
torch.set_num_threads(4)
NS = [10, 25, 50, 100, 200]
os.makedirs("results/recompute_cost_scaling", exist_ok=True)
rows = []
for ds, shape in (("fashionmnist", (1, 28, 28)), ("cifar10", (3, 32, 32))):
    if ds == "fashionmnist": from models.simplecnn import build_model
    else: from models.resnet8 import build_model
    g = build_model().eval(); X = torch.randn(2000, *shape); y = torch.randint(0, 10, (2000,))
    def client():
        m = build_model().eval()
        with torch.no_grad():
            acc = sum((m(X[i:i + 500]).argmax(1) == y[i:i + 500]).sum().item() for i in range(0, 2000, 500)) / 2000
            nrm = torch.sqrt(sum(((p - q) ** 2).sum() for p, q in zip(m.parameters(), g.parameters()))).item()
        return acc, nrm
    client()  # warm-up
    for n in NS:
        t0 = time.perf_counter(); per = []
        accs, norms = [], []
        for _ in range(n):
            c0 = time.perf_counter(); a, r = client(); per.append(time.perf_counter() - c0)
            accs.append(a); norms.append(r)
        med = np.median(norms); s = 0.7 * np.array(accs) + 0.3 * np.minimum(norms, med) / med
        total = time.perf_counter() - t0
        rows.append([ds, n, round(total, 3), round(float(np.median(per)), 4), round(min(per), 4), round(max(per), 4)])
        print(ds, n, "%.1f s" % total, flush=True)
with open("results/recompute_cost_scaling/round_timing.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["dataset", "n", "round_s", "per_client_median_s", "per_client_min_s", "per_client_max_s"]); w.writerows(rows)
open("results/recompute_cost_scaling/env.txt", "w").write(
    "CPU, 4 threads, torch %s, %s; idle machine (no training running)\n" % (torch.__version__, platform.processor()))
