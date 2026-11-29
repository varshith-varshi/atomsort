"""
GT3: gap-transport planner, compiled (AtomSort v7).  Our own algorithm; the gap-transport hardware option is credited
to HiPARS (Winklmann & Schulz 2025).  No code from HiPARS.

Operation = line transfer: atoms of one source line (row or column; reservoir atoms only) are carried, along the gap
lanes, onto holes of one destination line, order-preservingly.  Unlike a full matching, a transfer takes only the
pairs that are worth it:

    value of filling hole b with atom a  =  lam0 + d_near(b) - d(a, b)          (sites)
    score of the transfer                =  sum over chosen pairs of the value  -  c_move

d(a, b) = |s - t| + |a - b| (lane route; + the two half-site diagonals, common to all), d_near(b) = Manhattan distance
from b to its nearest reservoir atom (refreshed as atoms are used), c_move = the vacuum cost of one more AOD operation
expressed in sites of transport: n_atoms * T_move / tau / (1 - s_t).  The best subset of pairs is an order-preserving
partial matching found exactly by DP.  Greedy: execute the best-scoring transfer, re-score only lines it touched.
Every pick-up fills a hole (one pick-up per hole, the minimum).
"""
from __future__ import annotations
import math
import time
import numpy as np
from numba import njit

from ..model.gap import make_gap_move, apply_gap_move
from ..model.move import Plan


@njit(cache=True)
def _pmatch(A, B, s, t, dnearB, lam0):
    """Order-preserving partial matching maximising sum(lam0 + dnear(b) - |s-t| - |a-b|).  Returns (value, k, ia, ib)."""
    m, n = A.size, B.size
    dv = abs(s - t)
    f = np.zeros((m + 1, n + 1))
    ch = np.zeros((m + 1, n + 1), np.int8)       # 0 skip a, 1 skip b, 2 match
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            best = f[i - 1, j]; c = 0
            if f[i, j - 1] > best:
                best = f[i, j - 1]; c = 1
            g = lam0 + dnearB[j - 1] - dv - abs(A[i - 1] - B[j - 1])
            if g > 0 and f[i - 1, j - 1] + g > best:
                best = f[i - 1, j - 1] + g; c = 2
            f[i, j] = best; ch[i, j] = c
    ia = np.empty(min(m, n), np.int64); ib = np.empty(min(m, n), np.int64)
    k = 0
    i, j = m, n
    while i > 0 and j > 0:
        c = ch[i, j]
        if c == 2:
            ia[k] = i - 1; ib[k] = j - 1; k += 1; i -= 1; j -= 1
        elif c == 1:
            j -= 1
        else:
            i -= 1
    return f[m, n], k, ia[:k][::-1].copy(), ib[:k][::-1].copy()


@njit(cache=True)
def _dnear(res):
    """Manhattan distance of every site to its nearest reservoir atom (two-pass L1 distance transform)."""
    nr, nc = res.shape
    INF = 10 ** 6
    d = np.full((nr, nc), INF, np.int64)
    for i in range(nr):
        for j in range(nc):
            if res[i, j]:
                d[i, j] = 0
    for i in range(nr):
        for j in range(nc):
            if i > 0 and d[i - 1, j] + 1 < d[i, j]:
                d[i, j] = d[i - 1, j] + 1
            if j > 0 and d[i, j - 1] + 1 < d[i, j]:
                d[i, j] = d[i, j - 1] + 1
    for i in range(nr - 1, -1, -1):
        for j in range(nc - 1, -1, -1):
            if i < nr - 1 and d[i + 1, j] + 1 < d[i, j]:
                d[i, j] = d[i + 1, j] + 1
            if j < nc - 1 and d[i, j + 1] + 1 < d[i, j]:
                d[i, j] = d[i, j + 1] + 1
    return d


@njit(cache=True)
def _best_for_dst(O, T, dn, ax, t, lam0, c_fix, c_per, window, ratio=False):
    """Best transfer into destination line t (axis ax) from any source line within `window` lines.
    Returns (score, src line).  c_move(dv, dh) = c_fix + c_per * (sqrt(dv) + sqrt(dh))."""
    nr, nc = O.shape
    n_lines = nr if ax == 0 else nc
    L = nc if ax == 0 else nr
    B = np.empty(L, np.float64); dB = np.empty(L, np.float64); nb = 0
    for x in range(L):
        r, c = (t, x) if ax == 0 else (x, t)
        if T[r, c] and not O[r, c]:
            B[nb] = x; dB[nb] = dn[r, c]; nb += 1
    if nb == 0:
        return -1e18, -1
    B = B[:nb]; dB = dB[:nb]
    best = -1e18; bs = -1
    A = np.empty(L, np.float64)
    lo = max(0, t - window); hi = min(n_lines - 1, t + window)
    for s in range(lo, hi + 1):
        na = 0
        for x in range(L):
            r, c = (s, x) if ax == 0 else (x, s)
            if O[r, c] and not T[r, c]:
                A[na] = x; na += 1
        if na == 0:
            continue
        val, k, ia, ib = _pmatch(A[:na], B, s, t, dB, lam0)
        if k == 0:
            continue
        dh = 0.0
        for q in range(k):
            d = abs(A[ia[q]] - B[ib[q]])
            if d > dh:
                dh = d
        cm = c_fix + c_per * (math.sqrt(abs(s - t)) + math.sqrt(dh))
        sc = val / cm if ratio else val - cm
        if sc > best:
            best = sc; bs = s
    return best, bs


