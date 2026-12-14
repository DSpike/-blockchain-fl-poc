import csv, numpy as np
b = r"C:\Users\Dspike\Documents\PhD\blockchain-fl-poc\results\partition_seeds"
def jain(x): return x.sum()**2/(len(x)*(x**2).sum())
def best(g, gt, lo, hi, a=0.7, be=0.3):
    L = (a*lo+be*g)/gt; H = (a*hi+be*g)/gt
    return max(jain(np.clip(c, L, H)) for c in np.geomspace(max(L.min(), H.max()*1e-6), H.max(), 4000))
def medclip(g): m = np.median(g); return np.minimum(g, m)/m
for ds, tag, chance in (("cifar10","",0.10),("fashionmnist","_fashionmnist",0.10)):
    for s in (42,123,456):
        gt = np.loadtxt(b+r"\gt%s_alpha01_seed%d.csv"%(tag,s), delimiter=",", skiprows=1)[:,0]
        rows = [r for r in csv.reader(open(b+r"\stability%s_alpha01_seed%d.csv"%(tag,s))) if r[0]=="grad_norm"]
        G = np.array([[float(x) for x in r[2:]] for r in rows])
        comp = list(csv.DictReader(open(b+r"\comparison%s_alpha01_seed%d.csv"%(tag,s))))
        ours = np.mean([float(r["ours_fairness"]) for r in comp]); pocl = np.mean([float(r["valscore_fairness"]) for r in comp])
        accmax = max(float(r["ours_acc"]) for r in comp)
        ceil = jain(1/gt); gm = G.mean(0)
        rk = lambda x: np.argsort(np.argsort(x)); rho = np.corrcoef(rk(gm), rk(gt))[0,1]
        f = lambda fn: np.mean([fn(g) for g in G])
        print("\n%s seed %d | ceiling %.3f | gt max/min %.1fx | gradnorm max/min %.1fx | Spearman(gradnorm,gt) %+.2f" % (ds, s, ceil, gt.max()/gt.min(), gm.max()/gm.min(), rho))
        print("   measured: FairPoC %.3f  PoCL %.3f" % (ours, pocl))
        print("   reward ~ GradNorm only (max-norm) %.3f | (median-clip) %.3f" % (f(lambda g: jain(g/gt)), f(lambda g: jain(medclip(g)/gt))))
        print("   BEST CASE over any ValAcc in [chance, %.2f]:  as defined %.3f | median-clip %.3f" % (accmax, f(lambda g: best(g,gt,chance,accmax)), f(lambda g: best(medclip(g),gt,chance,accmax))))
        print("   BEST CASE baseline-subtracted ValAcc in [0, %.2f]: 0.7/0.3 %.3f | ValAcc only %.3f" % (accmax-chance, f(lambda g: best(g,gt,0,accmax-chance)), f(lambda g: best(g,gt,0,accmax-chance,1.0,0.0))))
        print("   required reward ratio for smallest-gt client vs mean: %.3f ; its GradNorm alone gives score floor %.3f of max possible score" % (gt.min()/gt.mean(), 0.3*gm[gt.argmin()]/(0.7*accmax+0.3)))
