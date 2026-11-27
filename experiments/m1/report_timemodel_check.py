"""
M1 step 3: tables and figures from the digests (sweep) and the idle timing (planning charge).

  python -m experiments.m1.report_timemodel_check

Outputs (results/m1/):
  timemodel_grid.csv       every profile x cell: v4-rt and best-reference charged loss, paired bootstrap CI, sort times
  timemodel_named.csv/.md  the hardware-dependent headline (named literature settings)
  overlap_T3.csv           IDEA T3 sensitivity: planning charged only beyond an overlap window
  idle_timing_summary.csv  planning latency (idle machine) per planner and cell; the share of the cycle spent waiting
  plan_independence.json   how often a planner's plan changed with the planner-side timing config
  figures: fig_m1_gain_vs_amax.png, fig_m1_gain_vs_vmax.png
"""
from __future__ import annotations
import json, math, os, pickle
from collections import defaultdict
import numpy as np

from atomsort.eval.report import _boot_rel
from atomsort.v5.timemodel import TimeProfile
from experiments.m1.sweep_timemodel_check import CONF, OUT

OURS = CONF["ours"]
FAST_REFS = CONF["fast_refs"]
SLOW_REFS = CONF["slow_refs"]
CELLS = [(m, p) for m in CONF["instances"]["models"] for p in CONF["instances"]["p"]]
TAU = CONF["tau_s"]


def profiles():
    g, out = CONF["grid"], {}
    for r in g["ramp_us"]:
        for a in g["a_max"]:
            for v in g["v_max"]:
                for sh in g["shape"]:
                    key = f"r{r}_a{a}_v{v if v else 'inf'}_{sh}"
                    out[key] = TimeProfile(name=key, t_pick=r * 1e-6, t_drop=r * 1e-6, a_max=float(a), v_max=v,
                                           shape=sh, tau=TAU)
    named = {}
    for k, v in CONF["named"].items():
        named[k] = TimeProfile(name=k, t_pick=v["ramp_us"] * 1e-6, t_drop=v["ramp_us"] * 1e-6, a_max=float(v["a_max"]),
                               v_max=v["v_max"], shape=v["shape"], tau=TAU)
    return out, named


TAG = os.environ.get("M1_TAG", "")          # "_s1" for smoke tests only
OUTR = os.path.join(OUT, "smoke") if TAG else OUT
os.makedirs(OUTR, exist_ok=True)


def load():
    fast = pickle.load(open(os.path.join(OUT, f"digests_fast{TAG}.pkl"), "rb"))
    slow_p = os.path.join(OUT, f"digests_slow{TAG}.pkl")
    slow = pickle.load(open(slow_p, "rb")) if os.path.exists(slow_p) else None
    import csv
    idle = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(OUT, f"idle_timing{TAG}.csv"))):
        idle[(r["model"], float(r["p"]), int(r["seed"]))][(r["planner"], float(r["ramp_us"]), float(r["a_max"]))] = \
            float(r["plan_ms"])
    return fast, slow, idle


def t_plan_s(idle, inst, name, pc):
    d = idle[inst]
    if (name, *pc) in d:
        return d[(name, *pc)] / 1e3
    return d[(name, 15.0, 6400.0)] / 1e3      # planning time does not depend on the timing config (checked below)


