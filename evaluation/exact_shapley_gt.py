"""Second review, M5: exact Shapley values as an alternative ground truth.
For each of the 26 clean signals_v2 runs and rounds 10, 30, 50: utility v(S) = validation accuracy of
global + mean_{i in S} delta_i (uniform mean, as the logged trajectory aggregates kept clients), v(empty) = accuracy
of the round's starting model; all 2^10 subsets evaluated, Shapley values exact.
Output: results/exact_shapley/<tag>.npz with sv (3 x 10), util (3 x 1024), rounds. Skips finished runs."""
import sys, os, glob, re, itertools, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from simulation.run_comparison import _get_model_and_loader
import simulation.run_adversarial as adv
from config import NUM_CLIENTS, LOCAL_BATCH_SIZE
ROUNDS = [10, 30, 50]; dev = "cuda"; OUT = "results/exact_shapley"; os.makedirs(OUT, exist_ok=True)
tags = sorted(re.search(r"models_(.+)", d).group(1) for d in glob.glob("results/signals_v2/models_*_none"))
for tag in tags:
    f = os.path.join(OUT, tag + ".npz")
    if os.path.exists(f): print("skip", tag); continue
    ds, seed = re.match(r"(\w+?)_seed(\d+)_none", tag).groups(); seed = int(seed)
    if ds == "cifar10": from data.cifar10_loader import build_client_loaders
    else: from data.fashionmnist_loader import build_client_loaders
    _, val, _, _, _ = build_client_loaders(alpha=adv.ALPHA_D, num_clients=NUM_CLIENTS, batch_size=LOCAL_BATCH_SIZE,
                                           partition_seed=seed, num_workers=0)
    X = torch.cat([b[0] for b in val]).to(dev); y = torch.cat([b[1] for b in val]).to(dev)
    m = _get_model_and_loader(ds)[0]().to(dev).eval(); pn = [k for k, _ in m.named_parameters()]
    def acc(st):
        m.load_state_dict(st)
        with torch.no_grad():
            return float(sum((m(X[k:k + 2000]).argmax(1) == y[k:k + 2000]).sum().item() for k in range(0, len(y), 2000)) / len(y))
    SV, U = [], []
    for r in ROUNDS:
        sn = torch.load("results/signals_v2/models_%s/r%03d.pt" % (tag, r), map_location=dev)
        g = sn["global"]; Dl = sn["deltas"]; n = len(Dl); fk = [k for k, t in g.items() if t.is_floating_point()]
        u = np.zeros(2 ** n)
        u[0] = acc(g)
        for mask in range(1, 2 ** n):
            idx = [i for i in range(n) if mask >> i & 1]
            st = {k: (g[k] + sum(Dl[i][k].float() for i in idx) / len(idx)) if k in fk else g[k] for k in g}
            u[mask] = acc(st)
        sv = np.zeros(n)
        for i in range(n):
            for mask in range(2 ** n):
                if mask >> i & 1: continue
                s = bin(mask).count("1")
                sv[i] += math.factorial(s) * math.factorial(n - s - 1) / math.factorial(n) * (u[mask | 1 << i] - u[mask])
        SV.append(sv); U.append(u)
        print(tag, "round", r, "sum sv %.4f = v(N)-v(0) %.4f" % (sv.sum(), u[-1] - u[0]), flush=True)
    np.savez(f, sv=np.array(SV), util=np.array(U), rounds=np.array(ROUNDS))
print("done")
