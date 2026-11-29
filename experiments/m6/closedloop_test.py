"""
v6 closed-loop Monte Carlo on the TEST set (first 20 arrays per cell of the ~1,000-atom test set, 10 MC repetitions,
common random numbers across planners; imaging errors 0.1 %, up to 3 rounds; the M3 harness `loop`). Fill success =
fraction of runs that end defect-free. At 10k-20k atoms every planner loses hundreds of atoms in expectation per cycle,
so defect-free fill is ~0 for all of them and is not simulated there.

  python -m experiments.m6.closedloop_test --procs 12   -> results/m6/v6_closedloop.csv, v6_closedloop.md
"""
from __future__ import annotations
import argparse, csv, math, os, time
from collections import defaultdict
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.eval.report import _boot_rel
from atomsort.v5.planner import plan_v5
from atomsort.v6.planner import plan_v6
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.closedloop_check import loop, IMAGING, PROFS
from experiments.m6.sets import jobs, make_instance

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m6")
SET = "test"                       # "test" (test set 1) or "test2"; set by --set


def _tag():
    return {"test": "_test1", "test2": "", "test3": "_test3"}[SET]
PLANNERS = ["v6", "v5", "psca-multi", "tetris", "tetris-repair"]


def fn_for(name, prof):
    if name == "v7":
        from atomsort.v7.planner import plan_v7
        return lambda o, t, c: plan_v7(o, t, c, prof)
    if name == "v6":
        return lambda o, t, c: plan_v6(o, t, c, prof)
    if name == "v5":
        return lambda o, t, c: plan_v5(o, t, c, prof)
    f = get_planner(name)
    return lambda o, t, c: f(o, t, c)


def run(job):
    model, p, seed, reps, which = job
    occ, tgt = make_instance("heldout", model, 46, p, seed, None)
    named = profiles()[1]
    global SET
    SET = which
    out = []
    for pn in PROFS:
        prof = named[pn]
        cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
        for name in PLANNERS + (["v7"] if which == "test3" else []):
            f = fn_for(name, prof)
            for k in range(reps):
                rng = np.random.default_rng([seed, k, PROFS.index(pn), 7])          # same MC draws for every planner
                r = loop(occ, tgt, f, cfg, dict(IMAGING["default"]), rng)
                out.append(dict(model=model, p=p, seed=seed, profile=pn, planner=name, rep=k, atoms=int(occ.sum()),
                                total_lost=r["total_lost"], success=int(r["success"]), rounds=r["rounds"]))
    return out


def report():
    rows = list(csv.DictReader(open(os.path.join(OUT, f"v6_closedloop{_tag()}.csv"))))
    idle = {}
    for r in csv.DictReader(open(os.path.join(OUT, f"idle_{SET}_heldout_full.csv"))):
        idle[(r["model"], float(r["p"]), int(r["seed"]))] = r
    G = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        t = idle[(r["model"], float(r["p"]), int(r["seed"]))]
        key = {"v6": f"e2e_v6@{r['profile']}", "v5": f"e2e_v5@{r['profile']}", "v7": f"e2e_v7@{r['profile']}"}.get(r["planner"], r["planner"])
        ch = int(r["atoms"]) * (1 - math.exp(-float(t[key]) / 1e3 / 30.0))
        G[(r["model"], float(r["p"]), r["profile"])][r["planner"]][(int(r["seed"]), int(r["rep"]))] = \
            (int(r["total_lost"]) + ch, int(r["success"]))
    L = ["## 7. Closed loop with imaging errors (test set, ~1,000 atoms)", "",
         "First 20 test arrays per cell × 10 Monte Carlo repetitions, common random numbers; imaging errors 0.1 %; up to "
         "3 rearrangement rounds; charged = all atoms lost over the rounds + first-round planning charge (idle end-to-end "
         "time). Fill success = fraction of runs ending defect-free; CIs over (array, repetition) pairs.", "",
         "| model | p | timing | Δ lost v6 vs v5 | Δ vs psca-multi | Δ vs best Tetris | fill success v6 / v5 / psca-multi / Tetris best | success v6 − psca-multi [CI] | success v6 − v5 [CI] |",
         "|---|---|---|---|---|---|---|---|---|"]
    rng = np.random.default_rng(0)
    for k in sorted(G):
        g = G[k]; keys = sorted(g["v6"])
        lost = lambda n: np.array([g[n][x][0] for x in keys], float)
        succ = lambda n: np.array([g[n][x][1] for x in keys], float)
        bt = min(("tetris", "tetris-repair"), key=lambda n: lost(n).mean())

        def rel(n):
            e, lo, hi = _boot_rel(lost("v6"), lost(n))
            return f"{100 * e:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"

        def rel7(n):
            e, lo, hi = _boot_rel(lost("v7"), lost(n))
            return f"{100 * e:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"

        def sd(n):
            d = succ("v6") - succ(n)
            bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
            return f"{d.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}]"

        extra = (f" v7 vs v6: {rel7('v6')} ; v7 fill {succ('v7').mean():.2f} |" if "v7" in g else "")
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {rel('v5')} | {rel('psca-multi')} | {rel(bt)} | "
                 f"{succ('v6').mean():.2f} / {succ('v5').mean():.2f} / {succ('psca-multi').mean():.2f} / {succ(bt).mean():.2f} | "
                 f"{sd('psca-multi')} | {sd('v5')} |" + extra)
    open(os.path.join(OUT, f"v6_closedloop{_tag()}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--set", choices=["test", "test2", "test3"], default="test")
    a = ap.parse_args(argv)
    global SET
    SET = a.set
    if a.report:
        return report()
    js = [(m, p, seed, a.reps, SET) for (_, m, N, p, seed, _) in jobs(SET, "heldout")
          if seed < jobs(SET, "heldout")[0][4] + a.seeds]
    rows, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, js)):
            rows += r
            if (k + 1) % 20 == 0:
                print(f"  {k + 1}/{len(js)} ({time.time() - t0:.0f}s)", flush=True)
    with open(os.path.join(OUT, f"v6_closedloop{_tag()}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    report()


if __name__ == "__main__":
    main()
