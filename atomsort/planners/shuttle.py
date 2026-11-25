"""
Lattice shuttling baseline -- simplified re-implementation of the
square-root-time plan of Aoyama, Tomita & Ino 2026 (LITERATURE A12).

Primitive ("1D task"): turn every row's pattern into a desired pattern with
the same atom count using only UNIT rigid shifts of whole row segments,
many rows at once:
  LeftAlign   for x = n-2 .. 0 : rows with a hole at x shift columns x+1.. left by 1
  RightDeliver for x = 0 .. n-2: rows whose desired pattern is empty at x
                                 shift their packed remainder right by 1
<= 2(n-1) AOD moves per phase regardless of the number of rows.

Simplification vs the paper: we use the same two-phase balanced
assignment as the Tetris baseline to define the intermediate pattern,
instead of their Gale-Ryser based grid / two-step / three-step decomposer.
So this baseline can leave holes when balancing fails (the paper's
three-step strategy would not).  Each atom may be moved O(n) times.
"""
from __future__ import annotations
import numpy as np
from ..model.move import Move
from ..model.legality import apply_move


def shuttle_rows(O, Dest, cfg, tag=""):
    """All rows at once.  O, Dest: boolean (rows x cols), equal row counts."""
    O = O.copy()
    n = O.shape[1]
    active = np.flatnonzero((O != Dest).any(1))
    moves = []
    if active.size == 0:
        return moves, O
    for x in range(n - 2, -1, -1):                       # LeftAlign
        sub = O[active]
        I = active[(~sub[:, x]) & sub[:, x + 1:].any(1)]
        if I.size:
            mv = Move(tuple(I), tuple(range(x + 1, n)), 0, -1, tag + ":left")
            O = apply_move(O, mv, cfg, check=False)
            moves.append(mv)
    for x in range(0, n - 1):                            # RightDeliver
        sub = O[active]
        I = active[(~Dest[active, x]) & sub[:, x]]
        if I.size:
            mv = Move(tuple(I), tuple(range(x, n - 1)), 0, 1, tag + ":right")
            O = apply_move(O, mv, cfg, check=False)
            moves.append(mv)
    return moves, O


def dest_from_D(O, D):
    """Desired occupancy after applying horizontal pending displacements D."""
    Dest = np.zeros_like(O)
    r, c = np.nonzero(O)
    Dest[r, c + D[r, c]] = True
    return Dest
