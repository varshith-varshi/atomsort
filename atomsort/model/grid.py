"""Grid state = a boolean numpy array ``occ`` of shape (n_rows, n_cols).

occ[r, c] is True when static SLM trap (r, c) holds an atom.  Row index r
grows downward, column index c grows to the right.  We never store atoms
"in the AOD" between moves: every move is pick -> transport -> drop, so
between moves all atoms sit in SLM traps (DECISION_LOG D2).
"""
from __future__ import annotations
import numpy as np


def random_occupancy(n: int, p: float, rng: np.random.Generator | int | None = None,
                     n_cols: int | None = None) -> np.ndarray:
    """Stochastic loading: each site filled independently with probability p."""
    rng = np.random.default_rng(rng)
    return rng.random((n, n_cols or n)) < p


def n_atoms(occ: np.ndarray) -> int:
    return int(np.count_nonzero(occ))


def to_ascii(occ: np.ndarray, target: np.ndarray | None = None) -> str:
    """Tiny text rendering: '#' atom in target, 'o' atom outside, '.' hole in target, ' ' empty."""
    out = []
    for r in range(occ.shape[0]):
        row = []
        for c in range(occ.shape[1]):
            t = target is not None and target[r, c]
            row.append(('#' if t else 'o') if occ[r, c] else ('.' if t else '_'))
        out.append(''.join(row))
    return '\n'.join(out)