@njit(cache=True)
def _plan_core(O, T, lam0, c_fix, c_per, window, max_ops, refresh_every, allow_occ, reach, qmax, ratio):
    """Greedy core.  Returns ops as (axis, s, t, k) + flat source/destination positions."""
    nr, nc = O.shape
    res = O & ~T
    dn = _dnear(res)
    sc0 = np.full(nr, -1e18); sr0 = np.full(nr, -1, np.int64)
    sc1 = np.full(nc, -1e18); sr1 = np.full(nc, -1, np.int64)
    for t in range(nr):
        sc0[t], sr0[t] = _best_for_dst(O, T, dn, 0, t, lam0, c_fix, c_per, window, ratio)
    for t in range(nc):
        sc1[t], sr1[t] = _best_for_dst(O, T, dn, 1, t, lam0, c_fix, c_per, window, ratio)
    ops = np.zeros((max_ops, 4), np.int64)
    pa = np.zeros(max_ops * max(nr, nc), np.int64); pb = np.zeros(max_ops * max(nr, nc), np.int64)
    dirty0 = np.zeros(nr, np.bool_); dirty1 = np.zeros(nc, np.bool_)
    npos = 0; nops = 0
    lsrc = np.zeros(max_ops * 8, np.int64); ldst = np.zeros(max_ops * 8, np.int64); nlp = 0
    L0 = nc; L1 = nr
    A = np.empty(max(nr, nc), np.float64); B = np.empty(max(nr, nc), np.float64); dB = np.empty(max(nr, nc), np.float64)
    while nops < max_ops:
        # best destination line over both axes
        b0 = -1; v0 = -1e18
        for t in range(nr):
            if sr0[t] >= 0 and sc0[t] > v0:
                v0 = sc0[t]; b0 = t
        b1 = -1; v1 = -1e18
        for t in range(nc):
            if sr1[t] >= 0 and sc1[t] > v1:
                v1 = sc1[t]; b1 = t
        if b0 < 0 and b1 < 0:
            break
        ax = 0 if v0 >= v1 else 1
        t = b0 if ax == 0 else b1
        # lazy greedy: a dirty top candidate is re-scored and the selection repeated (stale scores are upper bounds)
        if ax == 0 and dirty0[t]:
            sc0[t], sr0[t] = _best_for_dst(O, T, dn, 0, t, lam0, c_fix, c_per, window, ratio); dirty0[t] = False
            continue
        if ax == 1 and dirty1[t]:
            sc1[t], sr1[t] = _best_for_dst(O, T, dn, 1, t, lam0, c_fix, c_per, window, ratio); dirty1[t] = False
            continue
        s = sr0[t] if ax == 0 else sr1[t]
        L = L0 if ax == 0 else L1
        na = 0; nb = 0
        for x in range(L):
            r, c = (s, x) if ax == 0 else (x, s)
            if O[r, c] and not T[r, c]:
                A[na] = x; na += 1
            r, c = (t, x) if ax == 0 else (x, t)
            if T[r, c] and not O[r, c]:
                B[nb] = x; dB[nb] = dn[r, c]; nb += 1
        nl_ = nr if ax == 0 else nc
        if min(s, t) == 0 and max(s, t) == nl_ - 1:
            if ax == 0:
                sr0[t] = -1
            else:
                sr1[t] = -1
            continue
        SS, DD = _grow_fast(O, T, dn, ax, s, t, lam0, c_fix, c_per, allow_occ, reach, qmax, ratio)
        val, k, ia, ib, dh = _joint(O, T, dn, ax, SS, DD, lam0, allow_occ)
        if k == 0:
            if ax == 0:
                sr0[t] = -1
            else:
                sr1[t] = -1
            continue
        ops[nops, 0] = ax; ops[nops, 1] = nlp; ops[nops, 2] = SS.size; ops[nops, 3] = k
        for i in range(SS.size):
            lsrc[nlp] = SS[i]; ldst[nlp] = DD[i]; nlp += 1
        # move every carried atom (all line pairs, mapped positions)
        moved_s = np.zeros(SS.size * k, np.int64); moved_d = np.zeros(SS.size * k, np.int64); nm = 0
        for qq in range(k):
            a = ia[qq]; b = ib[qq]
            pa[npos] = a; pb[npos] = b; npos += 1
        # simultaneous move: snapshot the carried atoms, clear all sources, then place all arrivals
        carr = np.zeros((SS.size, k), np.bool_)
        for i in range(SS.size):
            for qq in range(k):
                a = ia[qq]
                carr[i, qq] = O[SS[i], a] if ax == 0 else O[a, SS[i]]
        for i in range(SS.size):
            for qq in range(k):
                if carr[i, qq]:
                    a = ia[qq]
                    if ax == 0:
                        O[SS[i], a] = False
                    else:
                        O[a, SS[i]] = False
        for i in range(SS.size):
            for qq in range(k):
                if carr[i, qq]:
                    b = ib[qq]
                    if ax == 0:
                        O[DD[i], b] = True
                    else:
                        O[b, DD[i]] = True
        nops += 1
        s = SS[0]; t = DD[0]
        if nops % refresh_every == 0:
            res = O & ~T
            dn = _dnear(res)
            for tt in range(nr):
                sc0[tt], sr0[tt] = _best_for_dst(O, T, dn, 0, tt, lam0, c_fix, c_per, window, ratio)
                dirty0[tt] = False
            for tt in range(nc):
                sc1[tt], sr1[tt] = _best_for_dst(O, T, dn, 1, tt, lam0, c_fix, c_per, window, ratio)
                dirty1[tt] = False
            continue
        # targeted refresh: destination lines whose holes changed, and destination lines whose cached best source
        # lost atoms (scores of all other candidates are unchanged)
        if ax == 0:
            ch_src_same = np.zeros(nr, np.bool_); ch_dst_same = np.zeros(nr, np.bool_)
            ch_src_x = np.zeros(nc, np.bool_); ch_dst_x = np.zeros(nc, np.bool_)
        else:
            ch_src_same = np.zeros(nc, np.bool_); ch_dst_same = np.zeros(nc, np.bool_)
            ch_src_x = np.zeros(nr, np.bool_); ch_dst_x = np.zeros(nr, np.bool_)
        for i in range(SS.size):
            ch_src_same[SS[i]] = True; ch_dst_same[DD[i]] = True
        for qq in range(k):
            ch_src_x[ia[qq]] = True; ch_dst_x[ib[qq]] = True
        if ax == 0:
            for tt in range(nr):
                if ch_dst_same[tt] or (sr0[tt] >= 0 and ch_src_same[sr0[tt]]):
                    dirty0[tt] = True
            for tt in range(nc):
                if ch_dst_x[tt] or (sr1[tt] >= 0 and ch_src_x[sr1[tt]]):
                    dirty1[tt] = True
        else:
            for tt in range(nc):
                if ch_dst_same[tt] or (sr1[tt] >= 0 and ch_src_same[sr1[tt]]):
                    dirty1[tt] = True
            for tt in range(nr):
                if ch_dst_x[tt] or (sr0[tt] >= 0 and ch_src_x[sr0[tt]]):
                    dirty0[tt] = True
    return ops[:nops], pa[:npos], pb[:npos], lsrc[:nlp], ldst[:nlp]


