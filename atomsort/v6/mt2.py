"""
v6 candidate planner MT2: minimal-transfer two-phase planning (ours), for any target shape.

Motivation (results/m5/GAP_ANALYSIS.md): in the regimes where lean PSCA beats v5, v5 is either pick-up heavy (S1
picks lr1 / Tetris, whose water-filling row phase moves many atoms) or move heavy (the v4-rt core and its relay mode
move few atoms but use many AOD moves, which costs vacuum loss on slow hardware). MT2 aims at both: few pick-ups AND
one AOD move per line.

1. Row phase (minimal transfer). Each target column c needs need[c] atoms (its number of target sites; any shape).
   A deficit is fixed by a CHAIN in one row: the nearest donor atom (in a column with surplus) and the k atoms between
   it and the empty site shift one atom-slot towards the site. Column counts of the intermediate columns are unchanged,
   the donor column loses one, c gains one; cost k + 1 pick-ups. Chains are chosen greedily by
       (k + 1) + lam * (vertical distance from the row to the nearest target site of column c)
   (generalises atomsort/planners/lines.assign_min_rows from rectangles to arbitrary targets). Each atom moves at most
   once in this phase, so the row phase is one order-preserving map per row.
2. Column phase (minimal movers). Each target column maps its atoms order-preservingly onto all its target sites (extra
   atoms to non-target sites), minimising  w_move * (#atoms that move) + total displacement  (exact DP). With the
   default w_move = (1 - s_h^2) / (1 - s_t) ~= 10 sites this is the loss-model price of one pick-up in sites.
3. Execution: the shared line-phase engine (atomsort/planners/lines.execute_line_phase): in the P model each line's
   movers go in one move (per-tone displacements) and lines with compatible displacements share a move; in the U model
   equal-displacement groups (rank-1 multi-line moves). Order preservation makes every move legal.
4. Repair: if the row phase could not supply a column (rare), the remaining holes are filled by the v4-rt core.
"""
from __future__ import annotations
import math
import time
import numpy as np

from ..config import Config, DEFAULT
from ..model.move import Plan
from ..planners import lines
from ..planners.base import register

try:
    import numba as nb
    HAVE_NUMBA = True
except Exception:          # pragma: no cover
    HAVE_NUMBA = False


def _prefix(mat):
    P = np.zeros((mat.shape[0], mat.shape[1] + 1), np.int32)
    np.cumsum(mat, axis=1, out=P[:, 1:])
    return P


def vertical_distance(target):
    """vdist[r, c] = |r - nearest target row of column c| (0 for columns without target sites)."""
    nr, nc = target.shape
    out = np.zeros((nr, nc))
    rows = np.arange(nr)
    for c in np.flatnonzero(target.any(0)):
        t = np.flatnonzero(target[:, c])
        out[:, c] = np.abs(rows[:, None] - t[None, :]).min(1)
    return out


def assign_rows_min(occ, need, vdist, lam=0.5, max_pass=6):
    """Row phase: pending horizontal displacement D (0 = no move). See module docstring, step 1."""
    nr, nc = occ.shape
    O = occ.copy()
    D = np.zeros(occ.shape, int)
    moved = np.zeros(occ.shape, bool)
    cnt = O.sum(0).astype(int)
    has_need = need > 0
    for _ in range(max_pass):
        progress = False
        deficit = np.where(has_need, need - cnt, 0)
        for c in np.argsort(-deficit, kind="stable"):
            if not has_need[c] or need[c] - cnt[c] <= 0:
                continue
            donor_col = (cnt > need) & (cnt > 0)
            V = O & ~moved & donor_col[None, :]
            P, Pm = _prefix(O), _prefix(moved)
            cand = []
            empty = ~O[:, c]
            if c > 0:
                has = V[:, :c].any(1)
                a = c - 1 - np.argmax(V[:, :c][:, ::-1], axis=1)
                rr = np.flatnonzero(empty & has); aa = a[rr]
                k = P[rr, c] - P[rr, aa + 1]
                clean = (Pm[rr, c] - Pm[rr, aa]) == 0
                rr, aa, k = rr[clean], aa[clean], k[clean]
                cand += list(zip((k + 1 + lam * vdist[rr, c]).tolist(), rr.tolist(), aa.tolist()))
            if c < nc - 1:
                has = V[:, c + 1:].any(1)
                a = c + 1 + np.argmax(V[:, c + 1:], axis=1)
                rr = np.flatnonzero(empty & has); aa = a[rr]
                k = P[rr, aa] - P[rr, c + 1]
                clean = (Pm[rr, aa + 1] - Pm[rr, c + 1]) == 0
                rr, aa, k = rr[clean], aa[clean], k[clean]
                cand += list(zip((k + 1 + lam * vdist[rr, c]).tolist(), rr.tolist(), aa.tolist()))
            cand.sort()
            used = set()
            for cost, r, a in cand:
                if need[c] - cnt[c] <= 0:
                    break
                if r in used or O[r, c] or not O[r, a] or moved[r, a]:
                    continue
                if not (cnt[a] > need[a]):
                    continue
                lo, hi = (a, c) if a < c else (c, a)
                seg = np.flatnonzero(O[r, lo:hi + 1]) + lo
                if moved[r, seg].any():
                    continue
                new_pos = np.append(seg[1:], c) if a < c else np.insert(seg[:-1], 0, c)
                O[r, seg] = False
                O[r, new_pos] = True
                D[r, seg] = new_pos - seg
                moved[r, new_pos] = True
                cnt[a] -= 1; cnt[c] += 1
                used.add(r)
                progress = True
        if not progress:
            break
    return D, O


