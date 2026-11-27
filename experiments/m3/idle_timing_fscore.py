"""Idle-machine timing of the compiled scorer used by S1 run-all mode (fast_score on the tetris plan), NEW held-out N=46.

  python -m experiments.m3.idle_timing_fscore      -> results/m3/idle_timing_fscore.csv
"""
from __future__ import annotations
import csv, os, time
from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.fastcheck import fast_score
from experiments.m3.gen_candidates import CONF, OUT, instance, warm
from experiments.m3.idle_timing import loadavg, med


def main():
    S, I = CONF["sets"]["heldout"], CONF["instances"]
    rows = []
    print("start", time.ctime(), loadavg(), flush=True)
    for m in I["models"]:
        warm(m); cfg = V2Config(uniform_displacement=(m == "U"))
        for p in I["p"]:
            for s in range(S["seeds_per_cell"]):
                occ, tgt = instance(p, S["seed_offset"] + s)
                pl = get_planner("tetris")(occ, tgt, cfg)
                fast_score(occ, pl.moves, tgt, cfg)
                ms, _ = med(lambda: fast_score(occ, pl.moves, tgt, cfg), 3)
                rows.append(dict(model=m, p=p, seed=S["seed_offset"] + s, fscore=ms))
    with open(os.path.join(OUT, "idle_timing_fscore.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("done", time.ctime(), loadavg(), flush=True)


if __name__ == "__main__":
    main()