@njit(cache=True)
def _joint(O, T, dn, ax, S, Dl, lam0, allow_occ):
    """Joint order-preserving partial matching for q parallel line pairs (S[i] -> Dl[i]) sharing one map a -> b along
    the lines.  A pair (a, b) carries every reservoir atom at (a, S[i]) to (b, Dl[i]); feasible iff each such atom lands
    on a hole and no stored target atom is picked (and, strict model, empty tweezers land on empty sites)."""
    nr, nc = O.shape
    L = nc if ax == 0 else nr
    q = S.size
    Apos = np.empty(L, np.int64); m = 0
    for x in range(L):
        has = False; bad = False
        for i in range(q):
            r, c = (S[i], x) if ax == 0 else (x, S[i])
            if O[r, c]:
                if T[r, c]:
                    bad = True
                else:
                    has = True
        if has and not bad:
            Apos[m] = x; m += 1
    Bpos = np.empty(L, np.int64); n = 0
    for x in range(L):
        h = False
        for i in range(q):
            r, c = (Dl[i], x) if ax == 0 else (x, Dl[i])
            if T[r, c] and not O[r, c]:
                h = True
        if h:
            Bpos[n] = x; n += 1
    if m == 0 or n == 0:
        return -1e18, 0, np.empty(0, np.int64), np.empty(0, np.int64), 0.0
    f = np.zeros((m + 1, n + 1)); ch = np.zeros((m + 1, n + 1), np.int8)
    for ii in range(1, m + 1):
        a = Apos[ii - 1]
        for jj in range(1, n + 1):
            b = Bpos[jj - 1]
            best = f[ii - 1, jj]; c0 = 0
            if f[ii, jj - 1] > best:
                best = f[ii, jj - 1]; c0 = 1
            g = 0.0; ok = True
            for i in range(q):
                rs, cs = (S[i], a) if ax == 0 else (a, S[i])
                rd, cd = (Dl[i], b) if ax == 0 else (b, Dl[i])
                if O[rs, cs]:
                    if not (T[rd, cd] and not O[rd, cd]):
                        ok = False; break
                    g += lam0 + dn[rd, cd] - abs(S[i] - Dl[i]) - abs(a - b)
                elif not allow_occ and O[rd, cd]:
                    ok = False; break
            if ok and g > 0 and f[ii - 1, jj - 1] + g > best:
                best = f[ii - 1, jj - 1] + g; c0 = 2
            f[ii, jj] = best; ch[ii, jj] = c0
    ia = np.empty(min(m, n), np.int64); ib = np.empty(min(m, n), np.int64); k = 0
    ii, jj = m, n
    dh = 0.0
    while ii > 0 and jj > 0:
        c0 = ch[ii, jj]
        if c0 == 2:
            ia[k] = Apos[ii - 1]; ib[k] = Bpos[jj - 1]
            if abs(Apos[ii - 1] - Bpos[jj - 1]) > dh:
                dh = abs(Apos[ii - 1] - Bpos[jj - 1])
            k += 1; ii -= 1; jj -= 1
        elif c0 == 1:
            jj -= 1
        else:
            ii -= 1
    return f[m, n], k, ia[:k][::-1].copy(), ib[:k][::-1].copy(), dh


