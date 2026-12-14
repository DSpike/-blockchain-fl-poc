"""PoCL (Sokhankhosh and Rouhani, IEEE Blockchain 2024) payment shares from saved snapshots, following the official
code (third_party/pocl): miner.py (each voter ranks the OTHER miners' predictions on test_size = 50 random records of
its own test split by accuracy, ties to the faster miner), voteAssign.js SelectWinners (Borda count: a vote at
position i scores len(votes) - i; top winnerCount), app1.js (winnerCount = 5), aggregator.py (reward of a winner =
mean over weight tensors of mean |W_global - W_local|, the paper's Eq. (1); global = mean of the winners' models).
Adaptation: each client's "own test split" is a disjoint 1/n shard of the shared validation set; prediction time is
not modelled, so ties are broken at random; the payment share is the reward normalised over winners (losers 0).
Weight tensors = all floating tensors of the state dict (Keras get_weights includes BatchNorm statistics).
Score-only replay on the host protocol's trajectories (PoCL's own aggregation of winners is not fed back)."""
import os, glob
import numpy as np, torch

def pocl_payments(model_dir, model_fn, Xv, yv, device="cuda", K=5, test_size=50, seed=0):
    rng = np.random.default_rng(seed); m = model_fn().to(device)
    files = sorted(glob.glob(os.path.join(model_dir, "r*.pt"))); W, WIN = [], []
    N = len(yv)
    for f in files:
        snap = torch.load(f, map_location=device); g = snap["global"]; D = snap["deltas"]; n = len(D)
        fk = [k for k, t in g.items() if t.is_floating_point()]
        preds = []
        with torch.no_grad():
            for i in range(n):
                st = dict(g)
                for k in fk: st[k] = g[k] + D[i][k].float()
                m.load_state_dict(st); m.eval()
                preds.append(torch.cat([m(Xv[k:k + 1000]).argmax(1) for k in range(0, N, 1000)]))
        P = torch.stack(preds)                                    # [n, N]
        shards = np.array_split(np.arange(N), n)
        board = np.zeros(n)
        for v in range(n):                                        # voter v ranks the other miners
            idx = torch.as_tensor(rng.choice(shards[v], size=min(test_size, len(shards[v])), replace=False), device=device)
            others = [j for j in range(n) if j != v]
            acc = np.array([(P[j, idx] == yv[idx]).float().mean().item() for j in others])
            order = [others[j] for j in np.lexsort((rng.random(len(others)), -acc))]   # most accurate first, random tie-break
            for pos, j in enumerate(order): board[j] += len(order) - pos                # Borda, voteAssign.js
        winners = np.lexsort((rng.random(n), -board))[:K]
        R = np.zeros(n)
        for i in winners:                                          # aggregator.py reward, Eq. (1)
            R[i] = np.mean([D[i][k].float().abs().mean().item() for k in fk])
        W.append(R / R.sum() if R.sum() > 0 else np.where(np.isin(np.arange(n), winners), 1.0 / K, 0.0))
        WIN.append(np.isin(np.arange(n), winners))
    return np.array(W), np.array(WIN)
