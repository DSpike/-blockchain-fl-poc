"""Reward rules evaluated offline on logged per-client signals.

Every rule maps the signals of one training run to a (rounds x clients) array
of non-negative reward weights. Rules never see the ground truth. Clients that
are inactive in a round (filtered or blacklisted by the deployed rule) get
zero from every rule, so all rules are compared on the same trajectory.

Signals, each of shape (T, n):
    val_acc    validation accuracy of the client's local model
    grad_norm  update norm, max-normalised within the round
    loo        leave-one-out gain: Acc(all) - Acc(all but i), uniform average
    active     bool, client took part in aggregation this round
"""
import numpy as np

EMA_RHO = 0.8


def _ema(x, rho=EMA_RHO):
    out = np.zeros_like(x, dtype=float)
    acc = np.zeros(x.shape[1])
    for t in range(x.shape[0]):
        acc = x[t] if t == 0 else rho * acc + (1.0 - rho) * x[t]
        out[t] = acc
    return out


def legacy(sig, n_classes, alpha=0.7, beta=0.3):
    """Deployed FairPoC score: additive blend."""
    return alpha * sig["val_acc"] + beta * sig["grad_norm"]


def valacc(sig, n_classes):
    """Validation accuracy only (the PoCL reward basis)."""
    return sig["val_acc"].copy()


def gain(sig, n_classes):
    """Validation accuracy above chance: a model that learned nothing gets 0."""
    return np.maximum(sig["val_acc"] - 1.0 / n_classes, 0.0)


def prod(sig, n_classes):
    """Chance-adjusted accuracy times update norm: no additive floor."""
    return gain(sig, n_classes) * sig["grad_norm"]


def loo(sig, n_classes):
    """Smoothed leave-one-out gain, clipped at zero after smoothing."""
    return np.maximum(_ema(sig["loo"]), 0.0)


def shares(sig, n_classes, alpha=0.7, beta=0.3):
    """Frozen candidate (notes/fixes_plan_2026_12_09.md): chance-adjusted
    accuracy and update norm are each normalised to shares over the active
    clients of the round, then blended with the paper's weights."""
    act = sig["active"]
    g = gain(sig, n_classes) * act
    m = sig["grad_norm"] * act
    sh = lambda x: x / (x.sum(1, keepdims=True) + 1e-12)
    return alpha * sh(g) + beta * sh(m)


def coverage(sig, n_classes):
    """Label-coverage signal: normalised Shannon entropy of the local model's
    predicted-class histogram on the validation set, in [0, 1]."""
    p = sig["pred_hist"]
    h = -(p * np.log(np.where(p > 0, p, 1.0))).sum(-1)
    return h / np.log(n_classes)


def _sh(x, act):
    x = x * act
    return x / (x.sum(1, keepdims=True) + 1e-12)


def cov(sig, n_classes):
    return coverage(sig, n_classes)


def cov_mirror(sig, n_classes, gamma=0.5):
    """Mirror of the ground-truth definition gamma*volume + (1-gamma)*entropy,
    with update-norm share standing in for volume and coverage for entropy."""
    return gamma * _sh(sig["grad_norm"], sig["active"])         + (1 - gamma) * coverage(sig, n_classes)


def cov_shares(sig, n_classes):
    a = sig["active"]
    return 0.5 * _sh(coverage(sig, n_classes), a) + 0.5 * _sh(sig["grad_norm"], a)


def cov_prod(sig, n_classes):
    return coverage(sig, n_classes) * sig["grad_norm"]


def cov_three(sig, n_classes):
    a = sig["active"]
    return (_sh(coverage(sig, n_classes), a) + _sh(gain(sig, n_classes), a)
            + _sh(sig["grad_norm"], a)) / 3.0


NEEDS_PROFILE = ("cov", "cov_mirror", "cov_shares", "cov_prod", "cov_three")

RULES = {"cov": cov, "cov_mirror": cov_mirror, "cov_shares": cov_shares,
         "cov_prod": cov_prod, "cov_three": cov_three,
         "legacy": legacy, "shares": shares, "valacc": valacc, "gain": gain,
         "prod": prod, "loo": loo}


def rewards(rule, sig, n_classes):
    """Per-round reward shares, each row summing to 1 over active clients."""
    raw = RULES[rule](sig, n_classes) * sig["active"]
    out = np.zeros_like(raw, dtype=float)
    for t in range(raw.shape[0]):
        s = raw[t].sum()
        if s > 1e-12:
            out[t] = raw[t] / s
        else:                       # nothing to tell clients apart: equal split
            k = sig["active"][t].sum()
            out[t] = sig["active"][t] / max(k, 1)
    return out