@njit(cache=True)
def _grow(O, T, dn, ax, s, t, lam0, c_fix, c_per, allow_occ, reach, qmax):
    """Start from the line pair (s, t) and greedily add parallel line pairs (within `reach` lines, order-preserving)
    while the joint score beats executing them separately."""
    nr, nc = O.shape
    nl = nr if ax == 0 else nc
    S = np.array([s], np.int64); D = np.array([t], np.int64)
    v, k, ia, ib, dh = _joint(O, T, dn, ax, S, D, lam0, allow_occ)
    dv = abs(s - t)
    cur = v - (c_fix + c_per * (math.sqrt(dv) + math.sqrt(dh)))
    while S.size < qmax:
        best = cur; bS = S; bD = D
        for ds in range(-reach, reach + 1):
            s2 = s + ds
            if s2 < 0 or s2 >= nl:
                continue
            for dt in range(ds - 1, ds + 2):          # parallel pairs: (nearly) the same offset as the first pair
                t2 = t + dt
                if t2 < 0 or t2 >= nl or (ds > 0) != (dt > 0) or ds == 0 or dt == 0:
                    continue
                dup = False
                lo_l = min(s2, t2); hi_l = max(s2, t2)
                for i in range(S.size):
                    if S[i] == s2 or D[i] == t2 or (S[i] < s2) != (D[i] < t2) or S[i] == t2 or D[i] == s2:
                        dup = True
                    lo_l = min(lo_l, min(S[i], D[i])); hi_l = max(hi_l, max(S[i], D[i]))
                if lo_l == 0 and hi_l == nl - 1:
                    dup = True                       # no common lane offset for the line tones
                if dup:
                    continue
                S2 = np.empty(S.size + 1, np.int64); D2 = np.empty(S.size + 1, np.int64)
                o = 0; placed = False
                for i in range(S.size):
                    if not placed and s2 < S[i]:
                        S2[o] = s2; D2[o] = t2; o += 1; placed = True
                    S2[o] = S[i]; D2[o] = D[i]; o += 1
                if not placed:
                    S2[o] = s2; D2[o] = t2
                v2, k2, ia2, ib2, dh2 = _joint(O, T, dn, ax, S2, D2, lam0, allow_occ)
                dv2 = 0
                for i in range(S2.size):
                    if abs(S2[i] - D2[i]) > dv2:
                        dv2 = abs(S2[i] - D2[i])
                sc = v2 - (c_fix + c_per * (math.sqrt(dv2) + math.sqrt(dh2)))
                if sc > best + 1e-9:
                    best = sc; bS = S2; bD = D2
        if bS.size == S.size:
            break
        S = bS; D = bD; cur = best
    return S, D