def main():
    fast, slow, idle = load()
    grid, named = profiles()
    inst = {}
    for r in fast["results"]:
        inst[(r["model"], r["p"], r["seed"])] = r
    slow_by = defaultdict(dict)
    if slow:
        for r in slow["results"]:
            for name, h in r["plans"].items():
                slow_by[name][(r["model"], r["p"], r["seed"])] = r["digests"][next(iter(h.values()))]

    # --- plan independence ---------------------------------------------------------------------------------------
    indep = {}
    for name in OURS + FAST_REFS:
        n_ch = sum(len(set(r["plans"][name].values())) > 1 for r in inst.values())
        indep[name] = dict(instances=len(inst), instances_with_changed_plan=int(n_ch))
    # timing dependence of planning time (ours): median ratio of each extra config to spec
    tdep = {}
    for name in OURS:
        for pc in [(300.0, 80.0), (175.0, 891.0)]:
            ratios = [idle[k][(name, *pc)] / idle[k][(name, 15.0, 6400.0)] for k in inst if (name, *pc) in idle[k]]
            tdep[f"{name}@{pc}"] = float(np.median(ratios)) if ratios else None
    json.dump(dict(plans=indep, plan_time_ratio_vs_spec=tdep), open(os.path.join(OUTR, "plan_independence.json"), "w"),
              indent=1)

    def cell_values(prof, cell, overlap=0.0, names=OURS + FAST_REFS):
        m, p = cell
        keys = sorted(k for k in inst if k[0] == m and k[1] == p)
        pc = (round(prof.t_pick * 1e6, 6), float(prof.a_max))
        vals = {}
        for name in names:
            ch, pl, st = [], [], []
            for k in keys:
                r = inst[k]
                hs = r["plans"][name]
                if name in OURS and pc not in hs:
                    raise KeyError(f"{name} was not planned at planner config {pc}")
                h = hs[pc] if pc in hs else hs[(15.0, 6400.0)]     # refs: plan verified timing-independent
                ev = r["digests"][h].evaluate(prof, t_plan_s(idle, k, name, pc), overlap)
                ch.append(ev["exp_losses_plan"]); pl.append(ev["exp_losses"]); st.append(ev["sort_time_ms"])
            vals[name] = dict(charged=np.array(ch), plain=np.array(pl), sort=np.array(st))
        return keys, vals

    def compare(prof, cell, overlap=0.0):
        keys, v = cell_values(prof, cell, overlap)
        best = min(FAST_REFS, key=lambda n: v[n]["charged"].mean())
        best_plain = min(FAST_REFS, key=lambda n: v[n]["plain"].mean())
        row = dict(profile=prof.name, model=cell[0], p=cell[1], ramp_us=round(prof.t_pick * 1e6, 6), a_max=prof.a_max,
                   v_max=prof.v_max if prof.v_max else math.inf, shape=prof.shape, n=len(keys), best_ref=best)
        for name in OURS:
            est, lo, hi = _boot_rel(v[name]["charged"], v[best]["charged"])
            row[f"{name}_charged"] = v[name]["charged"].mean()
            row[f"{name}_rel"], row[f"{name}_lo"], row[f"{name}_hi"] = 100 * est, 100 * lo, 100 * hi
        est, lo, hi = _boot_rel(v["v4-rt"]["charged"], v["tetris"]["charged"])
        row.update(vs_tetris_rel=100 * est, vs_tetris_lo=100 * lo, vs_tetris_hi=100 * hi)
        est, lo, hi = _boot_rel(v["v4-rt"]["plain"], v[best_plain]["plain"])
        row.update(best_ref_plain=best_plain, plain_rel=100 * est, plain_lo=100 * lo, plain_hi=100 * hi)
        row.update(best_ref_charged=v[best]["charged"].mean(), sort_v4=v["v4-rt"]["sort"].mean(),
                   sort_ref=v[best]["sort"].mean(), sort_tetris=v["tetris"]["sort"].mean(),
                   v4_vs_lr1_rel=100 * (v["v4-rt"]["charged"].mean() / v["lr1"]["charged"].mean() - 1))
        for n in FAST_REFS:
            row[f"ref_{n}_charged"] = v[n]["charged"].mean()
        return row

    import csv

    def write(path, rows):
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)

    grid_rows = [compare(pr, c) for pr in grid.values() for c in CELLS]
    write(os.path.join(OUTR, "timemodel_grid.csv"), grid_rows)
    named_rows = [compare(pr, c) for pr in named.values() for c in CELLS]

    # slow references: plain loss only (their idle planning time was not measured; charged >= plain)
    for row in named_rows:
        cell_keys = sorted(k for k in inst if k[0] == row["model"] and k[1] == row["p"])
        row["slow_refs_min_plain"], row["slow_refs_best"] = math.nan, ""
        if row["profile"] in CONF["slow_refs_settings"] and slow_by:
            prof = named[row["profile"]]
            best_n, best_v = None, math.inf
            for name in SLOW_REFS:
                ks = [k for k in cell_keys if k in slow_by[name]]
                if not ks:
                    continue
                mv = np.mean([slow_by[name][k].evaluate(prof)["exp_losses"] for k in ks])
                row[f"slow_{name}_plain"] = mv
                row[f"slow_{name}_n"] = len(ks)
                if mv < best_v:
                    best_n, best_v = name, mv
            row["slow_refs_min_plain"], row["slow_refs_best"] = best_v, best_n
            # slow refs can only be the best reference if their PLAIN loss beats the best fast ref's CHARGED loss
            row["slow_ref_could_be_best"] = bool(best_v < row["best_ref_charged"])
    write(os.path.join(OUTR, "timemodel_named.csv"), named_rows)

    # T3 overlap sensitivity (named settings)
    t3 = []
    for pr in named.values():
        for c in CELLS:
            for ov in CONF["overlap_ms_T3"]:
                r = compare(pr, c, overlap=ov / 1e3)
                t3.append(dict(profile=pr.name, model=c[0], p=c[1], overlap_ms=ov, best_ref=r["best_ref"],
                               v4_rel=r["v4-rt_rel"], lo=r["v4-rt_lo"], hi=r["v4-rt_hi"]))
    write(os.path.join(OUTR, "overlap_T3.csv"), t3)

    # idle timing summary + share of the cycle the hardware waits for the planner
    idle_rows = []
    for c in CELLS:
        keys = sorted(k for k in inst if k[0] == c[0] and k[1] == c[1])
        for name in OURS + FAST_REFS:
            ts = np.array([idle[k][(name, 15.0, 6400.0)] for k in keys])
            row = dict(model=c[0], p=c[1], planner=name, n=len(ts), median_ms=np.median(ts),
                       p95_ms=np.percentile(ts, 95), max_ms=ts.max(), mean_ms=ts.mean())
            for pn, pr in named.items():
                _, v = cell_values(pr, c, names=[name])
                srt = v[name]["sort"]
                row[f"wait_share_{pn}"] = float(np.mean(ts / (ts + srt)))
            idle_rows.append(row)
    write(os.path.join(OUTR, "idle_timing_summary.csv"), idle_rows)

    md = markdown(named_rows, t3, idle_rows, indep, tdep)
    open(os.path.join(OUTR, "timemodel_named.md"), "w").write(md)
    figures(grid_rows)
    print(md)


