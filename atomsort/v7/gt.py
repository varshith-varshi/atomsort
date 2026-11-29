"""
GT: gap-transport planner (AtomSort v7).  Our own algorithm for the optional gap-transport hardware model
(atomsort/model/gap.py; the gap-transport idea is credited to HiPARS, Winklmann & Schulz 2025 — no code from it).

Principle: with gap lanes an atom can travel from any reservoir site to any hole without passing over stored atoms, so
every hole can be filled by exactly ONE pick-up (the minimum).  The planner therefore only has to choose which reservoir
atom fills which hole and how to batch these transfers into few AOD operations, cheaply enough to stay fast at 20k atoms.

Move family ("line transfer"): one source line (a row or a column holding reservoir atoms) and one destination line
(holding holes); the source atoms are matched order-preservingly to holes (exact DP minimising the sideways travel), and
the transfer is one GapMove (half-site diagonal into the gaps, along the lanes, half-site back).  Same-line transfers
(a side atom into a hole of its own row) are included.

Greedy with exact costs from the loss and time models the planner is told: a candidate costs
    transport  (1 - s_t) * sum of path lengths   +   vacuum  n_atoms * T_move / tau
per hole it fills (pick-ups are one per hole for every candidate, so they do not change the ranking).  Candidates are
re-evaluated only for lines a move touched.

Extension (more holes per AOD operation): after a line transfer is chosen, further row (column) pairs are added to the
same operation when every atom they would carry lands on a hole and no stored target atom is picked; all pairs are tested
at once with one boolean matrix product.  Empty tweezers may come down onto stored atoms only if the hardware option
gap_empty_onto_occupied allows it.
"""
from __future__ import annotations
import math
import time
import numpy as np
from numba import njit

from ..model.gap import make_gap_move, check_gap_move, apply_gap_move
from ..model.move import Plan


@njit(cache=True)
def _match(A, B):
    """Order-preserving matching of sorted A (m) and B (n), k = min(m, n) pairs, min sum |a - b|.
    Returns (cost, ia, ib) with the matched indices."""
    m, n = A.size, B.size
    k = min(m, n)
    if k == 0:
        return 0.0, np.empty(0, np.int64), np.empty(0, np.int64)
    swap = m < n
    if swap:
        X, Y, m2, n2 = B, A, n, m
    else:
        X, Y, m2, n2 = A, B, m, n
    INF = 1e18
    f = np.full((m2 + 1, n2 + 1), INF)
    for i in range(m2 + 1):
        f[i, 0] = 0.0
    for i in range(1, m2 + 1):
        for j in range(1, min(i, n2) + 1):
            a = f[i - 1, j]
            b = f[i - 1, j - 1] + abs(X[i - 1] - Y[j - 1])
            f[i, j] = a if a <= b else b
    ix = np.empty(n2, np.int64); iy = np.empty(n2, np.int64)
    i, j = m2, n2
    while j > 0:
        if f[i, j] == f[i - 1, j] and i - 1 >= j:
            i -= 1
        else:
            ix[j - 1] = i - 1; iy[j - 1] = j - 1
            i -= 1; j -= 1
    if swap:
        return f[m2, n2], iy, ix
    return f[m2, n2], ix, iy


def _motion(d_sites, cfg):
    return 2.0 * math.sqrt(max(d_sites, 0.0) * cfg.spacing / cfg.a_max)


