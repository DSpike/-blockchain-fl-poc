"""Fill in PoCL (valscore) at n=50 for seeds 123 and 456 so the n=50
comparison carries the same 3-seed spread as every other number in the
paper. Seed 42 is already in results/scale50/wide_seed42.csv.

One method per invocation keeps each cell near 1.2 h. Existing outputs are
never overwritten: a cell whose CSV already exists is skipped.
"""
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "results", "scale50")
os.makedirs(OUT, exist_ok=True)

for seed in (123, 456):
    csv = os.path.join(OUT, "pocl_seed%d.csv" % seed)
    log = os.path.join(OUT, "pocl_seed%d.log" % seed)
    if os.path.exists(csv):
        print("SKIP seed %d (exists)" % seed, flush=True)
        continue
    print("===== pocl seed %d  %s" % (seed, time.strftime("%H:%M:%S")), flush=True)
    with open(log, "w") as lf:
        rc = subprocess.call(
            [sys.executable, "-u", os.path.join(HERE, "simulation", "run_scale.py"),
             "--clients", "50", "--alpha", "0.1", "--seed", str(seed),
             "--methods", "valscore", "--workers", "0", "--out", csv],
            cwd=HERE, stdout=lf, stderr=subprocess.STDOUT)
    if rc == 0 and os.path.exists(csv):
        n = sum(1 for l in open(csv) if l.strip())
        if n == 2:
            print("---- OK seed %d" % seed, flush=True)
            print(open(csv).read().strip(), flush=True)
            continue
        print("---- BAD SCHEMA seed %d (%d lines)" % (seed, n), flush=True)
    else:
        print("---- FAILED seed %d (exit %s)" % (seed, rc), flush=True)
        print("".join(open(log).readlines()[-12:]), flush=True)
    if os.path.exists(csv):
        os.rename(csv, csv + ".failed")
print("POCL SEEDS DONE", flush=True)
