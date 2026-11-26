"""
v4 compiled legality checker + exact expected-loss scorer for rank-1 AOD moves.

``fast_validate`` mirrors model/legality.check_move rule for rule (L1-L5,
same clearance geometry, same tone rules); tests/test_v4.py cross-checks it
against the frozen ground-truth checker on random moves (legal and illegal)
and on every v4 plan.  It exists because the anytime planner and the RF
exporter must validate plans inside a millisecond budget; the frozen checker
(Python, ~20 us per move) stays the ground truth for benchmarks.

``fast_score`` returns the same expected_losses / sort_time / filled as
model/v2_eval.v2_analyse for plans of ordinary Moves.
"""
from __future__ import annotations
import math
import numpy as np
import numba as nb

from ..model.fastscore import _flatten

REASONS = {
    0: "ok", 1: "L1: empty row or column set", 2: "L1: tone lists must be strictly increasing",
    3: "L1: tone outside grid", 4: "L2: per-tone displacements not allowed in the uniform (U) move model",
    5: "L2: AOD tones cross or come closer than min_tone_sep_sites", 6: "L2: too many row tones",
    7: "L2: too many column tones", 8: "L3: a tweezer destination leaves the grid",
    9: "L4: move picks no atom", 10: "L1: zero displacement",
    11: "L5: tweezer passes/lands within clearance of a stationary atom",
}


@nb.njit(cache=True)
def _offsets(a, b, clearance):
    """Same set as legality.path_offsets(a, b, clearance)."""
    pad = int(math.ceil(clearance))
    L2 = float(a * a + b * b)
    out = np.empty(((abs(a) + 2 * pad + 1) * (abs(b) + 2 * pad + 1), 2), np.int64)
    k = 0
    for gr in range(min(0, a) - pad, max(0, a) + pad + 1):
        for gc in range(min(0, b) - pad, max(0, b) + pad + 1):
            if gr == 0 and gc == 0:
                continue
            t = (gr * a + gc * b) / L2
            t = min(1.0, max(0.0, t))
            dist = math.hypot(gr - t * a, gc - t * b)
            if dist < clearance - 1e-9 or (gr == a and gc == b):
                out[k, 0] = gr; out[k, 1] = gc; k += 1
    return out[:k]


@nb.njit(cache=True)
def _check_one(occ, R, C, dR, dC, uniform, sep, max_r, max_c, clearance, etc, inR, inC):
    nr, nc = occ.shape
    if R.size == 0 or C.size == 0:
        return 1
    for i in range(1, R.size):
        if R[i] <= R[i - 1]:
            return 2
    for j in range(1, C.size):
        if C[j] <= C[j - 1]:
            return 2
    if R[0] < 0 or R[R.size - 1] >= nr or C[0] < 0 or C[C.size - 1] >= nc:
        return 3
    if uniform:
        for i in range(1, R.size):
            if dR[i] != dR[0]:
                return 4
        for j in range(1, C.size):
            if dC[j] != dC[0]:
                return 4
    for i in range(1, R.size):
        if R[i] - R[i - 1] < sep or (R[i] + dR[i]) - (R[i - 1] + dR[i - 1]) < sep:
            return 5
    for j in range(1, C.size):
        if C[j] - C[j - 1] < sep or (C[j] + dC[j]) - (C[j - 1] + dC[j - 1]) < sep:
            return 5
    if max_r >= 0 and R.size > max_r:
        return 6
    if max_c >= 0 and C.size > max_c:
        return 7
    for i in range(R.size):
        e = R[i] + dR[i]
        if e < 0 or e >= nr:
            return 8
    for j in range(C.size):
        e = C[j] + dC[j]
        if e < 0 or e >= nc:
            return 8
    picked = False
    for i in range(R.size):
        for j in range(C.size):
            if occ[R[i], C[j]]:
                picked = True
    if not picked:
        return 9
    allz = True
    for i in range(R.size):
        if dR[i] != 0:
            allz = False
    for j in range(C.size):
        if dC[j] != 0:
            allz = False
    if allz:
        return 10
    for i in range(R.size):
        inR[R[i]] = True
    for j in range(C.size):
        inC[C[j]] = True
    code = 0
    # L5, grouped by (dR_i, dC_j) pair: offsets computed once per distinct pair
    for i in range(R.size):
        if code:
            break
        for j in range(C.size):
            a = dR[i]; b = dC[j]
            if a == 0 and b == 0:
                continue
            if not etc and not occ[R[i], C[j]]:
                continue
            offs = _offsets(a, b, clearance)
            for k in range(offs.shape[0]):
                rr = R[i] + offs[k, 0]; cc = C[j] + offs[k, 1]
                if 0 <= rr < nr and 0 <= cc < nc and occ[rr, cc] and not (inR[rr] and inC[cc]):
                    code = 11
                    break
            if code:
                break
    for i in range(R.size):
        inR[R[i]] = False
    for j in range(C.size):
        inC[C[j]] = False
    return code


