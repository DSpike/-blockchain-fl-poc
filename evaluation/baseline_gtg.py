"""GTG-Shapley (Liu et al., ACM TIST 2022) per-round values from saved snapshots, transcribing the authors' code chain:
cyy_torch_algorithm GTGShapleyValue._compute_impl / not_convergent and RoundBasedShapleyValue.compute /
normalize_shapley_values (third_party/gtg), with the metric of distributed_learning_simulator ShapleyValueAlgorithm:
the accuracy of the FedAVG (data-size weighted) aggregate of the subset's client models.
Constants from GTGShapleyValue.__init__: eps = 0.001, round_trunc_threshold = 0.001, converge_min = max(30, n),
last_k = 10, converge_criteria = 0.05, max_number = min(2^n, max(converge_min, 0.8 * 2^n + randint(-5, 5))).
Here: subset model = global + sum_{i in S} (n_i / sum_S n_j) * delta_i over all floating tensors (BatchNorm buffers
included, integer buffers from the global state); accuracy on the shared validation set (2000 samples).
v(empty set) = accuracy of the round's starting global model, V(M(t)), as in the paper's Algorithm 1 (line 2). The
authors' code uses the previous round's full-set metric, which equals V(M(t)) only when the server's next model is the
data-weighted full-set aggregate; our host protocol averages uniformly over active clients, so the paper's definition
is the faithful one here (also FLCE's choice). Rounds whose full-set metric differs from V(M(t)) by <= 0.001 are
truncated: no values (NaN rows), and the round is excluded from per-round fairness (GTG pays 0 to everyone).
Payment share (our adaptation): per-round values with negatives clipped to 0, normalised; a round in which every value
clips to 0 is treated like a truncated round (NaN)."""
import os, glob, math
import numpy as np, torch

def _normalize_sv(sv, gain):                       # ShapleyValue.normalize_shapley_values
    if gain >= 0:
        s = sum(v for v in sv if v >= 0); s = 1e-9 if math.isclose(s, 0) else s
    else:
        s = sum(v for v in sv if v < 0); s = -1e-9 if math.isclose(s, 0) else s
    return [gain * v / s for v in sv]

class _Metric:
    def __init__(self, model_fn, Xv, yv, device):
        self.m = model_fn().to(device); self.Xv, self.yv, self.dev = Xv, yv, device
    @torch.no_grad()
    def acc(self, state):
        self.m.load_state_dict(state); self.m.eval(); correct = 0
        for k in range(0, len(self.Xv), 1000):
            correct += (self.m(self.Xv[k:k + 1000]).argmax(1) == self.yv[k:k + 1000]).sum().item()
        return correct / len(self.yv)

def gtg_round(n, metric_fun, this_round_metric, last_round_metric, rng):
    eps, converge_min, last_k, crit = 0.001, max(30, n), 10, 0.05
    max_number = min(2 ** n, max(converge_min, 0.8 * (2 ** n) + rng.integers(-5, 5)))
    metrics, index, contribution_records = {}, 0, []
    def not_convergent():
        if index >= max_number: return False
        if index <= converge_min: return True
        allv = (np.cumsum(contribution_records, 0) / np.arange(1, len(contribution_records) + 1).reshape(-1, 1))[-last_k:]
        errors = np.mean(np.abs(allv[-last_k:] - allv[-1:]) / (np.abs(allv[-1:]) + 1e-12), -1)
        return bool(np.max(errors) > crit)
    while not metrics or not_convergent():
        for player_id in range(n):
            index += 1
            v = [0.0] * (n + 1); v[0] = last_round_metric; mc = [0.0] * n
            perm = np.concatenate((np.array([player_id]), rng.permutation([i for i in range(n) if i != player_id]))).astype(int)
            for j in range(n):
                subset = tuple(sorted(perm[: j + 1].tolist()))
                if abs(this_round_metric - v[j]) >= eps:
                    if subset not in metrics: metrics[subset] = metric_fun(subset)
                    v[j + 1] = metrics[subset]
                else:
                    v[j + 1] = v[j]
                mc[perm[j]] = v[j + 1] - v[j]
            contribution_records.append(mc)
    # full-set values (the best_S branch only replaces them when best_S is the full set, where they coincide)
    sv = list(np.sum(contribution_records, 0) / len(contribution_records))
    return _normalize_sv(sv, this_round_metric - last_round_metric), len(metrics)

def gtg_payments(model_dir, shard_sizes, model_fn, Xv, yv, device="cuda", seed=0):
    rng = np.random.default_rng(seed); M = _Metric(model_fn, Xv, yv, device)
    sizes = np.asarray(shard_sizes, dtype=np.float64); files = sorted(glob.glob(os.path.join(model_dir, "r*.pt")))
    last = None; W, SV, evals = [], [], []
    for f in files:
        snap = torch.load(f, map_location=device); g = snap["global"]; D = snap["deltas"]; n = len(D)
        fk = [k for k, t in g.items() if t.is_floating_point()]
        stack = {k: torch.stack([D[i][k].float() for i in range(n)]) for k in fk}   # [n, ...] per tensor, once per round
        sz = torch.tensor(sizes, dtype=torch.float32, device=device)
        def state_of(subset):                                    # global + sum_{i in S} (n_i / n_S) delta_i
            w = torch.zeros(n, device=device); idx = list(subset)
            w[idx] = sz[idx] / sz[idx].sum(); st = dict(g)
            for k in fk: st[k] = g[k] + torch.tensordot(w, stack[k], dims=1)
            return st
        last = M.acc(g)                                         # v(empty) = V(M(t)), paper Alg. 1 line 2
        full = M.acc(state_of(tuple(range(n))))                 # RoundBasedShapleyValue.compute
        if abs(full - last) <= 0.001:                           # round truncation
            W.append(np.full(n, np.nan)); SV.append(np.full(n, np.nan)); evals.append(2); continue
        sv, ne = gtg_round(n, lambda s: M.acc(state_of(s)), full, last, rng)
        p = np.maximum(np.array(sv), 0.0)
        W.append(p / p.sum() if p.sum() > 0 else np.full(n, np.nan)); SV.append(np.array(sv)); evals.append(ne + 2)
    return np.array(W), np.array(SV), np.array(evals)
