"""
Comparison runner: FedAVG, ValScore, CosineFilter, FairPoC.

Fairness is measured as Jain's index of reward_i / data_quality_gt_i,
where data_quality_gt is an INDEPENDENT ground truth derived purely from
the client data partitions (volume fraction + normalised class entropy).
This is not circular: gt does not depend on any method's score.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import copy, csv, argparse, yaml
import torch
import numpy as np

from config import *


def _get_model_and_loader(dataset):
    if dataset == "fashionmnist":
        from models.simplecnn import build_model
        from data.fashionmnist_loader import build_client_loaders
    elif dataset == "cifar100":
        from models.resnet8 import build_model as _build
        from data.cifar100_loader import build_client_loaders
        def build_model():
            return _build(num_classes=100)
        return build_model, build_client_loaders
    elif dataset == "svhn":
        from models.resnet8 import build_model
        from data.svhn_loader import build_client_loaders
        return build_model, build_client_loaders
    else:
        from models.resnet8 import build_model
        from data.cifar10_loader import build_client_loaders
    return build_model, build_client_loaders


from fl.client import FLClient
from fl.aggregator import weighted_fedavg
from fl.contribution import (compute_contribution_scores, filter_byzantine,
                              evaluate_accuracy, flatten_params,
                              compute_loo_contributions,
                              compute_data_quality_gt,
                              data_quality_components, tmc_shapley,
                              fltrust_scores, krum_select)
from evaluation.metrics import accuracy, fairness_index, ConvergenceTracker
from evaluation.byzantine import inject_byzantine


# ---------------------------------------------------------------------------
# aggregation strategies
# ---------------------------------------------------------------------------

def _clipped_fedavg(global_model, models, w, norms):
    """parameters: global + sum_i w_i min(1, med/norm_i) delta_i with med the median update norm of `models`;
    non-parameter floating buffers: weighted mean (as weighted_fedavg); integer buffers: kept from the global model."""
    import torch
    g = {k: v.detach().clone() for k, v in global_model.state_dict().items()}
    pn = set(k for k, _ in global_model.named_parameters())
    med = float(np.median(norms)); c = np.minimum(1.0, med / np.maximum(norms, 1e-12))
    sds = [m.state_dict() for m in models]; new = dict(g)
    for k, v in g.items():
        if k in pn:
            new[k] = v + sum(float(w[i] * c[i]) * (sds[i][k].float() - v.float()) for i in range(len(models))).to(v.dtype)
        elif v.is_floating_point():
            new[k] = sum(float(w[i]) * sds[i][k].float() for i in range(len(models))).to(v.dtype)
    global_model.load_state_dict(new)


_FINAL_STATE = {}   # per-run blacklist/round state for "ours_final"


def run_method(method, clients, global_model, val_loader,
               full_val_loader, device, cfg, rng_seed):
    """
    Run one FL round for the given method.

    Returns (global_model, weights, true_poc_scores, raw, keep)
      weights        — per-kept-client reward (normalised, sums to 1)
      true_poc_scores — PoC scores for kept clients (for reference only)
      raw            — dict with val_acc, grad_div per client
      keep           — boolean mask (length = n_clients) indicating which
                       clients are included this round
    """
    n = len(clients)

    for c in clients:
        c.set_global_weights(global_model.state_dict())
        c.train()

    local_models = [c.model for c in clients]

    if cfg["byzantine_fraction"] > 0:
        local_models, _ = inject_byzantine(
            local_models, cfg["byzantine_fraction"],
            cfg["byzantine_attack"], seed=rng_seed,
            global_model=global_model)

    # compute PoC scores (used for FairPoC aggregation and reference logging)
    true_scores, raw = compute_contribution_scores(
        local_models, global_model, val_loader, device,
        alpha=cfg["alpha_poc"], beta=cfg["beta_poc"])

    if method == "fedavg":
        keep    = np.ones(n, dtype=bool)
        weights = np.ones(n) / n
        weighted_fedavg(global_model, local_models, weights)

    elif method == "fedavg_clip":
        # 2026-12-19 control: uniform weights, every update clipped to the median norm of all n updates
        keep    = np.ones(n, dtype=bool)
        weights = np.ones(n) / n
        g       = flatten_params(global_model)
        norms   = np.array([(flatten_params(m) - g).norm().item() for m in local_models])
        _clipped_fedavg(global_model, local_models, weights, norms)

    elif method == "valscore":
        val_accs = np.array([evaluate_accuracy(m, val_loader, device)
                             for m in local_models])
        cutoff   = val_accs.mean() - 2.0 * val_accs.std()
        keep     = val_accs >= cutoff
        active   = [m for m, k in zip(local_models, keep) if k]
        w        = val_accs[keep]
        weights  = w / w.sum()
        weighted_fedavg(global_model, active, weights)

    elif method == "cosinefilter":
        import torch.nn.functional as F
        global_vec = flatten_params(global_model)
        grads      = [flatten_params(m) - global_vec for m in local_models]
        mean_grad  = torch.stack(grads).mean(dim=0)
        cos_sims   = np.array([
            F.cosine_similarity(g.unsqueeze(0), mean_grad.unsqueeze(0)).item()
            for g in grads])
        cutoff  = cos_sims.mean() - 2.0 * cos_sims.std()
        keep    = cos_sims >= cutoff
        active  = [m for m, k in zip(local_models, keep) if k]
        weights = np.ones(len(active)) / len(active)
        weighted_fedavg(global_model, active, weights)

    elif method == "ours":
        keep    = filter_byzantine(true_scores, raw)
        active  = [m for m, k in zip(local_models, keep) if k]
        w       = true_scores[keep]
        weights = w / w.sum()
        weighted_fedavg(global_model, active, weights)

    elif method == "ours_pf":
        # Filter-exclusion correction ("pay-filtered"): aggregation is exactly
        # that of "ours" (score-weighted over the clients the filter keeps),
        # but a filtered client is still paid by its score. Clean runs have no
        # slashing, so every client is paid.
        agg_keep = filter_byzantine(true_scores, raw)
        active   = [m for m, k in zip(local_models, agg_keep) if k]
        w        = true_scores[agg_keep]
        weighted_fedavg(global_model, active, w / w.sum())
        keep     = np.ones(n, dtype=bool)
        weights  = true_scores / true_scores.sum()

    elif method in ("ours_final", "ours_final_clip", "ours_final_max_clip"):
        # "ours_final_max_clip" (simulated TNSE review M1, 2026-12-14): FairPoC-max live, i.e. "ours_final_clip" with
        # the max-normalised GradNorm in the score; everything else (zero rule, warm-up, filter, clipped aggregation,
        # payment) identical.
        # "ours_final_clip" (review 2026-12-14, paper Eq. aggregate): identical, except that every admitted update
        # is clipped to the median update norm of the admitted set before the score-weighted combination
        # (FLAME-style); "ours_final" (Table IV runs of 2026-12-12) aggregates the raw updates.
        # Final FairPoC rule (TNSE revision): median-clipped GradNorm; zero-update
        # rule (update norm < 0.01 x round median -> slashed, any round); score
        # threshold (share < 0.3/n -> slashed) from round 2 only (one-round
        # warm-up); 2-sigma filter decides AGGREGATION only; every client not
        # blacklisted is PAID by its score. State persists across rounds per run.
        if rng_seed == 1 or id(clients) not in _FINAL_STATE:   # rng_seed is the round
            _FINAL_STATE[id(clients)] = {"bl": np.zeros(n, bool), "t": 0}
        st = _FINAL_STATE[id(clients)]
        st["t"] += 1
        mc_scores, mc_raw = compute_contribution_scores(
            local_models, global_model, val_loader, device,
            alpha=cfg["alpha_poc"], beta=cfg["beta_poc"],
            grad_norm_clip="max" if method == "ours_final_max_clip" else "median")
        gvec  = flatten_params(global_model)
        norms = np.array([(flatten_params(m) - gvec).norm().item()
                          for m in local_models])
        s_raw = mc_raw["raw"].copy()
        zero  = norms < 0.01 * np.median(norms)
        s_raw[zero] = 0.0
        share = s_raw / (s_raw.sum() + 1e-12)
        new   = zero | ((share < 0.3 / n) if st["t"] >= 2 else np.zeros(n, bool))
        st["bl"] |= new
        paid  = ~st["bl"]
        if not paid.any():
            paid = np.ones(n, bool)
        agg   = (s_raw >= s_raw.mean() - 2.0 * s_raw.std()) & paid
        if not agg.any():
            agg = paid
        active = [m for m, k in zip(local_models, agg) if k]
        w      = s_raw[agg]
        wn     = w / w.sum() if w.sum() > 0 else np.ones(len(active)) / len(active)
        if method in ("ours_final_clip", "ours_final_max_clip"):
            _clipped_fedavg(global_model, active, wn, norms[agg])
        else:
            weighted_fedavg(global_model, active, wn)
        keep    = paid
        weights = s_raw[paid] / (s_raw[paid].sum() + 1e-12)
        true_scores = s_raw / (s_raw.sum() + 1e-12)

    elif method == "shapfed_live":
        # ShapFed (Tastan et al., IJCAI 2024) live, simulated TNSE review M1. Same rule as the replay
        # (evaluation/baseline_shapfed.py, variant "paper"): aggregate with the current weights (uniform in round 1),
        # class-wise cosine of each client's last-layer update with that weighted aggregate, sv = mu sv + (1-mu) sv_t
        # with mu = 0.9, gamma = (1 + sv)/2 normalised (paper Eq. 6) = this round's payment and next round's weights.
        import torch.nn.functional as F
        if rng_seed == 1 or ("shapfed", id(clients)) not in _FINAL_STATE:
            _FINAL_STATE[("shapfed", id(clients))] = {"w": np.ones(n) / n, "sv": None}
        st = _FINAL_STATE[("shapfed", id(clients))]
        w_cur = st["w"] / st["w"].sum()
        gsd = global_model.state_dict()
        lin = [k for k, v in gsd.items() if k.endswith("weight") and v.dim() == 2][-1]
        bkey = lin[:-len("weight")] + "bias"
        G = [((m.state_dict()[lin].float() - gsd[lin].float()).cpu(),
              (m.state_dict()[bkey].float() - gsd[bkey].float()).cpu()) for m in local_models]
        aW = sum(float(w_cur[i]) * G[i][0] for i in range(n)); aB = sum(float(w_cur[i]) * G[i][1] for i in range(n))
        C = aW.shape[0]; sim = np.zeros((n, C))
        for c in range(C):
            v1 = F.normalize(torch.cat([aW[c].view(-1), aB[c].view(-1)]).view(1, -1), p=2)
            for i in range(n):
                v2 = F.normalize(torch.cat([G[i][0][c].view(-1), G[i][1][c].view(-1)]).view(1, -1), p=2)
                sim[i, c] = F.cosine_similarity(v1, v2).item()
        sv_t = sim.mean(1)
        st["sv"] = sv_t.copy() if st["sv"] is None else 0.9 * st["sv"] + 0.1 * sv_t
        weighted_fedavg(global_model, local_models, w_cur)
        gamma = (1.0 + st["sv"]) / 2.0
        st["w"] = gamma / gamma.sum()
        keep = np.ones(n, dtype=bool)
        weights = st["w"].copy()

    elif method == "flare_live":
        # FLARE (Chai et al., 2026) live, simulated TNSE review M1. Same rule as the replay
        # (evaluation/replay_final.flare_payments, c = 0.001): S_i = ||delta_i||^2, theta_t = c * median_j S_j^(t-1)
        # (same round in round 1), pay ln(1 + S_i/theta) over C' = {S_i >= theta}, nothing to the others.
        # FLARE specifies no aggregation rule, so C' is averaged uniformly, as FedAVG is here.
        if rng_seed == 1 or ("flare", id(clients)) not in _FINAL_STATE:
            _FINAL_STATE[("flare", id(clients))] = {"prev": None}
        st = _FINAL_STATE[("flare", id(clients))]
        gvec = flatten_params(global_model)
        sq = np.array([((flatten_params(m) - gvec).norm().item()) ** 2 for m in local_models])
        theta = 0.001 * np.median(st["prev"] if st["prev"] is not None else sq)
        st["prev"] = sq.copy()
        keep = sq >= theta if theta > 0 else sq > 0
        if keep.any():
            phi = np.log1p(sq[keep] / max(theta, 1e-300)); weights = phi / phi.sum()
            active = [m for m, k in zip(local_models, keep) if k]
            weighted_fedavg(global_model, active, np.ones(len(active)) / len(active))
        else:
            weights = np.zeros(0)
            weighted_fedavg(global_model, local_models, np.ones(n) / n)

    elif method == "ours_uniagg":
        # M3 ablation: FairPoC reward rule with FedAVG (uniform) aggregation.
        # In "ours" the PoC score is both the reward basis and the
        # aggregation weight, so the accuracy column conflates the two.
        # Here the returned reward vector stays PoC-proportional while the
        # model is averaged uniformly over kept clients, which isolates the
        # reward rule from the effect of PoC-weighted averaging.
        keep    = filter_byzantine(true_scores, raw)
        active  = [m for m, k in zip(local_models, keep) if k]
        w       = true_scores[keep]
        weights = w / w.sum()
        weighted_fedavg(global_model, active,
                        np.ones(len(active)) / len(active))

    elif method == "ours_ip":
        ip_scores, ip_raw = compute_contribution_scores(
            local_models, global_model, val_loader, device,
            alpha=cfg["alpha_poc"], beta=cfg["beta_poc"],
            grad_signal="inner_product")
        keep    = filter_byzantine(ip_scores, ip_raw)
        active  = [m for m, k in zip(local_models, keep) if k]
        w       = ip_scores[keep]
        weights = w / w.sum()
        weighted_fedavg(global_model, active, weights)
        true_scores = ip_scores
        raw         = ip_raw

    elif method == "shapley":
        keep    = np.ones(n, dtype=bool)
        sv      = tmc_shapley(local_models, global_model, val_loader, device,
                              T=cfg.get("shapley_T", 20))
        weights = sv   # already normalised, non-negative
        weighted_fedavg(global_model, local_models, weights)

    elif method == "fltrust":
        ts, _   = fltrust_scores(local_models, global_model, val_loader, device,
                                 lr=cfg["lr"], local_epochs=1)
        keep    = ts > 1e-6
        if not keep.any():
            keep = np.ones(n, dtype=bool)
        active  = [m for m, k in zip(local_models, keep) if k]
        weights = ts[keep] / ts[keep].sum()
        weighted_fedavg(global_model, active, weights)

    elif method == "krum":
        f_byz   = max(1, int(round(cfg.get("byzantine_fraction", 0.2) * n)))
        keep    = krum_select(local_models, global_model, n_byzantine=f_byz)
        active  = [m for m, k in zip(local_models, keep) if k]
        weights = np.ones(len(active)) / len(active)
        weighted_fedavg(global_model, active, weights)

    return global_model, weights, true_scores[keep], raw, keep


# ---------------------------------------------------------------------------
# main comparison loop
# ---------------------------------------------------------------------------

def run_comparison(cfg, save_csv=True):
    torch.manual_seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    device  = "cuda" if torch.cuda.is_available() else "cpu"
    dataset = cfg.get("dataset", "cifar10")

    build_model, build_client_loaders = _get_model_and_loader(dataset)

    print(f"\nDevice: {device} | Dataset: {dataset} | alpha_D={cfg['alpha_dirichlet']} | "
          f"Clients: {cfg['num_clients']} | Rounds: {cfg['num_rounds']}", flush=True)
    print("=" * 65, flush=True)

    # shared partition — identical for ALL methods
    client_loaders, val_loader, partitions, full_val_loader, targets = \
        build_client_loaders(
            alpha=cfg["alpha_dirichlet"],
            num_clients=cfg["num_clients"],
            batch_size=cfg["local_batch_size"],
            # The Dirichlet draw follows the run seed, so a seed sweep
            # re-draws the split instead of varying only the model init.
            # Defaults to cfg["seed"] = 42, the submitted partition.
            partition_seed=cfg.get("partition_seed", cfg["seed"]),
            # Optional: absent from cfg -> loader default (2), so runs that
            # do not set it stay bit-identical to the submitted results.
            # Needed at large n, where 2 persistent workers per client
            # exhausts Windows spawn.
            **({"num_workers": cfg["num_workers"]}
               if "num_workers" in cfg else {}))

    # independent contribution ground truth (volume + class diversity entropy)
    num_classes = len(np.unique(targets))
    gt_vol, gt_ent = data_quality_components(partitions, targets,
                                             num_classes=num_classes)
    data_gt     = compute_data_quality_gt(partitions, targets,
                                          num_classes=num_classes, gamma=0.5)
    print(f"  Data-quality GT (independent): {np.round(data_gt, 3)}", flush=True)

    methods  = cfg.get("methods", ["fedavg", "valscore", "cosinefilter",
                                    "fltrust", "krum", "ours"])
    trackers = {m: ConvergenceTracker() for m in methods}
    final_acc  = {}
    final_fair = {}

    for method in methods:
        print(f"\n{'='*65}", flush=True)
        print(f"  Method: {method.upper()}", flush=True)
        print(f"{'='*65}", flush=True)

        torch.manual_seed(cfg["seed"])
        np.random.seed(cfg["seed"])

        global_model = build_model().to(device)
        clients = [
            FLClient(i, global_model, client_loaders[i],
                     lr=cfg["lr"], local_epochs=cfg["local_epochs"],
                     device=device)
            for i in range(cfg["num_clients"])]

        n_clients          = cfg["num_clients"]
        cumulative_rewards = np.zeros(n_clients)
        cumulative_loo     = np.zeros(n_clients)
        grad_norm_history  = []
        loo_history        = []
        reward_history     = []

        for rnd in range(1, cfg["num_rounds"] + 1):
            global_model, weights, poc_scores, raw, keep = run_method(
                method, clients, global_model, val_loader,
                full_val_loader, device, cfg, rng_seed=rnd)

            # full n-client reward vector: filtered clients receive 0
            full_reward = np.zeros(n_clients)
            full_reward[keep] = weights
            cumulative_rewards += full_reward * REWARD_PER_ROUND

            # fairness relative to INDEPENDENT data-quality ground truth
            fair = fairness_index(data_gt, full_reward + 1e-12)

            grad_norm_history.append(raw["grad_norm"].copy())
            reward_history.append(full_reward.copy())

            if rnd % 10 == 0:
                local_models = [c.model for c in clients]
                loo = compute_loo_contributions(
                    local_models, global_model, val_loader, device)
                cumulative_loo += loo
                loo_history.append((rnd, loo.copy()))

            acc = accuracy(global_model, full_val_loader, device)
            trackers[method].log(rnd, acc, fair)

            if rnd % 10 == 0:
                print(f"  Round {rnd:3d} | Acc: {acc:.4f} | GT-Fairness: {fair:.4f}",
                      flush=True)

        trackers[method].grad_norm_history = grad_norm_history
        trackers[method].loo_history       = loo_history
        trackers[method].reward_history    = reward_history
        if cfg.get("dump_rewards"):   # optional (review M1 runs): per-round payment vectors and accuracy
            np.savez(cfg["dump_rewards"].replace("{method}", method), W=np.array(reward_history),
                     acc=np.array(trackers[method].accuracies), gt=np.asarray(data_gt))

        final_acc[method]  = trackers[method].accuracies[-1]
        final_fair[method] = np.mean(trackers[method].fairness)

        from scipy.stats import spearmanr
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            rho, pval = spearmanr(cumulative_rewards, cumulative_loo)
        trackers[method].loo_spearman   = float(rho)  if not np.isnan(rho)  else 0.0
        trackers[method].loo_spearman_p = float(pval) if not np.isnan(pval) else 1.0
        trackers[method].cumulative_loo = cumulative_loo.copy()
        trackers[method].cumulative_rew = cumulative_rewards.copy()

    # summary
    print(f"\n{'='*75}", flush=True)
    print(f"  FINAL RESULTS  (alpha_D={cfg['alpha_dirichlet']}, {cfg['num_rounds']} rounds)", flush=True)
    print(f"  Fairness = Jain index relative to DATA-QUALITY ground truth", flush=True)
    print(f"{'='*75}", flush=True)
    print(f"  {'Method':<14} {'Final Acc':>10} {'Avg GT-Fair':>13}", flush=True)
    print(f"  {'-'*40}", flush=True)
    for m in methods:
        marker = " <-- FairPoC" if m == "ours" else ""
        print(f"  {m.upper():<14} {final_acc[m]:>9.4f}  {final_fair[m]:>12.4f}{marker}",
              flush=True)
    print(f"{'='*75}\n", flush=True)

    if save_csv:
        os.makedirs("results", exist_ok=True)
        alpha_tag = str(cfg["alpha_dirichlet"]).replace(".", "")
        ds_tag    = f"_{dataset}" if dataset != "cifar10" else ""
        outdir    = cfg.get("outdir", "results")
        os.makedirs(outdir, exist_ok=True)
        seed_tag  = cfg.get("seed_tag", "")
        csv_path  = (f"{outdir}/comparison{ds_tag}_alpha{alpha_tag}"
                     f"{seed_tag}.csv")

        with open(csv_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["round"] +
                            [f"{m}_acc"      for m in methods] +
                            [f"{m}_fairness" for m in methods])
            for i, rnd in enumerate(trackers["fedavg"].rounds):
                row  = [rnd]
                row += [trackers[m].accuracies[i] for m in methods]
                row += [trackers[m].fairness[i]   for m in methods]
                writer.writerow(row)
        print(f"  Saved: {csv_path}", flush=True)

        loo_path = csv_path.replace("comparison_", "loo_")
        with open(loo_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["method", "loo_spearman_rho", "loo_spearman_p"])
            for m in methods:
                writer.writerow([m, trackers[m].loo_spearman,
                                    trackers[m].loo_spearman_p])

        stab_path = csv_path.replace("comparison_", "stability_")
        with open(stab_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["type", "round"] +
                            [f"client_{i}" for i in range(n_clients)])
            for rnd_idx, gn in enumerate(trackers["ours"].grad_norm_history):
                writer.writerow(["grad_norm", rnd_idx + 1] + list(gn))
            for rnd, loo in trackers["ours"].loo_history:
                writer.writerow(["loo", rnd] + list(loo))

        # save GT vector plus its two gamma-independent components, so
        # GT-Fairness can be recomputed for any gamma without re-running
        gt_path = csv_path.replace("comparison_", "gt_")
        np.savetxt(gt_path, np.column_stack([data_gt, gt_vol, gt_ent]),
                   delimiter=",",
                   header="data_quality_gt,vol_frac,entropy", comments="")
        print(f"  GT saved: {gt_path}", flush=True)

    trackers["_gt"] = {"gt": data_gt, "vol_frac": gt_vol,
                       "entropy": gt_ent, "gamma": 0.5}

    return trackers, final_acc, final_fair


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=str, default=None)
    parser.add_argument("--outdir", type=str, default=None,
                        help="write results here instead of results/; "
                             "use a new directory so prior runs are kept")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--alpha", type=float, default=None)
    parser.add_argument("--dataset", type=str, default=None)
    args = parser.parse_args()

    cfg = {
        "num_clients": NUM_CLIENTS, "num_rounds": NUM_ROUNDS,
        "local_epochs": LOCAL_EPOCHS, "local_batch_size": LOCAL_BATCH_SIZE,
        "lr": LEARNING_RATE, "alpha_dirichlet": DIRICHLET_ALPHA,
        "alpha_poc": ALPHA_ACC, "beta_poc": BETA_DIV,
        "byzantine_fraction": 0.0, "byzantine_attack": "random", "seed": SEED,
        "dataset": "cifar10",
    }
    if args.config:
        with open(args.config) as f:
            cfg.update(yaml.safe_load(f))
    if args.seed is not None:
        cfg["seed"] = args.seed
        cfg["seed_tag"] = "_seed%d" % args.seed
    if args.alpha is not None:
        cfg["alpha_dirichlet"] = args.alpha
    if args.dataset is not None:
        cfg["dataset"] = args.dataset
    if args.outdir is not None:
        cfg["outdir"] = args.outdir

    run_comparison(cfg)