@njit(cache=True)
def _grow_fast(O, T, dn, ax, s, t, lam0, c_fix, c_per, allow_occ, reach, qmax, ratio):
    """Greedy extension: candidate parallel line pairs are scored cheaply against the current position map (O(k));
    the best few are re-scored with the joint DP (which re-optimises the map) and the best improving one is added."""
    nr, nc = O.shape
    nl = nr if ax == 0 else nc
    S = np.array([s], np.int64); D = np.array([t], np.int64)
    v, k, ia, ib, dh = _joint(O, T, dn, ax, S, D, lam0, allow_occ)
    if k == 0:
        return S, D
    cm0 = c_fix + c_per * (math.sqrt(abs(s - t)) + math.sqrt(dh))
    cur = v / cm0 if ratio else v - cm0
    NC = 4
    while S.size < qmax:
        cs = np.full(NC, -1e18); c2s = np.full(NC, -1, np.int64); c2t = np.full(NC, -1, np.int64)
        for ds in range(-reach, reach + 1):
            s2 = s + ds
            if ds == 0 or s2 < 0 or s2 >= nl:
                continue
            for dt in range(ds - 1, ds + 2):
                t2 = t + dt
                if dt == 0 or t2 < 0 or t2 >= nl or (ds > 0) != (dt > 0):
                    continue
                dup = False
                lo_l = min(s2, t2); hi_l = max(s2, t2)
                for i in range(S.size):
                    if S[i] == s2 or D[i] == t2 or (S[i] < s2) != (D[i] < t2) or S[i] == t2 or D[i] == s2:
                        dup = True
                    lo_l = min(lo_l, min(S[i], D[i])); hi_l = max(hi_l, max(S[i], D[i]))
                if dup or (lo_l == 0 and hi_l == nl - 1):
                    continue
                # cheap score: atoms of the new source line at mapped positions that would land on holes
                g = 0.0; nbad = 0
                for qq in range(k):
                    a = ia[qq]; b = ib[qq]
                    rs, cs_ = (s2, a) if ax == 0 else (a, s2)
                    rd, cd = (t2, b) if ax == 0 else (b, t2)
                    if O[rs, cs_] and not T[rs, cs_]:
                        if T[rd, cd] and not O[rd, cd]:
                            g += lam0 + dn[rd, cd] - abs(s2 - t2) - abs(a - b)
                        else:
                            nbad += 1
                g -= 3.0 * nbad
                # also count the new line's own reservoir atoms (the joint DP may re-map them)
                L = nc if ax == 0 else nr
                for x in range(L):
                    rs, cs_ = (s2, x) if ax == 0 else (x, s2)
                    if O[rs, cs_] and not T[rs, cs_]:
                        g += 0.25
                j = 0
                for jj in range(NC):
                    if cs[jj] < cs[j]:
                        j = jj
                if g > cs[j]:
                    cs[j] = g; c2s[j] = s2; c2t[j] = t2
        best = cur; bS = S; bD = D
        for j in range(NC):
            if c2s[j] < 0:
                continue
            s2 = c2s[j]; t2 = c2t[j]
            S2 = np.empty(S.size + 1, np.int64); D2 = np.empty(S.size + 1, np.int64)
            o = 0; placed = False
            for i in range(S.size):
                if not placed and s2 < S[i]:
                    S2[o] = s2; D2[o] = t2; o += 1; placed = True
                S2[o] = S[i]; D2[o] = D[i]; o += 1
            if not placed:
                S2[o] = s2; D2[o] = t2
            v2, k2, ia2, ib2, dh2 = _joint(O, T, dn, ax, S2, D2, lam0, allow_occ)
            dv2 = 0
            for i in range(S2.size):
                if abs(S2[i] - D2[i]) > dv2:
                    dv2 = abs(S2[i] - D2[i])
            cm2 = c_fix + c_per * (math.sqrt(dv2) + math.sqrt(dh2))
            sc = v2 / cm2 if ratio else v2 - cm2
            if sc > best + 1e-9:
                best = sc; bS = S2; bD = D2
        if bS.size == S.size:
            break
        S = bS; D = bD; cur = best
        v, k, ia, ib, dh = _joint(O, T, dn, ax, S, D, lam0, allow_occ)
    return S, D

def split_product(R, C, RT, CT, shape, tag="gt3"):
    """GapMove(s) for the product R x C -> RT x CT; if the rows (columns) span both array edges, no common lane offset
    exists and the product is split into two products (one per lane side); together they carry the same atoms."""
    nr, nc = shape
    mv = make_gap_move(R, C, RT, CT, shape, tag=tag)
    if mv is not None:
        return [mv]
    R, C, RT, CT = (np.asarray(x) for x in (R, C, RT, CT))
    out = []
    if min(R.min(), RT.min()) == 0 and max(R.max(), RT.max()) == nr - 1:
        hi = np.maximum(R, RT) >= nr - 1
        for g in (~hi, hi):
            if g.any():
                out += split_product(R[g], C, RT[g], CT, shape, tag)
        return out
    hi = np.maximum(C, CT) >= nc - 1
    for g in (~hi, hi):
        if g.any():
            out += split_product(R, C[g], RT, CT[g], shape, tag)
    return out


