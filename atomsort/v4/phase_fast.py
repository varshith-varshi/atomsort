"""
v4: faster twin of the frozen v1 line-phase kernel (planners/lines_nb._phase)
for the U model.  The output is IDENTICAL move for move (tests/test_v4.py
checks this on random instances); only the bookkeeping is cheaper:

  * per-row ready counts are kept incrementally (best-row scan O(n), not O(n m));
  * for each displacement value only the rows that still hold an atom with
    that displacement are recomputed (D entries are only ever zeroed);
  * rows_valid rejects a row on the cheap O(|C|) tests (wrong pending
    displacement / nothing to pick) before building its O(m) prefix sum.

The P model and non-default tone rules use the frozen kernel unchanged.
"""
from __future__ import annotations
import numpy as np
import numba as nb

from ..model.move import Move
from ..planners.lines_nb import _chain_ready_row, _apply


@nb.njit(cache=True)
def _row_ok2(O, D, r, C, dv, inC, etc, pre):
    m = O.shape[1]
    any_pick = False
    for k in range(C.size):                       # cheap tests first (same result as _row_ok)
        c = C[k]
        if O[r, c]:
            if D[r, c] != dv[k]:
                return False
            any_pick = True
    if not any_pick:
        return False
    pre[0] = 0
    for c in range(m):
        pre[c + 1] = pre[c] + (1 if (O[r, c] and not inC[c]) else 0)
    for k in range(C.size):
        c = C[k]
        d = dv[k]
        if not O[r, c] and not etc:
            continue
        if d > 0:
            cnt = pre[c + d + 1] - pre[c + 1]
        else:
            cnt = pre[c] - pre[c + d]
        if cnt > 0:
            return False
    return True


@nb.njit(cache=True)
def _phase_u(O, D, multi, etc):
    n, m = O.shape
    R_list = []
    C_list = []
    V_list = []
    inC = np.zeros(m, np.bool_)
    ready = np.zeros((n, m), np.bool_)
    rcnt = np.zeros(n, np.int64)
    rowbuf = np.zeros(m, np.bool_)
    wb = np.zeros(m + 2, np.int32)
    has = np.zeros((n, 2 * m + 1), np.bool_)
    act = np.empty(n, np.int64)
    nact = 0
    guard = 0
    while True:
        pend = 0
        cnt = np.zeros(2 * m + 1, np.int64)
        has[:, :] = False
        for r in range(n):
            for c in range(m):
                if O[r, c] and D[r, c] != 0:
                    pend += 1
                    cnt[D[r, c] + m] += 1
                    has[r, D[r, c] + m] = True
        if pend == 0:
            break
        guard += 1
        if guard > 4 * n * m + 10:
            raise RuntimeError("line phase did not terminate")
        n_before = len(R_list)
        order = np.argsort(-cnt, kind="mergesort")
        for oi in range(order.size):
            di = order[oi]
            if cnt[di] == 0:
                break
            delta = di - m
            for i in range(nact):                      # clear previous snapshot
                r = act[i]
                for c in range(m):
                    ready[r, c] = False
                rcnt[r] = 0
            nact = 0
            for r in range(n):
                if not has[r, di]:
                    continue
                _chain_ready_row(O, D, r, delta, rowbuf, wb)
                k = 0
                for c in range(m):
                    ready[r, c] = rowbuf[c]
                    if rowbuf[c]:
                        k += 1
                rcnt[r] = k
                act[nact] = r; nact += 1
            while True:
                best_r, best_n = -1, 0
                for r in range(n):
                    if rcnt[r] > best_n:
                        best_n, best_r = rcnt[r], r
                if best_r < 0:
                    break
                seed = best_r
                C = np.empty(best_n, np.int64)
                k = 0
                for c in range(m):
                    if ready[seed, c]:
                        C[k] = c
                        k += 1
                dv = np.full(best_n, delta, np.int64)
                inC[:] = False
                for c in C:
                    inC[c] = True
                if not _row_ok2(O, D, seed, C, dv, inC, etc, wb):
                    for c in range(m):
                        ready[seed, c] = False
                    rcnt[seed] = 0
                    continue
                if multi:
                    Rm = np.zeros(n, np.bool_)
                    for r in range(n):
                        Rm[r] = (r == seed) or _row_ok2(O, D, r, C, dv, inC, etc, wb)
                    inC2 = np.zeros(m, np.bool_)
                    n2c = 0
                    for r in range(n):
                        if Rm[r] and rcnt[r] > 0:
                            for c in range(m):
                                if ready[r, c] and not inC2[c]:
                                    inC2[c] = True
                                    n2c += 1
                    score1 = 0
                    for r in range(n):
                        if Rm[r]:
                            for c in C:
                                if O[r, c]:
                                    score1 += 1
                    if n2c > C.size:
                        C2 = np.empty(n2c, np.int64)
                        k = 0
                        for c in range(m):
                            if inC2[c]:
                                C2[k] = c
                                k += 1
                        dv2 = np.full(n2c, delta, np.int64)
                        Rm2 = np.zeros(n, np.bool_)
                        score2 = 0
                        for r in range(n):
                            if _row_ok2(O, D, r, C2, dv2, inC2, etc, wb):
                                Rm2[r] = True
                                for c in C2:
                                    if O[r, c]:
                                        score2 += 1
                        if score2 > score1:
                            Rm = Rm2
                            C = C2
                            dv = dv2
                    R = np.flatnonzero(Rm)
                else:
                    R = np.array([seed], np.int64)
                _apply(O, D, R, C, dv)
                for r in R:
                    for c in C:
                        if ready[r, c]:
                            ready[r, c] = False
                            rcnt[r] -= 1
                R_list.append(R.astype(np.int32))
                C_list.append(C.astype(np.int32))
                V_list.append(dv.astype(np.int32))
            if (not multi) and len(R_list) > n_before:
                break
        if len(R_list) == n_before:
            raise RuntimeError("line phase stuck")
    return R_list, C_list, V_list


def execute_line_phase_v4(occ, D, cfg, axis=0, multi=True, tag=""):
    """Same contract as planners.lines.execute_line_phase (fast path only)."""
    from ..planners import lines
    if (not cfg.uniform_displacement) or lines._needs_col_filter(cfg) or cfg.max_row_tones is not None \
            or lines.clearance_bad(cfg):
        return lines.execute_line_phase(occ, D, cfg, axis=axis, multi=multi, tag=tag)
    O = np.ascontiguousarray(occ.T if axis else occ, dtype=np.bool_).copy()
    Dm = np.ascontiguousarray((D.T if axis else D), dtype=np.int64) * O
    R_, C_, V_ = _phase_u(O, Dm, multi, cfg.empty_tweezer_clearance)
    moves = []
    for R, C, V in zip(R_, C_, V_):
        Rt, Ct, Vt = tuple(R.tolist()), tuple(C.tolist()), tuple(V.tolist())
        Zr = (0,) * len(Rt)
        moves.append(Move.fast(Ct, Rt, Vt, Zr, tag) if axis else Move.fast(Rt, Ct, Zr, Vt, tag))
    return moves, (O.T.copy() if axis else O)
