"""v6 line planner (LP): Python wrapper around atomsort/v6/line_nb.py (see its docstring for what is ours)."""
from __future__ import annotations
import math
import time
import numpy as np

from ..config import Config, DEFAULT
from ..model.move import Move, Plan
from ..planners.base import register

DEFAULTS = dict(hole_pref=True, res_pref=True, row_mode=0, w_move=None, passes=100)


def _w(cfg, w_move):
    if w_move is not None:
        return float(w_move)
    return (1 - cfg.s_handoff ** 2) / max(1e-12, 1 - cfg.s_transport_per_site)


def plan_line(occ, target, cfg: Config = DEFAULT, dop=None, hole_pref=True, res_pref=True, row_mode=0, w_move=None,
              passes=100, repair=True, first_only=False, hole_passes=0, name="v6-line"):
    from .line_nb import plan_line_nb
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    target = np.ascontiguousarray(target, dtype=np.bool_)
    if cfg.min_tone_sep_sites > 1:
        raise ValueError("v6-line needs min_tone_sep_sites == 1")
    d = dop or 2 ** 62
    for cap in (cfg.max_col_tones, cfg.max_row_tones):
        if cap is not None:
            d = min(d, cap)
    uniform = bool(cfg.uniform_displacement)
    ax, ln, off, src, dsp, O, st = plan_line_nb(occ, target, int(d), uniform, int(passes), bool(hole_pref),
                                                bool(res_pref), int(row_mode), _w(cfg, w_move), bool(first_only), int(hole_passes))
    t_kernel = time.perf_counter() - t0
    moves = []
    for k in range(ax.size):
        s_, d_ = src[off[k]:off[k + 1]].tolist(), dsp[off[k]:off[k + 1]].tolist()
        line = (int(ln[k]),)
        dv = (d_[0],) * len(d_) if uniform else tuple(d_)
        if ax[k] == 0:
            moves.append(Move.fast(line, tuple(s_), (0,), dv, "v6-rows"))
        else:
            moves.append(Move.fast(tuple(s_), line, dv, (0,), "v6-cols"))
    info = dict(n_row_lines=int(st[0]), n_col_lines=int(st[1]), n_row_moves=int(st[2]), n_col_moves=int(st[3]),
                kernel_s=t_kernel)
    if repair and not first_only and not O[target].all() and O.sum() >= target.sum():
        from ..v4.rt_core import plan_rt
        from ..model.v2_eval import v2_apply
        rp = plan_rt(O, target, cfg)
        for m in rp.moves:
            O = v2_apply(O, m, cfg)
        moves += list(rp.moves)
        info["n_repair_moves"] = len(rp.moves)
    info["complete"] = bool(O[target].all())
    info["plan_time_s"] = time.perf_counter() - t0
    return Plan(moves, name, info)


@register("v6-line")
def _v6_line(occ, target, cfg: Config = DEFAULT):
    return plan_line(occ, target, cfg)


