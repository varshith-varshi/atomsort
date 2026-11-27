"""
M5: build the interactive demo page demo/index.html (single self-contained file, no server, works offline).

  .venv/bin/python demo/build_demo.py

Precomputes, for every combination of array size, loading probability, move model and hardware profile, the AtomSort v5
plan and the Tetris plan on the SAME loaded array (same seed), and a stochastic replay of each (atommovr-style loss
model of the paper, fixed seed) with per-move stage, hardware clock and lost atoms. The page animates them side by side
on a common hardware clock.
"""
from __future__ import annotations
import json, math, os, sys, time
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v5.planner import plan_v5
from atomsort.v5.demo_trace import trace
from atomsort.v5.timemodel import digest, CompactDigest
from atomsort.model.v2_eval import v2_validate
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import instance

HERE = os.path.dirname(__file__)
SIZES = [16, 24, 32, 46]
PS = [0.5, 0.55, 0.6]
PROFS = ["spec", "darmstadt", "barredo"]
MODELS = ["P", "U"]
SEED = 424242


def build():
    _, named = profiles()
    tet = get_planner("tetris")
    data = {}
    for N in SIZES:
        for p in PS:
            occ, tgt = instance(p, SEED, N, 0.6)
            for model in MODELS:
                for pn in PROFS:
                    prof = named[pn]
                    cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
                    entry = dict(N=N, occ=np.argwhere(occ).tolist(), tgt=np.argwhere(tgt).tolist(), planners={})
                    for name in ("AtomSort v5", "Tetris"):
                        for _ in range(2):                 # warm-up: compilation/cache load is not planning time
                            plan_v5(occ, tgt, cfg, prof) if name.startswith("AtomSort") else tet(occ, tgt, cfg)
                        t0 = time.perf_counter()
                        pl = plan_v5(occ, tgt, cfg, prof) if name.startswith("AtomSort") else tet(occ, tgt, cfg)
                        tp = time.perf_counter() - t0
                        assert v2_validate(occ, pl.moves, cfg, tgt)["legal"]
                        ev = CompactDigest.of(digest(occ, pl.moves, tgt, cfg)).evaluate(prof, tp)
                        tr = trace(occ, pl.moves, cfg, prof, rng=[SEED, N, int(p * 100), len(name)], t_plan_s=tp)
                        mv = []
                        for m in tr["moves"]:
                            u = len(set(m["dr"])) <= 1 and len(set(m["dc"])) <= 1
                            mv.append([m["r"], m["c"], m["dr"][0] if u else m["dr"], m["dc"][0] if u else m["dc"],
                                       m["stage"], m["t"], m["lost"]])
                        entry["planners"][name] = dict(
                            moves=mv, t_plan_ms=round(tp * 1e3, 2), lost_planning=tr["lost_planning"],
                            chosen=pl.info.get("chosen", "tetris") if name.startswith("AtomSort") else "tetris",
                            expected_loss=round(ev["exp_losses_plan"], 2), sort_ms=round(ev["sort_time_ms"], 2),
                            filled_in_replay=bool(tr["final"][tgt].all()))
                    data[f"{N}|{p}|{model}|{pn}"] = entry
            print("built", N, p, flush=True)
    return data


def main():
    data = build()
    tpl = open(os.path.join(HERE, "template.html")).read()
    html = tpl.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
    open(os.path.join(HERE, "index.html"), "w").write(html)
    json.dump({k: {n: dict(expected_loss=v["planners"][n]["expected_loss"], moves=len(v["planners"][n]["moves"]),
                         chosen=v["planners"][n]["chosen"]) for n in v["planners"]} for k, v in data.items()},
              open(os.path.join(HERE, "demo_summary.json"), "w"), indent=0)
    print("wrote demo/index.html", os.path.getsize(os.path.join(HERE, "index.html")) // 1024, "KB")


if __name__ == "__main__":
    main()
