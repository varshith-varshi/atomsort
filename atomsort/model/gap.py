"""
Gap-transport moves (v7, optional hardware model "G").

Idea credited to HiPARS (J. Winklmann and M. Schulz, IEEE QCE 2025, arXiv:2509.12083): AOD traps may leave the lattice
lines and travel in the gaps between the rows and columns of static traps, so a carried atom never passes over a
stored atom.  This module is our own implementation (no code from the HiPARS repository).

A GapMove is one AOD operation: row tones R and column tones C (sorted integer start sites) follow a polyline of
waypoints that is common to all tones of an axis, sub-step by sub-step:

    rows[k] (len(R) floats) and cols[k] (len(C) floats), k = 0..m;   rows[0] = R, cols[0] = C (integers),
    rows[m], cols[m] = final sites (integers).

During sub-step k every tweezer (r, c) at the intersection of row tone i and column tone j moves on a straight line from
(rows[k-1][i], cols[k-1][j]) to (rows[k][i], cols[k][j]); all tones start and stop together.  Every atom at an
intersection at the start is picked up (spectator rule, as for ordinary moves) and dropped at its final site.

Legality (``check_gap_move``):
  G0  the hardware option is on: cfg.gap_transport and the site pitch cfg.spacing >= cfg.gap_min_spacing;
  G1  >= 2 waypoints, start and end integer, row/column tones strictly increasing with separation >= min_tone_sep_sites
      at every waypoint (so tones never cross: linear ramps), within the grid [0, n-1] at every waypoint; tone budgets;
  G2  at least one atom is picked;
  G3  clearance: every tweezer path (carried atoms, and empty tweezers if cfg.empty_tweezer_clearance) keeps a
      Euclidean distance >= cfg.gap_clearance_sites (default 0.5 site: a gap lane) from every stationary atom during
      every sub-step, except an empty tweezer's own final site when cfg.gap_empty_onto_occupied;
  G4  a carried atom never ends on a stationary atom (no two atoms in one trap).
Time:  t_pick + t_drop + sum_k motion_time(hypot(max_i |drow_i|, max_j |dcol_j|))  (stop at every waypoint).
Loss:  each carried atom: s_handoff^2 * s_transport^(its own path length in sites).
"""
from __future__ import annotations
import math
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class GapMove:
    rows: tuple            # start row sites (sorted ints)
    cols: tuple            # start column sites (sorted ints)
    row_path: tuple        # waypoints: tuple of tuples of floats, row_path[0] == rows
    col_path: tuple
    tag: str = ""

    @property
    def end_rows(self):
        return tuple(int(round(x)) for x in self.row_path[-1])

    @property
    def end_cols(self):
        return tuple(int(round(x)) for x in self.col_path[-1])

    def substeps(self):
        """Per sub-step: (max |drow|, max |dcol|) and the per-tone displacement arrays."""
        out = []
        for k in range(1, len(self.row_path)):
            dr = np.abs(np.asarray(self.row_path[k]) - np.asarray(self.row_path[k - 1]))
            dc = np.abs(np.asarray(self.col_path[k]) - np.asarray(self.col_path[k - 1]))
            out.append((dr, dc))
        return out

    def seg_dists(self):
        """Duration-relevant distance of every sub-step (the farthest tweezer)."""
        return [math.hypot(dr.max(initial=0.0), dc.max(initial=0.0)) for dr, dc in self.substeps()]

    def tweezer_dists(self):
        """Path length (sites) of every tweezer, shape (len(rows), len(cols))."""
        tot = np.zeros((len(self.rows), len(self.cols)))
        for dr, dc in self.substeps():
            tot += np.hypot(dr[:, None], dc[None, :])
        return tot


