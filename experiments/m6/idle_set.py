"""
v6: idle-machine planning times (1 process, median of reps, after warm-up) on an instance set:
  * every component v5's planning time is composed of (as experiments/m3/idle_timing.py): rt{mc}, s2_{mc}_{w}, lr1,
    tetris, gate; the references tetris-repair, psca-multi; the v6 line planners lp2, lp3 (Move objects) and
    lp3flat (flat move buffers, the executable AOD schedule, no Python Move objects);
  * END-TO-END plan_v5 and plan_v6 for each named profile (they read the profile): the same-machine speedup numbers.

  python -m experiments.m6.idle_set --set dev  --what frontier
  python -m experiments.m6.idle_set --set test --what heldout|scaling|targets

Writes results/m6/idle_<set>_<what>_full.csv (+ _meta.json).
"""
from __future__ import annotations
import argparse, csv, json, os, platform, time

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan_fast
from atomsort.v5.planner import plan_v5, features, gate_choice, load_policy
from atomsort.v6.line import plan_line2, plan_line3, plan_line4
from atomsort.v6.planner import plan_v6, decide, is_rect, load_policy as load_v6_policy
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.idle_timing import loadavg, med
from experiments.m6.gen_set import MCS, WINS, NAMED
from experiments.m6.sets import jobs, make_instance

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m6")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test", "test2", "test3"], required=True)
    ap.add_argument("--what", required=True)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--no-e2e", action="store_true")
    ap.add_argument("--skip-slow-refs", action="store_true", help="dev only: do not time tetris*/hungarian/endres/shuttle "
                    "(their planning time is not used for tuning)")
    a = ap.parse_args(argv)
    named = profiles()[1]
    pol5 = load_policy()
    have_v6 = os.path.exists(os.path.join(os.path.dirname(__file__), "..", "..", "atomsort", "v6", "policy.json"))
    meta = dict(start=time.ctime(), load_start=loadavg(), cpu=platform.processor(), reps=a.reps, v6_policy=have_v6,
                note="slow references (tetris*, hungarian, endres, shuttle) are timed with 1 repetition above 10,000 atoms; "
                     "started when the 1-min load was < 4 (the desktop's browsers keep it at ~3.5; 16 hardware threads, timing is 1 process)")
    rows, t0 = [], time.time()
    for model in "UP":
        cfg = V2Config(uniform_displacement=(model == "U"))
        o, t = make_instance("heldout", "P", 24, 0.5, 1, None)
        for fn in (lambda: plan_rt(o, t, cfg), lambda: plan_line2(o, t, cfg), lambda: plan_line3(o, t, cfg),
                   lambda: plan_v5(o, t, cfg, named["spec"])) + ((lambda: plan_v6(o, t, cfg, named["spec"]),) if have_v6 else ()):
            fn(); fn()
        for name in ("lr1", "tetris", "tetris-repair", "psca-multi", "tetris-rr3", "endres", "shuttle", "hungarian"):
            get_planner(name)(o, t, cfg)
        if a.set == "test3":
            from atomsort.v7.planner import plan_v7, GT3_S, GT3_L
            from atomsort.v7.gt3 import plan_gt3
            for pn in NAMED + ["psca_atlas"]:
                plan_v7(o, t, cfg, named[pn]); plan_v7(o, t, cfg, named[pn])
                gcfg = V2Config(uniform_displacement=False, gap_transport=True, gap_empty_onto_occupied=True, **named[pn].planner_overrides())
                plan_gt3(o, t, gcfg, **GT3_S); plan_gt3(o, t, gcfg, **GT3_L)
        for job in jobs(a.set, a.what):
            _, m, N, p, seed, shape = job
            if m != model:
                continue
            occ, tgt = make_instance(a.what, m, N, p, seed, shape)
            row = dict(model=m, N=N, p=p, seed=seed, shape=shape or "")
            rect = is_rect(tgt)
            if a.what != "targets":
                for mc in MCS:
                    row[f"rt{mc}"], pl = med(lambda: plan_rt(occ, tgt, cfg, mc=mc), a.reps)
                    for w in WINS:
                        if w:
                            row[f"s2_{mc}_{w}"], _ = med(lambda: batch_plan_fast(occ, pl.moves, cfg, tgt, window=w), a.reps)
            refs = ("lr1", "tetris", "tetris-repair", "psca-multi") + (("tetris-rr3", "endres", "shuttle", "hungarian") if a.what == "heldout" else ())
            if a.skip_slow_refs:
                assert a.set == "dev"
                refs = tuple(n for n in refs if n in ("lr1", "psca-multi"))
            for name in refs:
                if rect or name == "psca-multi":
                    # slow references above 10k atoms (Tetris and Hungarian take seconds there): one repetition
                    reps = 1 if (int(occ.sum()) > 10000 and name in ("tetris", "tetris-repair", "tetris-rr3", "hungarian", "endres", "shuttle")) else a.reps
                    row[name], _ = med(lambda: get_planner(name)(occ, tgt, cfg), reps)
            row["lp2"], _ = med(lambda: plan_line2(occ, tgt, cfg), a.reps)
            row["lp3"], _ = med(lambda: plan_line3(occ, tgt, cfg), a.reps)
            row["lp3flat"], _ = med(lambda: plan_line3(occ, tgt, cfg, objects=False), a.reps)
            row["lp4"], _ = med(lambda: plan_line4(occ, tgt, cfg), a.reps)
            # time to first move of the line planner: the global row assignment + the first line's moves are known
            from atomsort.v6.line_nb import row_assign_nb, line_map_disp_nb
            row["ttfm_lp3"], _ = med(lambda: line_map_disp_nb(occ, row_assign_nb(occ, tgt, 100, True, True, 1, 0)), a.reps)
            row["gate"], _ = med(lambda: gate_choice(features(occ, tgt, cfg, named["darmstadt"]), pol5), a.reps)
            if have_v6:
                pol6 = load_v6_policy()
                row["gate6"], _ = med(lambda: decide(features(occ, tgt, cfg, named["darmstadt"]), is_rect(tgt), pol6, pol5), a.reps)
            if not a.no_e2e:
                for pn in NAMED + ["psca_atlas"]:
                    row[f"e2e_v5@{pn}"], _ = med(lambda: plan_v5(occ, tgt, cfg, named[pn]), a.reps)   # non-rect too (v5 with its S1 fix)
                    if have_v6:
                        row[f"e2e_v6@{pn}"], _ = med(lambda: plan_v6(occ, tgt, cfg, named[pn]), a.reps)
                    if a.set == "test3":
                        from atomsort.v7.planner import plan_v7
                        row[f"e2e_v7@{pn}"], _ = med(lambda: plan_v7(occ, tgt, cfg, named[pn]), a.reps)
                        if not cfg.uniform_displacement:
                            from atomsort.v7.planner import GT3_S, GT3_L
                            from atomsort.v7.gt3 import plan_gt3
                            gcfg = V2Config(uniform_displacement=False, gap_transport=True, gap_empty_onto_occupied=True,
                                            **named[pn].planner_overrides())
                            row[f"gt3s@{pn}"], _ = med(lambda: plan_gt3(occ, tgt, gcfg, **GT3_S), a.reps)
                            row[f"gt3l@{pn}"], _ = med(lambda: plan_gt3(occ, tgt, gcfg, **GT3_L), a.reps)
            rows.append(row)
            if len(rows) % 50 == 0:
                print(f"    {len(rows)} rows ({time.time() - t0:.0f}s)", flush=True)
        print(f"  {a.set} {a.what} {model} done ({time.time() - t0:.0f}s, load {loadavg()})", flush=True)
    meta.update(end=time.ctime(), load_end=loadavg(), seconds=time.time() - t0)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(os.path.join(OUT, f"idle_{a.set}_{a.what}_full.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(meta, open(os.path.join(OUT, f"idle_{a.set}_{a.what}_full_meta.json"), "w"), indent=1)
    print("wrote", meta, flush=True)


if __name__ == "__main__":
    main()
