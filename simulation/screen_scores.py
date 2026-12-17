"""Screening of candidate contribution signals for the redesigned FairPoC score (option 1, 2026-12-15).

Why: the median-norm noise free-rider (noisemed) earns 1.23-1.31 equal shares under the current rule because
ValAcc(local model) rewards staying at the global model on non-IID data (results/final_attacks_noisemed).

What: one neutral training trajectory per (dataset, seed, attack): uniform weights, every update clipped to the
round's median norm (no candidate score steers training). Each round records, per client, every candidate signal on
the SAME updates, so candidates are compared without trajectory confounds. Payment rules are applied offline
(evaluation/screen_scores_eval.py). Development seeds only (42, 789); held-out partitions are not touched here.

Signals per round and client:
  val_acc   accuracy of the local model on the 2,000-sample validation subset (current FairPoC term)
  norm      L2 norm of the parameter update
  cos_loo   cosine of the update with the mean of the other clients' updates
  align     -<delta_i, grad L_val(w_t)>: first-order decrease of the validation loss caused by the update
            (the exact Shapley value of the linearised aggregate-loss game)
  loo_acc   Acc(uniform aggregate of all) - Acc(aggregate without i), validation subset
  loo_loss  Loss(aggregate without i) - Loss(aggregate of all), validation subset
Output: <outdir>/<dataset>_seed<S>_<attack>.npz ; refuses to overwrite.
"""
import sys, os, argparse, copy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
import torch.nn.functional as F
from fl.client import FLClient
from fl.contribution import compute_data_quality_gt, flatten_params
from evaluation.metrics import accuracy
from config import NUM_CLIENTS, LOCAL_EPOCHS, LOCAL_BATCH_SIZE, LEARNING_RATE
import simulation.run_adversarial as adv
from simulation.run_comparison import _get_model_and_loader
from simulation.run_final_attacks import inject, aggregate


def acc_loss(model, loader, device):
    model.eval(); correct = tot = 0; loss = 0.0
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device); out = model(x)
            loss += F.cross_entropy(out, y, reduction="sum").item()
            correct += (out.argmax(1) == y).sum().item(); tot += len(y)
    return correct / tot, loss / tot


def val_grad(model, loader, device):
    model.eval(); model.zero_grad(); tot = 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        F.cross_entropy(model(x), y, reduction="sum").backward(); tot += len(y)
    g = torch.cat([p.grad.detach().cpu().flatten() for p in model.parameters()]) / tot
    model.zero_grad()
    return g


def run(dataset, seed, attack, outdir, rounds, num_workers):
    out = os.path.join(outdir, "%s_seed%d_%s.npz" % (dataset, seed, attack))
    if os.path.exists(out): sys.exit("refusing to overwrite " + out)
    os.makedirs(outdir, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(seed); np.random.seed(seed)
    if dataset == "cifar10": from data.cifar10_loader import build_client_loaders
    else: from data.fashionmnist_loader import build_client_loaders
    loaders, val_loader, partitions, full_val, targets = build_client_loaders(
        alpha=adv.ALPHA_D, num_clients=NUM_CLIENTS, batch_size=LOCAL_BATCH_SIZE, partition_seed=seed,
        num_workers=num_workers)
    n = NUM_CLIENTS; C = len(np.unique(targets))
    gt = compute_data_quality_gt(partitions, targets, num_classes=C, gamma=0.5)
    sizes = np.array([len(p) for p in partitions])
    torch.manual_seed(seed)
    global_model = _get_model_and_loader(dataset)[0]().to(device)
    clients = [FLClient(i, global_model, loaders[i], lr=LEARNING_RATE, local_epochs=LOCAL_EPOCHS, device=device)
               for i in range(n)]
    atk = [0] if attack != "none" else []
    R = {k: [] for k in ("val_acc", "norm", "cos_loo", "align", "loo_acc", "loo_loss")}
    ACC = []
    uni = np.ones(n) / n
    for rnd in range(1, rounds + 1):
        for c in clients: c.set_global_weights(global_model.state_dict())
        local = [c.train() for c in clients]
        inject(attack, atk, local, global_model, loaders, C, device)
        g0 = flatten_params(global_model)
        D = torch.stack([flatten_params(x) - g0 for x in local]).double()
        dn = D.norm(dim=1); tot = D.sum(0)
        loo_mean = torch.stack([(tot - D[i]) / (n - 1) for i in range(n)])
        R["cos_loo"].append(((D * loo_mean).sum(1) / (dn * loo_mean.norm(dim=1) + 1e-12)).numpy())
        R["norm"].append(dn.numpy())
        gv = val_grad(global_model, val_loader, device).double()
        R["align"].append((-(D @ gv)).numpy())
        del D, loo_mean, tot
        R["val_acc"].append(np.array([acc_loss(m, val_loader, device)[0] for m in local]))
        full = copy.deepcopy(global_model); aggregate(full, local, uni, clip=False)
        fa, fl = acc_loss(full, val_loader, device); del full
        la, ll = np.zeros(n), np.zeros(n)
        for i in range(n):
            w = uni.copy() * n / (n - 1); w[i] = 0.0
            m_ = copy.deepcopy(global_model); aggregate(m_, local, w, clip=False)
            a_, l_ = acc_loss(m_, val_loader, device); del m_
            la[i] = fa - a_; ll[i] = l_ - fl
        R["loo_acc"].append(la); R["loo_loss"].append(ll)
        aggregate(global_model, local, uni, clip=True)     # neutral trajectory: uniform, median-norm clipped
        ACC.append(accuracy(global_model, full_val, device))
        if rnd % 10 == 0 or rnd == rounds:
            a = atk[0] if atk else None
            def r(k): return np.argsort(np.argsort(-R[k][-1]))[a] + 1 if a is not None else -1
            print("  %s s%d %s round %3d | acc %.4f | attacker rank (1=best) val_acc %d align %d loo_acc %d loo_loss %d"
                  % (dataset, seed, attack, rnd, ACC[-1], r("val_acc"), r("align"), r("loo_acc"), r("loo_loss")),
                  flush=True)
    np.savez(out, acc=np.array(ACC), attackers=np.array(atk), gt=gt, sizes=sizes,
             **{k: np.array(v) for k, v in R.items()})
    print("saved " + out, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=["cifar10", "fashionmnist"])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--attack", required=True,
                    choices=["none", "gradscale", "labelflip", "freerider", "noisyfree", "noisemed", "replay"])
    ap.add_argument("--outdir", default="results/screen_scores")
    ap.add_argument("--rounds", type=int, default=50)
    ap.add_argument("--num_workers", type=int, default=0)
    a = ap.parse_args()
    run(a.dataset, a.seed, a.attack, a.outdir, a.rounds, a.num_workers)
