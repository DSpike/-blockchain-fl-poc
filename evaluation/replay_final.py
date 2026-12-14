"""Final replay protocol for the TNSE paper (one place, imported by the scorers and figures).
FairPoC: s = 0.7 ValAcc + 0.3 min(norm, med)/med; zero-update rule (norm < 0.01 med -> slashed, any round);
threshold rule (share < 0.3/n) from round 2 (one-round warm-up); pays every non-blacklisted client by score.
FairPoC-max: same with max-normalised GradNorm.
PoCL: score = ValAcc; its own threshold rule from round 1; variant 'filter' also pays 0 to clients
outside its 2-sigma filter in that round (as our live `valscore` runs do), variant 'nofilter' does not."""
import csv, numpy as np

def read(path):
    R = list(csv.DictReader(open(path)))
    T = max(int(r["round"]) for r in R); n = max(int(r["client"]) for r in R) + 1
    keys = ["val_acc", "grad_norm", "raw_norm"] + [k for k in ("cos_mean", "fltrust", "krum_keep") if k in R[0]]
    S = {k: np.zeros((T, n)) for k in keys}; A = None
    for r in R:
        t, i = int(r["round"]) - 1, int(r["client"])
        for k in S: S[k][t, i] = float(r[k])
        if r["is_attacker"] == "1": A = i
    return S, A

def scores(S, rule):
    if rule.startswith("PoCL"): return S["val_acc"]
    if rule == "FairPoC-max": return 0.7 * S["val_acc"] + 0.3 * S["grad_norm"]
    med = np.median(S["raw_norm"], 1, keepdims=True) + 1e-9
    return 0.7 * S["val_acc"] + 0.3 * np.minimum(S["raw_norm"], med) / med

def payments(S, rule):
    """weights W[t, i] (sum 1 per round) and the round each client is blacklisted (0 = never)."""
    raw = scores(S, rule); T, n = raw.shape
    bl = np.zeros(n, bool); when = np.zeros(n, int); W = np.zeros((T, n))
    fairpoc = rule.startswith("FairPoC")
    for t in range(T):
        r = raw[t]; s = r / (r.sum() + 1e-12)
        new = np.zeros(n, bool)
        if fairpoc:
            med = np.median(S["raw_norm"][t])
            new |= S["raw_norm"][t] < 0.01 * med
            if t >= 1: new |= s < 0.3 / n
        else:
            new |= s < 0.3 / n
        new &= ~bl; when[new] = t + 1; bl |= new
        paid = ~bl
        if rule == "PoCL-filter": paid &= r >= r.mean() - 2 * r.std()
        if not paid.any(): paid = ~bl
        w = r * paid; W[t] = w / (w.sum() + 1e-12)
    return W, when

def flare_payments(S, c=0.01):
    """FLARE (Chai et al., Sensors 2026), Eqs. (6)-(8): S_i = ||update||^2 (the paper uses the gradient norm; the common
    scale cancels in S/theta), phi = ln(1 + S_i/theta), w_i = phi * R_rsc with R_rsc = 1 (oracle resource score, not
    simulated by the paper), share w_i / sum_{j in C'} w_j over C' = {S_j >= theta} (non-strict, as the zk proof).
    theta is "automatically adjusted" in the paper with no rule given; it is a public input fixed before clients submit,
    so here theta_t = c * median_j S_j^(t-1) (same-round median in round 1), c reported with sensitivity.
    Simplifications (stated in the paper): every client is in the committee every round, and the reputation threshold
    tau_min that excludes low-reputation clients from the candidate pool (Sec. 5.4) is not applied.
    If no client passes, the round's pool is not paid out (all zeros)."""
    sq = S["raw_norm"] ** 2; T, n = sq.shape; W = np.zeros((T, n))
    for t in range(T):
        theta = c * np.median(sq[t - 1] if t > 0 else sq[t])
        valid = sq[t] >= theta if theta > 0 else sq[t] > 0
        w = np.where(valid, np.log1p(sq[t] / max(theta, 1e-300)), 0.0)
        if w.sum() > 0: W[t] = w / w.sum()
    return W


def aggregator_payments(S, name):
    """Payment share = the aggregation weight each defence assigns, exactly as simulation/run_comparison.py does:
    BLADE-FL ("cosinefilter"): equal weight among clients with cos-to-mean >= mean - 2 std, 0 otherwise;
    FLTrust: ReLU-cosine trust scores to a server-trained update, normalised (fl.contribution.fltrust_scores);
    Multi-Krum: equal weight among the n - f selected clients (f = 2). No slashing in any of them.
    Requires a signals_v2 log (columns cos_mean, fltrust, krum_keep)."""
    T, n = S["val_acc"].shape; W = np.zeros((T, n))
    for t in range(T):
        if name == "BLADE-FL":
            c = S["cos_mean"][t]; w = (c >= c.mean() - 2.0 * c.std()).astype(float)
        elif name == "FLTrust":
            w = S["fltrust"][t].copy()
            if w.sum() <= 1e-6: w = np.ones(n)
        elif name == "Krum":
            w = S["krum_keep"][t].copy()
        else:
            raise ValueError(name)
        W[t] = w / w.sum()
    return W
