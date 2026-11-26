"""
v3 idea 1+6: parallel column supply from RESERVOIR rows only (original model).

Diagnosis from v2 (DECISION_LOG V2-12): in the column-supply hybrid the supply
relays cost 342 moves / 42 ms -- they run one at a time.  Here the same job
(raise every target column's atom count to H) is done ONLY by horizontal
order-preserving chain transfers inside rows OUTSIDE the target rows, so
  * target-row atoms are never moved horizontally (no double moves), and
  * every reservoir row's transfers form one order-preserving line map, which
    v1's parallel line executor runs in ONE move per row (P model) or a few
    rank-1 rectangles per displacement (U model).
Then v1's parallel column phase, then relay repair for leftovers.
"""
from __future__ import annotations
import time
import numpy as np

from ..model.move import Plan
from .base import register, REGISTRY
from . import lines
from . import planners as v1p
from .lines import _prefix
from .singles import reorder_batch


def reservoir_chain_supply(occ, box, max_chain=6, lam=0.5, state=None, target_rows=False):
    """Like v1 lines.assign_min_rows (chain transfers) but only in rows outside the
    target rows (unless ``target_rows``), with a cap on chain length.
    ``state`` = (O, D, moved) lets a second pass continue from the first one
    (atoms already moved are never moved again, chains never pass them).
    Returns the horizontal pending matrix D (w.r.t. the ORIGINAL positions)."""
    r0, r1, c0, c1 = box
    H = r1 - r0
    nr, nc = occ.shape
    if state is None:
        O = occ.copy(); D = np.zeros(occ.shape, int); moved = np.zeros(occ.shape, bool)
    else:
        O, D, moved = state
    cnt = O.sum(0)
    rows_ok = np.ones(nr, bool)
    if not target_rows:
        rows_ok[r0:r1] = False
    dist_row = np.maximum(np.maximum(r0 - np.arange(nr), np.arange(nr) - (r1 - 1)), 0).astype(float)
    cols = np.arange(nc)
    in_band = (cols >= c0) & (cols < c1)
    for _ in range(8):
        progress = False
        for c in np.argsort(-(np.where(in_band, H - cnt, -10 ** 6)), kind="stable"):
            need = H - cnt[c]
            if not in_band[c] or need <= 0:
                continue
            donor_col = (~in_band) | (cnt > H)
            V = O & ~moved & donor_col[None, :] & rows_ok[:, None]
            P = _prefix(O); Pm = _prefix(moved)
            empty = ~O[:, c] & rows_ok
            cand = []
            if c > 0:
                has = V[:, :c].any(1); a = c - 1 - np.argmax(V[:, :c][:, ::-1], axis=1)
                rr = np.flatnonzero(empty & has); aa = a[rr]
                k = P[rr, c] - P[rr, aa + 1]
                ok = ((Pm[rr, c] - Pm[rr, aa]) == 0) & (k + 1 <= max_chain)
                cand += list(zip((k[ok] + 1 + lam * dist_row[rr[ok]]).tolist(), rr[ok].tolist(), aa[ok].tolist()))
            if c < nc - 1:
                has = V[:, c + 1:].any(1); a = c + 1 + np.argmax(V[:, c + 1:], axis=1)
                rr = np.flatnonzero(empty & has); aa = a[rr]
                k = P[rr, aa] - P[rr, c + 1]
                ok = ((Pm[rr, aa + 1] - Pm[rr, c + 1]) == 0) & (k + 1 <= max_chain)
                cand += list(zip((k[ok] + 1 + lam * dist_row[rr[ok]]).tolist(), rr[ok].tolist(), aa[ok].tolist()))
            cand.sort()
            used = set()
            for cost, r, a in cand:
                if need <= 0:
                    break
                if r in used or O[r, c] or not O[r, a] or moved[r, a] or (in_band[a] and cnt[a] <= H):
                    continue
                lo, hi = (a, c) if a < c else (c, a)
                seg = np.flatnonzero(O[r, lo:hi + 1]) + lo
                if moved[r, seg].any():
                    continue
                new_pos = np.append(seg[1:], c) if a < c else np.insert(seg[:-1], 0, c)
                O[r, seg] = False; O[r, new_pos] = True
                D[r, seg] = new_pos - seg        # unmoved atoms: current position == original position
                moved[r, new_pos] = True
                cnt[a] -= 1; cnt[c] += 1
                need -= 1; used.add(r); progress = True
        if not progress:
            break
    if state is not None:
        return D, (O, D, moved)
    return D


def _plan(occ, target, cfg, max_chain, name, second_pass=False, repair="relay", fast=False, batch=True):
    from .v2_paths import route_relay
    from .singles import hungarian_singles
    t0 = time.perf_counter()
    box = v1p._box(target)
    if second_pass:
        st = (occ.copy(), np.zeros(occ.shape, int), np.zeros(occ.shape, bool))
        _, st = reservoir_chain_supply(occ, box, max_chain=max_chain, state=st)
        D, st = reservoir_chain_supply(occ, box, max_chain=max_chain, state=st, target_rows=True)
    else:
        D = reservoir_chain_supply(occ, box, max_chain=max_chain)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    holes_before_repair = int((target & ~cur).sum())
    if not cur[target].all():
        if repair == "relay":
            rest, cur_r, _ = route_relay(cur, target, cfg, "segments", strict_disjoint=not fast, fast=fast)
        else:
            rest, cur_r = hungarian_singles(cur, target, cfg)
        if batch:
            rep, cur = reorder_batch(cur, rest, cfg, tag="repair")
        else:
            rep, cur = rest, cur_r
        moves += rep
    p = Plan(moves, name, dict(complete=bool(cur[target].all()), holes_before_repair=holes_before_repair))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


@register("v3-ressup")
def plan_v3_ressup(occ, target, cfg):
    return _plan(occ, target, cfg, 6, "v3-ressup")


@register("v3-ressup12")
def plan_v3_ressup12(occ, target, cfg):
    return _plan(occ, target, cfg, 12, "v3-ressup12")


@register("v3-ressup3")
def plan_v3_ressup3(occ, target, cfg):
    return _plan(occ, target, cfg, 3, "v3-ressup3")


@register("v3-ressup3-2p")
def plan_v3_ressup3_2p(occ, target, cfg):
    """reservoir rows first, then a second chain pass in ALL rows for residual deficits."""
    return _plan(occ, target, cfg, 3, "v3-ressup3-2p", second_pass=True)


@register("v3-ressup3-h")
def plan_v3_ressup3_h(occ, target, cfg):
    """as v3-ressup3 but Hungarian+domino repair (faster to plan)."""
    return _plan(occ, target, cfg, 3, "v3-ressup3-h", repair="hungarian")


@register("v3-ressup3-2p-h")
def plan_v3_ressup3_2p_h(occ, target, cfg):
    return _plan(occ, target, cfg, 3, "v3-ressup3-2p-h", second_pass=True, repair="hungarian")


@register("v3-fast")
def plan_v3_fast(occ, target, cfg):
    """v3-ressup3 with the fast relay repair (non-disjoint rounds, cheap exact hop checks)."""
    return _plan(occ, target, cfg, 3, "v3-fast", fast=True)


@register("v3-fast-nb")
def plan_v3_fast_nb(occ, target, cfg):
    """as v3-fast, repair hops not batched (sequential singles)."""
    return _plan(occ, target, cfg, 3, "v3-fast-nb", fast=True, batch=False)
