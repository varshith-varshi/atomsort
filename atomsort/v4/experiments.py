"""
v4 experiments (development seeds unless --heldout):

  python -m atomsort.v4.experiments targets    # arbitrary / zoned targets
  python -m atomsort.v4.experiments reload     # continuous reloading vs fresh load
  python -m atomsort.v4.experiments scaling    # planning time vs atoms (N=20..120)
  python -m atomsort.v4.experiments profiles   # every hardware profile, planning-charged loss
  python -m atomsort.v4.experiments closedloop # imaging errors: naive vs Bayes tracker, round caps

All plans are replayed through the frozen strict checker.  Planning time is
wall clock on whatever load the machine has (see v4 idle timing pass for the
real-time claim).  Results -> results/v4_<name>.csv
"""
from __future__ import annotations
import math
import os
import sys
import time
import numpy as np

from ..config_v2 import V2Config
from ..model import random_occupancy, centered_square, side_for_ratio
from ..model.legality import validate_plan
from ..planners.base import REGISTRY
from ..eval.table import write_csv
from . import anytime  # noqa: F401
from . import targets as T
from .fastcheck import fast_score, fast_validate
from .profiles import load_profile, list_profiles
from .closedloop import run_continuous, run_closed_loop_bayes, run_closed_loop
from .rt_core import plan_rt
from ..eval.benchmark import HELDOUT_OFFSET

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")


def _row(name, occ, tgt, cfg, fn, **extra):
    t0 = time.perf_counter()
    p = fn(occ, tgt, cfg)
    dt = time.perf_counter() - t0
    v = validate_plan(occ, p.moves, cfg, tgt)
    assert v["legal"], (name, v["reason"])
    s = fast_score(occ, p.moves, tgt, cfg)
    a = int(occ.sum())
    return dict(planner=name, atoms=a, target_sites=int(tgt.sum()), filled=s["filled"], n_moves=len(p.moves),
                exp_losses=s["expected_losses"], exp_losses_plan=s["expected_losses"] + a * (1 - math.exp(-dt / cfg.tau_vacuum)),
                sort_time_ms=s["sort_time"] * 1e3, plan_time_ms=dt * 1e3, **extra)


def _warm(cfg, names):
    o = random_occupancy(30, 0.55, 1)
    for n in names:
        REGISTRY[n](o, centered_square(30, 18), cfg)


def targets_exp(seeds=10, off=0):
    N = 46
    shapes = {"square28": T.centered_rect(N, N, 28, 28),
              "zones2": T.zones(N, N, [(4, 4, 12, 38), (26, 4, 12, 38)]),
              "ring": T.ring(N, N, 34, 18),
              "checker": T.checkerboard(N, N, 36, 36),
              "rect20x40": T.centered_rect(N, N, 20, 40)}
    rows = []
    for model in ("U", "P"):
        cfg = V2Config(uniform_displacement=model == "U")
        names = ["v4-rt", "lr1", "tetris-rr3", "hungarian"]
        _warm(cfg, names)
        for sh, tgt in shapes.items():
            for s in range(seeds):
                occ = random_occupancy(N, 0.55, np.random.default_rng([off + s, 46, 550, 1]))
                for n in names:
                    try:
                        rows.append(_row(n, occ, tgt, cfg, REGISTRY[n], model=model, shape=sh, seed=off + s))
                    except Exception as e:                     # a baseline that cannot handle the shape
                        rows.append(dict(planner=n, model=model, shape=sh, seed=off + s, error=type(e).__name__))
    write_csv(os.path.join(RESULTS, "v4_targets.csv"), rows)
    return rows


def reload_exp(seeds=10, cycles=8, off=0):
    """Continuous reloading (repair the kept target, refill the reservoir) versus
    re-sorting a fresh load every cycle.  Both use the Bayes closed loop."""
    N = 46
    prof = load_profile("spec_default")
    cfg, im = prof.cfg, dict(prof.imaging)
    tgt = centered_square(N, 28)
    rows = []
    _warm(cfg, ["v4-rt"])
    for s in range(seeds):
        occ = random_occupancy(N, 0.55, np.random.default_rng([off + s, 9]))
        cont = run_continuous(occ, tgt, plan_rt, cfg, im, rng=[off + s, 1], cycles=cycles, max_rounds=8)
        for c, r in enumerate(cont):
            rows.append(dict(mode="continuous", seed=off + s, cycle=c, success=r["success"], rounds=r["rounds"],
                             cycle_time=r["cycle_time"] + r["t_reload"]))
        rng = np.random.default_rng([off + s, 2])
        for c in range(cycles):
            occ = random_occupancy(N, 0.55, rng)
            r = run_closed_loop(occ, tgt, plan_rt, cfg, im, rng=rng, max_rounds=8)
            rows.append(dict(mode="fresh", seed=off + s, cycle=c, success=r["success"], rounds=r["rounds"],
                             cycle_time=r["cycle_time"] + 0.2))          # + 200 ms MOT load (ASSUMPTION)
    write_csv(os.path.join(RESULTS, "v4_reload.csv"), rows)
    return rows


