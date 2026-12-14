"""CGSV (Xu et al., NeurIPS 2021) payment share from the saved per-round model snapshots (results/signals_v2).
Line-by-line transcription of the official main.py, lines 232-267 (third_party/cgsv/main.py), defaults from
utils/arguments.py: alpha = 0.95 (all datasets); Gamma (0.5 mnist, 0.15 cifar) only rescales the normalised gradients
and cancels in every cosine, so it does not affect rs.
Per round t:
  g_i   = Gamma * u_i / (||u_i|| + 1e-7),  u_i = local_i - global over model PARAMETERS (compute_grad_update uses
          model.parameters(), so BatchNorm buffers are excluded)
  w     = shard sizes / sum (iteration 0, "first iteration use FedAvg"), else rs from the previous round
  agg   = sum_i w_i g_i
  phi_i = cos(g_i, agg)            (F.cosine_similarity(..., 0, 1e-10))
  rs    = alpha * rs + (1 - alpha) * phi ; rs = clamp(rs, min=1e-3) ; rs = rs / rs.sum()
Payment share in round t = rs after the round-t update (the paper's per-agent reputation/contribution). CGSV rewards
with sparsified gradients (q = tanh(beta*rs)/max), so using rs as a payment share is our adaptation; score-only replay:
in CGSV each agent keeps its own model, in our runs every client starts each round from the global model."""
import os, glob
import numpy as np, torch
import torch.nn.functional as F

def _param_keys(snap, model_fn):
    names = [k for k, _ in model_fn().named_parameters()]
    assert all(k in snap["global"] for k in names), "parameter names missing from snapshot"
    return names

def cgsv_payments(model_dir, shard_sizes, model_fn, alpha=0.95, Gamma=1.0, device="cpu"):
    files = sorted(glob.glob(os.path.join(model_dir, "r*.pt")))
    keys = None; rs = None; W = []
    sizes = torch.tensor(np.asarray(shard_sizes, dtype=np.float64), dtype=torch.float32, device=device)
    for it, f in enumerate(files):
        snap = torch.load(f, map_location="cpu")
        if keys is None: keys = _param_keys(snap, model_fn)
        N = len(snap["deltas"])
        if rs is None: rs = torch.zeros(N, device=device)                      # line 198
        gradients = []
        for dd in snap["deltas"]:
            flattened = torch.cat([dd[k].float().view(-1) for k in keys]).to(device)   # flatten(gradient)
            norm_value = torch.linalg.norm(flattened) + 1e-7                    # line 234
            gradients.append(torch.multiply(torch.tensor(Gamma, device=device), torch.div(flattened, norm_value)))  # 236
        weights = torch.div(sizes, torch.sum(sizes)) if it == 0 else rs        # lines 246-250
        agg = torch.zeros_like(gradients[0])
        for g, w in zip(gradients, weights): agg += g * w                       # add_gradient_updates
        phis = torch.tensor([F.cosine_similarity(g, agg, 0, 1e-10) for g in gradients], device=device)  # line 261
        rs = alpha * rs + (1 - alpha) * phis                                    # line 264
        rs = torch.clamp(rs, min=1e-3)                                          # line 266
        rs = torch.div(rs, rs.sum())                                            # line 267
        W.append(rs.cpu().numpy().astype(float))
    return np.array(W)