def plan_gt3(occ, target, cfg, name="gt3", lam0=8.0, window=12, refresh_every=16, objects=True, reach=8, qmax=10, alpha=0.0, ratio=False, merge=True, merge_window=20):
    t0 = time.perf_counter()
    O = np.asarray(occ, bool).copy(); T = np.asarray(target, bool)
    nr, nc = O.shape
    n_atoms = int(O.sum())
    lst = 1.0 - cfg.s_transport_per_site
    vac = n_atoms / cfg.tau_vacuum
    m1 = lambda d: 2.0 * math.sqrt(max(d, 0) * cfg.spacing / cfg.a_max)
    c_fix = vac * (cfg.t_pick + cfg.t_drop + 2 * m1(math.sqrt(0.5))) / lst
    c_per = vac * 2.0 * math.sqrt(cfg.spacing / cfg.a_max) / lst
    if window is None:
        window = max(nr, nc)
    allow_occ = bool(getattr(cfg, "gap_empty_onto_occupied", False) or not cfg.empty_tweezer_clearance)
    W = O.copy()
    parts = []
    lam, win = float(lam0) + alpha * c_fix, int(window)
    for _ in range(6):                       # completion passes: wider window, larger base value
        if not (T & ~W).any() or not (W & ~T).any():
            break
        r = _plan_core(W, T, lam, c_fix, c_per, win, 4 * int((T & ~W).sum()) + 10, int(refresh_every), allow_occ,
                       int(reach), int(qmax), bool(ratio))
        parts.append(r)
        lam *= 2.0; win = min(2 * win + 2, max(nr, nc))
    if parts:
        off_l = 0; off_p = 0
        OPS, PA, PB, LS, LD = [], [], [], [], []
        for o_, a_, b_, s_, d_ in parts:
            o2 = o_.copy(); o2[:, 1] += off_l
            OPS.append(o2); PA.append(a_); PB.append(b_); LS.append(s_); LD.append(d_)
            off_l += s_.size
        ops, pa, pb, ls, ld = (np.concatenate(x) if x else np.zeros(0, np.int64) for x in (OPS, PA, PB, LS, LD))
        ops = ops.reshape(-1, 4)
    else:
        ops = np.zeros((0, 4), np.int64); pa = pb = ls = ld = np.zeros(0, np.int64)
    if merge and ops.shape[0]:
        alive, RR, RT, nR, CC, CT, nC = _merge_nb(O, ops, pa, pb, ls, ld, allow_occ, int(merge_window))
    plan_s = time.perf_counter() - t0
    moves = []
    if objects and merge and ops.shape[0]:
        for i in np.flatnonzero(alive):
            r = RR[i, :nR[i]]; rt = RT[i, :nR[i]]; c = CC[i, :nC[i]]; ct = CT[i, :nC[i]]
            orr = np.argsort(r); occ_ = np.argsort(c)
            moves += split_product(r[orr], c[occ_], rt[orr], ct[occ_], O.shape)
    elif objects:
        q = 0
        for ax, l0, nl, k in ops:
            a = pa[q:q + k]; b = pb[q:q + k]; q += k
            S = list(ls[l0:l0 + nl]); D = list(ld[l0:l0 + nl])
            L = nc if ax == 0 else nr
            mk = lambda g: (make_gap_move(S, list(a[g]), D, list(b[g]), O.shape, tag="gt3") if ax == 0 else
                            make_gap_move(list(a[g]), S, list(b[g]), D, O.shape, tag="gt3"))
            mv = mk(np.arange(k))
            if mv is None:
                hi = np.maximum(a, b) >= L - 1
                gs = [g for g in (np.flatnonzero(~hi), np.flatnonzero(hi)) if g.size]
                mvs = [mk(g) for g in gs]
            else:
                mvs = [mv]
            for mv in mvs:
                if mv is None:
                    raise RuntimeError("GT3: no lane offset for an operation (planner bug)")
                O = apply_gap_move(O, mv)
                moves.append(mv)
    plan = Plan(moves, name, dict(n_moves=len(ops)))
    plan.info["complete"] = bool(W[T].all())
    plan.info["plan_time_s"] = plan_s
    plan.info["flat"] = (ops, pa, pb)
    return plan


