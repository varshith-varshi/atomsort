"""Target patterns: boolean masks of the sites that must be filled.

The default target is a centred, fully filled L x L square (problem spec).
Arbitrary masks are supported by the assignment-based planners; the
two-phase planners need a rectangle (they raise otherwise).
"""
from __future__ import annotations
import math
import numpy as np


def centered_rect(n_rows: int, n_cols: int, h: int, w: int) -> np.ndarray:
    if h > n_rows or w > n_cols:
        raise ValueError("target larger than grid")
    t = np.zeros((n_rows, n_cols), bool)
    r0, c0 = (n_rows - h) // 2, (n_cols - w) // 2
    t[r0:r0 + h, c0:c0 + w] = True
    return t


def centered_square(n: int, side: int) -> np.ndarray:
    return centered_rect(n, n, side, side)


def side_for_ratio(n: int, ratio: float) -> int:
    """Target side L = round(ratio * N) (benchmark convention, see RESULTS.md)."""
    return max(1, int(round(ratio * n)))


def side_for_fill(n: int, p: float, eta: float) -> int:
    """Largest L with L^2 <= eta * (expected atom number p N^2)."""
    return max(1, int(math.floor(math.sqrt(eta * p * n * n))))


def target_bbox(target: np.ndarray):
    """(r0, r1, c0, c1) half-open bounding box; also tells whether target is a full rectangle."""
    rs = np.flatnonzero(target.any(1))
    cs = np.flatnonzero(target.any(0))
    r0, r1, c0, c1 = rs[0], rs[-1] + 1, cs[0], cs[-1] + 1
    is_rect = bool(target[r0:r1, c0:c1].all())
    return int(r0), int(r1), int(c0), int(c1), is_rect
