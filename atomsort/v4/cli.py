"""
atomsort command line (v4).

  atomsort plan  --grid occ.npy|occ.txt|random:N,p,seed --target center:28 \
                 [--profile spec_default] [--budget-ms 10] [--anytime] [--method auto] \
                 [--json sched.json] [--csv sched.csv] [--moves moves.json]
  atomsort profiles                 # list built-in profiles with their key numbers
  atomsort validate --grid ... --target ... --schedule sched.json [--profile ...]
  atomsort simulate --grid random:46,0.55,1 --target center:28 [--rounds 6] [--err 0.001] [--bayes]

Exit code 0 = success, 2 = bad input, 1 = validation failure.
"""
from __future__ import annotations
import argparse
import json
import sys
import numpy as np

from . import api
from .profiles import list_profiles, load_profile, ProfileError
from .targets import from_ascii


def _load_grid(spec):
    if spec.startswith("random:"):
        try:
            N, p, seed = spec[7:].split(",")
            from ..model import random_occupancy
            return random_occupancy(int(N), float(p), np.random.default_rng(int(seed)))
        except ValueError:
            raise api.InputError("random grid spec is random:N,p,seed") from None
    try:
        if spec.endswith(".npy"):
            return np.load(spec)
        with open(spec) as f:
            return from_ascii(f.read())
    except FileNotFoundError:
        raise api.InputError(f"grid file not found: {spec}") from None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="atomsort", description="neutral-atom rearrangement planner (v4)")
    ap.add_argument("--version", action="version", version=f"atomsort {api.__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "validate", "simulate"):
        p = sub.add_parser(name)
        p.add_argument("--grid", required=True)
        p.add_argument("--target", required=True)
        p.add_argument("--profile", default="spec_default")
        if name == "plan":
            p.add_argument("--budget-ms", type=float, default=10.0)
            p.add_argument("--anytime", action="store_true", help="anytime portfolio (timing-dependent)")
            p.add_argument("--method", default="auto")
            p.add_argument("--json"); p.add_argument("--csv"); p.add_argument("--moves")
        if name == "validate":
            p.add_argument("--schedule", required=True)
        if name == "simulate":
            p.add_argument("--rounds", type=int, default=6)
            p.add_argument("--err", type=float, default=None, help="false pos/neg rate (default: profile)")
            p.add_argument("--bayes", action="store_true")
            p.add_argument("--seed", type=int, default=0)
    sub.add_parser("profiles")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "profiles":
            for n in list_profiles():
                print(load_profile(n).summary())
            return 0
        grid = _load_grid(a.grid)
        if a.cmd == "plan":
            api.warmup(a.profile)          # one-shot process: keep JIT time out of plan_time_ms
            r = api.plan(grid, a.target, a.profile, a.budget_ms, a.method, deterministic=not a.anytime)
            print(json.dumps(r.stats, indent=1, default=float))
            if a.json:
                r.save_json(a.json)
            if a.csv:
                r.save_csv(a.csv)
            if a.moves:
                with open(a.moves, "w") as f:
                    json.dump([dict(rows=m.rows, cols=m.cols, dr=m.dr, dc=m.dc) for m in r.moves], f)
            if a.json or a.csv:
                v = r.validate_schedule()
                print("schedule check:", "OK" if v["ok"] else v["problems"])
                return 0 if v["ok"] else 1
            return 0
        prof = load_profile(a.profile)
        from .targets import parse_target
        tgt = parse_target(a.target, np.asarray(grid).shape)
        if a.cmd == "validate":
            from .rf import validate_schedule
            with open(a.schedule) as f:
                sched = json.load(f)
            v = validate_schedule(sched, np.asarray(grid, bool), prof.cfg, tgt, rf=prof.rf)
            print(json.dumps(v, indent=1))
            return 0 if v["ok"] else 1
        if a.cmd == "simulate":
            from .closedloop import run_closed_loop, run_closed_loop_bayes
            from .rt_core import plan_rt
            im = dict(prof.imaging)
            if a.err is not None:
                im.update(p_false_pos=a.err, p_false_neg=a.err)
            f = run_closed_loop_bayes if a.bayes else run_closed_loop
            r = f(np.asarray(grid, bool), tgt, plan_rt, prof.cfg, im, rng=a.seed, max_rounds=a.rounds)
            r.pop("final")
            print(json.dumps(r, indent=1, default=float))
            return 0
    except (api.InputError, ProfileError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
