"""Simulated TNSE review M3: cost for a validator to recompute one round's FairPoC scores.
Per client: one forward pass of the client's model over the 2,000-sample validation set (ValAcc) and one update norm.
Random inputs of the true shapes; weights do not affect the timing. Writes results/recompute_cost/timing.txt."""
import sys, os, time, platform
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch, numpy as np
torch.set_num_threads(4)
out = []
for ds, shape in (("fashionmnist", (1, 28, 28)), ("cifar10", (3, 32, 32))):
    if ds == "fashionmnist": from models.simplecnn import build_model
    else: from models.resnet8 import build_model
    g = build_model().eval(); X = torch.randn(2000, *shape); y = torch.randint(0, 10, (2000,))
    nparam = sum(p.numel() for p in g.parameters())
    def one():
        m = build_model().eval()
        with torch.no_grad():
            acc = sum((m(X[i:i + 500]).argmax(1) == y[i:i + 500]).sum().item() for i in range(0, 2000, 500)) / 2000
            nrm = torch.sqrt(sum(((p - q) ** 2).sum() for p, q in zip(m.parameters(), g.parameters()))).item()
        return acc, nrm
    one()
    ts = []
    for _ in range(20):
        t0 = time.perf_counter(); one(); ts.append(time.perf_counter() - t0)
    med = float(np.median(ts))
    out.append("%s: %d parameters; per-client recompute median %.3f s (min %.3f, max %.3f) over 20; n=10: %.1f s, n=50: %.1f s, n=200: %.1f s"
               % (ds, nparam, med, min(ts), max(ts), 10 * med, 50 * med, 200 * med))
out.append("CPU, 4 threads, torch %s, %s; measured while two training workers ran on the same machine (upper bound)" % (torch.__version__, platform.processor()))
open("results/recompute_cost/timing.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))
