"""
M3 step 5 (user item 3): does the full closed-loop Monte Carlo agree with the analytic charged loss?

  python -m experiments.m3.closedloop_check --procs 12 [--seeds 20] [--reps 10]

Instances: NEW HELD-OUT, first `seeds` seeds per cell. Profiles: spec, darmstadt, barredo (bang-bang, no velocity cap,
so the frozen closed-loop executor's time model is exact for them). Planners: v4-rt, v5 (gate, told the profile), lr1,
tetris, tetris-repair. Common random numbers: the same MC seed per (instance, profile, rep) for every planner.

Loop (atomsort.v4.closedloop primitives, unchanged): image -> plan on the image -> execute on the TRUE grid (stochastic
hand-off/transport/vacuum loss; unseen atoms swept or collided are lost) -> re-image -> repair, at most 3 rounds.
Planning-time charge: the wall clock in this run is under load, so the executor's charge is OFF; instead the
first-round idle-machine planning time (results/m3/idle_timing_heldout.csv) is charged analytically, as in the headline.
Repair-round planning (few holes, ~1 ms) is not charged; this is stated in the report.

Two imaging settings: 'perfect' (no imaging error: round 1 is a direct MC test of the analytic E) and 'default'
(false pos = false neg = 0.1%, no imaging loss, t_image = 20 ms, max 3 repair rounds).
Outputs results/m3/closedloop_check.csv and .md.
"""
from __future__ import annotations
import argparse, csv, math, os, time
from collections import defaultdict
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.closedloop import acquire, execute_true
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.planner import plan_v5
from atomsort.v5.timemodel import TimeProfile, digest, CompactDigest
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import CONF, OUT, instance

PLANNERS = ["v4-rt", "v5", "lr1", "tetris", "tetris-repair"]
PROFS = ["spec", "darmstadt", "barredo"]
IMAGING = {"perfect": dict(p_loss_image=0.0, p_false_pos=0.0, p_false_neg=0.0),
           "default": dict(p_loss_image=0.0, p_false_pos=0.001, p_false_neg=0.001)}


def planner_fn(name, prof):
    if name == "v4-rt":
        return lambda o, t, c: plan_rt(o, t, c)
    if name == "v5":
        return lambda o, t, c: plan_v5(o, t, c, prof)
    f = get_planner(name)
    return lambda o, t, c: f(o, t, c)


def loop(occ, target, plan_fn, cfg, imaging, rng, max_rounds=3):
    true = occ.copy()
    true, meas, _ = acquire(true, rng, imaging, cfg)
    n0 = int(true.sum())
    rounds, r1_lost, first = 0, None, None
    while not meas[target].all() and rounds < max_rounds and meas.sum() >= target.sum():
        plan = plan_fn(meas, target, cfg)
        if first is None:
            first = plan
        before = int(true.sum())
        true, T, ev = execute_true(true, plan.moves, cfg, rng)
        if r1_lost is None:
            r1_lost = before - int(true.sum())
        rounds += 1
        true, meas, _ = acquire(true, rng, imaging, cfg)
    return dict(success=bool(true[target].all()), rounds=rounds, r1_lost=r1_lost or 0,
                total_lost=n0 - int(true.sum()), first=first)


