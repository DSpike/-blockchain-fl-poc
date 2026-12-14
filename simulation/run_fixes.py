"""One training run per (dataset, seed, attack), logging raw per-client signals.

The deployed FairPoC rule (additive score, max-normalised) decides filtering
and slashing, and the kept clients are averaged uniformly. Rewards therefore
do not feed back into training, so any number of reward rules can be scored
offline on the same trajectory (evaluation/score_reward_rules.py) without
retraining. With the deployed reward rule this trajectory is the existing
"ours_uniagg" ablation, not the score-weighted "ours".

Attacks:
    none, adaptive_median, adaptive_graze, adaptive_mimic   as run_adversarial
    stale_median, stale_graze   the same copy attacks under commit-reveal:
        the attacker sees other clients' updates only after the round closes,
        so it copies the previous round's mean direction and median norm. In
        round 1 it has nothing to copy and trains honestly.

Usage:
    python simulation/run_fixes.py --dataset cifar10 --seed 42 --attack none \
        --outdir results/fixes
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse, csv
import numpy as np
import torch

import simulation.run_adversarial as adv
from fl.client import FLClient
from fl.aggregator import weighted_fedavg
from fl.contribution import (fltrust_scores, krum_select)
from fl.contribution import (compute_contribution_scores, filter_byzantine,
                             compute_loo_contributions, compute_data_quality_gt,
                             data_quality_components)
from evaluation.metrics import accuracy
from config import (NUM_CLIENTS, NUM_ROUNDS, LOCAL_EPOCHS, LOCAL_BATCH_SIZE,
                    LEARNING_RATE, ALPHA_ACC, BETA_DIV)

A = adv.ATTACKER_IDX


def pred_profile(model, loader, device, n_classes):
    """Predicted-class histogram and per-class recall of one local model on
    the shared validation set. A model trained on few classes predicts few
    classes, so the spread of the histogram reflects the label diversity of
    the data behind the update. Evaluation only: no RNG, no weight change."""
    model.eval()
    hist = np.zeros(n_classes)
    hit = np.zeros(n_classes)
    tot = np.zeros(n_classes)
    with torch.no_grad():
        for x, y in loader:
            p = model(x.to(device)).argmax(dim=1).cpu().numpy()
            y = y.numpy()
            hist += np.bincount(p, minlength=n_classes)
            tot += np.bincount(y, minlength=n_classes)
            hit += np.bincount(y[p == y], minlength=n_classes)
    return hist / max(hist.sum(), 1), hit / np.maximum(tot, 1)
STALE = ("stale_median", "stale_graze")


def run(dataset, seed, attack, outdir, rounds, num_workers=None):
    tag = "%s_seed%d_%s" % (dataset, seed, attack)
    sig_path = os.path.join(outdir, "signals_%s.csv" % tag)
    if os.path.exists(sig_path):
        sys.exit("refusing to overwrite " + sig_path)
    os.makedirs(outdir, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(seed)
    np.random.seed(seed)

    if dataset == "cifar10":
        from data.cifar10_loader import build_client_loaders
    else:
        from data.fashionmnist_loader import build_client_loaders
    kw = dict(alpha=adv.ALPHA_D, num_clients=NUM_CLIENTS,
              batch_size=LOCAL_BATCH_SIZE, partition_seed=seed)
    if num_workers is not None and dataset == "cifar10":
        kw["num_workers"] = num_workers
    client_loaders, val_loader, partitions, full_val_loader, targets = \
        build_client_loaders(**kw)

    n = NUM_CLIENTS
    n_classes = len(np.unique(targets))
    gt = compute_data_quality_gt(partitions, targets,
                                 num_classes=n_classes, gamma=0.5)
    vol, ent = data_quality_components(partitions, targets,
                                       num_classes=n_classes)
    np.savetxt(os.path.join(outdir, "gt_%s_seed%d.csv" % (dataset, seed)),
               np.column_stack([gt, vol, ent]), delimiter=",",
               header="data_quality_gt,vol_frac,entropy", comments="")

    torch.manual_seed(seed)
    np.random.seed(seed)
    global_model = adv._build_model(dataset).to(device)
    clients = [FLClient(i, global_model, client_loaders[i], lr=LEARNING_RATE,
                        local_epochs=LOCAL_EPOCHS, device=device)
               for i in range(n)]

    slash_thr = adv.SLASH_THRESHOLD / n
    blacklisted = np.zeros(n, dtype=bool)
    prev_dir, prev_med = None, None
    rows, accs = [], []

    for rnd in range(1, rounds + 1):
        for c in clients:
            c.set_global_weights(global_model.state_dict())
        local_models = [c.train() for c in clients]

        if attack in STALE:
            if prev_dir is not None:
                q = adv.GRAZE_Q if attack == "stale_graze" else 1.0
                adv._write_attacker_delta(local_models, global_model,
                                          prev_dir, q * prev_med)
        else:
            adv._inject_attack(attack, local_models, global_model,
                               client_loaders, n_classes, device)

        # what becomes public once the round closes
        _, d = adv._deltas(local_models, global_model)
        prev_med = adv._median_norm_excluding(d, A)
        prev_dir = torch.stack([x for j, x in enumerate(d)
                                if j != A]).mean(dim=0).clone()
        raw_norm = np.array([x.norm().item() for x in d])

        scores, raw = compute_contribution_scores(
            local_models, global_model, val_loader, device,
            alpha=ALPHA_ACC, beta=BETA_DIV, grad_norm_clip="max")
        keep = filter_byzantine(scores, raw)
        slashed = (scores < slash_thr) & ~blacklisted
        blacklisted |= slashed
        active = keep & ~blacklisted
        if not active.any():
            active = ~blacklisted

        loo = compute_loo_contributions(local_models, global_model,
                                        val_loader, device)
        # Model snapshots for offline baselines (CGSV, GTG-Shapley, ShapFed): only for runs
        # written to a folder named "signals_v2". Saved after attack injection, before aggregation:
        # global state at full precision, each client's (local - global) delta per floating tensor
        # in float16 (deltas, not models, so subtraction keeps precision), integer buffers as is.
        import shutil
        _free_gb = shutil.disk_usage(outdir).free / 1e9
        if os.path.basename(os.path.normpath(outdir)) == "signals_v2" and _free_gb < 20:
            if rnd == 1:
                print("  snapshots SKIPPED: only %.1f GB free" % _free_gb, flush=True)
                open(os.path.join(outdir, "SNAPSHOTS_SKIPPED_%s.txt" % tag), "w").write("%.1f GB free\n" % _free_gb)
        elif os.path.basename(os.path.normpath(outdir)) == "signals_v2":
            mdir = os.path.join(outdir, "models_" + tag); os.makedirs(mdir, exist_ok=True)
            g_sd = {k: v.detach().cpu().clone() for k, v in global_model.state_dict().items()}
            deltas = []
            for m in local_models:
                dd = {}
                for k, v in m.state_dict().items():
                    v = v.detach().cpu()
                    dd[k] = (v - g_sd[k]).half() if v.is_floating_point() else v.clone()
                deltas.append(dd)
            torch.save({"round": rnd, "global": g_sd, "deltas": deltas},
                       os.path.join(mdir, "r%03d.pt" % rnd))
        # baseline signals, computed as in run_comparison.py
        mean_d = torch.stack(d).mean(dim=0)
        cos_mean = np.array([torch.nn.functional.cosine_similarity(
            x.unsqueeze(0), mean_d.unsqueeze(0)).item() for x in d])
        flt, _ = fltrust_scores(local_models, global_model, val_loader, device,
                                lr=LEARNING_RATE, local_epochs=1)
        krum_keep = krum_select(local_models, global_model,
                                n_byzantine=max(1, int(round(0.2 * n))))
        prof = [pred_profile(m, val_loader, device, n_classes)
                for m in local_models]

        act_models = [m for m, k in zip(local_models, active) if k]
        weighted_fedavg(global_model, act_models,
                        np.ones(len(act_models)) / len(act_models))
        acc = accuracy(global_model, full_val_loader, device)
        accs.append((rnd, acc))

        for i in range(n):
            rows.append([rnd, i, int(i == A and attack != "none"),
                         raw["val_acc"][i], raw["grad_norm"][i], raw_norm[i],
                         loo[i], scores[i], int(active[i]), int(slashed[i]),
                         cos_mean[i], flt[i], int(krum_keep[i])]
                        + list(prof[i][0]) + list(prof[i][1]))
        if rnd % 10 == 0 or rnd == rounds:
            print("  %s round %3d | acc %.4f | active %d" %
                  (tag, rnd, acc, int(active.sum())), flush=True)

    with open(sig_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["round", "client", "is_attacker", "val_acc", "grad_norm",
                    "raw_norm", "loo", "legacy_score", "active", "slashed",
                    "cos_mean", "fltrust", "krum_keep"]
                   + ["ph%d" % k for k in range(n_classes)]
                   + ["rc%d" % k for k in range(n_classes)])
        w.writerows(rows)
    with open(os.path.join(outdir, "acc_%s.csv" % tag), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["round", "acc"])
        w.writerows(accs)
    print("saved " + sig_path, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True,
                    choices=["cifar10", "fashionmnist"])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--attack", default="none")
    ap.add_argument("--outdir", default="results/fixes")
    ap.add_argument("--rounds", type=int, default=NUM_ROUNDS)
    ap.add_argument("--num_workers", type=int, default=None)
    a = ap.parse_args()
    run(a.dataset, a.seed, a.attack, a.outdir, a.rounds, a.num_workers)