def plan_line2(occ, target, cfg: Config = DEFAULT, hole_pref=True, res_pref=True, row_mode=1, w_move=None, passes=100,
               hole_passes=0, multi=True, repair=True, name="v6-line2"):
    """LP2: the row phase collapsed to one order-preserving map per row (each atom picked up at most once), both
    phases executed by the shared line engine (atomsort/planners/lines.execute_line_phase): per-tone moves, one or more
    lines per move in the P model; displacement-labelled rank-1 multi-line moves in the U model."""
    from .line_nb import row_assign_nb, line_map_disp_nb, col_assign_nb
    from ..planners import lines
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    target = np.ascontiguousarray(target, dtype=np.bool_)
    O1 = row_assign_nb(occ, target, int(passes), bool(hole_pref), bool(res_pref), int(row_mode), int(hole_passes))
    D = line_map_disp_nb(occ, O1)
    plan = Plan(planner=name)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=multi, tag="v6-rows")
    plan.extend(mv); nrm = len(mv)
    Dv = col_assign_nb(np.ascontiguousarray(cur), target, _w(cfg, w_move))
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=multi, tag="v6-cols")
    plan.extend(mv)
    plan.info.update(n_row_moves=nrm, n_col_moves=len(mv))
    if repair and not cur[target].all() and cur.sum() >= target.sum():
        from ..v4.rt_core import plan_rt
        from ..model.v2_eval import v2_apply
        rp = plan_rt(cur, target, cfg)
        for m in rp.moves:
            cur = v2_apply(cur, m, cfg)
        plan.extend(rp.moves)
        plan.info["n_repair_moves"] = len(rp.moves)
    plan.info["complete"] = bool(cur[target].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


@register("v6-line2")
def _v6_line2(occ, target, cfg: Config = DEFAULT):
    return plan_line2(occ, target, cfg)


def _moves_from_flat(ax, lines_buf, loff, pos, dsp, off, uniform, tag):
    moves = []
    for q in range(ax.size):
        L = tuple(lines_buf[loff[q]:loff[q + 1]].tolist())
        S = tuple(pos[off[q]:off[q + 1]].tolist())
        d = dsp[off[q]:off[q + 1]].tolist()
        dv = (d[0],) * len(d) if uniform else tuple(d)
        zero = (0,) * len(L)
        if ax[q] == 0:
            moves.append(Move.fast(L, S, zero, dv, tag))
        else:
            moves.append(Move.fast(S, L, dv, zero, tag))
    return moves


def plan_line3(occ, target, cfg: Config = DEFAULT, row_mode=1, w_move=None, passes=100, dop=None, repair=True,
               objects=True, subset=True, name="v6-line3"):
    """LP3 = LP2's assignment (collapsed row map, minimal-movers column map) with the fast paths for large arrays:
    O(k log k) window column map for contiguous targets and the compiled per-line executor (exec_lines_nb).
    objects=False returns the flat move buffers in plan.info["flat"] (what an AOD tone schedule needs) without
    building Python Move objects; plan.moves is then empty."""
    from .line_nb import row_assign_nb, line_map_disp_nb, col_assign_fast_nb, exec_lines_nb
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    target = np.ascontiguousarray(target, dtype=np.bool_)
    if cfg.min_tone_sep_sites > 1:
        raise ValueError("v6 line planner needs min_tone_sep_sites == 1")
    d = dop or 2 ** 62
    for cap in (cfg.max_col_tones, cfg.max_row_tones):
        if cap is not None:
            d = min(d, cap)
    uniform = bool(cfg.uniform_displacement)
    O1 = row_assign_nb(occ, target, int(passes), True, True, int(row_mode), 0)
    D = line_map_disp_nb(occ, O1)
    r = exec_lines_nb(occ, D, 0, uniform, int(d), bool(subset))
    t_first = time.perf_counter() - t0                         # all row moves are known here (first move earlier)
    cur = r[6]
    Dv = col_assign_fast_nb(np.ascontiguousarray(cur), target, _w(cfg, w_move))
    c = exec_lines_nb(np.ascontiguousarray(cur), Dv, 1, uniform, int(d), bool(subset))
    cur = c[6]
    t_kernel = time.perf_counter() - t0
    plan = Plan(planner=name)
    info = dict(n_row_moves=int(r[0].size), n_col_moves=int(c[0].size), kernel_s=t_kernel, rows_done_s=t_first)
    if objects:
        plan.extend(_moves_from_flat(*r[:6], uniform, "v6-rows"))
        plan.extend(_moves_from_flat(*c[:6], uniform, "v6-cols"))
    else:
        info["flat"] = (r[:6], c[:6])
    if repair and not cur[target].all() and cur.sum() >= target.sum():
        from ..v4.rt_core import plan_rt
        from ..model.v2_eval import v2_apply
        rp = plan_rt(cur, target, cfg)
        for m in rp.moves:
            cur = v2_apply(cur, m, cfg)
        plan.extend(rp.moves)
        info["n_repair_moves"] = len(rp.moves)
    info["complete"] = bool(cur[target].all())
    info["plan_time_s"] = time.perf_counter() - t0
    plan.info.update(info)
    return plan


@register("v6-line3")
def _v6_line3(occ, target, cfg: Config = DEFAULT):
    return plan_line3(occ, target, cfg)


def flat_cost(flat, n_atoms, cfg):
    """First-order expected loss of a flat plan under cfg (pick-ups + transport + vacuum during sorting; the
    bang-bang time model of the planner config): used to pick between two candidate plans without building objects."""
    pu = 1 - cfg.s_handoff ** 2
    st = 1 - cfg.s_transport_per_site
    picks = 0.0
    dist = 0.0
    T = 0.0
    for (ax, lines_buf, loff, pos, dsp, off) in flat:
        nl = np.diff(loff).astype(float)
        npos = np.diff(off).astype(float)
        picks += float((nl * npos).sum())
        a = np.abs(dsp).astype(float)
        seg = np.repeat(np.arange(ax.size), np.diff(off))
        dmax = np.zeros(ax.size); np.maximum.at(dmax, seg, a)
        dist += float((a * np.repeat(nl, np.diff(off))).sum())
        T += float((cfg.t_pick + cfg.t_drop + 2.0 * np.sqrt(dmax * cfg.spacing / cfg.a_max)).sum())
    return picks * pu + dist * st + n_atoms * (1 - math.exp(-T / cfg.tau_vacuum))


def plan_line4(occ, target, cfg: Config = DEFAULT, orient="best", **kw):
    """LP4 = LP3 in the better of two orientations (rows-then-columns, or the transposed problem), chosen by
    flat_cost. orient in {'best', 'rows', 'cols'}."""
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    target = np.ascontiguousarray(target, dtype=np.bool_)
    n = int(occ.sum())
    cands = []
    if orient in ("best", "rows"):
        cands.append(("rows", plan_line3(occ, target, cfg, objects=False, repair=False, **kw)))
    if orient in ("best", "cols"):
        cands.append(("cols", plan_line3(np.ascontiguousarray(occ.T), np.ascontiguousarray(target.T), cfg,
                                         objects=False, repair=False, **kw)))
    best = min(cands, key=lambda c: (not c[1].info["complete"], flat_cost(c[1].info["flat"], n, cfg)))
    which, pl = best
    (r, c) = pl.info["flat"]
    uniform = bool(cfg.uniform_displacement)
    if which == "cols":                                  # transpose back: swap axis labels
        r = (1 - r[0],) + tuple(r[1:]); c = (1 - c[0],) + tuple(c[1:])
    t_flat = time.perf_counter() - t0
    plan = Plan(planner="v6-line4")
    plan.extend(_moves_from_flat(*r, uniform, "v6-rows"))
    plan.extend(_moves_from_flat(*c, uniform, "v6-cols"))
    plan.info.update(orientation=which, flat_s=t_flat, complete=pl.info["complete"])
    if not pl.info["complete"] and occ.sum() >= target.sum():
        from ..v4.rt_core import plan_rt
        from ..model.v2_eval import v2_apply
        cur = occ.copy()
        for m in plan.moves:
            cur = v2_apply(cur, m, cfg)
        rp = plan_rt(cur, target, cfg)
        for m in rp.moves:
            cur = v2_apply(cur, m, cfg)
        plan.extend(rp.moves)
        plan.info["n_repair_moves"] = len(rp.moves)
        plan.info["complete"] = bool(cur[target].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan
