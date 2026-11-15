"""
Mo1: aggregate the CLP-detector experiment over seeds.

Section VI-E was single-seed while the main results used three, which is
the reverse of the rigour a reviewer expects: the paper's strongest claim
was its least replicated. This script reads one
clp_attack_verification*.csv per seed and reports mean +/- std for each
arm, plus the noise-floor statistics that the section now leads with.

Round 1 is classified critical by construction in every arm (prev_fgn is
undefined), so CLP-round counts here exclude it and are reported as
post-warmup detections. The paper's Table IV counts include it; the
caption says so.

    python evaluation/aggregate_clp_seeds.py
    python evaluation/aggregate_clp_seeds.py --glob "results/clp_attack_verification*.csv"
"""

import argparse, csv, glob, os, re
import numpy as np

TAU_DEFAULT = 0.01   # this script's historical default; pass --tau 0.05
                     # for R3T's shipped threshold (see verify_clp_attack.py)
WARMUP = 10          # the noise-floor window starts after this round
ARMS = ["clean", "fixed", "ramp", "adaptive", "adaptive_mc"]


def seed_of(path):
    m = re.search(r"seed(\d+)", os.path.basename(path))
    return int(m.group(1)) if m else 42


def load(path):
    rows = list(csv.DictReader(open(path)))
    out = {}
    for r in rows:
        out.setdefault(r["arm"], []).append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default="results/clp_attack_verification*.csv")
    ap.add_argument("--out", default="results/clp_multiseed_summary.csv")
    ap.add_argument("--tau", type=float, default=TAU_DEFAULT,
                    help="CLP relative-change threshold the runs used")
    args = ap.parse_args()
    TAU = args.tau

    files = sorted(glob.glob(args.glob))
    files = [f for f in files if "summary" not in f]
    if not files:
        raise SystemExit("no files match " + args.glob)
    print("seeds found: " + ", ".join(str(seed_of(f)) for f in files))

    # arm -> metric -> list over seeds
    agg = {a: {k: [] for k in ("nclp", "drain", "smax", "acc")} for a in ARMS}
    noise = {k: [] for k in ("sd", "lo", "hi", "n_exceed", "n_up", "n_post")}

    for path in files:
        d = load(path)
        if "clean" not in d:
            print("  %s has no clean arm, skipping" % os.path.basename(path))
            continue
        clean_bonus = float(d["clean"][-1]["cum_bonus"])

        for arm in ARMS:
            if arm not in d:
                continue
            r = d[arm]
            # exclude the round-1 bootstrap detection
            nclp = sum(1 for x in r
                       if x["is_clp"] == "1" and int(x["round"]) > 1)
            agg[arm]["nclp"].append(nclp)
            agg[arm]["drain"].append(float(r[-1]["cum_bonus"]) / clean_bonus)
            agg[arm]["smax"].append(max(float(x["scale"]) for x in r))
            agg[arm]["acc"].append(float(r[-1]["acc"]) * 100)

        # noise floor, attack-free arm only
        post = [x for x in d["clean"] if int(x["round"]) > WARMUP]
        rc = np.array([float(x["rel_change"]) for x in post])
        rc = rc[~np.isnan(rc)]
        noise["sd"].append(rc.std(ddof=0))
        noise["lo"].append(rc.min())
        noise["hi"].append(rc.max())
        noise["n_exceed"].append(int((np.abs(rc) >= TAU).sum()))
        noise["n_up"].append(int((rc >= TAU).sum()))
        noise["n_post"].append(len(rc))

    def ms(v):
        a = np.array(v, dtype=float)
        return a.mean(), a.std(ddof=0)

    print("\nPost-warmup CLP rounds / drain / peak scale / accuracy "
          "(mean +/- std over %d seeds)" % len(files))
    print("  %-14s %13s %15s %13s %14s" %
          ("arm", "CLP rnds", "drain", "peak scale", "acc (%)"))
    rows = []
    for arm in ARMS:
        if not agg[arm]["nclp"]:
            continue
        n_m, n_s = ms(agg[arm]["nclp"])
        d_m, d_s = ms(agg[arm]["drain"])
        s_m, s_s = ms(agg[arm]["smax"])
        a_m, a_s = ms(agg[arm]["acc"])
        print("  %-14s %6.1f+-%-5.1f %6.3f+-%-6.3f %6.1f+-%-6.1f %6.2f+-%-6.2f"
              % (arm, n_m, n_s, d_m, d_s, s_m, s_s, a_m, a_s))
        rows.append([arm, len(files), n_m, n_s, d_m, d_s, s_m, s_s, a_m, a_s])

    sd_m, sd_s = ms(noise["sd"])
    print("\nNoise floor in the attack-free arm (rounds > %d):" % WARMUP)
    print("  sd of relative change : %.5f +/- %.5f  (tau = %.3f, "
          "i.e. tau = %.2f sd)" % (sd_m, sd_s, TAU, TAU / sd_m))
    print("  range                 : [%.4f, %.4f] to [%.4f, %.4f] across seeds"
          % (min(noise["lo"]), max(noise["lo"]),
             min(noise["hi"]), max(noise["hi"])))
    print("  |rel change| >= tau   : %.1f +/- %.1f of %d post-warmup rounds"
          % (ms(noise["n_exceed"])[0], ms(noise["n_exceed"])[1],
             int(np.mean(noise["n_post"]))))
    print("  upward crossings      : %.1f +/- %.1f  (false critical rounds "
          "with no adversary)" % (ms(noise["n_up"])[0], ms(noise["n_up"])[1]))

    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "n_seeds", "nclp_mean", "nclp_std",
                    "drain_mean", "drain_std", "peak_scale_mean",
                    "peak_scale_std", "acc_mean", "acc_std"])
        w.writerows(rows)
        w.writerow([])
        w.writerow(["noise_sd_mean", "noise_sd_std", "tau", "tau_in_sd",
                    "n_exceed_mean", "n_up_mean", "n_post_rounds"])
        w.writerow([sd_m, sd_s, TAU, TAU / sd_m,
                    ms(noise["n_exceed"])[0], ms(noise["n_up"])[0],
                    int(np.mean(noise["n_post"]))])
    print("\nwrote " + args.out)


if __name__ == "__main__":
    main()
