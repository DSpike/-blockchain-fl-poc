"""GTG-Shapley for every signals_v2 run; worker k of K takes runs k, k+K, ...; caches gtg_<tag>.npy (payment shares,
NaN rows = truncated rounds), gtgsv_<tag>.npy (raw normalised values), gtgevals_<tag>.npy."""
import sys, os, glob, re, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from simulation.run_comparison import _get_model_and_loader
import simulation.run_adversarial as adv
from config import NUM_CLIENTS, LOCAL_BATCH_SIZE
from evaluation.baseline_gtg import gtg_payments
torch.backends.cudnn.benchmark = True   # autotuning only; predictions verified identical (fp32 kept)
k, K = int(sys.argv[1]), int(sys.argv[2]); D = "results/signals_v2"
runs = sorted(glob.glob(D + "/models_*"))[k::K]
for md in runs:
    tag = os.path.basename(md)[7:]; out = os.path.join(D, "gtg_%s.npy" % tag)
    if os.path.exists(out): continue
    ds, s = re.search(r"(\w+?)_seed(\d+)_", tag + "_").groups()
    if ds == "cifar10": from data.cifar10_loader import build_client_loaders
    else: from data.fashionmnist_loader import build_client_loaders
    _, val, _, _, _ = build_client_loaders(alpha=adv.ALPHA_D, num_clients=NUM_CLIENTS, batch_size=LOCAL_BATCH_SIZE,
                                           partition_seed=int(s), num_workers=0)
    X = torch.cat([b[0] for b in val]).cuda(); y = torch.cat([b[1] for b in val]).cuda()
    vol = np.loadtxt(os.path.join(D, "gt_%s_seed%s.csv" % (ds, s)), delimiter=",", skiprows=1)[:, 1]
    t = time.time(); W, SV, E = gtg_payments(md, vol, _get_model_and_loader(ds)[0], X, y, seed=int(s))
    np.save(os.path.join(D, "gtgsv_%s.npy" % tag), SV); np.save(os.path.join(D, "gtgevals_%s.npy" % tag), E); np.save(out, W)
    print("%s %.0fs truncated %d evals/round %.0f" % (tag, time.time() - t, int(np.isnan(W[:, 0]).sum()), E.mean()), flush=True)
print("gtg worker %d done" % k, flush=True)