def gap_path(R, C, R2, C2, nr, nc):
    """Canonical lane route for a product move (R -> R2, C -> C2, both order-preserving):
    half-site diagonal into the gaps, rows along column lanes, columns along row lanes, half-site diagonal back.
    Sub-steps with no motion are dropped.  Lane offset +0.5 unless that would leave the grid."""
    R, C, R2, C2 = (np.asarray(x, float) for x in (R, C, R2, C2))
    sr = 0.5 if max(R.max(), R2.max()) + 0.5 <= nr - 1 else -0.5
    sc = 0.5 if max(C.max(), C2.max()) + 0.5 <= nc - 1 else -0.5
    if min(R.min(), R2.min()) + sr < 0 or min(C.min(), C2.min()) + sc < 0:
        return None
    wr = [R, R + sr, R2 + sr, R2 + sr, R2]
    wc = [C, C + sc, C + sc, C2 + sc, C2]
    pr, pc = [tuple(wr[0])], [tuple(wc[0])]
    for a, b in zip(wr[1:], wc[1:]):
        if np.allclose(a, pr[-1]) and np.allclose(b, pc[-1]):
            continue
        pr.append(tuple(a)); pc.append(tuple(b))
    return tuple(pr), tuple(pc)


def make_gap_move(R, C, R2, C2, shape, tag="gap"):
    """Fast constructor of the canonical lane route (pure Python tuples)."""
    nr, nc = shape
    R = [int(x) for x in R]; C = [int(x) for x in C]; R2 = [int(x) for x in R2]; C2 = [int(x) for x in C2]
    sr = 0.5 if max(max(R), max(R2)) + 0.5 <= nr - 1 else -0.5
    sc = 0.5 if max(max(C), max(C2)) + 0.5 <= nc - 1 else -0.5
    if min(min(R), min(R2)) + sr < 0 or min(min(C), min(C2)) + sc < 0:
        return None
    w = [(tuple(float(x) for x in R), tuple(float(x) for x in C)),
         (tuple(x + sr for x in R), tuple(x + sc for x in C)),
         (tuple(x + sr for x in R2), tuple(x + sc for x in C)),
         (tuple(x + sr for x in R2), tuple(x + sc for x in C2)),
         (tuple(float(x) for x in R2), tuple(float(x) for x in C2))]
    pr, pc = [w[0][0]], [w[0][1]]
    for a, b in w[1:]:
        if a == pr[-1] and b == pc[-1]:
            continue
        pr.append(a); pc.append(b)
    return GapMove(tuple(R), tuple(C), tuple(pr), tuple(pc), tag)


def _seg_point_dist(ax, ay, bx, by, px, py):
    """Distance from points (px, py) to the segment a-b (vectorised over points)."""
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    if L2 == 0:
        return np.hypot(px - ax, py - ay)
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / L2, 0.0, 1.0)
    return np.hypot(px - (ax + t * vx), py - (ay + t * vy))


