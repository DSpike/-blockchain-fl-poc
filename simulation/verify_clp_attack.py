"""
Verification experiment: is the R3T CLP detector manipulable?

R3T (Carpe Diem, IEEE TNSE 2026, DOI 10.1109/TNSE.2026.3717827) decides
which rounds are "critical learning periods" (CLPs) from a weighted sum of
squared gradient norms, their Eq. (4):

    FGN(t) = -eta * sum_n omega_n * ||g_n||^2 ,   omega_n = e_n / sum_m e_m

and classifies round t as a CLP when the RELATIVE change exceeds a
threshold, their Eq. (5):

    ( FGN(t) - FGN(t-1) ) / FGN(t-1)  >=  tau_CLP

CLP rounds carry the bonus multiplier h(t) = 1 + vartheta / ln(2t); non-CLP
rounds carry h(t) = 1.

HYPOTHESIS UNDER TEST
    Because the test is on the RELATIVE change, a client that ramps its
    update scale each round can hold rounds in CLP state far beyond the
    true critical window, extending the high-bonus schedule and draining
    the reward budget. Median-clipping the norms before forming FGN should
    remove the effect.

    This is derived from their published equations and is NOT an
    established result. If the ramp arm does not separate from the clean
    arm, the hypothesis is wrong and the paper claim must be dropped.

ARMS
    clean    no attacker
    fixed    attacker scales by a constant factor (control: a constant
             scale shifts FGN once and should NOT extend the CLP window)
    ramp     attacker scales by a geometrically growing factor
    ramp_mc  ramp attack, FGN formed from median-clipped norms

NOTE ON THE PROXY
    R3T forms FGN from mini-batch gradients. This harness has the
    parameter delta (local minus global), which is -lr times the
    accumulated gradient. We use the squared delta norm as the proxy and
    state so in the paper. The attack argument depends only on the
    attacker's ability to inflate its own term, which holds either way.

Usage:
    python simulation/verify_clp_attack.py --rounds 40 --alpha 0.1
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import argparse
import csv
import math
import time
import numpy as np
import torch

from fl.client import FLClient
from fl.aggregator import weighted_fedavg
from fl.contribution import flatten_params
from evaluation.metrics import accuracy
from simulation.run_adversarial import _build_loaders, _build_model
from config import NUM_CLIENTS, LOCAL_EPOCHS, LOCAL_BATCH_SIZE, LEARNING_RATE

ATTACKER_IDX = 0
# Default relative-change threshold for CLP detection. The Carpe Diem
# paper gives no numeric value, only "empirically determined"; R3T's public
# implementation (github.com/linhnt31/R3T) ships --threshold 0.05, and
# run_seeds.sh sets THRESHOLD=0.05. 0.01 is kept as this script's default
# so earlier results reproduce; pass --tau 0.05 for their shipped value.
TAU_CLP = 0.01
EPS_OVER = 1e-6     # adaptive attacker's relative overshoot of tau
VARTHETA = 1.0      # bonus unit coefficient; R3T leaves this free
THETA = 1.0         # per-client capability index, held uniform here


def h_bonus(t, is_clp):
    """R3T Eq. (2): time-aware bonus unit function."""
    if is_clp and t >= 1:
        return 1.0 + VARTHETA / math.log(2.0 * t)
    return 1.0


def fgn(norms_sq, omega, clip):
    """R3T Eq. (4), optionally with median-clipped norms."""
    v = np.asarray(norms_sq, dtype=float)
    if clip == "median":
        v = np.minimum(v, float(np.median(v)))
    return float(np.sum(np.asarray(omega, dtype=float) * v))


def run_arm(arm, cfg, loaders, val_loader, sizes, device):
    n = cfg["num_clients"]
    torch.manual_seed(cfg["seed"])
    np.random.seed(cfg["seed"])

    global_model = _build_model(cfg["dataset"]).to(device)
    clients = [FLClient(i, global_model, loaders[i], lr=cfg["lr"],
                        local_epochs=cfg["local_epochs"], device=device)
               for i in range(n)]

    # omega_n: R3T weights by contracted effort, and effort is the amount of
    # contributed data, so we use the client partition sizes.
    omega = np.asarray(sizes, dtype=float)
    omega = omega / omega.sum()

    clip = "median" if arm.endswith("_mc") else "max"
    rows = []
    prev_fgn = None
    cum_bonus = 0.0
    cum_bonus_attacker = 0.0

    for rnd in range(1, cfg["num_rounds"] + 1):
        for c in clients:
            c.set_global_weights(global_model.state_dict())
        local_models = [c.train() for c in clients]

        # ---- unscaled squared update norms (before any attack) ----
        gvec = flatten_params(global_model)
        norms_sq = []
        for m in local_models:
            d = flatten_params(m) - gvec
            norms_sq.append(float((d.norm() ** 2).item()))

        # ---- choose the attacker's scale factor ----
        if arm.startswith("fixed"):
            s = cfg["scale"]
        elif arm.startswith("ramp"):
            s = cfg["scale"] ** (1.0 + cfg["ramp"] * (rnd - 1))
        elif arm.startswith("adaptive"):
            # Solve for the MINIMUM scale that keeps this round classified as
            # a CLP, rather than guessing a ramp rate. With
            #   FGN(t) = a_t * s^2 + H_t,  a_t = omega_0 * ||d_0||^2
            #   H_t    = sum over honest clients
            # the detector fires when FGN(t) >= FGN(t-1) * (1 + tau).
            # So  s^2 >= ( FGN(t-1)*(1+tau) - H_t ) / a_t .
            # Reporting the required s is the result: if it has to be
            # astronomically large, the vulnerability is not practical.
            if prev_fgn is None:
                s = 1.0
            else:
                a_t = float(omega[ATTACKER_IDX] * norms_sq[ATTACKER_IDX])
                H_t = float(sum(omega[i] * norms_sq[i]
                                for i in range(n) if i != ATTACKER_IDX))
                tau = cfg.get("tau", TAU_CLP)
                # Overshoot the threshold by a relative margin. Solving for
                # *exactly* (1 + tau) puts rel_change on the knife edge of
                # the >= test, where double rounding decides the outcome: in
                # the tau=0.01 runs the attacker cleared the threshold in all
                # 39 post-warmup rounds by construction, yet the test failed
                # on 14 to 24 of them per seed, which understated the attack
                # as a seed-dependent effect when it was numerical noise. A
                # real attacker would overshoot; EPS_OVER costs it a 1e-6
                # relative increase in scale.
                need = ((prev_fgn * (1.0 + tau) * (1.0 + EPS_OVER) - H_t)
                        / a_t) if a_t > 0 else 1.0
                s = math.sqrt(need) if need > 1.0 else 1.0
                s = min(s, cfg["max_scale"])   # cap: beyond this it is absurd
        else:
            s = 1.0

        # ---- apply the attack ----
        if s != 1.0:
            with torch.no_grad():
                for p_l, p_g in zip(local_models[ATTACKER_IDX].parameters(),
                                    global_model.parameters()):
                    p_l.data = p_g.data + (p_l.data - p_g.data) * s
            norms_sq[ATTACKER_IDX] *= s * s

        # ---- R3T CLP detection ----
        f = fgn(norms_sq, omega, clip)
        if prev_fgn is None or prev_fgn == 0.0:
            is_clp = True          # round 1 is inside the window by construction
            rel = float("nan")
        else:
            rel = (f - prev_fgn) / abs(prev_fgn)
            is_clp = bool(rel >= cfg.get("tau", TAU_CLP))
        prev_fgn = f

        # ---- bonus schedule ----
        h = h_bonus(rnd, is_clp)
        bonus_n = THETA * h * omega          # per-client bonus this round
        cum_bonus += float(bonus_n.sum())
        cum_bonus_attacker += float(bonus_n[ATTACKER_IDX])

        # ---- aggregate and continue training ----
        # signature is weighted_fedavg(global_model, client_models, weights)
        global_model = weighted_fedavg(global_model, local_models,
                                       omega.tolist())
        acc = accuracy(global_model, val_loader, device)

        rows.append(dict(arm=arm, round=rnd, scale=s, fgn=f, rel_change=rel,
                         is_clp=int(is_clp), h=h, cum_bonus=cum_bonus,
                         cum_bonus_attacker=cum_bonus_attacker, acc=acc))
        rel_show = 0.0 if rel != rel else rel
        print("  [%-8s] r%02d  s=%8.2f  FGN=%10.4g  rel=%8.4f  CLP=%d  "
              "h=%.3f  budget=%8.3f  acc=%.4f"
              % (arm, rnd, s, f, rel_show, is_clp, h, cum_bonus, acc))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="cifar10")
    ap.add_argument("--alpha", type=float, default=0.1)
    ap.add_argument("--rounds", type=int, default=40)
    ap.add_argument("--clients", type=int, default=NUM_CLIENTS)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--scale", type=float, default=2.0,
                    help="base scale factor for the attacker")
    ap.add_argument("--ramp", type=float, default=0.15,
                    help="geometric growth of the exponent per round")
    ap.add_argument("--max-scale", dest="max_scale", type=float, default=1e6,
                    help="cap on the adaptive attacker's scale factor; if the "
                         "attack needs more than this it is not practical")
    ap.add_argument("--tau", type=float, default=TAU_CLP,
                    help="relative-change threshold for CLP detection; "
                         "R3T's own repo ships 0.05")
    ap.add_argument("--out", default="results/clp_attack_verification.csv")
    a = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device:", device)
    print("tau_CLP:", a.tau)

    # build_client_loaders returns 5 values:
    #   client_loaders, val_loader, partitions, full_val_loader, targets
    loaders, val_loader, partitions, full_val_loader, targets = _build_loaders(
        a.dataset, a.alpha, a.clients, LOCAL_BATCH_SIZE)
    sizes = [len(p) for p in partitions]
    print("partition sizes:", sizes)

    cfg = dict(dataset=a.dataset, num_clients=a.clients, num_rounds=a.rounds,
               seed=a.seed, lr=LEARNING_RATE, local_epochs=LOCAL_EPOCHS,
               scale=a.scale, ramp=a.ramp, max_scale=a.max_scale,
               tau=a.tau)

    ARMS = ["clean", "fixed", "ramp", "adaptive", "adaptive_mc"]
    all_rows = []
    for arm in ARMS:
        print("=" * 72)
        print("ARM:", arm)
        t0 = time.time()
        all_rows += run_arm(arm, cfg, loaders, val_loader, sizes, device)
        print("  (%.1f min)" % ((time.time() - t0) / 60.0))

    out_dir = os.path.dirname(a.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    # ---- verdict ----
    print("=" * 72)
    print("SUMMARY")
    print("%-12s %9s %9s %12s %12s %11s %7s"
          % ("arm", "CLP rnds", "last CLP", "total bonus", "attacker sh.",
             "max scale", "acc"))
    base = None
    stat = {}
    for arm in ARMS:
        r = [x for x in all_rows if x["arm"] == arm]
        nclp = sum(x["is_clp"] for x in r)
        clp_rounds = [x["round"] for x in r if x["is_clp"]]
        last = max(clp_rounds) if clp_rounds else 0
        tot = r[-1]["cum_bonus"]
        shr = r[-1]["cum_bonus_attacker"] / tot if tot else 0.0
        smax = max(x["scale"] for x in r)
        stat[arm] = dict(nclp=nclp, last=last, tot=tot, smax=smax,
                         acc=r[-1]["acc"], rows=r)
        if arm == "clean":
            base = (nclp, tot)
        print("%-12s %9d %9d %12.3f %12.4f %11.3g %7.4f"
              % (arm, nclp, last, tot, shr, smax, r[-1]["acc"]))
    print("")

    ad, admc = stat["adaptive"], stat["adaptive_mc"]
    drain = ad["tot"] / base[1] if base[1] else 0.0
    drain_mc = admc["tot"] / base[1] if base[1] else 0.0
    print("CLP rounds:  clean=%d   adaptive=%d   adaptive_mc=%d"
          % (base[0], ad["nclp"], admc["nclp"]))
    print("Budget drain vs clean:  adaptive=%.3fx   adaptive_mc=%.3fx"
          % (drain, drain_mc))
    print("")

    # what the attack COSTS: the scale trajectory the attacker must sustain
    print("Scale factor the adaptive attacker needed (every 5th round):")
    traj = [(x["round"], x["scale"]) for x in ad["rows"]
            if x["round"] % 5 == 0 or x["round"] == 1]
    print("  " + "  ".join("r%d:%.3g" % (r, s) for r, s in traj))
    print("")

    if ad["nclp"] > base[0] and drain > 1.05:
        print("VERDICT: hypothesis SUPPORTED. An adaptive attacker can hold the")
        print("         CLP window open and inflate the bonus budget.")
        if admc["nclp"] < ad["nclp"]:
            print("         Median-clip reduces the extension: the defence")
            print("         carries over to this setting.")
        else:
            print("         WARNING: median-clip did NOT reduce the extension.")
            print("         The defence claim does not carry over as written.")
        if ad["smax"] > 1e3:
            print("")
            print("         CAVEAT: peak scale %.3g. A factor that large is"
                  % ad["smax"])
            print("         trivially caught by any norm sanity check, so the")
            print("         vulnerability may be theoretical, not practical.")
            print("         Report the required scale honestly in the paper.")
    else:
        print("VERDICT: hypothesis NOT SUPPORTED at these settings.")
        print("         The adaptive attacker solves for the minimum scale")
        print("         exactly, so if it still fails the detector is robust")
        print("         here. Check whether the cap (--max-scale) bound it.")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