def merge_ops(occ, moves, cfg, window=12):
    """Post-merge of gap operations (fewer AOD operations, same atoms carried): a later operation j joins an earlier
    one i when (1) j's footprint (start and end sites) is disjoint from i's and from every operation between them, so j
    can be executed at i's time, (2) the union of their row maps and column maps is a consistent order-preserving map
    with a common lane offset, and (3) the merged operation picks exactly the atoms i and j pick (cross intersections
    hold no atom); empty tweezers may come down on stored atoms only if the hardware option allows it."""
    allow_occ = getattr(cfg, "gap_empty_onto_occupied", False) or not cfg.empty_tweezer_clearance
    nr, nc = occ.shape
    ops = [dict(rm=dict(zip(m.rows, m.end_rows)), cm=dict(zip(m.cols, m.end_cols))) for m in moves]
    alive = [True] * len(ops)
    states = []
    O = np.asarray(occ, bool).copy()
    for m in moves:
        states.append(O.copy())
        O = apply_gap_move(O, m)

    def fp(op):
        f = set()
        for r, r2 in op["rm"].items():
            for c, c2 in op["cm"].items():
                f.add((r, c)); f.add((r2, c2))
        return f

    def consistent(m):
        ks = sorted(m); vs = [m[k] for k in ks]
        return len(set(vs)) == len(vs) and all(b > a for a, b in zip(vs, vs[1:]))

    def lane_ok(m, n):
        lo = min(min(m), min(m.values())); hi = max(max(m), max(m.values()))
        return not (lo == 0 and hi == n - 1)

    for i in range(len(ops)):
        if not alive[i]:
            continue
        between = set()
        for j in range(i + 1, min(len(ops), i + 1 + window)):
            if not alive[j]:
                continue
            fj = fp(ops[j])
            if fj & between or fj & fp(ops[i]):
                between |= fj
                continue
            rm = dict(ops[i]["rm"]); cm = dict(ops[i]["cm"])
            ok = True
            for k, v in ops[j]["rm"].items():
                if rm.get(k, v) != v:
                    ok = False
                rm[k] = v
            for k, v in ops[j]["cm"].items():
                if cm.get(k, v) != v:
                    ok = False
                cm[k] = v
            if not ok or not consistent(rm) or not consistent(cm) or not lane_ok(rm, nr) or not lane_ok(cm, nc):
                between |= fj
                continue
            S = states[i]
            R = sorted(rm); C = sorted(cm)
            picked = S[np.ix_(R, C)]
            want = np.zeros_like(picked)
            ri = {r: a for a, r in enumerate(R)}; ci = {c: a for a, c in enumerate(C)}
            for op in (ops[i], ops[j]):
                for r in op["rm"]:
                    for c in op["cm"]:
                        want[ri[r], ci[c]] = S[r, c] if op is ops[i] else states[j][r, c]
            if not np.array_equal(picked, want):
                between |= fj
                continue
            if not allow_occ:
                R2 = [rm[r] for r in R]; C2 = [cm[c] for c in C]
                land = S[np.ix_(R2, C2)] & ~picked
                if land.any():
                    between |= fj
                    continue
            ops[i] = dict(rm=rm, cm=cm)
            alive[j] = False
    out = []
    for k, op in enumerate(ops):
        if not alive[k]:
            continue
        R = sorted(op["rm"]); C = sorted(op["cm"])
        mv = make_gap_move(R, C, [op["rm"][r] for r in R], [op["cm"][c] for c in C], occ.shape, tag="gt3m")
        out.append(mv)
    return out