def run(job):
    model, p, seed, reps = job
    occ, tgt = instance(p, seed)
    _, named = profiles()
    out = []
    for pn in PROFS:
        prof = named[pn]
        cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
        for name in PLANNERS:
            f = planner_fn(name, prof)
            # analytic E on the TRUE initial grid (the perfect-imaging plan is the noiseless plan)
            pl = f(occ, tgt, cfg)
            E = CompactDigest.of(digest(occ, pl.moves, tgt, cfg)).evaluate(prof)["exp_losses"]
            for im, ip in IMAGING.items():
                for k in range(reps):
                    rng = np.random.default_rng([seed, k, PROFS.index(pn), 7 if im == "default" else 3])
                    r = loop(occ, tgt, f, cfg, dict(ip), rng)
                    out.append(dict(model=model, p=p, seed=seed, profile=pn, planner=name, imaging=im, rep=k,
                                    atoms=int(occ.sum()), analytic_E=E, mc_r1_lost=r["r1_lost"],
                                    mc_total_lost=r["total_lost"], success=int(r["success"]), rounds=r["rounds"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--reps", type=int, default=10)
    a = ap.parse_args(argv)
    S, I = CONF["sets"]["heldout"], CONF["instances"]
    jobs = [(m, p, S["seed_offset"] + s, a.reps) for m in I["models"] for p in I["p"] for s in range(a.seeds)]
    rows, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs)):
            rows += r
            if (k + 1) % 10 == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    with open(os.path.join(OUT, "closedloop_check.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    report(rows)


def report(rows=None):
    if rows is None:
        rows = [dict(r) for r in csv.DictReader(open(os.path.join(OUT, "closedloop_check.csv")))]
        for r in rows:
            for k in ("p", "analytic_E"):
                r[k] = float(r[k])
            for k in ("seed", "atoms", "mc_r1_lost", "mc_total_lost", "success", "rounds", "rep"):
                r[k] = int(r[k])
    idle = {}
    for r in csv.DictReader(open(os.path.join(OUT, "idle_timing_heldout.csv"))):
        idle[(r["model"], float(r["p"]), int(r["seed"]))] = r
    pol_t = {"v4-rt": "rt2", "lr1": "lr1", "tetris": "tetris", "tetris-repair": "tetris-repair"}
    _, named = profiles()

    def tplan(r):
        t = idle[(r["model"], r["p"], r["seed"])]
        if r["planner"] == "v5":
            return None
        return float(t[pol_t[r["planner"]]]) / 1e3

    # v5's first-round planning time: compose from components (same rule as report_heldout)
    from atomsort.v5.planner import load_policy, _lookup, gate_choice, overhead_ratio
    pol = load_policy()

    def tplan_v5(r):
        t = idle[(r["model"], r["p"], r["seed"])]
        prof = named[r["profile"]]
        occ, tgt = instance(r["p"], r["seed"])
        cfg = V2Config(uniform_displacement=(r["model"] == "U"))
        k = overhead_ratio(int(occ.sum()), cfg, prof)
        f = dict(model=r["model"], kappa=k, hole_frac=int((tgt & ~occ).sum()) / int(tgt.sum()), n_atoms=int(occ.sum()))
        ch = gate_choice(f, pol)
        if ch != "core":
            return (float(t[ch]) + float(t["gate"])) / 1e3
        mc = _lookup(pol["t2_mc"][r["model"]], k); w = _lookup(pol["s2_window"][r["model"]], k)
        return (float(t[f"rt{mc}"]) + (float(t[f"s2_{mc}_{w}"]) if w else 0) + float(t["gate"])) / 1e3

    cache = {}
    G = defaultdict(lambda: defaultdict(list))
    for r in rows:
        key = (r["model"], r["p"], r["seed"], r["planner"], r["profile"])
        if key not in cache:
            cache[key] = tplan_v5(r) if r["planner"] == "v5" else tplan(r)
        ch = r["atoms"] * (1 - math.exp(-cache[key] / 30.0))
        g = G[(r["model"], r["p"], r["profile"], r["imaging"], r["planner"])]
        g["an"].append(r["analytic_E"] + ch); g["mc1"].append(r["mc_r1_lost"] + ch)
        g["tot"].append(r["mc_total_lost"] + ch); g["succ"].append(r["success"]); g["rounds"].append(r["rounds"])
    L = ["# Closed-loop Monte Carlo check of the analytic charged loss (NEW HELD-OUT subset)", "",
         f"{len({(r['model'], r['p'], r['seed']) for r in rows})} instances (first seeds of each cell), "
         f"{max(r['rep'] for r in rows) + 1} MC repetitions each, common random numbers across planners. "
         "Charged = loss + idle first-round planning charge (repair-round planning not charged).", "",
         "## A. Perfect imaging: MC first-round loss vs analytic E_ch (same plans)", "",
         "| model | p | profile | planner | analytic | MC round 1 (±2 s.e.) |", "|---|---|---|---|---|---|"]
    worst_z = 0
    for (m, p, pn, im, pl), g in sorted(G.items()):
        if im != "perfect":
            continue
        a = np.mean(g["an"]); x = np.array(g["mc1"]); se = x.std(ddof=1) / math.sqrt(len(x))
        worst_z = max(worst_z, abs(x.mean() - a) / max(se, 1e-9))
        if pl in ("v5", "tetris", "v4-rt"):
            L.append(f"| {m} | {p} | {pn} | {pl} | {a:.2f} | {x.mean():.2f} ± {2 * se:.2f} |")
    L += ["", f"Largest |MC − analytic| over all {sum(1 for k in G if k[3] == 'perfect')} groups = {worst_z:.1f} standard errors.", "",
          "## B. Default imaging (0.1% false pos./neg.), up to 3 repair rounds: v5 vs best reference", "",
          "Δ = relative difference of mean total charged loss (all rounds) vs the best of tetris / tetris-repair in that "
          "cell; the analytic Δ (open loop, same instances) is shown next to it.", "",
          "| model | p | profile | v5 MC Δ | analytic Δ | sign agrees | v5 success | best-ref success | v4-rt MC Δ |",
          "|---|---|---|---|---|---|---|---|---|"]
    agree = tot = 0
    for m in "UP":
        for p in sorted({k[1] for k in G}):
            for pn in PROFS:
                gd = {pl: G[(m, p, pn, "default", pl)] for pl in PLANNERS}
                ga = {pl: G[(m, p, pn, "perfect", pl)] for pl in PLANNERS}
                br = min(("tetris", "tetris-repair"), key=lambda n: np.mean(gd[n]["tot"]))
                bra = min(("tetris", "tetris-repair"), key=lambda n: np.mean(ga[n]["an"]))
                d_mc = 100 * (np.mean(gd["v5"]["tot"]) / np.mean(gd[br]["tot"]) - 1)
                d_an = 100 * (np.mean(ga["v5"]["an"]) / np.mean(ga[bra]["an"]) - 1)
                d_v4 = 100 * (np.mean(gd["v4-rt"]["tot"]) / np.mean(gd[br]["tot"]) - 1)
                ok = (d_mc < 0) == (d_an < 0); agree += ok; tot += 1
                L.append(f"| {m} | {p} | {pn} | {d_mc:+.1f}% | {d_an:+.1f}% | {'yes' if ok else '**no**'} | "
                         f"{np.mean(gd['v5']['succ']):.2f} | {np.mean(gd[br]['succ']):.2f} | {d_v4:+.1f}% |")
    L += ["", f"Sign agreement (v5 better/worse than best reference): {agree}/{tot} cells."]
    # C. paired bootstrap CIs over (instance, MC rep) for the closed-loop comparison (plain loss over all rounds; the
    # first-round planning charge is the same as in B and is omitted here)
    from atomsort.eval.report import _boot_rel
    H = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        if r["imaging"] == "default":
            H[(r["model"], r["p"], r["profile"])][r["planner"]][(r["seed"], r["rep"])] = (r["mc_total_lost"], r["success"])
    L += ["", "## C. Closed loop with paired bootstrap 95% CIs (default imaging; pairs = instance × MC repetition)", "",
          "| model | p | profile | v5 lost Δ vs best ref [CI] | verdict | success v5 / ref | success diff [CI] |",
          "|---|---|---|---|---|---|---|"]
    rng = np.random.default_rng(0)
    for k in sorted(H):
        g = H[k]; keys = sorted(g["v5"])
        br = min(("tetris", "tetris-repair"), key=lambda n: np.mean([g[n][x][0] for x in keys]))
        a = np.array([g["v5"][x][0] for x in keys], float); b = np.array([g[br][x][0] for x in keys], float)
        est, lo, hi = _boot_rel(a, b)
        d = np.array([g["v5"][x][1] - g[br][x][1] for x in keys], float)
        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
        v = "v5 better" if hi < 0 else ("v5 worse" if lo > 0 else "tie")
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {100 * est:+.1f}% [{100 * lo:+.1f}, {100 * hi:+.1f}] | {v} | "
                 f"{np.mean([g['v5'][x][1] for x in keys]):.2f} / {np.mean([g[br][x][1] for x in keys]):.2f} | "
                 f"{np.mean(d):+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] |")
    open(os.path.join(OUT, "closedloop_check.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
