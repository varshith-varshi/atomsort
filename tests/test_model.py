import numpy as np
import pytest
from atomsort.config import Config
from atomsort.model import Move, check_move, apply_move, path_offsets, analyse_plan, centered_square, move_time

cfg = Config()


def grid(rows):
    return np.array([[ch == '1' for ch in r] for r in rows])


def test_one_site_move_time_is_80us():
    m = Move((0,), (0,), 0, 1)
    assert abs(move_time(m, cfg) - 80e-6) < 1e-9          # 15 + 50 + 15 us


def test_simple_shift_into_empty():
    g = grid(["10", "00"])
    ok, why = check_move(g, Move((0,), (0,), 0, 1), cfg)
    assert ok, why
    assert apply_move(g, Move((0,), (0,), 0, 1), cfg).tolist() == [[False, True], [False, False]]


def test_cannot_land_on_atom():
    g = grid(["11"])
    ok, why = check_move(g, Move((0,), (0,), 0, 1), cfg)
    assert not ok and why.startswith("L5")


def test_rigid_block_shift_is_legal():
    g = grid(["110"])
    ok, why = check_move(g, Move((0,), (0, 1), 0, 1), cfg)
    assert ok, why


def test_cannot_fly_over_atom():
    g = grid(["1100"])
    ok, why = check_move(g, Move((0,), (0,), 0, 2), cfg)
    assert not ok


def test_diagonal_passes_between_sites():
    g = grid(["11", "10"])         # move (0,0)->(1,1) passes between (0,1) and (1,0)
    assert check_move(g, Move((0,), (0,), 1, 1), cfg)[0]
    assert set(map(tuple, path_offsets(1, 1, 0.5))) == {(1, 1)}


def test_knight_move_blocked_by_neighbours():
    offs = set(map(tuple, path_offsets(1, 2, 0.5)))
    assert (0, 1) in offs and (1, 1) in offs and (1, 2) in offs


def test_spectator_is_picked():
    # rows {0,1} x cols {0}: both atoms move -- including the one in row 1
    g = grid(["10", "10"])
    new = apply_move(g, Move((0, 1), (0,), 0, 1), cfg)
    assert new.tolist() == [[False, True], [False, True]]


def test_empty_tweezer_clearance():
    # R={0,1}, C={0}: tweezer at (1,0) is empty and would land on atom (1,1)
    g = grid(["10", "01"])
    ok, _ = check_move(g, Move((0, 1), (0,), 0, 1), cfg)
    assert not ok
    ok, _ = check_move(g, Move((0, 1), (0,), 0, 1), cfg.replace(empty_tweezer_clearance=False))
    assert ok


def test_destination_outside_grid():
    g = grid(["01"])
    assert not check_move(g, Move((0,), (1,), 0, 1), cfg)[0]


def test_tone_separation():
    g = grid(["11"])
    c2 = cfg.replace(min_tone_sep_sites=2)
    assert not check_move(np.vstack([g, g]), Move((0, 1), (0, 1), 0, 0 + 1), c2)[0]


def test_no_atom_picked_illegal():
    g = grid(["00", "01"])
    assert not check_move(g, Move((0,), (0,), 0, 1), cfg)[0]


def test_analyse_plan_success_probability():
    g = grid(["010", "000", "000"])
    t = np.zeros((3, 3), bool); t[0, 0] = True
    a = analyse_plan(g, [Move((0,), (1,), 0, -1)], t, cfg)
    s = cfg.s_handoff ** 2 * cfg.s_transport_per_site * np.exp(-a["sort_time"] / cfg.tau_vacuum)
    assert a["filled"] and abs(a["p_success"] - s) < 1e-12


cfgP = Config(uniform_displacement=False)


def test_per_tone_row_compression_one_move():
    # Endres-style: 1 0 1 0 1 -> 1 1 1 0 0 in ONE per-tone move (P model only)
    g = grid(["10101"])
    mv = Move((0,), (0, 2, 4), 0, (0, -1, -2))
    assert not check_move(g, mv, cfg)[0]              # U model forbids it
    # tone at col 0 has zero displacement: picked & dropped in place (allowed but wasteful)
    assert check_move(g, mv, cfgP)[0]
    assert apply_move(g, mv, cfgP).tolist() == [[True, True, True, False, False]]


def test_per_tone_crossing_forbidden():
    g = grid(["11000"])
    assert not check_move(g, Move((0,), (0, 1), 0, (3, 1)), cfgP)[0]   # tones would cross


def test_per_tone_static_obstacle():
    g = grid(["10100"])
    # only col 0 picked, moves +3 over the stationary atom at col 2
    assert not check_move(g, Move((0,), (0,), 0, (3,)), cfgP)[0]
