"""Loss model and exact (analytic) plan analysis.

Every atom carried by a move survives with probability
    s_move(d) = s_handoff (pick)  *  s_transport_per_site ** d  *  s_handoff (drop)
and EVERY atom in the array (moving or not) survives the elapsed time t
with probability exp(-t / tau_vacuum).

Loss events are independent between atoms, and (legality monotonicity, see
legality.py) a lost atom never makes a later move illegal.  Therefore the
probability that a plan ends with the target completely filled is EXACTLY
    P_success = prod_{atoms i that end in the target} S_i,
where S_i is the product of all survival factors atom i experiences.
"""
from __future__ import annotations
import math
import numpy as np

from ..config import Config, DEFAULT
from .move import Move, Plan
from .legality import apply_move
from .timing import move_time


def move_survival(mv: Move, cfg: Config = DEFAULT, dist_sites: float | None = None) -> float:
    """Survival of ONE carried atom; per-tone moves give each tweezer its own distance."""
    d = mv.dist_sites if dist_sites is None else dist_sites
    return cfg.s_handoff ** 2 * cfg.s_transport_per_site ** d


def analyse_plan(occ: np.ndarray, plan, target: np.ndarray, cfg: Config = DEFAULT,
                 time_model=None, check: bool = True) -> dict:
    """Deterministic replay + analytic loss accounting.

    Returns a dict with: legal, filled (noiseless), n_moves, sort_time,
    n_handoffs (atom pick-ups), atom_distance (sum over atoms of sites
    travelled), expected_losses, p_success (no feedback), moves_per_atom_max.
    """
    moves = plan.moves if isinstance(plan, Plan) else plan
    ids = np.full(occ.shape, -1, int)
    ids[occ] = np.arange(int(occ.sum()))
    n = int(occ.sum())
    log_s = np.zeros(n)          # log survival from handling
    moves_per_atom = np.zeros(n, int)
    dist_per_atom = np.zeros(n)
    cur = occ.copy()
    T = 0.0
    for mv in moves:
        R = np.asarray(mv.rows); C = np.asarray(mv.cols)
        who = ids[np.ix_(R, C)]
        dd = mv.tweezer_dists()
        sel = who >= 0
        who, dd = who[sel], dd[sel]
        log_s[who] += 2 * math.log(cfg.s_handoff) + dd * math.log(cfg.s_transport_per_site)
        moves_per_atom[who] += 1
        dist_per_atom[who] += dd
        T += move_time(mv, cfg, time_model)
        cur, ids = apply_move(cur, mv, cfg, check=check, ids=ids)
    log_s += -T / cfg.tau_vacuum            # vacuum loss over the sorting window
    S = np.exp(log_s)
    filled = bool(np.all(cur[target]))
    in_target = ids[target]
    in_target = in_target[in_target >= 0]
    p_succ = float(np.exp(log_s[in_target].sum())) if filled else 0.0
    return dict(
        legal=True, filled=filled, n_moves=len(moves), sort_time=T,
        n_handoffs=int(moves_per_atom.sum()), atoms_moved=int((moves_per_atom > 0).sum()),
        moves_per_atom_max=int(moves_per_atom.max()) if n else 0,
        atom_distance=float(dist_per_atom.sum()),
        expected_losses=float((1 - S).sum()),
        expected_losses_in_target=float((1 - S[in_target]).sum()),
        p_success=p_succ, final=cur,
        target_handoffs=int(moves_per_atom[in_target].sum()),
        unfilled=int((~cur & target).sum()),
    )