@njit(cache=True)
def _merge_nb(occ, ops, pa, pb, ls, ld, allow_occ, window):
    """Compiled post-merge on the flat schedule.  Returns padded row/col maps of the merged operations."""
    nr, nc = occ.shape
    n = ops.shape[0]
    MX = max(nr, nc)
    RR = np.full((n, MX), -1, np.int64); RT = np.full((n, MX), -1, np.int64); nR = np.zeros(n, np.int64)
    CC = np.full((n, MX), -1, np.int64); CT = np.full((n, MX), -1, np.int64); nC = np.zeros(n, np.int64)
    q = 0
    for o in range(n):
        ax, l0, nl, k = ops[o, 0], ops[o, 1], ops[o, 2], ops[o, 3]
        if ax == 0:
            for i in range(nl):
                RR[o, i] = ls[l0 + i]; RT[o, i] = ld[l0 + i]
            nR[o] = nl
            for i in range(k):
                CC[o, i] = pa[q + i]; CT[o, i] = pb[q + i]
            nC[o] = k
        else:
            for i in range(k):
                RR[o, i] = pa[q + i]; RT[o, i] = pb[q + i]
            nR[o] = k
            for i in range(nl):
                CC[o, i] = ls[l0 + i]; CT[o, i] = ld[l0 + i]
            nC[o] = nl
        q += k
    alive = np.ones(n, np.bool_)
    S = occ.copy()
    busy = np.zeros((nr, nc), np.int64)          # stamp: footprint of skipped ops between i and j
    fpi = np.zeros((nr, nc), np.int64)
    stamp = 0
    for i in range(n):
        if not alive[i]:
            continue
        stamp += 1
        # footprint of op i (current, grows with merges)
        for a in range(nR[i]):
            for b in range(nC[i]):
                fpi[RR[i, a], CC[i, b]] = stamp; fpi[RT[i, a], CT[i, b]] = stamp
        for j in range(i + 1, min(n, i + 1 + window)):
            if not alive[j]:
                continue
            clash = False
            for a in range(nR[j]):
                for b in range(nC[j]):
                    for (r, c) in ((RR[j, a], CC[j, b]), (RT[j, a], CT[j, b])):
                        if busy[r, c] == stamp or fpi[r, c] == stamp:
                            clash = True
            ok = not clash
            # consistent maps (shared tones must agree), union order-preserving
            if ok:
                for a in range(nR[j]):
                    for a2 in range(nR[i]):
                        if RR[j, a] == RR[i, a2] and RT[j, a] != RT[i, a2]:
                            ok = False
                        if RR[j, a] != RR[i, a2] and RT[j, a] == RT[i, a2]:
                            ok = False
                        if (RR[j, a] < RR[i, a2]) != (RT[j, a] < RT[i, a2]) and RR[j, a] != RR[i, a2]:
                            ok = False
                for b in range(nC[j]):
                    for b2 in range(nC[i]):
                        if CC[j, b] == CC[i, b2] and CT[j, b] != CT[i, b2]:
                            ok = False
                        if CC[j, b] != CC[i, b2] and CT[j, b] == CT[i, b2]:
                            ok = False
                        if (CC[j, b] < CC[i, b2]) != (CT[j, b] < CT[i, b2]) and CC[j, b] != CC[i, b2]:
                            ok = False
            # lane offsets of the union
            if ok:
                lo = nr; hi = -1
                for a in range(nR[i]):
                    lo = min(lo, min(RR[i, a], RT[i, a])); hi = max(hi, max(RR[i, a], RT[i, a]))
                for a in range(nR[j]):
                    lo = min(lo, min(RR[j, a], RT[j, a])); hi = max(hi, max(RR[j, a], RT[j, a]))
                if lo == 0 and hi == nr - 1:
                    ok = False
                lo = nc; hi = -1
                for b in range(nC[i]):
                    lo = min(lo, min(CC[i, b], CT[i, b])); hi = max(hi, max(CC[i, b], CT[i, b]))
                for b in range(nC[j]):
                    lo = min(lo, min(CC[j, b], CT[j, b])); hi = max(hi, max(CC[j, b], CT[j, b]))
                if lo == 0 and hi == nc - 1:
                    ok = False
            # cross intersections must hold no atom (no extra pick-up); empty tweezers' landings (strict model)
            if ok:
                for a in range(nR[i]):
                    for b in range(nC[j]):
                        shared = False
                        for b2 in range(nC[i]):
                            if CC[i, b2] == CC[j, b]:
                                shared = True
                        if not shared and S[RR[i, a], CC[j, b]]:
                            ok = False
                        if not shared and not allow_occ and not S[RR[i, a], CC[j, b]] and S[RT[i, a], CT[j, b]]:
                            ok = False
                for a in range(nR[j]):
                    shared_r = False
                    for a2 in range(nR[i]):
                        if RR[i, a2] == RR[j, a]:
                            shared_r = True
                    if shared_r:
                        continue
                    for b in range(nC[i]):
                        shared = False
                        for b2 in range(nC[j]):
                            if CC[j, b2] == CC[i, b]:
                                shared = True
                        if not shared and S[RR[j, a], CC[i, b]]:
                            ok = False
                        if not shared and not allow_occ and not S[RR[j, a], CC[i, b]] and S[RT[j, a], CT[i, b]]:
                            ok = False
            if not ok:
                for a in range(nR[j]):
                    for b in range(nC[j]):
                        busy[RR[j, a], CC[j, b]] = stamp; busy[RT[j, a], CT[j, b]] = stamp
                continue
            # merge j into i
            for a in range(nR[j]):
                dup = False
                for a2 in range(nR[i]):
                    if RR[i, a2] == RR[j, a]:
                        dup = True
                if not dup:
                    RR[i, nR[i]] = RR[j, a]; RT[i, nR[i]] = RT[j, a]; nR[i] += 1
            for b in range(nC[j]):
                dup = False
                for b2 in range(nC[i]):
                    if CC[i, b2] == CC[j, b]:
                        dup = True
                if not dup:
                    CC[i, nC[i]] = CC[j, b]; CT[i, nC[i]] = CT[j, b]; nC[i] += 1
            for a in range(nR[i]):
                for b in range(nC[i]):
                    fpi[RR[i, a], CC[i, b]] = stamp; fpi[RT[i, a], CT[i, b]] = stamp
            alive[j] = False
        # apply op i to S
        tmp = np.zeros((nR[i], nC[i]), np.bool_)
        for a in range(nR[i]):
            for b in range(nC[i]):
                tmp[a, b] = S[RR[i, a], CC[i, b]]
                S[RR[i, a], CC[i, b]] = False
        for a in range(nR[i]):
            for b in range(nC[i]):
                if tmp[a, b]:
                    S[RT[i, a], CT[i, b]] = True
    return alive, RR, RT, nR, CC, CT, nC