def check_gap_move(occ, mv: GapMove, cfg):
    nr, nc = occ.shape
    if not getattr(cfg, "gap_transport", False):
        return False, "G0: gap transport disabled in this hardware model"
    if cfg.spacing < getattr(cfg, "gap_min_spacing", float("inf")) - 1e-12:
        return False, "G0: site pitch below the minimum spacing for gap transport"
    m = len(mv.row_path)
    if m < 2 or len(mv.col_path) != m:
        return False, "G1: need >= 2 waypoints"
    R = np.asarray(mv.rows, int); C = np.asarray(mv.cols, int)
    if R.size == 0 or C.size == 0:
        return False, "G1: empty tone set"
    if not (np.allclose(mv.row_path[0], R) and np.allclose(mv.col_path[0], C)):
        return False, "G1: path must start at the tone sites"
    for w in (mv.row_path[-1], mv.col_path[-1]):
        if not np.allclose(w, np.round(w)):
            return False, "G1: final positions must be sites"
    sep = cfg.min_tone_sep_sites
    for k in range(m):
        for w, n in ((np.asarray(mv.row_path[k], float), nr), (np.asarray(mv.col_path[k], float), nc)):
            if w.size > 1 and np.diff(w).min() < sep - 1e-9:
                return False, "G1: tones cross or come closer than min_tone_sep_sites"
            if w.min() < -1e-9 or w.max() > n - 1 + 1e-9:
                return False, "G1: tone outside the grid"
    if cfg.max_row_tones is not None and R.size > cfg.max_row_tones:
        return False, "G1: too many row tones"
    if cfg.max_col_tones is not None and C.size > cfg.max_col_tones:
        return False, "G1: too many column tones"
    picked = np.zeros_like(occ); picked[np.ix_(R, C)] = occ[np.ix_(R, C)]
    if not picked.any():
        return False, "G2: move picks no atom"
    static = occ & ~picked
    clr = getattr(cfg, "gap_clearance_sites", 0.5)
    allow_empty_on_occ = getattr(cfg, "gap_empty_onto_occupied", False)
    sub = occ[np.ix_(R, C)]
    Re, Ce = np.asarray(mv.end_rows), np.asarray(mv.end_cols)
    # G4 / landing of empty tweezers
    land = static[np.ix_(Re, Ce)]
    if (land & sub).any():
        return False, "G4: a carried atom lands on a stationary atom"
    if (land & ~sub).any() and cfg.empty_tweezer_clearance and not allow_empty_on_occ:
        return False, "G3: an empty tweezer lands on a stationary atom"
    sr, sc = np.nonzero(static)
    if sr.size == 0:
        return True, "ok"
    check_empty = cfg.empty_tweezer_clearance
    for k in range(1, m):
        r0 = np.asarray(mv.row_path[k - 1], float); r1 = np.asarray(mv.row_path[k], float)
        c0 = np.asarray(mv.col_path[k - 1], float); c1 = np.asarray(mv.col_path[k], float)
        last = k == m - 1
        for i in range(R.size):
            lo_r, hi_r = min(r0[i], r1[i]) - clr - 1, max(r0[i], r1[i]) + clr + 1
            rsel = (sr >= lo_r) & (sr <= hi_r)
            if not rsel.any():
                continue
            for j in range(C.size):
                carried = bool(sub[i, j])
                if not carried and not check_empty:
                    continue
                lo_c, hi_c = min(c0[j], c1[j]) - clr - 1, max(c0[j], c1[j]) + clr + 1
                sel = rsel & (sc >= lo_c) & (sc <= hi_c)
                if not sel.any():
                    continue
                px, py = sr[sel].astype(float), sc[sel].astype(float)
                d = _seg_point_dist(r0[i], c0[j], r1[i], c1[j], px, py)
                if last and not carried and allow_empty_on_occ:
                    # an empty tweezer may come down onto a stored atom: ignore that atom only
                    d = np.where((px == Re[i]) & (py == Ce[j]), np.inf, d)
                if (d < clr - 1e-9).any():
                    t = int(np.argmin(d))
                    return False, (f"G3: tweezer ({R[i]},{C[j]}) passes within {d[t]:.2f} site of stationary atom "
                                   f"({int(px[t])},{int(py[t])}) in sub-step {k}")
    return True, "ok"


def apply_gap_move(occ, mv: GapMove, ids=None):
    R, C = np.asarray(mv.rows), np.asarray(mv.cols)
    Re, Ce = np.asarray(mv.end_rows), np.asarray(mv.end_cols)
    sub = occ[np.ix_(R, C)].copy()
    new = occ.copy()
    new[np.ix_(R, C)] = False
    new[np.ix_(Re, Ce)] |= sub
    if ids is None:
        return new
    sid = ids[np.ix_(R, C)].copy()
    nid = ids.copy(); nid[np.ix_(R, C)] = -1
    blk = nid[np.ix_(Re, Ce)]
    nid[np.ix_(Re, Ce)] = np.where(sub, sid, blk)
    return new, nid
