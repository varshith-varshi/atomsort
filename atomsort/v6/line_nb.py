"""
v6 line planner (LP): compiled kernel. Structure as in PSCA (atomsort/planners/psca_nb.py; Tian et al. 2023): rows are
sorted to give every target column its need, then columns are compressed, one AOD move per line (P model), all moves
order-preserving. What is ours (each switchable, for the ablation):

  hole_pref  a row transfer lands preferentially on an EMPTY TARGET SITE of the receiving column (it fills a hole now,
             so the column phase has one hole fewer to fill by shifting); PSCA picks receivers by deficit only.
  res_pref   donors are taken preferentially from reservoir sites, never first from occupied target sites (removing an
             atom from a target site creates a new hole); PSCA picks donors by surplus and distance only.
  w_move     column phase minimises w_move * (#atoms moved) + total displacement (loss-model price of a pick-up in
             sites, ~10); PSCA minimises displacement only (w_move ~ 0).
  row_mode   0 = rows nearest half-filled first (PSCA); 1 = rows with the most target holes first.
  hole_passes  the first hole_passes sweeps over the rows only accept transfers that land on an empty TARGET site
             (the receiving row is then a target row and the atom needs no vertical move); later sweeps accept any
             empty site of a deficit column, as PSCA.

Sub-move splitting (DOP) and move emission are reused unchanged from psca_nb.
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
    from ..planners.psca_nb import _stable_order, _emit

    @nb.njit(cache=True)
    def row_sort_v6(row, deficit, tgt_row, hole_pref, res_pref, holes_only):
        n = row.size
        new = row.copy()
        nrv = 0
        nd = 0
        for c in range(n):
            if (not row[c]) and deficit[c] > 0 and (tgt_row[c] or not holes_only):
                nrv += 1
            if row[c] and deficit[c] < 0:
                nd += 1
        t = min(nrv, nd)
        if t == 0:
            return new
        recv = np.empty(nrv, np.int64)
        don = np.empty(nd, np.int64)
        a = 0
        b = 0
        for c in range(n):
            if (not row[c]) and deficit[c] > 0 and (tgt_row[c] or not holes_only):
                recv[a] = c
                a += 1
            if row[c] and deficit[c] < 0:
                don[b] = c
                b += 1
        W = 2 * n + 2
        key = np.empty(nrv, np.int64)
        for i in range(nrv):
            c = recv[i]
            hole = 0 if (hole_pref and tgt_row[c]) else 1
            key[i] = (-deficit[c] * 2 + hole) * W + abs(2 * c - (n - 1))
        recv = recv[_stable_order(key)][:t]
        key = np.empty(nd, np.int64)
        for i in range(nd):
            c = don[i]
            dmin = 1 << 30
            for j in range(t):
                dd = abs(c - recv[j])
                if dd < dmin:
                    dmin = dd
            on_t = 1 if (res_pref and tgt_row[c]) else 0
            key[i] = ((on_t * 4 * n + (deficit[c] + 2 * n)) * W) + dmin
        don = don[_stable_order(key)][:t]
        for i in range(t):
            new[don[i]] = False
            new[recv[i]] = True
        return new

    @nb.njit(cache=True)
    def col_dp_nb(xs, is_t, n, w):
        k = xs.size
        y = np.full(k, -1, np.int64)
        if k == 0:
            return y
        INF = 1e300
        f = np.full((k + 1, n + 1), INF)
        f[0, 0] = 0.0
        for j in range(1, n + 1):
            site = j - 1
            if not is_t[site]:
                for i in range(k + 1):
                    f[i, j] = f[i, j - 1]
            for i in range(1, k + 1):
                d = abs(xs[i - 1] - site)
                c = f[i - 1, j - 1] + d + (w if d > 0 else 0.0)
                if c < f[i, j]:
                    f[i, j] = c
        if f[k, n] >= INF / 2:
            y[0] = -(10 ** 9)
            return y
        i = k
        j = n
        while i > 0:
            site = j - 1
            d = abs(xs[i - 1] - site)
            c = f[i - 1, j - 1] + d + (w if d > 0 else 0.0)
            if abs(f[i, j] - c) <= 1e-9:
                y[i - 1] = site
                i -= 1
            j -= 1
        return y

    @nb.njit(cache=True)
    def plan_line_nb(occ, target, dop, uniform, passes, hole_pref, res_pref, row_mode, w_move, first_only, hole_passes):
        nr, nc = occ.shape
        O = occ.copy()
        need = np.zeros(nc, np.int64)
        colsum = np.zeros(nc, np.int64)
        for r in range(nr):
            for c in range(nc):
                if target[r, c]:
                    need[c] += 1
                if O[r, c]:
                    colsum[c] += 1
        ax_l = List.empty_list(types.int64)
        ln_l = List.empty_list(types.int64)
        off_l = List.empty_list(types.int64)
        src_l = List.empty_list(types.int64)
        dsp_l = List.empty_list(types.int64)
        off_l.append(0)
        n_row_lines = 0
        for _p in range(max(1, passes) + hole_passes):
            holes_only = _p < hole_passes
            progress = False
            done = False
            key = np.empty(nr, np.int64)
            for r in range(nr):
                kr = 0
                holes = 0
                for c in range(nc):
                    if O[r, c]:
                        kr += 1
                    elif target[r, c]:
                        holes += 1
                if row_mode == 1:
                    key[r] = -holes * (2 * nr + 2) + abs(2 * r - (nr - 1))
                else:
                    key[r] = abs(2 * kr - nc) * (2 * nr + 2) + abs(2 * r - (nr - 1))
            order = _stable_order(key)
            for r in order:
                deficit = need - colsum
                anyd = False
                for c in range(nc):
                    if deficit[c] > 0:
                        anyd = True
                        break
                if not anyd:
                    done = True
                    break
                new = row_sort_v6(O[r].copy(), deficit, target[r], hole_pref, res_pref, holes_only)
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
                if first_only:
                    done = True
                    break
            if done or (not progress and not holes_only):
                break
        n_row_moves = len(ax_l)
        n_col_lines = 0
        if not (first_only and n_row_moves > 0):
            for c in range(nc):
                if need[c] == 0:
                    continue
                xs = np.flatnonzero(O[:, c]).astype(np.int64)
                if xs.size == 0:
                    continue
                is_t = target[:, c].copy()
                if xs.size < need[c]:
                    T = np.flatnonzero(target[:, c])
                    s0 = (T.size - xs.size) // 2
                    is_t[:] = False
                    for q in range(s0, s0 + xs.size):
                        is_t[T[q]] = True
                ys = col_dp_nb(xs, is_t, nr, w_move)
                if ys[0] == -(10 ** 9):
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
                if first_only:
                    break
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


if HAVE_NUMBA:
    @nb.njit(cache=True)
    def row_assign_nb(occ, target, passes, hole_pref, res_pref, row_mode, hole_passes):
        """Row phase only, on a copy: returns the occupancy after all row sweeps. Every sweep is an order-preserving
        map per row, so their composition is one order-preserving map (k-th atom -> k-th final site): the caller
        executes each row ONCE (every atom picked up at most once in this phase)."""
        nr, nc = occ.shape
        O = occ.copy()
        need = np.zeros(nc, np.int64)
        colsum = np.zeros(nc, np.int64)
        for r in range(nr):
            for c in range(nc):
                if target[r, c]:
                    need[c] += 1
                if O[r, c]:
                    colsum[c] += 1
        for _p in range(max(1, passes) + hole_passes):
            holes_only = _p < hole_passes
            progress = False
            done = False
            key = np.empty(nr, np.int64)
            for r in range(nr):
                kr = 0
                holes = 0
                for c in range(nc):
                    if O[r, c]:
                        kr += 1
                    elif target[r, c]:
                        holes += 1
                if row_mode == 1:
                    key[r] = -holes * (2 * nr + 2) + abs(2 * r - (nr - 1))
                else:
                    key[r] = abs(2 * kr - nc) * (2 * nr + 2) + abs(2 * r - (nr - 1))
            order = _stable_order(key)
            for r in order:
                deficit = need - colsum
                anyd = False
                for c in range(nc):
                    if deficit[c] > 0:
                        anyd = True
                        break
                if not anyd:
                    done = True
                    break
                new = row_sort_v6(O[r].copy(), deficit, target[r], hole_pref, res_pref, holes_only)
                for c in range(nc):
                    if new[c] != O[r, c]:
                        progress = True
                        if O[r, c]:
                            colsum[c] -= 1
                        else:
                            colsum[c] += 1
                O[r] = new
            if done or (not progress and not holes_only):
                break
        return O

    @nb.njit(cache=True)
    def line_map_disp_nb(before, after):
        """Per-site displacement along axis 1 of the order-preserving map before -> after (same count per line)."""
        nr, nc = before.shape
        D = np.zeros((nr, nc), np.int64)
        for r in range(nr):
            xs = np.flatnonzero(before[r])
            ys = np.flatnonzero(after[r])
            for i in range(xs.size):
                D[r, xs[i]] = ys[i] - xs[i]
        return D

    @nb.njit(cache=True)
    def col_assign_nb(O, target, w_move):
        """Column phase displacement (rows x cols) by the minimal-movers DP."""
        nr, nc = O.shape
        D = np.zeros((nr, nc), np.int64)
        for c in range(nc):
            nt = 0
            for r in range(nr):
                if target[r, c]:
                    nt += 1
            if nt == 0:
                continue
            xs = np.flatnonzero(O[:, c]).astype(np.int64)
            if xs.size == 0:
                continue
            is_t = target[:, c].copy()
            if xs.size < nt:
                T = np.flatnonzero(target[:, c])
                s0 = (T.size - xs.size) // 2
                is_t[:] = False
                for q in range(s0, s0 + xs.size):
                    is_t[T[q]] = True
            ys = col_dp_nb(xs, is_t, nr, w_move)
            if ys[0] == -(10 ** 9):
                continue
            for i in range(xs.size):
                D[xs[i], c] = ys[i] - xs[i]
        return D


# ------------------------------------------------------------------------------------------------ fast paths (large N)
if HAVE_NUMBA:
    from ..planners.psca_nb import split_line_nb

    @nb.njit(cache=True)
    def window_map_nb(xs, a, m, n, w):
        """Optimal order-preserving map of sorted positions xs (k >= m atoms) onto the CONTIGUOUS target interval
        [a, a + m) of a line of n sites, extras outside it; cost w * #moved + total displacement.
        The optimum is a window of m consecutive atoms (s .. s+m-1) mapped onto the interval, the atoms before it packed
        just below a and those after it just above a + m - 1 (each moves only if it must). With v_j = x_j - j
        (non-decreasing), window s costs sum_{j in window} |v_j - (a - s)| (+ w per nonzero), atoms before cost
        sum max(0, v_j - (a - s)), atoms after cost sum max(0, (a - s) - v_j) — all from prefix sums + binary search,
        O(log k) per window, O(k log k) per line (the DP is O(k n)). Returns y, or y[0] = -1e9 if no window fits."""
        k = xs.size
        y = np.empty(k, np.int64)
        v = np.empty(k, np.int64)
        for j in range(k):
            v[j] = xs[j] - j
        P = np.zeros(k + 1, np.int64)
        for j in range(k):
            P[j + 1] = P[j] + v[j]
        best_c = 1e300
        best_s = -1
        for s in range(k - m + 1):
            if s > a or (k - s - m) > n - (a + m):          # extras must fit below / above the interval
                continue
            t = a - s                                       # target value of v in the window
            # window j in [s, s+m): v sorted; split at first index with v >= t
            lo = np.searchsorted(v[s:s + m], t) + s
            hi = np.searchsorted(v[s:s + m], t, side="right") + s
            dist = (t * (lo - s) - (P[lo] - P[s])) + ((P[s + m] - P[hi]) - t * (s + m - hi))
            moved = (lo - s) + (s + m - hi)
            # before window: indices [0, s): move iff v_j > t
            b0 = np.searchsorted(v[:s], t, side="right")
            dist += (P[s] - P[b0]) - t * (s - b0)
            moved += s - b0
            # after window: indices [s+m, k): move iff v_j < t
            a1 = np.searchsorted(v[s + m:], t) + s + m
            dist += t * (a1 - s - m) - (P[a1] - P[s + m])
            moved += a1 - s - m
            c = dist + w * moved
            if c < best_c:
                best_c = c
                best_s = s
        if best_s < 0:
            y[0] = -(10 ** 9)
            return y
        t = a - best_s
        for j in range(k):
            if j < best_s:
                y[j] = min(xs[j], t + j)
            elif j < best_s + m:
                y[j] = t + j
            else:
                y[j] = max(xs[j], t + j)
        return y

    @nb.njit(cache=True)
    def col_assign_fast_nb(O, target, w_move):
        """Column phase: window_map for contiguous target columns, exact DP otherwise."""
        nr, nc = O.shape
        D = np.zeros((nr, nc), np.int64)
        for c in range(nc):
            T = np.flatnonzero(target[:, c])
            if T.size == 0:
                continue
            xs = np.flatnonzero(O[:, c]).astype(np.int64)
            if xs.size == 0:
                continue
            contiguous = T[T.size - 1] - T[0] + 1 == T.size
            if contiguous:
                if xs.size >= T.size:
                    ys = window_map_nb(xs, T[0], T.size, nr, w_move)
                else:
                    s0 = T[0] + (T.size - xs.size) // 2
                    ys = window_map_nb(xs, s0, xs.size, nr, w_move)
            else:
                is_t = target[:, c].copy()
                if xs.size < T.size:
                    s0 = (T.size - xs.size) // 2
                    is_t[:] = False
                    for q in range(s0, s0 + xs.size):
                        is_t[T[q]] = True
                ys = col_dp_nb(xs, is_t, nr, w_move)
            if ys[0] == -(10 ** 9):
                continue
            for i in range(xs.size):
                D[xs[i], c] = ys[i] - xs[i]
        return D

    @nb.njit(cache=True)
    def split_u_fast_nb(xs, ys, dop, gid, grnd):
        """U-model splitting of one line in O(k log k): wave w(i) of a right-mover is 0 if its front neighbour i+1 is
        not on its path, else w(i+1) (equal displacement: they move together) or w(i+1) + 1; left-movers mirrored.
        Group = (wave, displacement); groups ordered by wave, so every atom's blockers have moved before it or move
        with it. Groups larger than dop are cut front-most first (keeps chains closed). Returns #groups; gid[i] =
        group of atom i (-1 if it does not move), grnd[g] = wave of group g."""
        k = xs.size
        d = ys - xs
        w = np.zeros(k, np.int64)
        for i in range(k - 1, -1, -1):                     # right-movers, front = larger index
            if d[i] > 0:
                j = i + 1
                if j < k and d[j] > 0 and xs[j] <= xs[i] + d[i]:
                    w[i] = w[j] if d[j] == d[i] else w[j] + 1
        for i in range(k):                                  # left-movers, front = smaller index
            if d[i] < 0:
                j = i - 1
                if j >= 0 and d[j] < 0 and xs[j] >= xs[i] + d[i]:
                    w[i] = w[j] if d[j] == d[i] else w[j] + 1
        idx = np.flatnonzero(d != 0)
        for i in range(k):
            gid[i] = -1
        if idx.size == 0:
            return 0
        span = 1
        for i in idx:
            if abs(d[i]) > span:
                span = abs(d[i])
        key = np.empty(idx.size, np.int64)
        for q in range(idx.size):
            i = idx[q]
            # within (wave, d): front-most first (descending position for right-movers, ascending for left)
            fr = (k - i) if d[i] > 0 else i
            key[q] = (w[i] * (2 * span + 1) + (d[i] + span)) * (k + 1) + fr
        order = idx[np.argsort(key, kind="mergesort")]
        ng = 0
        cnt = 0
        pw = -1
        pd = 0
        for q in range(order.size):
            i = order[q]
            if q == 0 or w[i] != pw or d[i] != pd or cnt >= dop:
                if q > 0:
                    ng += 1
                cnt = 0
                pw = w[i]
                pd = d[i]
                grnd[ng] = w[i]
            gid[i] = ng
            cnt += 1
        return ng + 1

    @nb.njit(cache=True)
    def exec_lines_nb(O, D, axis, uniform, dop, subset):
        """Execute pending displacements D along rows (axis 0) or columns (axis 1), line by line.
        P model: each line's movers in ONE move per <= dop atoms (order-preserving sub-moves, split_line_nb).
        U model: each line split into equal-displacement groups (front-most first); in round k, the k-th groups of all
        lines with IDENTICAL (displacement, column set) are merged into one rank-1 move (all R x C intersections hold
        a mover, lines are independent, so the merged move is legal). Returns flat move buffers and the new grid:
        move q: axis ax[q], lines lines_buf[loff[q]:loff[q+1]], positions-along-line pos[off[q]:off[q+1]],
        displacements dsp[off[q]:off[q+1]] (one per position; equal in the U model)."""
        G = O.copy() if axis == 0 else O.T.copy()
        Dm = D.copy() if axis == 0 else D.T.copy()
        nl, ns = G.shape
        # per-line group sequences
        gl_line = []
        gl_start = []
        gl_len = []
        gl_round = []
        gl_disp = []
        g_pos = []
        g_dsp = []
        for r in range(nl):
            xs = np.flatnonzero(G[r]).astype(np.int64)
            if xs.size == 0:
                continue
            ys = xs.copy()
            anym = False
            for i in range(xs.size):
                ys[i] = xs[i] + Dm[r, xs[i]]
                if ys[i] != xs[i]:
                    anym = True
            if not anym:
                continue
            gid = np.empty(xs.size, np.int64)
            grnd = np.zeros(xs.size + 1, np.int64)
            if uniform:
                ng = split_u_fast_nb(xs, ys, dop, gid, grnd)
            else:
                ng = split_line_nb(xs, ys, dop, uniform, gid)
                for g in range(ng):
                    grnd[g] = g
            for g in range(ng):
                gl_line.append(r)
                gl_start.append(len(g_pos))
                cnt = 0
                d0 = 0
                for i in range(xs.size):
                    if gid[i] == g:
                        g_pos.append(xs[i])
                        g_dsp.append(ys[i] - xs[i])
                        d0 = ys[i] - xs[i]
                        cnt += 1
                gl_len.append(cnt)
                gl_round.append(grnd[g])
                gl_disp.append(d0)
        ngroups = len(gl_line)
        # Merge (U model only), round by round: sort the round's groups by (displacement, size desc); each unused group
        # seeds a move with column set C; another group of the same round and displacement joins if its columns are a
        # subset of C and, in its line, every extra column x of C is EMPTY and the empty tweezer's straight path
        # x -> x + d meets no stationary atom (an atom not at a column of C) -- the checker's rules L5/L6 for that line.
        key = np.empty(ngroups, np.int64)
        BIG = 4 * ns + 8
        for i in range(ngroups):
            key[i] = (gl_round[i] * (2 * BIG) + (gl_disp[i] + BIG)) * (ns + 2) + (ns + 1 - gl_len[i])
        order = np.argsort(key, kind="mergesort")
        ax_l = []
        loff = [0]
        lines_buf = []
        off = [0]
        pos = []
        dsp = []
        used = np.zeros(ngroups, np.bool_)
        inC = np.zeros(ns, np.bool_)
        own = np.zeros(ns, np.bool_)                       # reusable marker (cleared after each candidate)
        i0 = 0
        while i0 < ngroups:
            rnd = gl_round[order[i0]]
            dd = gl_disp[order[i0]]
            i1 = i0
            while i1 < ngroups and gl_round[order[i1]] == rnd and gl_disp[order[i1]] == dd:
                i1 += 1
            for a_ in range(i0, i1):
                ga = order[a_]
                if used[ga]:
                    continue
                used[ga] = True
                members = [gl_line[ga]]
                if uniform and subset and i1 - a_ > 1:
                    for q in range(gl_len[ga]):
                        inC[g_pos[gl_start[ga] + q]] = True
                    for b_ in range(a_ + 1, i1):
                        gb = order[b_]
                        if used[gb]:
                            continue
                        ok = True
                        for q in range(gl_len[gb]):              # subset
                            if not inC[g_pos[gl_start[gb] + q]]:
                                ok = False
                                break
                        if not ok:
                            continue
                        lb = gl_line[gb]
                        for q in range(gl_len[gb]):
                            own[g_pos[gl_start[gb] + q]] = True
                        for q in range(gl_len[ga]):              # extra columns: empty, clear path
                            x = g_pos[gl_start[ga] + q]
                            if own[x]:
                                continue
                            if G[lb, x]:
                                ok = False
                                break
                            lo_ = x + 1 if dd > 0 else x + dd
                            hi_ = x + dd if dd > 0 else x - 1
                            for y_ in range(lo_, hi_ + 1):
                                if G[lb, y_] and not inC[y_]:
                                    ok = False
                                    break
                                if G[lb, y_] and inC[y_] and not own[y_]:
                                    ok = False                   # an atom at a C column of this line would be picked up
                                    break
                            if not ok:
                                break
                        for q in range(gl_len[gb]):
                            own[g_pos[gl_start[gb] + q]] = False
                        if ok:
                            used[gb] = True
                            members.append(lb)
                    for q in range(gl_len[ga]):
                        inC[g_pos[gl_start[ga] + q]] = False
                elif uniform:                                   # exact-signature merging only
                    for b_ in range(a_ + 1, i1):
                        gb = order[b_]
                        if used[gb] or gl_len[gb] != gl_len[ga]:
                            continue
                        same = True
                        for q in range(gl_len[ga]):
                            if g_pos[gl_start[ga] + q] != g_pos[gl_start[gb] + q]:
                                same = False
                                break
                        if same:
                            used[gb] = True
                            members.append(gl_line[gb])
                ax_l.append(axis)
                members.sort()
                for mm in members:
                    lines_buf.append(mm)
                loff.append(len(lines_buf))
                for q in range(gl_len[ga]):
                    pos.append(g_pos[gl_start[ga] + q])
                    dsp.append(g_dsp[gl_start[ga] + q])
                off.append(len(pos))
                for mm in members:                               # apply: picks exactly the atoms at C in each line
                    moving = []
                    for q in range(gl_len[ga]):
                        x = g_pos[gl_start[ga] + q]
                        if G[mm, x]:
                            moving.append(x)
                            G[mm, x] = False
                    for x in moving:
                        G[mm, x + dd if uniform else x] = True
                    if not uniform:
                        for q in range(gl_len[ga]):
                            x = g_pos[gl_start[ga] + q]
                            G[mm, x] = False
                        for q in range(gl_len[ga]):
                            G[mm, g_pos[gl_start[ga] + q] + g_dsp[gl_start[ga] + q]] = True
            i0 = i1
        out_G = G if axis == 0 else G.T.copy()
        return (np.array(ax_l, np.int64), np.array(lines_buf, np.int64), np.array(loff, np.int64),
                np.array(pos, np.int64), np.array(dsp, np.int64), np.array(off, np.int64), out_G)
