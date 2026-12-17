"""Review item M1: does a below-median HONEST client gain payment by scaling its own update towards the median?
For each sampled round and each honest client with update norm below the round median, rebuild its model as
global + s * delta for s in {1.2, 1.5, ..., s_med} (s_med = median/own norm), recompute its validation accuracy and
median-clipped GradNorm (median over the other clients' unchanged norms), and report its payment share relative to
honest play (s = 1) under the final FairPoC score. Uses results/signals_v2 snapshots; offline, no training."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from simulation.run_comparison import _get_model_and_loader
import simulation.run_adversarial as adv
from config import NUM_CLIENTS, LOCAL_BATCH_SIZE
RUNS = [("cifar10", 1011), ("cifar10", 3333), ("fashionmnist", 42), ("fashionmnist", 4444)]
ROUNDS = [5, 15, 30, 50]
dev = "cuda"; rows = []
for ds, seed in RUNS:
    if ds == "cifar10": from data.cifar10_loader import build_client_loaders
    else: from data.fashionmnist_loader import build_client_loaders
    _, val, _, _, _ = build_client_loaders(alpha=adv.ALPHA_D, num_clients=NUM_CLIENTS, batch_size=LOCAL_BATCH_SIZE,
                                           partition_seed=seed, num_workers=0)
    X = torch.cat([b[0] for b in val]).to(dev); y = torch.cat([b[1] for b in val]).to(dev)
    m = _get_model_and_loader(ds)[0]().to(dev); pn = [k for k, _ in m.named_parameters()]
    def acc(st):
        m.load_state_dict(st); m.eval()
        with torch.no_grad(): return float(sum((m(X[k:k+1000]).argmax(1) == y[k:k+1000]).sum().item() for k in range(0, len(y), 1000)) / len(y))
    for r in ROUNDS:
        sn = torch.load("results/signals_v2/models_%s_seed%d_none/r%03d.pt" % (ds, seed, r), map_location=dev)
        g = sn["global"]; D = sn["deltas"]; n = len(D)
        fk = [k for k, t in g.items() if t.is_floating_point()]
        norms = np.array([torch.sqrt(sum((D[i][k].float() ** 2).sum() for k in pn)).item() for i in range(n)])
        va = np.array([acc({k: (g[k] + D[i][k].float()) if k in fk else g[k] for k in g}) for i in range(n)])
        for i in range(n):
            med_o = float(np.median(np.delete(norms, i)))
            if norms[i] >= med_o: continue
            s_med = med_o / norms[i]
            def share(s, a_i):
                nn = norms.copy(); nn[i] = s * norms[i]; med = np.median(nn)
                sc = 0.7 * va + 0.3 * np.minimum(nn, med) / med; sc[i] = 0.7 * a_i + 0.3 * min(nn[i], med) / med
                return sc[i] / sc.sum()
            base = share(1.0, va[i])
            for s in sorted(set([1.2, 1.5, 2.0, 3.0] + [s_med])):
                if s > s_med + 1e-9: continue
                a_s = acc({k: (g[k] + s * D[i][k].float()) if k in fk else g[k] for k in g})
                rows.append((ds, seed, r, i, norms[i] / med_o, s, a_s - va[i], share(s, a_s) / base - 1))
R = np.array([x[4:] for x in rows], dtype=float)
print("cases (client-rounds x scale factors): %d, distinct below-median client-rounds: %d" % (len(R), len(set((x[0], x[1], x[2], x[3]) for x in rows))))
at_med = np.array([x for x in rows if abs(x[5] - (1 / x[4])) < 1e-6 or x[5] == max(y[5] for y in rows if y[:4] == x[:4])], dtype=object)
g = np.array([x[7] for x in at_med], float); da = np.array([x[6] for x in at_med], float); rel = np.array([x[4] for x in at_med], float)
print("scaling to the median: payment gain relative to honest play: median %+.1f%%, mean %+.1f%%, min %+.1f%%, max %+.1f%%; gain > 0 in %d of %d" % (100*np.median(g), 100*g.mean(), 100*g.min(), 100*g.max(), (g > 0).sum(), len(g)))
print("accuracy change of the scaled model: median %+.3f, min %+.3f" % (np.median(da), da.min()))
for lo, hi in ((0, 0.5), (0.5, 0.8), (0.8, 1.0)):
    sel = (rel >= lo) & (rel < hi)
    if sel.any(): print("  own norm / median in [%.1f, %.1f): n=%d, median gain %+.1f%%, gain>0 in %d" % (lo, hi, sel.sum(), 100*np.median(g[sel]), (g[sel] > 0).sum()))
np.save("results/m1_scaling_gain.npy", np.array(rows, dtype=object), allow_pickle=True)
