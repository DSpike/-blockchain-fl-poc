"""CFFL (Lyu et al., 2020) payment share, using the AUTHORS' functions compute_reputations_sinh and
compute_reputation_threshold loaded unchanged from third_party/cffl/Federated_Learner.py (official repo).
Adapter only: per round, val_accs = validation accuracy of (global model + client's local update), i.e. of the
client's model after local training from the global model. This matches CFFL's server-side evaluation for
theta_u < 1, V(w_g + top-theta(dw_j)), without top-theta masking or clipping; it is NOT the theta_u = 1 branch,
which scores each participant's persistent own model. Score-only replay on FedAvg trajectories: excluded clients
still enter aggregation and nothing is downloaded by reputation.
alpha is held at 5; the authors' default alpha_decay ramps it to 10, which collapses reputation in every run we
checked, so constant alpha = 5 is the choice more favourable to CFFL.
Payment share in round t = CFFL reputation after the round-t update (0 for clients outside the reputable set R).
CFFL rewards with model downloads proportional to reputation; using reputation as the payment share is our adaptation."""
import ast, os
import numpy as np, torch

_SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "third_party", "cffl", "Federated_Learner.py")
_NS = {"torch": torch}
_tree = ast.parse(open(_SRC, encoding="utf-8").read())
for node in _tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in ("compute_reputations_sinh", "compute_reputation_threshold"):
        exec(compile(ast.Module(body=[node], type_ignores=[]), _SRC, "exec"), _NS)
compute_reputations_sinh = _NS["compute_reputations_sinh"]
compute_reputation_threshold = _NS["compute_reputation_threshold"]

def cffl_payments(S, alpha=5, split="dirichlet", coef=1.0 / 3.0):
    """S['val_acc'][t, i] -> W[t, i]; authors' defaults alpha=5, reputation_fade=1, threshold coef 1/3."""
    T, n = S["val_acc"].shape
    reputations = torch.zeros(n)
    threshold = compute_reputation_threshold(n, split, coef)
    R = list(range(n)); W = np.zeros((T, n))
    for t in range(T):
        val_accs = [float(v) for v in S["val_acc"][t]]
        reputations, threshold, R = compute_reputations_sinh(reputations, threshold, R, val_accs,
                                                             alpha=alpha, reputation_fade=1, split=split,
                                                             reputation_threshold_coef=coef)
        W[t] = reputations.numpy().astype(float)
    return W
