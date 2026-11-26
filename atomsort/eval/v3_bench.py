"""
v3 benchmark harness -- same instances / metrics as v1 and v2, plus the
correction demanded by the v2 audit (finding C1): **planning time is charged
as vacuum loss** on every atom, for every planner, in round 1 and in every
feedback round:

    exp_losses_plan = exp_losses + atoms * (1 - exp(-t_plan / tau))

(``exp_losses`` keeps the v1 definition so rows stay comparable.)  Each worker
warms up every planner once on a small instance before timing (removes numba
JIT outliers).  Planning time measured here is wall clock under whatever load
the machine has; the FINAL numbers use a separate idle-machine timing pass
(eval/v3_timing.py) -- see DECISION_LOG V3-*.

    python -m atomsort.eval.v3_bench --suite dev [--seeds 20]
    python -m atomsort.eval.v3_bench --suite large --heldout
"""
from __future__ import annotations
import argparse
import math
import os
import time
from multiprocessing import Pool
import numpy as np

from ..config_v2 import V2Config
from ..model import random_occupancy, centered_square, side_for_ratio
from ..model.v2_eval import v2_validate, v2_analyse, v2_execute_stochastic
from ..bounds import lower_bounds
from ..planners import REGISTRY
from ..planners import v2_paths, v2_hybrid, v3_supply, v3_fast  # noqa: F401  (register)
from .table import write_csv, group_summary
from .benchmark import HELDOUT_OFFSET, KEYS

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")
DEV = ["tetris", "tetris-rr3", "lr1", "shuttle", "v3", "v3-cell", "v3a"]
_WARM = set()


def _warm(name, cfg):
    key = (name, cfg.uniform_displacement)
    if key in _WARM:
        return
    occ = random_occupancy(16, 0.55, 1)
    REGISTRY[name](occ, centered_square(16, 10), cfg)
    _WARM.add(key)


def feedback(occ0, target, fn, cfg, rng, rounds=3):
    """plan -> execute -> image, with vacuum loss charged for planning time."""
    rng = np.random.default_rng(rng)
    cur = occ0.copy()
    sort_t = cyc = 0.0
    pts = []
    for k in range(1, rounds + 1):
        if cur[target].all():
            return dict(success=True, rounds=k - 1, sort_time=sort_t, cycle_time=cyc, plan_times=pts)
        if cur.sum() < target.sum():
            break
        t0 = time.perf_counter()
        plan = fn(cur, target, cfg)
        dt = time.perf_counter() - t0
        pts.append(dt)
        cur &= rng.random(cur.shape) < math.exp(-dt / cfg.tau_vacuum)        # atoms wait while we plan
        cur, T = v2_execute_stochastic(cur, plan.moves, cfg, rng)
        sort_t += T
        cyc += dt + T + cfg.t_image
        cur &= rng.random(cur.shape) < math.exp(-cfg.t_image / cfg.tau_vacuum)
    return dict(success=bool(cur[target].all()), rounds=rounds, sort_time=sort_t, cycle_time=cyc, plan_times=pts)


def run_instance(job):
    model, N, p, ratio, seed, planners, fb_rounds = job
    L = side_for_ratio(N, ratio)
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])     # identical to v1/v2
    occ = random_occupancy(N, p, rng)
    tgt = centered_square(N, L)
    base = V2Config(uniform_displacement=(model == "U"))
    lb = lower_bounds(occ, tgt, base, with_emd=True)
    rows = []
    for name in planners:
        cfg = base.replace(allow_multisegment=name.startswith("v2x"))
        _warm(name, cfg)
        fn = REGISTRY[name]
        t0 = time.perf_counter()
        plan = fn(occ, tgt, cfg)
        tp = time.perf_counter() - t0
        v = v2_validate(occ, plan.moves, cfg, tgt)
        if not v["legal"]:
            raise RuntimeError(f"ILLEGAL PLAN {name} {job}: {v['reason']}")
        a = v2_analyse(occ, plan.moves, tgt, cfg)
        atoms = int(occ.sum())
        row = dict(model=model, N=N, p=p, ratio=ratio, L=L, seed=seed, planner=name,
                   hw_model=("X1" if name.startswith("v2x") else "original"),
                   atoms=atoms, holes=lb["holes"], plan_time_ms=tp * 1e3, n_steps=a["n_moves"],
                   n_atom_moves=a["n_handoffs"], target_handoffs=a["target_handoffs"],
                   sort_time_ms=a["sort_time"] * 1e3, atom_distance=a["atom_distance"],
                   exp_losses=a["expected_losses"],
                   exp_losses_plan=a["expected_losses"] + atoms * (1 - math.exp(-tp / cfg.tau_vacuum)),
                   filled_noiseless=a["filled"], p_success_1round=a["p_success"],
                   time_lb_ms=lb["time_lb"] * 1e3, emd=lb["emd"], p_success_ub=lb["p_success_ub"],
                   chosen=plan.info.get("chosen", name))
        if fb_rounds:
            fb = feedback(occ, tgt, fn, cfg, [seed, 7, N], fb_rounds)
            later = fb["plan_times"][1:]
            row.update(success_fb=fb["success"], rounds_fb=fb["rounds"], sort_time_fb_ms=fb["sort_time"] * 1e3,
                       cycle_time_fb_ms=fb["cycle_time"] * 1e3, plan_time_fb_total_ms=sum(fb["plan_times"]) * 1e3,
                       plan_time_later_max_ms=(max(later) * 1e3 if later else 0.0))
        rows.append(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="dev", choices=["dev", "large", "large70"])
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--heldout", action="store_true")
    ap.add_argument("--planners", default=None)
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    pl = a.planners.split(",") if a.planners else DEV
    off = HELDOUT_OFFSET if a.heldout else 0
    N = 70 if a.suite == "large70" else 46
    seeds = a.seeds or {"dev": 20, "large": 200, "large70": 50}[a.suite]
    jobs = [(m, N, p, 0.6, off + s, pl, 3) for m in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    print(f"v3 suite={a.suite}: {len(jobs)} instances x {len(pl)} planners, {a.procs} procs", flush=True)
    rows = []
    t0 = time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run_instance, jobs, chunksize=1)):
            rows.extend(r)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    name = f"v3_{a.suite}" + ("_heldout" if a.heldout else "") + a.tag
    write_csv(os.path.join(RESULTS, f"{name}_raw.csv"), rows)
    write_csv(os.path.join(RESULTS, f"{name}_summary.csv"), group_summary(rows, KEYS))
    print("wrote", name)


if __name__ == "__main__":
    main()
