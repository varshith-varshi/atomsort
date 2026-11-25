"""v2 extended move type X1: strict checker vs independent brute-force geometry."""
import numpy as np
from atomsort.config_v2 import V2Config, EXTENDED_X1, ORIGINAL
from atomsort.model.v2_moves import PathMove, check_path_move, brute_force_check, apply_path_move

D8 = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]


def _random_move(rng, occ):
    n = occ.shape[0]
    atoms = np.argwhere(occ)
    if rng.random() < 0.9 and len(atoms):
        r, c = atoms[rng.integers(len(atoms))]
    else:
        r, c = rng.integers(0, n, 2)
    k = int(rng.integers(1, 5))
    segs = []
    for _ in range(k):
        if rng.random() < 0.6:
            d = D8[rng.integers(8)]
            L = int(rng.integers(1, 5))
            segs.append((d[0] * L, d[1] * L))
        else:
            segs.append((int(rng.integers(-4, 5)), int(rng.integers(-4, 5))))
    return PathMove(int(r), int(c), tuple(segs))


def test_checker_matches_brute_force_20k():
    rng = np.random.default_rng(2026)
    n_cases = n_legal = 0
    for trial in range(25000):
        n = int(rng.integers(4, 11))
        occ = rng.random((n, n)) < rng.uniform(0.2, 0.7)
        mv = _random_move(rng, occ)
        cfg = EXTENDED_X1 if trial % 10 else EXTENDED_X1.replace(max_segments=2)
        a = check_path_move(occ, mv, cfg)[0]
        b = brute_force_check(occ, mv, cfg)
        assert a == b, (trial, occ.astype(int).tolist(), mv)
        n_cases += 1; n_legal += a
    assert n_cases >= 20000 and n_legal > 1000      # enough legal cases to be meaningful


def test_original_model_rejects_path_moves():
    occ = np.zeros((5, 5), bool); occ[0, 0] = True
    assert not check_path_move(occ, PathMove(0, 0, ((0, 2),)), ORIGINAL)[0]
    assert check_path_move(occ, PathMove(0, 0, ((0, 2),)), EXTENDED_X1)[0]


def test_l_shaped_path_around_atom():
    occ = np.zeros((4, 4), bool)
    occ[0, 0] = True; occ[0, 1] = True        # blocker right of the mover
    mv = PathMove(0, 0, ((1, 0), (0, 3), (-1, 0)))   # down, right, up: goes around
    assert check_path_move(occ, mv, EXTENDED_X1)[0]
    assert apply_path_move(occ, mv)[0, 3]
    assert not check_path_move(occ, PathMove(0, 0, ((0, 3),)), EXTENDED_X1)[0]   # straight would fly over


def test_diagonal_squeeze_and_corner_must_be_empty():
    occ = np.zeros((3, 3), bool)
    occ[0, 0] = occ[0, 1] = occ[1, 0] = True
    assert check_path_move(occ, PathMove(0, 0, ((1, 1),)), EXTENDED_X1)[0]       # squeeze between neighbours
    assert not check_path_move(occ, PathMove(0, 0, ((1, 0), (0, 1))), EXTENDED_X1)[0]  # corner (1,0) occupied
