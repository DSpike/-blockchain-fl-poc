"""Write gt_<dataset>_seed<S>.csv for a partition without training (same partition code
as simulation/run_fixes.py and simulation/run_comparison.py)."""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from fl.contribution import compute_data_quality_gt, data_quality_components
from config import NUM_CLIENTS, LOCAL_BATCH_SIZE
ap = argparse.ArgumentParser(); ap.add_argument("--dataset"); ap.add_argument("--seed", type=int)
ap.add_argument("--outdir"); ap.add_argument("--alpha", type=float, default=0.1); a = ap.parse_args()
if a.dataset == "cifar10": from data.cifar10_loader import build_client_loaders
else: from data.fashionmnist_loader import build_client_loaders
_, _, partitions, _, targets = build_client_loaders(alpha=a.alpha, num_clients=NUM_CLIENTS,
    batch_size=LOCAL_BATCH_SIZE, partition_seed=a.seed, num_workers=0)
C = len(np.unique(targets))
gt = compute_data_quality_gt(partitions, targets, num_classes=C, gamma=0.5)
vol, ent = data_quality_components(partitions, targets, num_classes=C)
os.makedirs(a.outdir, exist_ok=True)
f = os.path.join(a.outdir, "gt_%s_seed%d.csv" % (a.dataset, a.seed))
if os.path.exists(f): sys.exit("exists: " + f)
np.savetxt(f, np.column_stack([gt, vol, ent]), delimiter=",", header="data_quality_gt,vol_frac,entropy", comments="")
print("wrote", f, "headroom %.3f" % (1 - gt.sum()**-0 * ((1/gt).sum()**2 / (len(gt) * ((1/gt)**2).sum()))))
