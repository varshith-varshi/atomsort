"""
Compiled (numba) twin of ``psca.plan_psca`` (the readable reference; read that one first).

Same algorithm and the same tie-breaking, so the plans are identical (tests/test_psca.py checks this on many
instances).  Used automatically when numba is available; the Python reference runs otherwise or when
``USE_FAST = False`` in psca.py.  It exists so that PSCA's planning time, which is charged as vacuum loss in
our benchmark, is not inflated by interpreter overhead relative to the compiled Tetris baseline.

Output: flat buffers.  Move k is on line line[k] of axis axis[k] (0 = row, 1 = column) and carries the atoms
src[off[k]:off[k+1]] (positions along the line) with displacements disp[off[k]:off[k+1]].
"""
from __future__ import annotations
import numpy as np

try:
    import numba as nb
    from numba.typed import List
    from numba import types
    HAVE_NUMBA = True
except Exception:          # pragma: no cover
    HAVE_NUMBA = False


if HAVE_NUMBA:
    from .lines_nb import line_map_nb

    @nb.njit(cache=True)
    def _stable_order(key):
        return np.argsort(key, kind="mergesort")

    @nb.njit(cache=True)
    def row_sort_one_nb(row, deficit, need, exact, one):
        n = row.size
        new = row.copy()
        # receivers / donors
        nrv = 0
        nd = 0
        for c in range(n):
            if (not row[c]) and deficit[c] > 0:
                nrv += 1
            if row[c] and deficit[c] < 0:
                nd += 1
        recv = np.empty(nrv, np.int64)
        don = np.empty(nd, np.int64)
        a = 0
        b = 0
        for c in range(n):
            if (not row[c]) and deficit[c] > 0:
                recv[a] = c
                a += 1
            if row[c] and deficit[c] < 0:
                don[b] = c
                b += 1
        W = 2 * n + 2
        if nrv > 0:
            key = np.empty(nrv, np.int64)
            for i in range(nrv):
                key[i] = -deficit[recv[i]] * W + abs(2 * recv[i] - (n - 1))
            recv = recv[_stable_order(key)]
            if one:
                recv = recv[:1]
        t = min(recv.size, don.size)
        if t > 0:
            recv = recv[:t]
            key = np.empty(don.size, np.int64)
            for i in range(don.size):
                dmin = 1 << 30
                for j in range(t):
                    dd = abs(don[i] - recv[j])
                    if dd < dmin:
                        dmin = dd
                key[i] = deficit[don[i]] * W + dmin
            don = don[_stable_order(key)][:t]
            for i in range(t):
                new[don[i]] = False
                new[recv[i]] = True
        if exact:
            n2 = 0
            m2 = 0
            for c in range(n):
                if new[c] and row[c] and deficit[c] < 0 and need[c] > 0:
                    n2 += 1
                if (not new[c]) and need[c] == 0:
                    m2 += 1
            t2 = min(n2, m2)
            if t2 > 0:
                don2 = np.empty(n2, np.int64)
                recv2 = np.empty(m2, np.int64)
                a = 0
                b = 0
                for c in range(n):
                    if new[c] and row[c] and deficit[c] < 0 and need[c] > 0:
                        don2[a] = c
                        a += 1
                    if (not new[c]) and need[c] == 0:
                        recv2[b] = c
                        b += 1
                key = np.empty(n2, np.int64)
                for i in range(n2):
                    dmin = 1 << 30
                    for j in range(m2):
                        dd = abs(don2[i] - recv2[j])
                        if dd < dmin:
                            dmin = dd
                    key[i] = deficit[don2[i]] * W + dmin
                don2 = don2[_stable_order(key)][:t2]
                key2 = np.empty(m2, np.int64)
                for i in range(m2):
                    dmin = 1 << 30
                    for j in range(t2):
                        dd = abs(recv2[i] - don2[j])
                        if dd < dmin:
                            dmin = dd
                    key2[i] = dmin
                recv2 = recv2[_stable_order(key2)][:t2]
                for i in range(t2):
                    new[don2[i]] = False
                    new[recv2[i]] = True
        return new

    @nb.njit(cache=True)
    def split_line_nb(xs, ys, dop, uniform, gid):
        """gid[i] = sub-move index of atom i (-1: does not move).  Returns the number of sub-moves."""
        k = xs.size
        d = ys - xs
        for i in range(k):
            gid[i] = -1
        ng = 0
        if not uniform:
            ri = k - 1
            li = 0
            while True:
                while ri >= 0 and d[ri] <= 0:
                    ri -= 1
                while li < k and d[li] >= 0:
                    li += 1
                if ri < 0 and li >= k:
                    break
                cnt = 0
                while cnt < dop and ri >= 0:
                    gid[ri] = ng
                    cnt += 1
                    ri -= 1
                    while ri >= 0 and d[ri] <= 0:
                        ri -= 1
                while cnt < dop and li < k:
                    gid[li] = ng
                    cnt += 1
                    li += 1
                    while li < k and d[li] >= 0:
                        li += 1
                ng += 1
            return ng
        pos = xs.copy()
        pending = d != 0
        n_pend = 0
        for i in range(k):
            if pending[i]:
                n_pend += 1
        span = 1
        for i in range(k):
            if abs(d[i]) > span:
                span = abs(d[i])
        counts = np.zeros(2 * span + 1, np.int64)
        ready = np.zeros(k, np.bool_)
        best = np.empty(k, np.int64)
        cand = np.empty(k, np.int64)
        while n_pend > 0:
            nbest = 0
            for sgn in (1, -1):
                for i in range(k):
                    ready[i] = False
                if sgn > 0:
                    i = k - 1
                    while i >= 0:
                        if pending[i] and d[i] > 0:
                            j = i + 1
                            if j >= k or pos[j] > pos[i] + d[i]:
                                ready[i] = True
                            else:
                                ready[i] = pending[j] and d[j] == d[i] and ready[j]
                        i -= 1
                else:
                    for i in range(k):
                        if pending[i] and d[i] < 0:
                            j = i - 1
                            if j < 0 or pos[j] < pos[i] + d[i]:
                                ready[i] = True
                            else:
                                ready[i] = pending[j] and d[j] == d[i] and ready[j]
                any_r = False
                for i in range(k):
                    counts_i = 0
                    if ready[i]:
                        any_r = True
                if not any_r:
                    continue
                counts[:] = 0
                for i in range(k):
                    if ready[i]:
                        counts[d[i] + span] += 1
                dv = 0
                cmax = -1
                for v in range(2 * span + 1):          # ascending d; first maximum (= np.unique + argmax)
                    if counts[v] > cmax:
                        cmax = counts[v]
                        dv = v - span
                nc = 0
                if sgn > 0:
                    i = k - 1
                    while i >= 0 and nc < dop:
                        if ready[i] and d[i] == dv:
                            cand[nc] = i
                            nc += 1
                        i -= 1
                else:
                    for i in range(k):
                        if nc >= dop:
                            break
                        if ready[i] and d[i] == dv:
                            cand[nc] = i
                            nc += 1
                if nc > nbest:
                    nbest = nc
                    best[:nc] = cand[:nc]
            for q in range(nbest):
                i = best[q]
                pos[i] += d[i]
                pending[i] = False
                gid[i] = ng
                n_pend -= 1
            ng += 1
        return ng

    @nb.njit(cache=True)
    def column_targets_nb(xs, T, n):
        k = xs.size
        y = np.full(k, -1, np.int64)
        if k > n or k < T.size:
            y[0:1] = -(10 ** 9)
            return y
        is_t = np.zeros(n, np.bool_)
        for t in T:
            is_t[t] = True
        INF = 1e300
        f = np.full((k + 1, n + 1), INF)
        f[0, 0] = 0.0
        for j in range(1, n + 1):
            site = j - 1
            if not is_t[site]:
                for i in range(k + 1):
                    f[i, j] = f[i, j - 1]
            for i in range(1, k + 1):
                c = f[i - 1, j - 1] + abs(xs[i - 1] - site) + (1e-6 if xs[i - 1] != site else 0.0)
                if c < f[i, j]:
                    f[i, j] = c
        if f[k, n] >= INF / 2:
            y[0:1] = -(10 ** 9)
            return y
        i = k
        j = n
        while i > 0:
            site = j - 1
            c = f[i - 1, j - 1] + abs(xs[i - 1] - site) + (1e-6 if xs[i - 1] != site else 0.0)
            if abs(f[i, j] - c) <= 1e-9:
                y[i - 1] = site
                i -= 1
            j -= 1
        return y

    @nb.njit(cache=True)
    def _emit(O, axis, line, xs, ys, dop, uniform, ax_l, ln_l, off_l, src_l, dsp_l):
        k = xs.size
        gid = np.empty(k, np.int64)
        ng = split_line_nb(xs, ys, dop, uniform, gid)
        for g in range(ng):
            ax_l.append(axis)
            ln_l.append(line)
            for i in range(k):
                if gid[i] == g:
                    src_l.append(xs[i])
                    dsp_l.append(ys[i] - xs[i])
                    if axis == 0:
                        O[line, xs[i]] = False
                    else:
                        O[xs[i], line] = False
            for i in range(k):
                if gid[i] == g:
                    if axis == 0:
                        O[line, ys[i]] = True
                    else:
                        O[ys[i], line] = True
            off_l.append(len(src_l))
        return ng

    @nb.njit(cache=True)
    def plan_psca_nb(occ, target, dop, uniform, passes, exact, one):
        nr, nc = occ.shape
        O = occ.copy()
        need = np.zeros(nc, np.int64)
        for r in range(nr):
            for c in range(nc):
                if target[r, c]:
                    need[c] += 1
        colsum = np.zeros(nc, np.int64)
        for r in range(nr):
            for c in range(nc):
                if O[r, c]:
                    colsum[c] += 1
        ax_l = List.empty_list(types.int64)
        ln_l = List.empty_list(types.int64)
        off_l = List.empty_list(types.int64)
        src_l = List.empty_list(types.int64)
        dsp_l = List.empty_list(types.int64)
        off_l.append(0)
        n_row_lines = 0
        for _p in range(max(1, passes)):
            progress = False
            done = False
            key = np.empty(nr, np.int64)
            for r in range(nr):
                kr = 0
                for c in range(nc):
                    if O[r, c]:
                        kr += 1
                key[r] = abs(2 * kr - nc) * (2 * nr + 2) + abs(2 * r - (nr - 1))
            order = _stable_order(key)
            for r in order:
                deficit = need - colsum
                anyd = False
                anys = False
                for c in range(nc):
                    if deficit[c] > 0:
                        anyd = True
                    if deficit[c] < 0 and need[c] > 0:
                        anys = True
                if (not anyd) and ((not exact) or (not anys)):
                    done = True
                    break
                new = row_sort_one_nb(O[r].copy(), deficit, need, exact, one)
                same = True
                for c in range(nc):
                    if new[c] != O[r, c]:
                        same = False
                        break
                if same:
                    continue
                xs = np.flatnonzero(O[r]).astype(np.int64)
                ys = np.flatnonzero(new).astype(np.int64)
                for c in range(nc):
                    if O[r, c]:
                        colsum[c] -= 1
                    if new[c]:
                        colsum[c] += 1
                _emit(O, 0, r, xs, ys, dop, uniform, ax_l, ln_l, off_l, src_l, dsp_l)
                n_row_lines += 1
                progress = True
            if done or not progress:
                break
        n_row_moves = len(ax_l)
        n_col_lines = 0
        for c in range(nc):
            if need[c] == 0:
                continue
            xs = np.flatnonzero(O[:, c]).astype(np.int64)
            if xs.size == 0:
                continue
            T = np.flatnonzero(target[:, c]).astype(np.int64)
            if xs.size < T.size:
                s0 = (T.size - xs.size) // 2
                T = T[s0:s0 + xs.size]
            ok = False
            ys = xs
            if T.size > 0 and T[T.size - 1] - T[0] + 1 == T.size:
                y1 = line_map_nb(xs, T, nr, 1e-6, 6)
                if y1[0] != -(10 ** 9):
                    ys = y1
                    ok = True
            if not ok:
                y2 = column_targets_nb(xs, T, nr)
                if y2[0] != -(10 ** 9):
                    ys = y2
                    ok = True
            if not ok:
                continue
            same = True
            for i in range(xs.size):
                if xs[i] != ys[i]:
                    same = False
                    break
            if same:
                continue
            _emit(O, 1, c, xs, ys, dop, uniform, ax_l, ln_l, off_l, src_l, dsp_l)
            n_col_lines += 1
        m = len(ax_l)
        ax = np.empty(m, np.int64)
        ln = np.empty(m, np.int64)
        off = np.empty(m + 1, np.int64)
        for i in range(m):
            ax[i] = ax_l[i]
            ln[i] = ln_l[i]
        for i in range(m + 1):
            off[i] = off_l[i]
        src = np.empty(len(src_l), np.int64)
        dsp = np.empty(len(src_l), np.int64)
        for i in range(len(src_l)):
            src[i] = src_l[i]
            dsp[i] = dsp_l[i]
        stats = np.array([n_row_lines, n_col_lines, n_row_moves, m - n_row_moves], np.int64)
        return ax, ln, off, src, dsp, O, stats
