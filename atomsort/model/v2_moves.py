"""
v2 move type for the EXTENDED model X1: a single-tweezer multi-segment move.

PathMove(r, c, segs): pick the atom at (r, c), translate it along the straight
segments segs = ((dr1, dc1), (dr2, dc2), ...) one after the other (stopping
at each corner), drop it at the final site.

Legality (``check_path_move``), all with the v1 clearance rule:
  P1  extended model enabled, 1 <= #segments <= max_segments, no zero segment;
  P2  an atom sits at the start site;
  P3  every waypoint (corner and end) lies inside the grid;
  P4  every segment keeps >= clearance_sites from every OTHER atom
      (path_offsets of that segment, endpoint included) -> no fly-over, no
      landing on atoms, corners must be empty sites.
The moving atom is the only one picked (single tweezer), so there are no
spectators and no empty tweezers.

``brute_force_check`` is an independent geometric implementation (continuous
point-to-segment distances) used to validate ``check_path_move`` on random moves.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np

from ..model.legality import path_offsets


@dataclass(frozen=True)
class PathMove:
    r: int
    c: int
    segs: tuple
    tag: str = ""

    @property
    def waypoints(self):
        pts = [(self.r, self.c)]
        for dr, dc in self.segs:
            pr, pc = pts[-1]
            pts.append((pr + dr, pc + dc))
        return pts

    @property
    def end(self):
        return self.waypoints[-1]

    @property
    def seg_lengths(self):
        return [math.hypot(dr, dc) for dr, dc in self.segs]

    @property
    def length(self):
        return float(sum(self.seg_lengths))

    # duck-typing helpers so generic code can treat it like a 1-atom move
    @property
    def rows(self):
        return (self.r,)

    @property
    def cols(self):
        return (self.c,)


def check_path_move(occ, mv: PathMove, cfg):
    nr, nc = occ.shape
    if not getattr(cfg, "allow_multisegment", False):
        return False, "P1: multi-segment moves need the extended model (V2Config.allow_multisegment)"
    if not (1 <= len(mv.segs) <= cfg.max_segments):
        return False, "P1: number of segments out of range"
    if any(dr == 0 and dc == 0 for dr, dc in mv.segs):
        return False, "P1: zero-length segment"
    if not (0 <= mv.r < nr and 0 <= mv.c < nc) or not occ[mv.r, mv.c]:
        return False, "P2: no atom at start"
    others = occ.copy()
    others[mv.r, mv.c] = False
    pts = mv.waypoints
    for (pr, pc), (dr, dc) in zip(pts[:-1], mv.segs):
        er, ec = pr + dr, pc + dc
        if not (0 <= er < nr and 0 <= ec < nc):
            return False, "P3: waypoint outside grid"
        offs = path_offsets(int(dr), int(dc), cfg.clearance_sites)
        rr = pr + offs[:, 0]
        cc = pc + offs[:, 1]
        inb = (rr >= 0) & (rr < nr) & (cc >= 0) & (cc < nc)
        if others[rr[inb], cc[inb]].any():
            return False, f"P4: segment from ({pr},{pc}) by ({dr},{dc}) passes/lands near an atom"
    return True, "ok"


def apply_path_move(occ, mv: PathMove, ids=None):
    new = occ.copy()
    new[mv.r, mv.c] = False
    er, ec = mv.end
    new[er, ec] = True
    if ids is None:
        return new
    nid = ids.copy()
    nid[er, ec] = ids[mv.r, mv.c]
    nid[mv.r, mv.c] = -1
    return new, nid


def brute_force_check(occ, mv: PathMove, cfg):
    """Independent geometric checker: exact point-to-segment distance of every
    other atom to every segment (no lattice-offset tables)."""
    nr, nc = occ.shape
    if not getattr(cfg, "allow_multisegment", False) or not (1 <= len(mv.segs) <= cfg.max_segments):
        return False
    if any(dr == 0 and dc == 0 for dr, dc in mv.segs):
        return False
    if not (0 <= mv.r < nr and 0 <= mv.c < nc) or not occ[mv.r, mv.c]:
        return False
    atoms = [(r, c) for r, c in zip(*np.nonzero(occ)) if (r, c) != (mv.r, mv.c)]
    A = np.array(atoms, float).reshape(-1, 2)
    pts = mv.waypoints
    for (p0, p1) in zip(pts[:-1], pts[1:]):
        if not (0 <= p1[0] < nr and 0 <= p1[1] < nc):
            return False
        a = np.array(p0, float); b = np.array(p1, float)
        d = b - a
        if A.size:
            t = np.clip(((A - a) @ d) / (d @ d), 0, 1)
            dist = np.linalg.norm(A - (a + t[:, None] * d), axis=1)
            if (dist < cfg.clearance_sites - 1e-9).any():
                return False
    return True
