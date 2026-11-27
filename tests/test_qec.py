"""atomsort.qec: effect table, pipeline equivalence with plain Stim+PyMatching at zero loss, Aoyama port, policies."""
import dataclasses
import numpy as np
import pymatching
import pytest
import stim

from atomsort.qec.code import QecCode, Noise
from atomsort.qec.profiles import SLOW, FAST, PROFILES
from atomsort.qec.sim import Simulator
from atomsort.qec.policies import Oracle, Seq, Par, Lazy, Aoyama, aoyama_block, gate_policies


def test_effects_are_graphlike_and_cover_all_points():
    c = QecCode(5, 5, Noise(p2=1e-3))
    eff = c.effects()
    assert all(len(v[0]) <= 2 for v in eff.values())
    n_data_points = sum(1 for p in c.points if p[0] in ("data", "final"))
    n_anc_points = sum(1 for p in c.points if p[0] == "anc")
    assert len(eff) == n_data_points * len(c.data) * 2 + n_anc_points * len(c.anc)


def test_single_x_error_effect_matches_stim():
    """X on a data qubit at the start of round 1 flips the same detectors as Stim reports for an X_ERROR there."""
    c = QecCode(3, 3, Noise(p2=1e-3))
    eff = c.effects()
    q = c.data[4]
    dets, obs = eff[("X", ("data", 1, 0), q)]
    i = c.point_index[("data", 1, 0)]
    circ = stim.Circuit()
    for j, seg in enumerate(c.segments):
        circ += seg.without_noise()
        if j == i:
            circ.append("X_ERROR", [q], 1.0)
    s = circ.compile_detector_sampler().sample(1, append_observables=True)[0]
    assert tuple(np.flatnonzero(s[:-1]).tolist()) == dets and bool(s[-1]) == obs


def test_zero_loss_pipeline_equals_plain_stim_pymatching():
    """With no loss, our FlipSimulator injection + per-shot decoder must give the plain Stim + PyMatching result
    statistically (same circuit, same noise)."""
    prof = dataclasses.replace(SLOW, p_loss_gate=0.0, data_loss_round=0.0, anc_loss_reset=0.0, idle_loss_rate=0.0,
                               idle_z_rate=0.0, sz_reload_every=0, sz_reload_dephase=0.0,
                               cx_pauli={"ZI": 4e-3, "IX": 4e-3, "ZX": 4e-3})
    sim = Simulator(3, 6, prof, detection="immediate")
    det, obs, log, T, _ = sim.run(Oracle(), 6000, seed=1)
    ours = sim.decode(det, obs, log, 0.0).mean()
    circ = sim.code.circuit
    m = pymatching.Matching.from_detector_error_model(circ.detector_error_model(decompose_errors=True,
                                                                                 approximate_disjoint_errors=True))
    d2, o2 = circ.compile_detector_sampler(seed=2).sample(20000, separate_observables=True)
    ref = (m.decode_batch(d2)[:, 0] != o2[:, 0]).mean()
    se = np.sqrt(ref * (1 - ref) / 6000) + np.sqrt(ref * (1 - ref) / 20000)
    assert abs(ours - ref) < 4 * se + 1e-3, (ours, ref)


def test_aoyama_port_examples():
    A = np.ones((4, 5), int)
    A[1, 2] = A[1, 4] = A[3, 2] = 0
    r, c = aoyama_block(A, 4, 5, 0.004)
    covered = {(i, j) for i in np.flatnonzero(r) for j in np.flatnonzero(c)}
    assert {(1, 2), (1, 4), (3, 2)} <= covered
    A = np.ones((3, 3), int)
    r, c = aoyama_block(A, 3, 3, 0.004)
    assert not r.any() and not c.any()           # nothing to reload


@pytest.mark.parametrize("name", list(PROFILES))
def test_policies_time_and_legality(name):
    sim = Simulator(3, 10, PROFILES[name], detection="immediate")
    for pol in gate_policies():
        det, obs, log, T, atoms = sim.run(pol, 200, seed=3)
        assert np.all(T >= PROFILES[name].t_core(3) - 1e-12)
        if isinstance(pol, Oracle):
            assert np.allclose(log["refill_time"], 0)
        fails = sim.decode(det, obs, log, float(T.mean()))
        assert fails.shape == (200,)


def test_par_never_slower_than_seq():
    sim = Simulator(5, 10, FAST, detection="immediate")
    seq, par = Seq(), Par()
    rng = np.random.default_rng(0)
    for _ in range(50):
        vd = sorted(rng.choice(sim.nd, size=rng.integers(1, 6), replace=False).tolist())
        assert par.decide(sim, 0, 0, vd, [], rng)[2] <= seq.decide(sim, 0, 0, vd, [], rng)[2] + 1e-15
