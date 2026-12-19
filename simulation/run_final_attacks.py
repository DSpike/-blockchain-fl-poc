"""Live attack runs with the FINAL FairPoC rule (review item M3).

Methods (each trains live with its own aggregation):
  fairpoc_clip    final rule + every admitted update clipped to the round's median update norm before aggregation
                  (FLAME-style norm bounding of the MODEL update, in addition to the median-clipped score)
  fairpoc_noclip  final rule, raw updates aggregated (the rule as written before the review)
  fedavg          uniform average of all updates, equal payment
  fedavg_clip     fedavg with every update clipped to the round's median update norm (control, 2026-12-19)
  krum            Multi-Krum (f = number of attackers, at least 1), equal payment among the selected
Final rule: s = 0.7 ValAcc + 0.3 min(norm, med)/med; s = 0 if norm < 0.01 med (zero-update rule); slash (permanent)
if s = 0 or (round >= 2 and share < 0.3/n); 2-sigma filter decides aggregation only; aggregation weights and payment
proportional to s over admitted / non-slashed clients.
Attacks on clients 0..m-1: gradscale (x10), labelflip, freerider (returns the global model), noisyfree (global model +
Gaussian noise with norm 0.1 x the honest median update norm: a disguised free-rider, cf. Fraboni et al. 2021),
noisemed (the same with norm 1.0 x the honest median: GradNorm = 1, so the share threshold cannot slash it; third
review M1, 2026-12-15).
Output: results/final_attacks/<dataset>_seed<S>_<attack>_m<M>_<method>.npz (acc per round, payment shares per round,
attackers, gt) ; refuses to overwrite.
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from fl.client import FLClient
from fl.contribution import (compute_contribution_scores, compute_data_quality_gt, flatten_params, krum_select,
                             compute_data_quality_gt_balanced, data_quality_components)
from evaluation.metrics import accuracy
from config import NUM_CLIENTS, LOCAL_EPOCHS, LOCAL_BATCH_SIZE, LEARNING_RATE, ALPHA_ACC, BETA_DIV
import simulation.run_adversarial as adv
from simulation.run_coalition_attack import _inject_coalition
from simulation.run_comparison import _get_model_and_loader


def inject(attack, idxs, local_models, global_model, loaders, n_classes, device):
    if attack in ("gradscale", "labelflip", "freerider"):
        _inject_coalition("coalition_" + attack, idxs, local_models, global_model, loaders, n_classes, device)
    elif attack in ("noisyfree", "noisemed"):
        factor = 0.1 if attack == "noisyfree" else 1.0
        g = flatten_params(global_model)
        honest = [i for i in range(len(local_models)) if i not in idxs]
        med = float(np.median([(flatten_params(local_models[i]) - g).norm().item() for i in honest]))
        for i in idxs:
            local_models[i].load_state_dict(global_model.state_dict())
            with torch.no_grad():
                noise = [torch.randn_like(p) for p in local_models[i].parameters()]
                nrm = torch.sqrt(sum((z ** 2).sum() for z in noise)).item()
                for p, z in zip(local_models[i].parameters(), noise):
                    p.data = p.data + z * (factor * med / nrm)
    elif attack == "replay":
        # adaptive free-rider (screening, 2026-12-15): no local training; sends the global model plus the LAST GLOBAL
        # UPDATE (w_t - w_{t-1}, known to every client) rescaled to the honest median norm, so it points roughly
        # along the descent direction and saturates the norm term. Round 1 (no previous update): Gaussian noise.
        g = flatten_params(global_model)
        honest = [i for i in range(len(local_models)) if i not in idxs]
        med = float(np.median([(flatten_params(local_models[i]) - g).norm().item() for i in honest]))
        prev = _REPLAY.get(id(global_model))
        d = (g - prev) if prev is not None else torch.randn_like(g)
        d = d * (med / (d.norm().item() + 1e-12))
        _REPLAY[id(global_model)] = g.clone()
        for i in idxs:
            local_models[i].load_state_dict(global_model.state_dict())
            off = 0
            with torch.no_grad():
                for p in local_models[i].parameters():
                    k = p.numel(); p.data = p.data + d[off:off + k].view_as(p).to(p.device, p.dtype); off += k
    elif attack != "none":
        raise ValueError(attack)


_REPLAY = {}   # previous global parameter vector per run (replay attack)


def aggregate(global_model, local_models, w, clip):
    """global <- weighted combination; parameters as global + sum w_i c_i delta_i (c_i = median-norm clip factor if
    clip), floating buffers as the weighted mean of the local buffers, integer buffers from the global model."""
    g_sd = {k: v.detach().clone() for k, v in global_model.state_dict().items()}
    pnames = [k for k, _ in global_model.named_parameters()]
    deltas = [{k: m.state_dict()[k].detach() - g_sd[k] for k in pnames} for m in local_models]
    norms = np.array([torch.sqrt(sum((d[k].float() ** 2).sum() for k in pnames)).item() for d in deltas])
    med = float(np.median(norms[w > 0])) if (w > 0).any() else 0.0
    c = np.minimum(1.0, med / np.maximum(norms, 1e-12)) if clip else np.ones(len(norms))
    new = dict(g_sd)
    for k in pnames:
        new[k] = g_sd[k] + sum(float(w[i] * c[i]) * deltas[i][k] for i in range(len(local_models)) if w[i] > 0)
    for k, v in g_sd.items():
        if k in pnames: continue
        if v.is_floating_point():
            new[k] = sum(float(w[i]) * local_models[i].state_dict()[k] for i in range(len(local_models)) if w[i] > 0)
    global_model.load_state_dict(new)


def run(dataset, seed, attack, m, method, outdir, rounds, num_workers, v2=None, n_clients=NUM_CLIENTS):
    tag = method if method != "fairpoc_v2" else "fairpoc_v2_%s_%s_%s_hb%g" % (
        v2["kind"], v2["slash"], v2["agg"], v2["hybrid_beta"])
    if n_clients != NUM_CLIENTS: tag += "_n%d" % n_clients
    out = os.path.join(outdir, "%s_seed%d_%s_m%d_%s.npz" % (dataset, seed, attack, m, tag))
    if os.path.exists(out): sys.exit("refusing to overwrite " + out)
    os.makedirs(outdir, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(seed); np.random.seed(seed)
    if dataset == "cifar10": from data.cifar10_loader import build_client_loaders
    else: from data.fashionmnist_loader import build_client_loaders
    loaders, val_loader, partitions, full_val, targets = build_client_loaders(
        alpha=adv.ALPHA_D, num_clients=n_clients, batch_size=LOCAL_BATCH_SIZE, partition_seed=seed,
        num_workers=num_workers)
    n = n_clients; C = len(np.unique(targets))
    gt = compute_data_quality_gt(partitions, targets, num_classes=C, gamma=0.5)
    gt_bal = compute_data_quality_gt_balanced(partitions, targets, num_classes=C, gamma=0.5)
    vol_frac, entropy = data_quality_components(partitions, targets, num_classes=C)
    torch.manual_seed(seed)
    global_model = _get_model_and_loader(dataset)[0]().to(device)
    clients = [FLClient(i, global_model, loaders[i], lr=LEARNING_RATE, local_epochs=LOCAL_EPOCHS, device=device)
               for i in range(n)]
    atk = list(range(m)) if attack != "none" else []
    bl = np.zeros(n, bool); ACC, W = [], []
    COS, NRM, VAL, SC = [], [], [], []   # diagnostics only (2026-12-15): read the updates, change nothing
    U = []
    if method == "fairpoc_v2":
        from fl.fairpoc_v2 import FairPoCV2
        rule = FairPoCV2(n, **v2)
    for rnd in range(1, rounds + 1):
        for c in clients: c.set_global_weights(global_model.state_dict())
        local = [c.train() for c in clients]
        inject(attack, atk, local, global_model, loaders, C, device)
        with torch.no_grad():
            g0 = flatten_params(global_model)
            D = torch.stack([flatten_params(x) - g0 for x in local]).double()
            tot = D.sum(0); dn = D.norm(dim=1)
            loo = torch.stack([(tot - D[i]) / (n - 1) for i in range(n)])
            COS.append(((D * loo).sum(1) / (dn * loo.norm(dim=1) + 1e-12)).cpu().numpy())
            NRM.append(dn.cpu().numpy())
            del D, loo, tot
        if method in ("fairpoc_clip", "fairpoc_noclip"):
            _, raw = compute_contribution_scores(local, global_model, val_loader, device,
                                                 alpha=ALPHA_ACC, beta=BETA_DIV, grad_norm_clip="median")
            g = flatten_params(global_model)
            norms = np.array([(flatten_params(x) - g).norm().item() for x in local])
            s = raw["raw"].copy(); s[norms < 0.01 * np.median(norms)] = 0.0
            share = s / (s.sum() + 1e-12)
            new = (s == 0) | ((share < 0.3 / n) if rnd >= 2 else np.zeros(n, bool))
            bl |= new
            paid = ~bl
            if not paid.any(): paid = np.ones(n, bool)
            keep = (s >= s.mean() - 2.0 * s.std()) & paid
            if not keep.any() or s[keep].sum() <= 0: keep = paid
            wa = np.where(keep, s, 0.0); wa = wa / wa.sum()
            aggregate(global_model, local, wa, clip=(method == "fairpoc_clip"))
            pay = np.where(paid, s, 0.0); pay = pay / pay.sum() if pay.sum() > 0 else np.ones(n) / n
            VAL.append(np.asarray(raw["val_acc"], float)); SC.append(s.copy())
        elif method == "fairpoc_v2":
            pay, s, u, _, _ = rule.round(local, global_model, val_loader, device)
            SC.append(s.copy()); U.append(u.copy())
        elif method == "fedavg":
            wa = np.ones(n) / n; aggregate(global_model, local, wa, clip=False); pay = wa
        elif method == "fedavg_clip":
            # 2026-12-19 control: uniform weights, every update clipped to the median norm of all n updates
            wa = np.ones(n) / n; aggregate(global_model, local, wa, clip=True); pay = wa
        elif method == "krum":
            keep = krum_select(local, global_model, n_byzantine=max(1, m))
            wa = keep / keep.sum(); aggregate(global_model, local, wa, clip=False); pay = wa
        elif method == "shapfed_live":
            # 2026-12-16: identical to simulation/run_comparison.py "shapfed_live" (ShapFed paper Eq. 6, mu = 0.9):
            # aggregate with the current weights (uniform in round 1), class-wise cosine of each client's last-layer
            # update with that aggregate, sv = 0.9 sv + 0.1 sv_t, gamma = (1 + sv)/2 normalised = payment and next weights
            import torch.nn.functional as F
            if rnd == 1: sf = {"w": np.ones(n) / n, "sv": None}
            w_cur = sf["w"] / sf["w"].sum()
            gsd = global_model.state_dict()
            lin = [k for k, v in gsd.items() if k.endswith("weight") and v.dim() == 2][-1]
            bkey = lin[:-len("weight")] + "bias"
            G = [((x.state_dict()[lin].float() - gsd[lin].float()).cpu(),
                  (x.state_dict()[bkey].float() - gsd[bkey].float()).cpu()) for x in local]
            aW = sum(float(w_cur[i]) * G[i][0] for i in range(n)); aB = sum(float(w_cur[i]) * G[i][1] for i in range(n))
            sim = np.zeros((n, aW.shape[0]))
            for c in range(aW.shape[0]):
                v1 = F.normalize(torch.cat([aW[c].view(-1), aB[c].view(-1)]).view(1, -1), p=2)
                for i in range(n):
                    v2 = F.normalize(torch.cat([G[i][0][c].view(-1), G[i][1][c].view(-1)]).view(1, -1), p=2)
                    sim[i, c] = F.cosine_similarity(v1, v2).item()
            sv_t = sim.mean(1)
            sf["sv"] = sv_t.copy() if sf["sv"] is None else 0.9 * sf["sv"] + 0.1 * sv_t
            aggregate(global_model, local, w_cur, clip=False)
            gamma = (1.0 + sf["sv"]) / 2.0
            sf["w"] = gamma / gamma.sum(); pay = sf["w"].copy()
        elif method == "flare_live":
            # 2026-12-16: identical to simulation/run_comparison.py "flare_live" (c = 0.001): S_i = ||delta_i||^2,
            # theta = c * median of the previous round's S (same round in round 1), pay ln(1 + S_i/theta) over
            # C' = {S_i >= theta}; FLARE gives no aggregation rule, so C' is averaged uniformly.
            if rnd == 1: fl_prev = None
            g = flatten_params(global_model)
            sq = np.array([((flatten_params(x) - g).norm().item()) ** 2 for x in local])
            theta = 0.001 * np.median(fl_prev if fl_prev is not None else sq)
            fl_prev = sq.copy()
            keep = sq >= theta if theta > 0 else sq > 0
            pay = np.zeros(n)
            if keep.any():
                phi = np.log1p(sq[keep] / max(theta, 1e-300)); pay[keep] = phi / phi.sum()
                aggregate(global_model, local, keep / keep.sum(), clip=False)
            else:
                aggregate(global_model, local, np.ones(n) / n, clip=False)
        else:
            raise ValueError(method)
        ACC.append(accuracy(global_model, full_val, device)); W.append(pay)
        if rnd % 10 == 0 or rnd == rounds:
            print("  %s s%d %s m%d %s round %3d | acc %.4f | attacker share x n %.2f" % (
                dataset, seed, attack, m, method, rnd, ACC[-1], (W[-1][atk].mean() * n) if atk else float("nan")),
                flush=True)
    extra = dict(cos_loo=np.array(COS), norms=np.array(NRM))
    if VAL: extra.update(val_acc=np.array(VAL), score=np.array(SC))
    if U: extra.update(score=np.array(SC), signal=np.array(U), blacklist=rule.bl)
    np.savez(out, acc=np.array(ACC), W=np.array(W), attackers=np.array(atk), gt=gt, gt_bal=gt_bal,
             vol_frac=vol_frac, entropy=entropy, **extra)
    print("saved " + out, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=["cifar10", "fashionmnist"])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--attack", required=True, choices=["none", "gradscale", "labelflip", "freerider", "noisyfree", "noisemed", "replay"])
    ap.add_argument("--m", type=int, default=1)
    ap.add_argument("--method", required=True, choices=["fairpoc_clip", "fairpoc_noclip", "fedavg", "fedavg_clip", "krum", "fairpoc_v2",
                                                       "shapfed_live", "flare_live"])
    ap.add_argument("--signal", default="loo_loss", choices=["loo_loss", "align"])
    ap.add_argument("--slash", default="cum", choices=["cum", "round"])
    ap.add_argument("--agg", default="uniform", choices=["uniform", "score"])
    ap.add_argument("--hybrid_beta", type=float, default=0.0)
    ap.add_argument("--r0", type=int, default=5)
    ap.add_argument("--clients", type=int, default=NUM_CLIENTS)
    ap.add_argument("--outdir", default="results/final_attacks")
    ap.add_argument("--rounds", type=int, default=50)
    ap.add_argument("--num_workers", type=int, default=0)
    a = ap.parse_args()
    v2 = dict(kind=a.signal, slash=a.slash, agg=a.agg, hybrid_beta=a.hybrid_beta, r0=a.r0)
    run(a.dataset, a.seed, a.attack, a.m, a.method, a.outdir, a.rounds, a.num_workers, v2=v2, n_clients=a.clients)