def scaling_exp(seeds=3, off=0):
    rows = []
    for model in ("U", "P"):
        cfg = V2Config(uniform_displacement=model == "U")
        _warm(cfg, ["v4-rt", "lr1", "tetris", "v3b"])
        for N in (20, 30, 46, 70, 100, 120):
            for s in range(seeds):
                occ, tgt = random_occupancy(N, 0.5, np.random.default_rng([off + s, N])), centered_square(N, side_for_ratio(N, 0.6))
                for n in ["v4-rt", "v3b", "tetris"] + (["lr1"] if N <= 70 else []):
                    rows.append(_row(n, occ, tgt, cfg, REGISTRY[n], model=model, N=N, seed=off + s))
    write_csv(os.path.join(RESULTS, "v4_scaling.csv"), rows)
    return rows


def profiles_exp(seeds=6, off=0):
    from .calibrate import load_priors
    from .anytime import plan_anytime
    rows = []
    N = 46
    for pn in list_profiles():
        cfg = load_profile(pn).cfg
        pr = (load_priors(pn) or {}).get("gain")
        fns = {"v4-rt": plan_rt, "v4-any10": lambda o, t, c: plan_anytime(o, t, c, 0.010, priors=pr),
               "v4-any50": lambda o, t, c: plan_anytime(o, t, c, 0.050, priors=pr),
               "lr1": REGISTRY["lr1"], "hungarian": REGISTRY["hungarian"], "tetris": REGISTRY["tetris"]}
        o = random_occupancy(30, 0.55, 1)
        for f in fns.values():
            f(o, centered_square(30, 18), cfg)
        for s in range(seeds):
            occ, tgt = random_occupancy(N, 0.55, np.random.default_rng([off + s, 77])), centered_square(N, 28)
            for n, f in fns.items():
                rows.append(_row(n, occ, tgt, cfg, f, profile=pn, seed=off + s))
    write_csv(os.path.join(RESULTS, "v4_profiles.csv"), rows)
    return rows


def _cl_job(a):
    pl, err, pol, s, off = a
    cfg = load_profile("spec_default").cfg
    im = dict(p_false_pos=err, p_false_neg=err, p_loss_image=0.0)
    rng = np.random.default_rng([off + s, 46, 550, 600])
    o = random_occupancy(46, 0.55, rng)
    t = centered_square(46, side_for_ratio(46, 0.6))
    REGISTRY[pl](random_occupancy(16, .55, 1), centered_square(16, 10), cfg)
    out = []
    for k in (3, 4, 6, 8, 12):
        f = run_closed_loop if pol == "single" else run_closed_loop_bayes
        kw = dict(n_images=1) if pol == "single" else dict(prior=0.55, hole_thr=0.02)
        r = f(o, t, REGISTRY[pl], cfg, im, rng=[off + s, k, 7], max_rounds=k, **kw)
        r.pop("final")
        out.append(dict(planner=pl, err=err, policy=pol, seed=off + s, k=k, **r))
    return out


def closedloop_exp(seeds=30, off=0, procs=4):
    """Naive vs Bayes closed loop, read-error rates 0.1/0.3/1 %, round caps 3..12
    (same RNG streams for both policies)."""
    from multiprocessing import Pool
    jobs = [(pl, err, pol, s, off) for pl in ("v4-rt", "tetris-rr3") for err in (0.001, 0.003, 0.01)
            for pol in ("single", "bayes") for s in range(seeds)]
    with Pool(procs) as P:
        rows = [r for rs in P.map(_cl_job, jobs) for r in rs]
    write_csv(os.path.join(RESULTS, "v4_closedloop.csv"), rows)
    return rows


if __name__ == "__main__":
    off = HELDOUT_OFFSET if "--heldout" in sys.argv else 0
    which = sys.argv[1]
    {"targets": targets_exp, "reload": reload_exp, "scaling": scaling_exp, "profiles": profiles_exp,
     "closedloop": closedloop_exp}[which](off=off)
    print("done", which)
