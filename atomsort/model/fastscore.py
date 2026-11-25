"""
Fast exact plan scoring (numba) used by lr1 at run time.  NOTE: uses the
default bang-bang time model (timing.BangBangTime); a custom time model is not
seen by lr1's internal plan selection (it is by the benchmark's analysis).
Computes the same p_success / sort_time / handoff numbers as
loss.analyse_plan (test_fastscore checks equality) but without the
legality re-check and without Python-level per-move work.
"""
from __future__ import annotations
import math
import numpy as np

try:
    import numba as nb
    HAVE_NUMBA = True
except Exception:  # pragma: no cover
    HAVE_NUMBA = False


def _flatten(moves):
    k = len(moves)
    roff = np.zeros(k + 1, np.int64); coff = np.zeros(k + 1, np.int64)
    for i, m in enumerate(moves):
        roff[i + 1] = roff[i] + len(m.rows)
        coff[i + 1] = coff[i] + len(m.cols)
    rb = np.fromiter((r for m in moves for r in m.rows), np.int64, roff[-1])
    cb = np.fromiter((c for m in moves for c in m.cols), np.int64, coff[-1])
    drb = np.fromiter((r for m in moves for r in m.dr), np.int64, roff[-1])
    dcb = np.fromiter((c for m in moves for c in m.dc), np.int64, coff[-1])
    return rb, roff, cb, coff, drb, dcb


if HAVE_NUMBA:
    @nb.njit(cache=True)
    def _core(occ, rb, roff, cb, coff, drb, dcb, ln_sh, ln_st):
        n, m = occ.shape
        ids = -np.ones((n, m), np.int64)
        k = 0
        for r in range(n):
            for c in range(m):
                if occ[r, c]:
                    ids[r, c] = k
                    k += 1
        logs = np.zeros(k)
        nmv = np.zeros(k, np.int64)
        dmax = np.zeros(roff.size - 1)
        for t in range(roff.size - 1):
            R = rb[roff[t]:roff[t + 1]]; C = cb[coff[t]:coff[t + 1]]
            dR = drb[roff[t]:roff[t + 1]]; dC = dcb[coff[t]:coff[t + 1]]
            mr = 0; mc = 0
            for v in dR:
                mr = max(mr, abs(v))
            for v in dC:
                mc = max(mc, abs(v))
            dmax[t] = math.hypot(mr, mc)
            tmp = np.empty((R.size, C.size), np.int64)
            for i in range(R.size):
                for j in range(C.size):
                    a = ids[R[i], C[j]]
                    tmp[i, j] = a
                    ids[R[i], C[j]] = -1
                    if a >= 0:
                        logs[a] += 2 * ln_sh + math.hypot(dR[i], dC[j]) * ln_st
                        nmv[a] += 1
            for i in range(R.size):
                for j in range(C.size):
                    if tmp[i, j] >= 0:
                        ids[R[i] + dR[i], C[j] + dC[j]] = tmp[i, j]
        return ids, logs, nmv, dmax


def score_plan(occ, plan, target, cfg):
    """dict(filled, p_success, log_p_success, sort_time, target_handoffs, handoffs)."""
    moves = plan.moves if hasattr(plan, "moves") else plan
    if not HAVE_NUMBA:
        from .loss import analyse_plan
        a = analyse_plan(occ, moves, target, cfg, check=False)
        return dict(filled=a["filled"], p_success=a["p_success"],
                    log_p_success=math.log(a["p_success"]) if a["p_success"] > 0 else -math.inf,
                    sort_time=a["sort_time"], target_handoffs=a["target_handoffs"], handoffs=a["n_handoffs"])
    if moves:
        ids, logs, nmv, dmax = _core(occ.astype(np.bool_), *_flatten(moves),
                                     math.log(cfg.s_handoff), math.log(cfg.s_transport_per_site))
    else:
        ids = -np.ones(occ.shape, np.int64); ids[occ] = np.arange(int(occ.sum()))
        logs = np.zeros(int(occ.sum())); nmv = np.zeros(int(occ.sum()), np.int64); dmax = np.zeros(0)
    T = float(np.sum(cfg.t_pick + cfg.t_drop + 2 * np.sqrt(dmax * cfg.spacing / cfg.a_max)))
    tid = ids[target]
    filled = bool((tid >= 0).all())
    tid = tid[tid >= 0]
    lp = float(logs[tid].sum() - tid.size * T / cfg.tau_vacuum) if filled else -math.inf
    return dict(filled=filled, p_success=math.exp(lp) if filled else 0.0, log_p_success=lp, sort_time=T,
                target_handoffs=int(nmv[tid].sum()), handoffs=int(nmv.sum()))