if HAVE_NUMBA:
    @nb.njit(cache=True)
    def _col_dp(xs, is_t, n, w):
        """Order-preserving map of sorted positions xs onto sites that include every target site (is_t);
        cost = w * #moved + total |displacement|. Returns y, or y[0] = -1e9 if infeasible."""
        k = xs.size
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
        y = np.full(k, -1, np.int64)
        if k == 0:
            return y
        if f[k, n] >= INF / 2:
            y[0] = -(10 ** 9)
            return y
        i, j = k, n
        while i > 0:
            site = j - 1
            d = abs(xs[i - 1] - site)
            c = f[i - 1, j - 1] + d + (w if d > 0 else 0.0)
            if abs(f[i, j] - c) <= 1e-9:
                y[i - 1] = site
                i -= 1
            j -= 1
        return y


def assign_columns_min(O, target, w_move):
    """Column phase: pending vertical displacement (rows x cols). See module docstring, step 2."""
    nr, nc = O.shape
    D = np.zeros(O.shape, int)
    for c in np.flatnonzero(target.any(0)):
        ys = np.flatnonzero(O[:, c]).astype(np.int64)
        T = np.flatnonzero(target[:, c])
        if ys.size == 0:
            continue
        is_t = target[:, c].copy()
        if ys.size < T.size:                         # under-supplied (repair fills the rest): centred subset
            s0 = (T.size - ys.size) // 2
            is_t[:] = False
            is_t[T[s0:s0 + ys.size]] = True
        y = _col_dp(ys, is_t, nr, float(w_move))
        if y[0] == -(10 ** 9):
            continue
        D[ys, c] = y - ys
    return D


def plan_mt2(occ, target, cfg: Config = DEFAULT, lam=0.5, w_move=None, multi=True, repair=True, name="mt2"):
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=bool)
    target = np.ascontiguousarray(target, dtype=bool)
    if w_move is None:
        w_move = (1 - cfg.s_handoff ** 2) / max(1e-12, 1 - cfg.s_transport_per_site)
    need = target.sum(0).astype(int)
    vd = vertical_distance(target)
    D, _ = assign_rows_min(occ, need, vd, lam)
    plan = Plan(planner=name)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=multi, tag="mt2-rows")
    plan.extend(mv); n_rows = len(mv)
    Dv = assign_columns_min(cur, target, w_move)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=multi, tag="mt2-cols")
    plan.extend(mv)
    plan.info.update(n_row_moves=n_rows, n_col_moves=len(mv), w_move=w_move, lam=lam)
    if repair and not cur[target].all() and cur.sum() >= target.sum():
        from ..v4.rt_core import plan_rt
        from ..model.legality import apply_move
        rp = plan_rt(cur, target, cfg)
        for m in rp.moves:
            cur = apply_move(cur, m, cfg, check=False) if not hasattr(m, "segs") else _apply_any(cur, m, cfg)
        plan.extend(rp.moves)
        plan.info["n_repair_moves"] = len(rp.moves)
    plan.info["complete"] = bool(cur[target].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


def _apply_any(cur, m, cfg):
    from ..model.v2_eval import v2_apply
    return v2_apply(cur, m, cfg)


@register("mt2")
def _mt2(occ, target, cfg: Config = DEFAULT):
    return plan_mt2(occ, target, cfg)