def plan_gt(occ, target, cfg, k_src=6, extend=True, name="gt", max_moves=None):
    t0 = time.perf_counter()
    O = np.asarray(occ, bool).copy(); T = np.asarray(target, bool)
    nr, nc = O.shape
    n_atoms = int(O.sum())
    lst = 1.0 - cfg.s_transport_per_site
    vac = n_atoms / cfg.tau_vacuum
    t_fix = cfg.t_pick + cfg.t_drop + 2 * _motion(math.sqrt(0.5), cfg)
    uniform = bool(cfg.uniform_displacement)
    moves = []

    def lines(axis):
        """per line: reservoir atom positions and hole positions along the line."""
        M = O if axis == 0 else O.T
        Tt = T if axis == 0 else T.T
        res = [np.flatnonzero(M[i] & ~Tt[i]).astype(np.float64) for i in range(M.shape[0])]
        hol = [np.flatnonzero(Tt[i] & ~M[i]).astype(np.float64) for i in range(M.shape[0])]
        return res, hol

    RES = {0: None, 1: None}; HOL = {0: None, 1: None}
    for ax in (0, 1):
        RES[ax], HOL[ax] = lines(ax)

    def refresh(axis, idx):
        M = O if axis == 0 else O.T
        Tt = T if axis == 0 else T.T
        RES[axis][idx] = np.flatnonzero(M[idx] & ~Tt[idx]).astype(np.float64)
        HOL[axis][idx] = np.flatnonzero(Tt[idx] & ~M[idx]).astype(np.float64)

    def evaluate(axis, s, t):
        A, B = RES[axis][s], HOL[axis][t]
        if A.size == 0 or B.size == 0:
            return None
        if uniform:
            # U model: one shared sideways shift for the whole operation
            best = None
            for dc in np.unique((B[:, None] - A[None, :]).ravel()):
                sel = np.isin(A + dc, B)
                k = int(sel.sum())
                if k and (best is None or k > best[0] or (k == best[0] and abs(dc) < abs(best[1]))):
                    best = (k, dc, sel)
            if best is None:
                return None
            k, dc, sel = best
            ia = np.flatnonzero(sel); ib = np.searchsorted(B, A[ia] + dc)
            hcost = k * abs(dc); hmax = abs(dc)
        else:
            hcost, ia, ib = _match(A, B)
            k = ia.size
            hmax = float(np.abs(A[ia] - B[ib]).max()) if k else 0.0
        dv = abs(s - t)
        T_move = t_fix + _motion(dv, cfg) + _motion(hmax, cfg)
        cost = (lst * (k * (dv + math.sqrt(2.0)) + hcost) + vac * T_move) / k
        return cost, ia, ib, T_move

    def candidates(axis, t):
        """best transfer into destination line t of this axis from the k_src nearest source lines (+ itself)."""
        if HOL[axis][t].size == 0:
            return None
        n = nr if axis == 0 else nc
        srcs = [i for i in range(n) if RES[axis][i].size]
        srcs.sort(key=lambda i: abs(i - t))
        best = None
        for s in srcs[:k_src]:
            e = evaluate(axis, s, t)
            if e is not None and (best is None or e[0] < best[0]):
                best = (e[0], s, e)
        return best

    cache = {}
    for ax, n in ((0, nr), (1, nc)):
        for t in range(n):
            cache[(ax, t)] = candidates(ax, t)
    steps = 0
    while (T & ~O).any():
        live = [(v[0], k) for k, v in cache.items() if v is not None]
        if not live:
            break
        _, (ax, t) = min(live)
        _, s, (cost, ia, ib, Tm) = cache[(ax, t)]
        A, B = RES[ax][s], HOL[ax][t]
        src = A[ia].astype(int); dst = B[ib].astype(int)
        if ax == 0:
            R, C, R2, C2 = [s], list(src), [t], list(dst)
        else:
            R, C, R2, C2 = list(src), [s], list(dst), [t]
        if extend:
            R, C, R2, C2 = _extend(O, T, R, C, R2, C2, cfg, uniform)
        mv = make_gap_move(R, C, R2, C2, O.shape, tag="gt")
        ok = mv is not None and check_gap_move(O, mv, cfg)[0]
        if not ok and extend:
            # fall back to the plain line transfer
            if ax == 0:
                R, C, R2, C2 = [s], list(src), [t], list(dst)
            else:
                R, C, R2, C2 = list(src), [s], list(dst), [t]
            mv = make_gap_move(R, C, R2, C2, O.shape, tag="gt")
            ok = mv is not None and check_gap_move(O, mv, cfg)[0]
        if not ok:
            cache[(ax, t)] = None                  # cannot be executed as such; drop this candidate
            continue
        O = apply_gap_move(O, mv)
        moves.append(mv)
        steps += 1
        touched_r = set(R) | set(R2); touched_c = set(C) | set(C2)
        for r in touched_r:
            refresh(0, r)
        for c in touched_c:
            refresh(1, c)
        # re-evaluate destination lines whose holes changed or whose nearby sources changed
        for r in range(nr):
            if r in touched_r or any(abs(r - x) <= 2 * k_src for x in touched_r):
                cache[(0, r)] = candidates(0, r)
        for c in range(nc):
            if c in touched_c or any(abs(c - x) <= 2 * k_src for x in touched_c):
                cache[(1, c)] = candidates(1, c)
        if max_moves is not None and steps >= max_moves:
            break
    plan = Plan(moves, name, dict(n_moves=len(moves)))
    plan.info["complete"] = bool(O[T].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


def _extend(O, T, R, C, R2, C2, cfg, uniform):
    """Add row pairs (then column pairs) to the operation while every newly carried atom lands on a hole."""
    allow_occ = getattr(cfg, "gap_empty_onto_occupied", False) or not cfg.empty_tweezer_clearance
    nr, nc = O.shape
    for axis in (0, 1):
        while True:
            if axis == 0:
                cur_s, cur_t, oth_s, oth_t = R, R2, C, C2
                Msrc = O[:, oth_s]; Tsrc = T[:, oth_s]
                Mdst = O[:, oth_t]; Tdst = T[:, oth_t]
                n = nr
            else:
                cur_s, cur_t, oth_s, oth_t = C, C2, R, R2
                Msrc = O[oth_s, :].T; Tsrc = T[oth_s, :].T
                Mdst = O[oth_t, :].T; Tdst = T[oth_t, :].T
                n = nc
            carry = Msrc & ~Tsrc                     # (n, k) atoms that would be carried from a new source line
            bad_src = (Msrc & Tsrc).any(1)           # would pick a stored target atom
            hole = Tdst & ~Mdst                      # (n, k) holes on a new destination line
            occd = Mdst
            # pair (s2, t2) feasible iff carry[s2] => hole[t2] (and, strict, ~carry[s2] => ~occd[t2])
            viol = carry.astype(np.int32) @ (~hole).T.astype(np.int32)
            if not allow_occ:
                viol += (~carry).astype(np.int32) @ occd.T.astype(np.int32)
            gain = carry.sum(1)
            ok = (viol == 0) & (gain[:, None] > 0) & ~bad_src[:, None]
            used_s = set(cur_s); used_t = set(cur_t)
            best = None
            for s2, t2 in zip(*np.nonzero(ok)):
                if s2 in used_s or t2 in used_t:
                    continue
                # order: every existing pair must keep the same relative order
                if any((s2 < a) != (t2 < b) for a, b in zip(cur_s, cur_t)):
                    continue
                g = int(gain[s2])
                if best is None or g > best[0] or (g == best[0] and abs(s2 - t2) < abs(best[1] - best[2])):
                    best = (g, int(s2), int(t2))
            if best is None:
                break
            _, s2, t2 = best
            pairs = sorted(zip(list(cur_s) + [s2], list(cur_t) + [t2]))
            if uniform and len(set(b - a for a, b in pairs)) > 1:
                break
            ns, nt = [a for a, _ in pairs], [b for _, b in pairs]
            if axis == 0:
                R, R2 = ns, nt
            else:
                C, C2 = ns, nt
    return R, C, R2, C2


# ================================================================================================ GT2 (structured, fast)
def _regions(O, T, box):
    """Assign every hole to the reservoir region at its nearest target edge (0 top, 1 bottom, 2 left, 3 right) and
    rebalance when a region has fewer atoms than holes."""
    r0, r1, c0, c1 = box
    nr, nc = O.shape
    H = np.argwhere(T & ~O)
    if H.size == 0:
        return H, np.zeros(0, int), [0, 0, 0, 0]
    d = np.stack([H[:, 0] - r0 + 1, r1 - H[:, 0] + 1, H[:, 1] - c0 + 1, c1 - H[:, 1] + 1], 1).astype(float)
    res = O & ~T
    sup = [int(res[:r0, :].sum()), int(res[r1 + 1:, :].sum()), int(res[r0:r1 + 1, :c0].sum()), int(res[r0:r1 + 1, c1 + 1:].sum())]
    reg = np.argmin(d, 1)
    for _ in range(4 * len(H)):
        cnt = np.bincount(reg, minlength=4)
        over = [g for g in range(4) if cnt[g] > sup[g]]
        if not over:
            break
        g = over[0]
        idx = np.flatnonzero(reg == g)
        # move the hole whose next-best region costs least extra
        alt = d[idx].copy(); alt[:, g] = np.inf
        for gg in range(4):
            if cnt[gg] >= sup[gg]:
                alt[:, gg] = np.inf
        if not np.isfinite(alt).any():
            break
        j = np.argmin((alt - d[idx, g][:, None]).min(1))
        reg[idx[j]] = int(np.argmin(alt[j]))
    return H, reg, sup


def plan_gt2(occ, target, cfg, name="gt2", extend=True, ext_slack=2.0, check=False, w_move=6.0, select="all", slack_src=0):
    t0 = time.perf_counter()
    O = np.asarray(occ, bool).copy(); T = np.asarray(target, bool)
    rr, cc = np.nonzero(T)
    box = (int(rr.min()), int(rr.max()), int(cc.min()), int(cc.max()))
    r0, r1, c0, c1 = box
    nr, nc = O.shape
    uniform = bool(cfg.uniform_displacement)
    H, reg, sup = _regions(O, T, box)
    want = np.zeros(O.shape, np.int8) - 1                  # region that should fill each hole
    if H.size:
        want[H[:, 0], H[:, 1]] = reg
    # source selection: in each region only the atoms nearest the target block are used (as many as the region's
    # holes, + slack_src); the transport-optimal assignment uses (almost) exactly this set
    usable = O & ~T
    if select == "near" and H.size:
        S = np.argwhere(O & ~T)
        sreg = np.where(S[:, 0] < r0, 0, np.where(S[:, 0] > r1, 1, np.where(S[:, 1] < c0, 2, 3)))
        dist = (np.maximum(r0 - S[:, 0], 0) + np.maximum(S[:, 0] - r1, 0) + np.maximum(c0 - S[:, 1], 0)
                + np.maximum(S[:, 1] - c1, 0))
        usable = np.zeros_like(O)
        cnt = np.bincount(reg, minlength=4)
        for g in range(4):
            idx = np.flatnonzero(sreg == g)
            take = idx[np.argsort(dist[idx], kind="stable")[:cnt[g] + slack_src]]
            usable[S[take, 0], S[take, 1]] = True
    moves = []

    def src_lines(g):
        if g == 0:
            return [(0, s) for s in range(r0 - 1, -1, -1)]
        if g == 1:
            return [(0, s) for s in range(r1 + 1, nr)]
        if g == 2:
            return [(1, s) for s in range(c0 - 1, -1, -1)]
        return [(1, s) for s in range(c1 + 1, nc)]

    def line_atoms(ax, s, g):
        if ax == 0:
            v = O[s] & ~T[s] & usable[s]
        else:
            v = O[:, s] & ~T[:, s] & usable[:, s]
            if g in (2, 3):
                v = v.copy(); v[:r0] = False; v[r1 + 1:] = False      # corners belong to the top/bottom regions
        return np.flatnonzero(v).astype(np.float64)

    def line_holes(ax, t, g):
        v = (T[t] & ~O[t] & (want[t] == g)) if ax == 0 else (T[:, t] & ~O[:, t] & (want[:, t] == g))
        return np.flatnonzero(v).astype(np.float64)

    for g in (0, 1, 2, 3):
        ax = 0 if g < 2 else 1
        dst = list(range(r0, r1 + 1)) if ax == 0 else list(range(c0, c1 + 1))
        if g in (1, 3):
            dst = dst[::-1]                                   # from the region's edge inward
        srcs = src_lines(g)
        for t in dst:
            while True:
                B = line_holes(ax, t, g)
                if B.size == 0:
                    break
                best = None
                n_tried = 0
                for (_, s) in srcs:
                    if n_tried >= 8:
                        break
                    A = line_atoms(ax, s, g)
                    if A.size == 0:
                        continue
                    n_tried += 1
                    if uniform:
                        dvals = np.unique((B[:, None] - A[None, :]).ravel())
                        cand = None
                        for dc in dvals:
                            sel = np.isin(A + dc, B); k = int(sel.sum())
                            if k and (cand is None or k > cand[0] or (k == cand[0] and abs(dc) < abs(cand[1]))):
                                cand = (k, dc, sel)
                        k, dc, sel = cand
                        ia = np.flatnonzero(sel); ib = np.searchsorted(B, A[ia] + dc); hc = k * abs(dc)
                    else:
                        hc, ia, ib = _match(A, B)
                        k = ia.size
                    score = (hc + k * abs(s - t) + w_move) / k  # travel per hole + a per-move charge
                    if best is None or score < best[0]:
                        best = (score, s, A[ia].astype(int), B[ib].astype(int))
                if best is None:
                    break
                _, s, src, dstp = best
                if ax == 0:
                    R, C, R2, C2 = [s], list(src), [t], list(dstp)
                else:
                    R, C, R2, C2 = list(src), [s], list(dstp), [t]
                if extend and not uniform:
                    R, C, R2, C2 = _extend_capped(O, T, want, R, C, R2, C2, cfg, ax, g, box, ext_slack)
                mv = make_gap_move(R, C, R2, C2, O.shape, tag=f"gt2-{g}")
                if mv is None or (check and not check_gap_move(O, mv, cfg)[0]):
                    if ax == 0:
                        R, C, R2, C2 = [s], list(src), [t], list(dstp)
                    else:
                        R, C, R2, C2 = list(src), [s], list(dstp), [t]
                    mv = make_gap_move(R, C, R2, C2, O.shape, tag=f"gt2-{g}")
                    if mv is None:
                        break
                O = apply_gap_move(O, mv)
                moves.append(mv)
    # leftovers (a region ran dry): any remaining hole from any reservoir line, nearest first
    if (T & ~O).any():
        rest = plan_gt(O, T, cfg, extend=False, name=name)
        moves += rest.moves
        for mv in rest.moves:
            O = apply_gap_move(O, mv)
    plan = Plan(moves, name, dict(n_moves=len(moves)))
    plan.info["complete"] = bool(O[T].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


def _extend_capped(O, T, want, R, C, R2, C2, cfg, ax, g, box, slack):
    """Add further source/destination line pairs to the operation (rows for row transfers, columns for column
    transfers) when every newly carried atom lands on a hole of the same region and its path is no longer than the
    operation's current longest path + slack (so the extension does not trade transport for fewer moves)."""
    allow_occ = getattr(cfg, "gap_empty_onto_occupied", False) or not cfg.empty_tweezer_clearance
    if ax == 0:
        lines_s, lines_t, oth_s, oth_t = list(R), list(R2), list(C), list(C2)
        Ms, Ts_, Md, Td, Wd = O[:, oth_s], T[:, oth_s], O[:, oth_t], T[:, oth_t], want[:, oth_t]
    else:
        lines_s, lines_t, oth_s, oth_t = list(C), list(C2), list(R), list(R2)
        Ms, Ts_, Md, Td, Wd = O[oth_s, :].T, T[oth_s, :].T, O[oth_t, :].T, T[oth_t, :].T, want[oth_t, :].T
    horiz = np.abs(np.asarray(oth_s) - np.asarray(oth_t))
    cur_len = max(abs(a - b) for a, b in zip(lines_s, lines_t)) + horiz.max(initial=0)
    carry = Ms & ~Ts_
    bad = (Ms & Ts_).any(1)
    hole = Td & ~Md if slack < 0 else Td & ~Md & (Wd == g)
    viol = carry.astype(np.float32) @ (~hole).T.astype(np.float32)
    if not allow_occ:
        viol += (~carry).astype(np.float32) @ Md.T.astype(np.float32)
    gain = carry.sum(1)
    ok = (viol < 0.5) & (gain[:, None] > 0) & ~bad[:, None]
    cand = []
    for s2, t2 in zip(*np.nonzero(ok)):
        if slack >= 0 and abs(int(s2) - int(t2)) + horiz.max(initial=0) > cur_len + slack:
            continue
        if slack < 0 and abs(int(s2) - int(t2)) > cur_len + (-slack):
            continue
        cand.append((-int(gain[s2]), abs(int(s2) - int(t2)), int(s2), int(t2)))
    cand.sort()
    for _, _, s2, t2 in cand:
        if s2 in lines_s or t2 in lines_t:
            continue
        if any((s2 < a) != (t2 < b) for a, b in zip(lines_s, lines_t)):
            continue
        lines_s.append(s2); lines_t.append(t2)
    pairs = sorted(zip(lines_s, lines_t))
    ls, lt = [a for a, _ in pairs], [b for _, b in pairs]
    if ax == 0:
        return ls, list(C), lt, list(C2)
    return list(R), ls, list(R2), lt
