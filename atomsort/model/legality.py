"""
The legality checker: GROUND TRUTH for every planner.

A move (R, C, d) on occupancy ``occ`` is legal iff ALL of the following hold
(see PROBLEM_SPEC.md section 3 for the formal statement):

 L1  R, C non-empty, strictly increasing, inside the grid, not all displacements 0.
 L2  AOD tone rules: in the U model all tones share one displacement.  In both
     models neighbouring tones in R (and in C) are >= ``min_tone_sep_sites``
     apart at the start AND at the end of the move; for simultaneous linear
     ramps the gap is a linear function of time, so it then never drops below
     the minimum in between -> tones never cross.  Tone budgets respected.
 L3  Every tweezer destination (r+dr_i, c+dc_j) lies inside the grid.
 L4  At least one atom is picked (no wasted moves).
 L5  Stationary atoms = atoms NOT at an R x C intersection.  No loaded tweezer
     (and, if ``empty_tweezer_clearance``, no empty tweezer) may pass within
     ``clearance_sites`` of a stationary atom, endpoint included.  This
     forbids: landing on an occupied site, flying over an occupied site and
     sweeping an empty tweezer over an atom (accidental pickup / heating).
 L6  Spectators: every atom at an intersection IS moved -- that is the
     physics.  The checker therefore needs no "intent"; planners that want to
     leave an atom alone must choose R, C so it is not at an intersection.
     ``check_move(..., expected=mask)`` optionally verifies the planner's intent.

Moving atoms never collide with each other: two tweezers differ in their
row tone or their column tone, and by L2 that coordinate difference stays
>= min_tone_sep_sites >= 1 site > clearance for the whole move.

Monotonicity (used by the simulator): if a move is legal for ``occ`` it is
also legal for any ``occ' <= occ`` with at least one picked atom left,
because removing atoms only removes obstacles.  So a plan stays executable
when atoms are lost mid-plan.
"""
from __future__ import annotations
from functools import lru_cache
import math
import numpy as np

from ..config import Config, DEFAULT
from .move import Move, Plan


class IllegalMoveError(RuntimeError):
    pass


@lru_cache(maxsize=4096)
def path_offsets(dr: int, dc: int, clearance: float) -> np.ndarray:
    """Lattice offsets o != (0,0) within ``clearance`` of the segment [0, d].

    Returned as an int array of shape (k, 2).  The endpoint (dr, dc) is always
    included (distance 0), so "destination must be free" is part of L5.
    """
    eps = 1e-9
    d = np.array([dr, dc], float)
    L2 = float(d @ d)
    pad = int(math.ceil(clearance))
    rr = np.arange(min(0, dr) - pad, max(0, dr) + pad + 1)
    cc = np.arange(min(0, dc) - pad, max(0, dc) + pad + 1)
    G = np.stack(np.meshgrid(rr, cc, indexing="ij"), -1).reshape(-1, 2).astype(float)
    t = np.clip((G @ d) / L2, 0.0, 1.0)
    dist = np.linalg.norm(G - t[:, None] * d, axis=1)
    keep = (dist < clearance - eps) | np.all(G == d, axis=1)
    keep &= ~np.all(G == 0, axis=1)
    out = G[keep].astype(int)
    out.setflags(write=False)          # cached: must not be modified by callers
    return out


def _rc_mask(shape, R, C):
    m = np.zeros(shape, bool)
    m[np.ix_(R, C)] = True
    return m