def fmt(r, k="v4-rt"):
    return f"{r[k + '_rel']:+.1f}% [{r[k + '_lo']:+.1f}, {r[k + '_hi']:+.1f}]"


def markdown(named_rows, t3, idle_rows, indep, tdep):
    L = ["# M1 — time-model sensitivity (held-out, N = 46, 200 seeds per cell, tau = 30 s)", "",
         "Charged loss E_ch = E + n(1 - e^(-t_plan/tau)), with t_plan from the IDLE-machine pass (median of 3).",
         "Δ = v4-rt vs the best of the 6 fast references (tetris, tetris-repair, tetris-rr3, endres, shuttle, hungarian), "
         "chosen per cell by charged loss. Paired bootstrap 95% CI.",
         "Planners see t_pick = t_drop = ramp and a_max; v_max and the profile shape are evaluation-only.", ""]
    L += ["## Hardware-dependent headline (named literature settings)", "",
          "| setting | ramp µs | a_max | v_max | shape | model | p = 0.5 | p = 0.55 | p = 0.6 | best ref | sort v4 / ref [ms] (p = .5/.55/.6) |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    by = defaultdict(list)
    for r in named_rows:
        by[(r["profile"], r["model"])].append(r)
    for (pn, m), rs in by.items():
        rs.sort(key=lambda r: r["p"])
        pr = CONF["named"][pn]
        L.append(f"| {pn} | {pr['ramp_us']} | {pr['a_max']} | {pr['v_max'] or '–'} | {pr['shape']} | {m} | "
                 + " | ".join(fmt(r) for r in rs) + " | " + "/".join(sorted({r['best_ref'] for r in rs})) + " | "
                 + " / ".join(f"{r['sort_v4']:.0f}/{r['sort_ref']:.0f}" for r in rs) + " |")
    L += ["", "Plain loss (no planning charge), v4-rt vs best fast ref by plain loss:", "",
          "| setting | model | p = 0.5 | p = 0.55 | p = 0.6 |", "|---|---|---|---|---|"]
    for (pn, m), rs in by.items():
        L.append(f"| {pn} | {m} | " + " | ".join(f"{r['plain_rel']:+.1f}% [{r['plain_lo']:+.1f}, {r['plain_hi']:+.1f}]"
                                                for r in rs) + " |")
    L += ["", "Slow references (atommovr ×10, parhungarian), plain loss, spec and darmstadt only:", ""]
    for r in named_rows:
        if r["profile"] in CONF["slow_refs_settings"] and r.get("slow_refs_best"):
            L.append(f"- {r['profile']} {r['model']} p = {r['p']}: best slow ref {r['slow_refs_best']} "
                     f"{r['slow_refs_min_plain']:.1f} atoms (plain) vs best fast ref {r['best_ref_charged']:.1f} (charged) "
                     f"→ can be best reference: {r['slow_ref_could_be_best']}")
    L += ["", "## T3 sensitivity: planning charged only beyond an overlap window w (not the headline)", "",
          "| setting | model | p | w = 0 | 1 ms | 5 ms | 20 ms |", "|---|---|---|---|---|---|---|"]
    t3d = defaultdict(dict)
    for r in t3:
        t3d[(r["profile"], r["model"], r["p"])][r["overlap_ms"]] = r
    for k, d in t3d.items():
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | " + " | ".join(f"{d[w]['v4_rel']:+.1f}%" for w in sorted(d)) + " |")
    L += ["", "## Idle timing (idle machine; time the hardware waits for the planner)", "",
          "| model | p | planner | median ms | p95 ms | max ms | waiting share of (plan + sort), spec | darmstadt | barredo |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in idle_rows:
        if r["planner"] in ("v4-rt", "v4-any10", "tetris", "tetris-repair", "lr1", "hungarian"):
            L.append(f"| {r['model']} | {r['p']} | {r['planner']} | {r['median_ms']:.2f} | {r['p95_ms']:.2f} | "
                     f"{r['max_ms']:.2f} | {100 * r['wait_share_spec']:.0f}% | {100 * r['wait_share_darmstadt']:.0f}% | "
                     f"{100 * r['wait_share_barredo']:.0f}% |")
    L += ["", "## Checks", "", f"- Plans changed with the planner-side timing config: "
          + ", ".join(f"{k} {v['instances_with_changed_plan']}/{v['instances']}" for k, v in indep.items()),
          f"- Planning-time ratio vs spec config (median): " + ", ".join(f"{k} {v:.2f}" for k, v in tdep.items() if v)]
    return "\n".join(L) + "\n"


def figures(grid_rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ramps = CONF["grid"]["ramp_us"]
    cols = {15: "#3CCB9A", 60: "#00A08A", 175: "#007173", 300: "#003134"}     # sequential: longer ramp = darker
    marks = {15: "o", 60: "s", 175: "^", 300: "D"}
    ink, muted, grid_c = "#1d2b2c", "#5b6b6c", "#e3ebe7"
    for fig_name, xkey, xs, filt in [
        ("fig_m1_gain_vs_amax.png", "a_max", CONF["grid"]["a_max"], lambda r: r["v_max"] == math.inf and r["shape"] == "bangbang"),
        ("fig_m1_gain_vs_vmax.png", "v_max", [0.13, 0.5, 1.0, math.inf], lambda r: r["a_max"] == 6400 and r["shape"] == "bangbang"),
    ]:
        fig, axes = plt.subplots(2, 3, figsize=(11, 6.2), sharex=True, sharey=True)
        for i, m in enumerate(["U", "P"]):
            for j, p in enumerate([0.5, 0.55, 0.6]):
                ax = axes[i, j]
                ax.axhline(0, color=muted, lw=1)
                for r_us in ramps:
                    rs = sorted([r for r in grid_rows if r["model"] == m and r["p"] == p and r["ramp_us"] == r_us and filt(r)],
                                key=lambda r: r[xkey])
                    x = np.arange(len(rs)) if xkey == "v_max" else [r[xkey] for r in rs]
                    y = [r["v4-rt_rel"] for r in rs]
                    lo = [r["v4-rt_lo"] for r in rs]; hi = [r["v4-rt_hi"] for r in rs]
                    ax.fill_between(x, lo, hi, color=cols[r_us], alpha=0.15, lw=0)
                    ax.plot(x, y, color=cols[r_us], lw=2, marker=marks[r_us], ms=6, label=f"ramp {r_us} µs")
                if xkey == "a_max":
                    ax.set_xscale("log"); ax.minorticks_off(); ax.set_xticks(xs); ax.set_xticklabels([str(v) for v in xs], fontsize=8)
                else:
                    ax.set_xticks(range(4)); ax.set_xticklabels(["0.13", "0.5", "1.0", "none"], fontsize=8)
                ax.grid(True, color=grid_c, lw=0.8); ax.set_axisbelow(True)
                for s in ("top", "right"):
                    ax.spines[s].set_visible(False)
                ax.set_title(f"{m} model, p = {p}", fontsize=10, color=ink)
                if j == 0:
                    ax.set_ylabel("charged loss vs best ref [%]\n(< 0: AtomSort better)", fontsize=9, color=ink)
                if i == 1:
                    ax.set_xlabel("a_max [m/s²] (bang-bang, no v cap)" if xkey == "a_max"
                                  else "v_max [m/s] (a_max = 6400, bang-bang)", fontsize=9, color=ink)
        axes[0, 0].legend(frameon=False, fontsize=8, loc="best")
        fig.suptitle("v4-rt vs best of 6 fast references, held-out N = 46, 200 seeds/cell, 95% CI shaded",
                     fontsize=10, color=ink)
        fig.tight_layout()
        fig.savefig(os.path.join(OUTR, fig_name), dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    main()
