"""FairPoC v2 round rule (score redesign, option 1, 2026-12-15). One implementation shared by every live runner.

Signal (per client, per round):
  align     u_i = -<delta_i, grad L_val(w_t)>                           (one backward pass on the validation set)
  loo_loss  u_i = L_val(aggregate without i) - L_val(aggregate of all)  (n + 1 forward passes; uniform aggregates)
Score: s_i = min(u_i+, m)/m, m = median of the positive u_j; optionally s <- (1-beta) s + beta GradNorm_mc ("hybrid").
Zero-update rule: norm < 0.01 x round median -> s = 0 -> slashed (any round).
Slashing:
  round  slash if s_i = 0 (zero-update) or (round >= 2 and s_i < tau_s mean(s))   [the v1 rule applied to the new s]
  cum    slash if zero-update, or (round >= r0 and running mean of s_i < tau_s x mean of running means)
Aggregation over non-slashed clients: "uniform" (screening trajectory) or "score" (s-weighted), each update clipped
to the median norm of the aggregated set. Payment per round proportional to s over non-slashed clients.
"""
import copy
import numpy as np
import torch
import torch.nn.functional as F
from fl.contribution import flatten_params

TAU_S = 0.3


def _acc_loss(model, loader, device):
    model.eval(); loss = 0.0; tot = 0
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            loss += F.cross_entropy(model(x), y, reduction="sum").item(); tot += len(y)
    return loss / tot


def _val_grad(model, loader, device):
    model.eval(); model.zero_grad(); tot = 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        F.cross_entropy(model(x), y, reduction="sum").backward(); tot += len(y)
    g = torch.cat([p.grad.detach().cpu().flatten() for p in model.parameters()]) / tot
    model.zero_grad()
    return g


def clipped_aggregate(global_model, local_models, w):
    """global <- global + sum_i w_i min(1, med/norm_i) delta_i over w_i > 0 (med over those clients);
    floating buffers: w-weighted mean of the local buffers; integer buffers kept from the global model."""
    g_sd = {k: v.detach().clone() for k, v in global_model.state_dict().items()}
    pn = [k for k, _ in global_model.named_parameters()]
    idx = [i for i in range(len(local_models)) if w[i] > 0]
    sds = {i: local_models[i].state_dict() for i in idx}
    deltas = {i: {k: sds[i][k].detach().float() - g_sd[k].float() for k in pn} for i in idx}
    norms = {i: float(torch.sqrt(sum((deltas[i][k] ** 2).sum() for k in pn))) for i in idx}
    med = float(np.median([norms[i] for i in idx]))
    new = dict(g_sd)
    for k in pn:
        new[k] = (g_sd[k].float() + sum(float(w[i] * min(1.0, med / max(norms[i], 1e-12))) * deltas[i][k]
                                        for i in idx)).to(g_sd[k].dtype)
    for k, v in g_sd.items():
        if k not in pn and v.is_floating_point():
            new[k] = sum(float(w[i]) * sds[i][k].float() for i in idx).to(v.dtype)
    global_model.load_state_dict(new)


def signal(kind, local_models, global_model, val_loader, device):
    n = len(local_models)
    if kind == "align":
        g0 = flatten_params(global_model)
        gv = _val_grad(global_model, val_loader, device).double()
        return np.array([-(flatten_params(m) - g0).double().dot(gv).item() for m in local_models])
    if kind == "loo_loss":
        uni = np.ones(n) / n
        full = copy.deepcopy(global_model); clipped_or_plain(full, local_models, uni)
        lf = _acc_loss(full, val_loader, device); del full
        u = np.zeros(n)
        for i in range(n):
            w = np.full(n, 1.0 / (n - 1)); w[i] = 0.0
            m_ = copy.deepcopy(global_model); clipped_or_plain(m_, local_models, w)
            u[i] = _acc_loss(m_, val_loader, device) - lf; del m_
        return u
    raise ValueError(kind)


def clipped_or_plain(model, local_models, w):
    """plain (unclipped) weighted aggregate, used to build the LOO aggregates exactly as in the screening runs."""
    from simulation.run_final_attacks import aggregate
    aggregate(model, local_models, w, clip=False)


class FairPoCV2:
    def __init__(self, n, kind="loo_loss", slash="cum", r0=5, agg="uniform", hybrid_beta=0.0):
        self.n, self.kind, self.slash, self.r0, self.agg, self.hb = n, kind, slash, r0, agg, hybrid_beta
        self.bl = np.zeros(n, bool); self.run = np.zeros(n); self.t = 0

    def round(self, local_models, global_model, val_loader, device):
        """Scores the round, updates the blacklist, aggregates into global_model in place.
        Returns (pay, s, u, norms, agg_w): pay sums to 1 over non-slashed clients."""
        n = self.n; self.t += 1
        g0 = flatten_params(global_model)
        norms = np.array([(flatten_params(m) - g0).norm().item() for m in local_models])
        u = signal(self.kind, local_models, global_model, val_loader, device)
        pos = u[u > 0]
        s = np.minimum(np.maximum(u, 0), np.median(pos)) / np.median(pos) if len(pos) else np.zeros(n)
        if self.hb > 0:
            med = np.median(norms) + 1e-12
            s = (1 - self.hb) * s + self.hb * np.minimum(norms, med) / med
        zero = norms < 0.01 * np.median(norms)
        s[zero] = 0.0
        self.run += s; avg = self.run / self.t
        new = zero.copy()
        if self.slash == "round":
            new |= (s == 0) | ((s < TAU_S * s.mean()) if self.t >= 2 else False)
        elif self.slash == "cum":
            if self.t >= self.r0: new |= avg < TAU_S * avg.mean()
        else:
            raise ValueError(self.slash)
        self.bl |= new
        paid = ~self.bl if (~self.bl).any() else np.ones(n, bool)
        if self.agg == "uniform":
            w = paid / paid.sum()
        else:
            w = np.where(paid, s, 0.0); w = w / w.sum() if w.sum() > 0 else paid / paid.sum()
        clipped_aggregate(global_model, local_models, w)
        p = np.where(paid, s, 0.0)
        pay = p / p.sum() if p.sum() > 0 else paid / paid.sum()
        return pay, s, u, norms, w