@nb.njit(cache=True)
def _validate_nb(occ, rb, roff, cb, coff, drb, dcb, uniform, sep, max_r, max_c, clearance, etc):
    cur = occ.copy()
    nr, nc = cur.shape
    inR = np.zeros(nr, np.bool_); inC = np.zeros(nc, np.bool_)
    for t in range(roff.size - 1):
        R = rb[roff[t]:roff[t + 1]]; C = cb[coff[t]:coff[t + 1]]
        dR = drb[roff[t]:roff[t + 1]]; dC = dcb[coff[t]:coff[t + 1]]
        code = _check_one(cur, R, C, dR, dC, uniform, sep, max_r, max_c, clearance, etc, inR, inC)
        if code:
            return t, code, cur
        tmp = np.empty((R.size, C.size), np.bool_)
        for i in range(R.size):
            for j in range(C.size):
                tmp[i, j] = cur[R[i], C[j]]
                cur[R[i], C[j]] = False
        for i in range(R.size):
            for j in range(C.size):
                if tmp[i, j]:
                    cur[R[i] + dR[i], C[j] + dC[j]] = True
    return -1, 0, cur


def _cfg_args(cfg):
    return (bool(cfg.uniform_displacement), float(cfg.min_tone_sep_sites),   # audit: no int truncation
            -1 if cfg.max_row_tones is None else int(cfg.max_row_tones),
            -1 if cfg.max_col_tones is None else int(cfg.max_col_tones),
            float(cfg.clearance_sites), bool(cfg.empty_tweezer_clearance))


def fast_validate(occ, moves, cfg, target=None, flat=None):
    """Same return dict as legality.validate_plan."""
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    if not moves:
        return dict(legal=True, first_illegal=None, reason="ok", final=occ.copy(),
                    filled=None if target is None else bool(occ[target].all()))
    flat = flat or _flatten(moves)
    k, code, fin = _validate_nb(occ, *flat, *_cfg_args(cfg))
    if k >= 0:
        return dict(legal=False, first_illegal=int(k), reason=REASONS[int(code)], final=fin, filled=None)
    return dict(legal=True, first_illegal=None, reason="ok", final=fin,
                filled=None if target is None else bool(fin[target].all()))


@nb.njit(cache=True)
def _score_nb(occ, rb, roff, cb, coff, drb, dcb, ln_sh, ln_st, t_fix, spacing, a_max):
    n, m = occ.shape
    ids = -np.ones((n, m), np.int64)
    k = 0
    for r in range(n):
        for c in range(m):
            if occ[r, c]:
                ids[r, c] = k
                k += 1
    logs = np.zeros(k)
    T = 0.0
    nh = 0
    for t in range(roff.size - 1):
        R = rb[roff[t]:roff[t + 1]]; C = cb[coff[t]:coff[t + 1]]
        dR = drb[roff[t]:roff[t + 1]]; dC = dcb[coff[t]:coff[t + 1]]
        mr = 0; mc = 0
        for v in dR:
            mr = max(mr, abs(v))
        for v in dC:
            mc = max(mc, abs(v))
        T += t_fix + 2.0 * math.sqrt(math.hypot(mr, mc) * spacing / a_max)
        tmp = np.empty((R.size, C.size), np.int64)
        for i in range(R.size):
            for j in range(C.size):
                a = ids[R[i], C[j]]
                tmp[i, j] = a
                ids[R[i], C[j]] = -1
                if a >= 0:
                    logs[a] += 2 * ln_sh + math.hypot(dR[i], dC[j]) * ln_st
                    nh += 1
        for i in range(R.size):
            for j in range(C.size):
                if tmp[i, j] >= 0:
                    ids[R[i] + dR[i], C[j] + dC[j]] = tmp[i, j]
    return ids, logs, T, nh


def fast_score(occ, moves, target, cfg, flat=None):
    """expected_losses (v1/v2 definition), sort_time, filled, handoffs, log p_success."""
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    flat = flat or (_flatten(moves) if moves else None)
    if flat is None:
        ids = -np.ones(occ.shape, np.int64); ids[occ] = np.arange(int(occ.sum()))
        logs = np.zeros(int(occ.sum())); T = 0.0; nh = 0
    else:
        ids, logs, T, nh = _score_nb(occ, *flat, math.log(cfg.s_handoff), math.log(cfg.s_transport_per_site),
                                     cfg.t_pick + cfg.t_drop, cfg.spacing, cfg.a_max)
    logs = logs - T / cfg.tau_vacuum
    tid = ids[target]
    filled = bool((tid >= 0).all())
    tid = tid[tid >= 0]
    return dict(expected_losses=float((1 - np.exp(logs)).sum()), sort_time=float(T), filled=filled,
                handoffs=int(nh), log_p_success=float(logs[tid].sum()) if filled else -math.inf,
                n_moves=len(moves), atoms=int(occ.sum()))