def check_move(occ: np.ndarray, mv: Move, cfg: Config = DEFAULT, expected: np.ndarray | None = None):
    """Return (ok: bool, reason: str).  Pure function, does not modify ``occ``."""
    nr, nc = occ.shape
    R = np.asarray(mv.rows, int)
    C = np.asarray(mv.cols, int)
    dR = np.asarray(mv.dr, int)
    dC = np.asarray(mv.dc, int)
    # L1
    if R.size == 0 or C.size == 0:
        return False, "L1: empty row or column set"
    if np.any(np.diff(R) <= 0) or np.any(np.diff(C) <= 0):
        return False, "L1: tone lists must be strictly increasing"
    if R[0] < 0 or R[-1] >= nr or C[0] < 0 or C[-1] >= nc:
        return False, "L1: tone outside grid"
    if cfg.uniform_displacement and not mv.uniform:
        return False, "L2: per-tone displacements not allowed in the uniform (U) move model"
    # L2 -- tone order and separation at start AND end (=> throughout, for linear ramps)
    sep = cfg.min_tone_sep_sites
    for start, end in ((R, R + dR), (C, C + dC)):
        if start.size > 1 and (np.diff(start).min() < sep or np.diff(end).min() < sep):
            return False, "L2: AOD tones cross or come closer than min_tone_sep_sites"
    if cfg.max_row_tones is not None and R.size > cfg.max_row_tones:
        return False, "L2: too many row tones"
    if cfg.max_col_tones is not None and C.size > cfg.max_col_tones:
        return False, "L2: too many column tones"
    # L3
    Re, Ce = R + dR, C + dC
    if Re.min() < 0 or Re.max() >= nr or Ce.min() < 0 or Ce.max() >= nc:
        return False, "L3: a tweezer destination leaves the grid"
    rc = _rc_mask(occ.shape, R, C)
    picked = occ & rc
    # L4
    if not picked.any():
        return False, "L4: move picks no atom"
    if np.all(dR == 0) and np.all(dC == 0):
        return False, "L1: zero displacement"
    if expected is not None and not np.array_equal(picked, expected):
        return False, "L6: picked set differs from planner's intended set (spectator pickup)"
    # L5 -- clearance from stationary atoms, grouped by per-tweezer displacement
    static = occ & ~rc
    if static.any():
        for a in np.unique(dR):
            ri = R[dR == a]
            for b in np.unique(dC):
                if a == 0 and b == 0:
                    # tones that do not move: atoms are picked and put back in place;
                    # their tweezer sits still, nothing to sweep over.
                    continue
                ci = C[dC == b]
                sub = np.zeros((ri.size, ci.size), bool) if not cfg.empty_tweezer_clearance else None
                if cfg.empty_tweezer_clearance:
                    pr, pc = np.repeat(ri, ci.size), np.tile(ci, ri.size)
                else:
                    sub = occ[np.ix_(ri, ci)]
                    pr, pc = np.nonzero(sub)
                    pr, pc = ri[pr], ci[pc]
                if pr.size == 0:
                    continue
                offs = path_offsets(int(a), int(b), cfg.clearance_sites)
                rr = pr[:, None] + offs[None, :, 0]
                cc = pc[:, None] + offs[None, :, 1]
                inb = (rr >= 0) & (rr < nr) & (cc >= 0) & (cc < nc)
                hit = np.zeros(rr.shape, bool)
                hit[inb] = static[rr[inb], cc[inb]]
                if hit.any():
                    i, j = np.argwhere(hit)[0]
                    return False, (f"L5: tweezer from ({pr[i]},{pc[i]}) passes/lands within clearance of "
                                   f"stationary atom at ({rr[i, j]},{cc[i, j]})")
    return True, "ok"


def apply_move(occ: np.ndarray, mv: Move, cfg: Config = DEFAULT, check: bool = True,
               ids: np.ndarray | None = None):
    """Apply a move.  Returns new occupancy (and new id map if ``ids`` given).

    ``ids`` is an int array with an atom identifier per site (-1 = empty); it
    lets the loss model follow individual atoms through a plan.
    """
    if check:
        ok, why = check_move(occ, mv, cfg)
        if not ok:
            raise IllegalMoveError(why)
    R = np.asarray(mv.rows, int)
    C = np.asarray(mv.cols, int)
    Re = R + np.asarray(mv.dr, int)
    Ce = C + np.asarray(mv.dc, int)
    sub = occ[np.ix_(R, C)]
    new = occ.copy()
    new[np.ix_(R, C)] = False
    new[np.ix_(Re, Ce)] |= sub
    if ids is None:
        return new
    sid = ids[np.ix_(R, C)].copy()
    nid = ids.copy()
    nid[np.ix_(R, C)] = -1
    blk = nid[np.ix_(Re, Ce)]
    nid[np.ix_(Re, Ce)] = np.where(sub, sid, blk)
    return new, nid


def validate_plan(occ: np.ndarray, plan: Plan | list, cfg: Config = DEFAULT, target: np.ndarray | None = None):
    """Replay a plan through the checker.

    Returns dict(legal, first_illegal, reason, final, filled).  ``filled`` is
    whether every target site is occupied at the end (None if no target).
    """
    moves = plan.moves if isinstance(plan, Plan) else plan
    cur = occ.copy()
    for k, mv in enumerate(moves):
        ok, why = check_move(cur, mv, cfg)
        if not ok:
            return dict(legal=False, first_illegal=k, reason=why, final=cur, filled=None)
        cur = apply_move(cur, mv, cfg, check=False)
    filled = None if target is None else bool(np.all(cur[target]))
    return dict(legal=True, first_illegal=None, reason="ok", final=cur, filled=filled)
