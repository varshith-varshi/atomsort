"""Move representation.

One AOD move = (R, C, dR, dC):
  * R   sorted tuple of row indices that get an AOD row tone,
  * C   sorted tuple of column indices that get an AOD column tone,
  * dR  displacement of each row tone   (tuple, one entry per row in R),
  * dC  displacement of each column tone (tuple, one entry per column in C).
Tweezers appear at all |R|*|C| intersections; the tweezer at (R[i], C[j])
travels by (dR[i], dC[j]).  EVERY atom sitting at an intersection is
picked up (the "spectator" issue -- see legality.py), transported, dropped.

Two move models (Config.uniform_displacement, DECISION_LOG D2):
  U  (default, the problem spec): all dR equal and all dC equal, i.e. one
     common displacement d = (dr, dc) for the whole group.
  P  ("per-tone", as in Endres 2016 / Tetris / PSCA hardware): each tone
     ramps to its own final frequency; tones keep their order and minimum
     separation at start and end (hence, for linear interpolation, during
     the whole move).

Pass scalars for the uniform case: ``Move((0, 2), (1, 3), 0, 1)``.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math
import numpy as np


def _tup(x, n):
    if np.isscalar(x):
        return (int(x),) * n
    t = tuple(int(v) for v in x)
    if len(t) != n:
        raise ValueError("per-tone displacement length mismatch")
    return t


@dataclass(frozen=True)
class Move:
    rows: tuple
    cols: tuple
    dr: object = 0          # int (uniform) or per-row-tone tuple
    dc: object = 0          # int (uniform) or per-column-tone tuple
    tag: str = ""           # free-form label written by the planner (phase name etc.)

    def __post_init__(self):
        rows = tuple(int(r) for r in self.rows)
        cols = tuple(int(c) for c in self.cols)
        object.__setattr__(self, "rows", rows)
        object.__setattr__(self, "cols", cols)
        object.__setattr__(self, "dr", _tup(self.dr, len(rows)))
        object.__setattr__(self, "dc", _tup(self.dc, len(cols)))

    @classmethod
    def fast(cls, rows: tuple, cols: tuple, dr: tuple, dc: tuple, tag: str = ""):
        """Trusted constructor (planner internals): arguments are already int tuples."""
        m = object.__new__(cls)
        object.__setattr__(m, "rows", rows)
        object.__setattr__(m, "cols", cols)
        object.__setattr__(m, "dr", dr)
        object.__setattr__(m, "dc", dc)
        object.__setattr__(m, "tag", tag)
        return m

    # -- helpers ---------------------------------------------------------
    @property
    def uniform(self) -> bool:
        return len(set(self.dr)) <= 1 and len(set(self.dc)) <= 1

    @property
    def d(self):
        """Common displacement (only for uniform moves)."""
        if not self.uniform:
            raise ValueError("non-uniform move has no single displacement")
        return (self.dr[0] if self.dr else 0, self.dc[0] if self.dc else 0)

    @property
    def dist_sites(self) -> float:
        """Duration-relevant distance: the longest tweezer trajectory.

        All tones share one time profile (they start/stop together), so the
        move lasts as long as its longest tweezer path."""
        return math.hypot(max(abs(v) for v in self.dr), max(abs(v) for v in self.dc))

    def tweezer_dists(self) -> np.ndarray:
        """|R| x |C| array of per-tweezer travel distance (sites)."""
        return np.hypot(np.asarray(self.dr, float)[:, None], np.asarray(self.dc, float)[None, :])

    def __repr__(self):
        if self.uniform:
            return f"Move(R={list(self.rows)}, C={list(self.cols)}, d={self.d}{', ' + self.tag if self.tag else ''})"
        return f"Move(R={list(self.rows)}, C={list(self.cols)}, dR={list(self.dr)}, dC={list(self.dc)})"


@dataclass
class Plan:
    moves: list = field(default_factory=list)
    planner: str = ""
    info: dict = field(default_factory=dict)   # planner diagnostics (phase counts, warnings ...)

    def __len__(self):
        return len(self.moves)

    def append(self, m: Move):
        self.moves.append(m)

    def extend(self, ms):
        self.moves.extend(ms)
