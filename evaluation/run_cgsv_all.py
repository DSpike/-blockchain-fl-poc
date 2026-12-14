"""Compute CGSV payment shares for every signals_v2 run; cache to results/signals_v2/cgsv_<tag>.npy."""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from simulation.run_comparison import _get_model_and_loader
from evaluation.baseline_cgsv import cgsv_payments
D = "results/signals_v2"; dev = "cuda" if torch.cuda.is_available() else "cpu"
for md in sorted(glob.glob(D + "/models_*")):
    tag = os.path.basename(md)[7:]; out = os.path.join(D, "cgsv_%s.npy" % tag)
    if os.path.exists(out): continue
    ds, s = re.search(r"(\w+?)_seed(\d+)_", tag + "_").groups()
    vol = np.loadtxt(os.path.join(D, "gt_%s_seed%s.csv" % (ds, s)), delimiter=",", skiprows=1)[:, 1]
    W = cgsv_payments(md, vol, _get_model_and_loader(ds)[0], device=dev)
    np.save(out, W); print(tag, W.shape, flush=True)
print("cgsv all done")
