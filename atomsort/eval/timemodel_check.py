"""
Time-model sensitivity of the held-out headline (paper, Phase A3; DECISION_LOG P-3).

The headline (results/v4_large_heldout_*) uses the problem-spec time model
t = 15 us + 2 sqrt(d a / a_max) + 15 us, a_max = 6400 m/s^2.  The pick/drop
times are 4-20x shorter than the transfer ramps reported by the experiments we
cite, so this script re-runs the SAME held-out instances, planners, harness
(eval/v3_bench.run_instance, unchanged) and loss model with literature-derived
time parameters.  Only t_pick, t_drop, a_max (and in one setting tau) change;
the planners receive the modified config, exactly as a lab would pass its own.

Settings (values and sources: DECISION_LOG P-3, atomsort/v4/profiles/*.json):
  darmstadt  t_pick = t_drop = 175 us, a_max = 891 m/s^2, tau = 30 s
             (Sturm et al. 2026, arXiv 2608.12021: single-pitch transport 478 us
             total with 128 us of motion; bang-bang a_max reproduces that motion time)
  darmstadt_tau10  as darmstadt, tau = 10 s (that paper's static lifetime)
  barredo    t_pick = t_drop = 300 us, a_max = 80 m/s^2, tau = 30 s
             (Barredo et al. 2016: ~0.3 ms ramps, ~10 nm/us transport; slow single-tweezer extreme)

    python -m atomsort.eval.timemodel_check --setting darmstadt --procs 3

Writes results/timemodel_<setting>_raw.csv / _summary.csv.
"""
from __future__ import annotations
import argparse
import os
import time
from multiprocessing import Pool

from ..config_v2 import V2Config
from . import v3_bench
from .table import write_csv, group_summary
from .benchmark import HELDOUT_OFFSET, KEYS
from ..planners import REGISTRY
from ..v4 import anytime  # noqa: F401  (registers v4-* planners)

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")
SETTINGS = {
    "spec": dict(t_pick=15e-6, t_drop=15e-6, a_max=6400.0, tau_vacuum=30.0),
    "darmstadt": dict(t_pick=175e-6, t_drop=175e-6, a_max=891.0, tau_vacuum=30.0),
    "darmstadt_tau10": dict(t_pick=175e-6, t_drop=175e-6, a_max=891.0, tau_vacuum=10.0),
    "barredo": dict(t_pick=300e-6, t_drop=300e-6, a_max=80.0, tau_vacuum=30.0),
}
PLANNERS = ["v4-rt", "v4-any10", "v3b", "lr1", "tetris", "tetris-rr3", "endres", "shuttle", "hungarian", "amv-BCv2+m"]


def _init(setting):
    over = SETTINGS[setting]

    def cfg(**kw):
        return V2Config(**{**over, **kw})
    v3_bench.V2Config = cfg                      # the harness builds its base config through this name
    if "amv-BCv2+m" not in REGISTRY:
        from ..external.atommovr_adapter import make_planner
        REGISTRY["amv-BCv2+m"] = make_planner("BCv2", merge=True)


def _run(job):
    return v3_bench.run_instance(job)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--setting", required=True, choices=sorted(SETTINGS))
    ap.add_argument("--procs", type=int, default=3)
    ap.add_argument("--seeds", type=int, default=200)
    ap.add_argument("--planners", default=None)
    a = ap.parse_args(argv)
    pl = a.planners.split(",") if a.planners else PLANNERS
    _init(a.setting)
    jobs = [(m, 46, p, 0.6, HELDOUT_OFFSET + s, pl, 3) for m in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(a.seeds)]
    print(f"time-model check {a.setting} {SETTINGS[a.setting]}: {len(jobs)} instances x {len(pl)} planners, "
          f"{a.procs} procs, load {os.getloadavg()}", flush=True)
    rows, t0 = [], time.time()
    with Pool(a.procs, initializer=_init, initargs=(a.setting,)) as pool:
        for k, r in enumerate(pool.imap_unordered(_run, jobs, chunksize=1)):
            for x in r:
                x["setting"] = a.setting
            rows.extend(r)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    write_csv(os.path.join(RESULTS, f"timemodel_{a.setting}_raw.csv"), rows)
    write_csv(os.path.join(RESULTS, f"timemodel_{a.setting}_summary.csv"), group_summary(rows, KEYS))
    print("wrote", f"timemodel_{a.setting}", f"load {os.getloadavg()}")


if __name__ == "__main__":
    main()
