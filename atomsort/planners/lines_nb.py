"""
Compiled (numba) fast path for ``lines.execute_line_phase``.

Same algorithm as the readable numpy reference in lines.py -- read that one
first.  Used automatically when numba is installed and the configuration
has default tone rules (min_tone_sep_sites == 1, no tone budgets);
otherwise lines.py's pure-numpy version runs.  tests/test_fastpath.py
checks that both produce identical plans.

Horizontal phase only (callers transpose for vertical phases).
Moves are returned as flat buffers: for move k,
rows = rbuf[roff[k]:roff[k+1]], cols = cbuf[coff[k]:coff[k+1]], per-column
displacement dvbuf[coff[k]:coff[k+1]].
"""
from __future__ import annotations
import numpy as np

try:
    import numba as nb
    HAVE_NUMBA = True
except Exception:          # pragma: no cover
    HAVE_NUMBA = False


if HAVE_NUMBA:
    @nb.njit(cache=True)
    def line_map_nb(xs, S, n, w_move, max_tries):
        """Compiled twin of lines.line_map_py (same tie-breaking)."""
        k, m = xs.size, S.size
        y = xs.copy()
        if m == 0:
            return y
        W = k - m + 1
        cost = np.empty(W)
        for w in range(W):
            c = 0.0
            for j in range(m):
                d = abs(xs[w + j] - S[j])
                c += d + (w_move if d > 0 else 0.0)
            cost[w] = c
        order = np.argsort(cost, kind="mergesort")
        best_c = np.inf
        best = np.empty(0, np.int64)
        for t in range(min(max_tries, W)):
            w = order[t]
            yy = np.empty(k, np.int64)
            for j in range(m):
                yy[w + j] = S[j]
            ok = True
            lim = S[0] - 1
            for i in range(w - 1, -1, -1):
                yy[i] = min(xs[i], lim)
                lim = yy[i] - 1
            if w > 0 and yy[0] < 0:
                ok = False
            lim = S[m - 1] + 1
            for i in range(w + m, k):
                yy[i] = max(xs[i], lim)
                lim = yy[i] + 1
            if w + m < k and yy[k - 1] > n - 1:
                ok = False
            if not ok:
                continue
            c = 0.0
            for i in range(k):
                d = abs(yy[i] - xs[i])
                c += d + (w_move if d > 0 else 0.0)
            if c < best_c:
                best_c = c
                best = yy
        if best.size == 0:
            out = np.empty(max(k, 1), np.int64)
            out[0] = -(10 ** 9)
            return out
        return best

    @nb.njit(cache=True)
    def _chain_ready_row(O, D, r, delta, out, suf):
        """out[c] = atom (r,c) with D == delta can move now (chain-aware)."""
        m = O.shape[1]
        suf[:] = 0
        if delta > 0:
            for c in range(m - 1, -1, -1):
                rdy = False
                if O[r, c] and D[r, c] == delta:
                    hi = c + delta
                    if hi < m:
                        rdy = (suf[c + 1] - suf[hi + 1]) == 0
                out[c] = rdy
                bad = 1 if (O[r, c] and not rdy) else 0
                suf[c] = suf[c + 1] + bad
        else:
            pre = suf                                  # pre[c+1] = #bad in [0, c]
            for c in range(m):
                rdy = False
                if O[r, c] and D[r, c] == delta:
                    lo = c + delta
                    if lo >= 0:
                        rdy = (pre[c] - pre[lo]) == 0
                out[c] = rdy
                bad = 1 if (O[r, c] and not rdy) else 0
                pre[c + 1] = pre[c] + bad

    @nb.njit(cache=True)
    def _row_ok(O, D, r, C, dv, inC, etc, pre):
        """rows_valid for one row (see lines.rows_valid); ``pre`` is a work buffer."""
        m = O.shape[1]
        pre[0] = 0
        any_pick = False
        for c in range(m):
            st = 1 if (O[r, c] and not inC[c]) else 0
            pre[c + 1] = pre[c] + st
        for k in range(C.size):
            c = C[k]
            d = dv[k]
            if O[r, c]:
                if D[r, c] != d:
                    return False
                any_pick = True
            elif not etc:
                continue
            if d > 0:
                cnt = pre[c + d + 1] - pre[c + 1]
            else:
                cnt = pre[c] - pre[c + d]
            if cnt > 0:
                return False
        return any_pick

    @nb.njit(cache=True)
    def _apply(O, D, R, C, dv):
        n_r = R.size
        n_c = C.size
        tmp = np.zeros((n_r, n_c), np.bool_)
        for i in range(n_r):
            for j in range(n_c):
                tmp[i, j] = O[R[i], C[j]]
                O[R[i], C[j]] = False
                D[R[i], C[j]] = 0
        for i in range(n_r):
            for j in range(n_c):
                if tmp[i, j]:
                    O[R[i], C[j] + dv[j]] = True

    @nb.njit(cache=True)
    def _phase(O, D, uniform, multi, etc):
        n, m = O.shape
        rbuf = np.empty(0, np.int32)
        R_list = []
        C_list = []
        V_list = []
        inC = np.zeros(m, np.bool_)
        ready = np.zeros((n, m), np.bool_)
        rowbuf = np.zeros(m, np.bool_)
        wb = np.zeros(m + 2, np.int32)
        guard = 0
        while True:
            # any pending?
            pend = 0
            for r in range(n):
                for c in range(m):
                    if O[r, c] and D[r, c] != 0:
                        pend += 1
            if pend == 0:
                break
            guard += 1
            if guard > 4 * n * m + 10:
                raise RuntimeError("line phase did not terminate")
            n_before = len(R_list)
            if uniform:
                cnt = np.zeros(2 * m + 1, np.int64)
                for r in range(n):
                    for c in range(m):
                        if O[r, c] and D[r, c] != 0:
                            cnt[D[r, c] + m] += 1
                order = np.argsort(-cnt, kind="mergesort")
                for oi in range(order.size):
                    di = order[oi]
                    if cnt[di] == 0:
                        break
                    delta = di - m
                    for r in range(n):
                        _chain_ready_row(O, D, r, delta, rowbuf, wb)
                        for c in range(m):
                            ready[r, c] = rowbuf[c]
                    while True:
                        best_r, best_n = -1, 0
                        for r in range(n):
                            k = 0
                            for c in range(m):
                                if ready[r, c]:
                                    k += 1
                            if k > best_n:
                                best_n, best_r = k, r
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
                        if not _row_ok(O, D, seed, C, dv, inC, etc, wb):
                            for c in range(m):
                                ready[seed, c] = False
                            continue
                        if multi:
                            Rm = np.zeros(n, np.bool_)
                            for r in range(n):
                                Rm[r] = (r == seed) or _row_ok(O, D, r, C, dv, inC, etc, wb)
                            # extension: all ready columns of the chosen rows
                            inC2 = np.zeros(m, np.bool_)
                            n2c = 0
                            for r in range(n):
                                if Rm[r]:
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
                                    if _row_ok(O, D, r, C2, dv2, inC2, etc, wb):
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
                                ready[r, c] = False
                        R_list.append(R.astype(np.int32))
                        C_list.append(C.astype(np.int32))
                        V_list.append(dv.astype(np.int32))
                    if (not multi) and len(R_list) > n_before:
                        break
            else:
                done = np.zeros(n, np.bool_)
                pc = np.zeros(n, np.int64)
                for r in range(n):
                    for c in range(m):
                        if O[r, c] and D[r, c] != 0:
                            pc[r] += 1
                order = np.argsort(-pc, kind="mergesort")
                for oi in range(n):
                    seed = order[oi]
                    if done[seed] or pc[seed] == 0:
                        continue
                    k = 0
                    for c in range(m):
                        if O[seed, c] and D[seed, c] != 0:
                            k += 1
                    if k == 0:
                        continue
                    C = np.empty(k, np.int64)
                    k = 0
                    for c in range(m):
                        if O[seed, c] and D[seed, c] != 0:
                            C[k] = c
                            k += 1
                    dv = np.empty(C.size, np.int64)
                    for j in range(C.size):
                        dv[j] = D[seed, C[j]]
                    inC[:] = False
                    for c in C:
                        inC[c] = True
                    if not _row_ok(O, D, seed, C, dv, inC, etc, wb):
                        continue
                    if multi:
                        Rm = np.zeros(n, np.bool_)
                        for r in range(n):
                            Rm[r] = (r == seed) or _row_ok(O, D, r, C, dv, inC, etc, wb)
                        R = np.flatnonzero(Rm)
                    else:
                        R = np.array([seed], np.int64)
                    _apply(O, D, R, C, dv)
                    for r in R:
                        done[r] = True
                    R_list.append(R.astype(np.int32))
                    C_list.append(C.astype(np.int32))
                    V_list.append(dv.astype(np.int32))
            if len(R_list) == n_before:
                raise RuntimeError("line phase stuck")
        return R_list, C_list, V_list


def execute_phase_fast(O, D, uniform, multi, etc):
    """Returns list of (rows, cols, dv) int arrays; modifies copies only."""
    O = np.ascontiguousarray(O, dtype=np.bool_).copy()
    D = np.ascontiguousarray(D, dtype=np.int64).copy()
    D[~O] = 0
    R, C, V = _phase(O, D, uniform, multi, etc)
    return list(zip(R, C, V)), O
