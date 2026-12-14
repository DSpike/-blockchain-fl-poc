"""ShapFed / CSSV (Tastan et al., IJCAI 2024) payment share from saved snapshots (results/signals_v2).
Transcription of the official main_cifar10.py (third_party/shapfed): compute_cssv_cifar() lines 74-114 and the round
loop lines 233-306, with aggregation == 2 (ShapFed):
  client "gradient" g_i = (initial - final) / lr per tensor (compute_full_grad); here delta_i = local - global, i.e.
    g_i = -delta_i / lr; the common factor -1/lr cancels in every cosine and in the weighted aggregate's direction.
  weights start uniform 1/n; agg = sum_i w_i g_i (Server.aggregate_gradients with normalised weights)
  for each class c: s_ic = cos( normalize([W_agg[c], b_agg[c]]), normalize([W_i[c], b_i[c]]) ) on the LAST linear layer
    (the released code evaluates only combinations(range(n), n), i.e. the grand coalition: a class-wise cosine to the
    aggregate, not a subset Shapley value)
  sv_t = mean_c s_ic ; sv = sv_t (first round) else mu * sv + (1 - mu) * sv_t, mu = 0.9
  normalized = sv / sum(sv) -> next round's aggregation weights
variant="paper" (default, primary): the paper's Eq. (6) (arXiv 2406.00569, Sec. 4.1), gamma_i = mean_c (1 + Gamma_ic)/2
  = (1 + sv_i)/2 by linearity, gamma~ = gamma / sum gamma, fed back as the next round's weights (Algorithm 1); always
  positive. The released code comments the +1 shift out (l.110) and normalises raw sv, whose sum drifts to ~0 and changes
  sign on CIFAR-10 (weights down to -23.5), so the code-exact rule is not a usable payment.
variant="code" (sensitivity only): code-exact normalized = sv/sum(sv) as weights; payment = max(normalized, 0) renormalised.
Payment share = the per-round weight vector. Score-only replay on the host protocol's trajectories (in ShapFed clients
restart from a personalised broadcast; here every client restarts from the shared global model)."""
import os, glob
import numpy as np, torch
import torch.nn.functional as F

LAST = {"cifar10": ("fc.weight", "fc.bias"), "fashionmnist": ("classifier.4.weight", "classifier.4.bias")}

def shapfed_payments(model_dir, dataset, mu=0.9, variant="paper"):
    wkey, bkey = LAST[dataset]
    files = sorted(glob.glob(os.path.join(model_dir, "r*.pt")))
    sv = None; weights = None; W = []
    for f in files:
        snap = torch.load(f, map_location="cpu")
        G = [(-dd[wkey].float(), -dd[bkey].float()) for dd in snap["deltas"]]   # g_i up to the factor 1/lr
        n = len(G); C = G[0][0].shape[0]
        if weights is None: weights = np.ones(n) / n                            # line 233
        w = np.asarray(weights, dtype=np.float64); w = w / np.sum(w)            # normalized_curr_weights (line 87)
        aggW = sum(float(w[i]) * G[i][0] for i in range(n)); aggB = sum(float(w[i]) * G[i][1] for i in range(n))
        sim = torch.zeros((n, C))
        for c in range(C):
            w1 = F.normalize(torch.cat([aggW[c].view(-1), aggB[c].view(-1)]).view(1, -1), p=2)
            for i in range(n):
                w2 = F.normalize(torch.cat([G[i][0][c].view(-1), G[i][1][c].view(-1)]).view(1, -1), p=2)
                sim[i][c] = F.cosine_similarity(w1, w2).item()
        sv_t = torch.mean(sim, dim=1).numpy()                                   # line 113
        sv = np.array(sv_t) if sv is None else mu * sv + (1 - mu) * sv_t        # lines 285-289
        if variant == "paper":
            gamma = (1.0 + sv) / 2.0                                            # paper Eq. (6)
            weights = gamma / gamma.sum()                                       # gamma~, next-round weights
            W.append(weights.copy())
        else:
            normalized = sv / np.sum(sv)                                        # code line 293
            weights = normalized                                                # code line 305 (aggregation == 2)
            p = np.maximum(normalized, 0.0); W.append(p / p.sum() if p.sum() > 0 else np.ones(n) / n)
    return np.array(W)
