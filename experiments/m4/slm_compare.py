"""
M4: when does AOD planning with AtomSort beat SLM parallel assembly (in our MODEL)?

  python -m experiments.m4.slm_compare      -> results/m4/slm_compare.csv, SLM_COMPARISON.md, fig_m4_regimes.png

Inputs: results/m3/scaling_heldout.pkl (AOD candidate plans + SLM assignment geometry, N = 32..120) and the scaling
idle timing (results/m3/idle_timing_scaling.csv). Metric: expected target defects after one pass, D = -ln P(success).
Also reported: the break-even SLM survival per moved atom s* at which both are equal: SLM wins iff its survival > s*.
"""
from __future__ import annotations
import csv, json, math, os, pickle
from collections import defaultdict
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v5.planner import overhead_ratio, load_policy, _lookup, gate_choice
from atomsort.v5.timemodel import TimeProfile
from experiments.m1.report_timemodel_check import profiles

HERE = os.path.dirname(__file__)
CONF = json.load(open(os.path.join(HERE, "config.json")))
R3 = os.path.join(HERE, "..", "..", "results", "m3")
OUT = os.path.join(HERE, "..", "..", "results", "m4")


def idle_scaling():
    T = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(os.path.join(R3, "idle_timing_scaling.csv"))):
        for k, v in r.items():
            if k not in ("model", "N", "p", "seed") and v != "":
                T[(r["model"], int(r["N"]), float(r["p"]), int(r["seed"]))][k] = float(v)
    return T


def aod_D(r, prof, T, pol):
    """-ln P for v5 and for the best AOD reference (lr1 excluded: it is ours), planning charged."""
    cfg = V2Config(uniform_displacement=(r["model"] == "U"))
    t = T[(r["model"], r["N"], r["p"], r["seed"])]
    k = overhead_ratio(r["atoms"], cfg, prof)
    f = dict(model=r["model"], kappa=k, hole_frac=r["holes"] / r["target"], n_atoms=r["atoms"])
    mc = _lookup(pol["t2_mc"][r["model"]], k); w = _lookup(pol["s2_window"][r["model"]], k)
    ch = gate_choice(f, pol)
    key, ms = ((f"core{mc}w{w}", t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0)) if ch == "core" else (ch, t[ch]))
    ms += t["gate"]

    def D(key, ms):
        cd = r["cands"][key]
        ev = cd.evaluate(prof, ms / 1e3)
        if not cd.filled:
            return math.inf
        return -(cd.sumH_target - cd.n_target * (ev["sort_time_ms"] / 1e3 + ms / 1e3) / prof.tau)

    refs = {n: D(n, t[n]) for n in ("tetris", "tetris-repair")}
    return D(key, ms), min(refs.values()), ch


def slm_D(geo, n_target, sc, s_atom, scope, tau):
    sp = CONF["spacing_um"]
    dmax = min(geo["sq"]["d_max"], geo["b8"]["d_max"])
    n_moved = min(geo["sq"]["n_moved"], geo["b8"]["n_moved"])
    T = sc["t_fixed_ms"] + (math.ceil(dmax * sp / sc["step_um"]) * sc["frame_ms"] if sc["step_um"] else 0.0)
    n_loss = n_moved if scope == "moved" else n_target
    return n_loss * -math.log(s_atom) + n_target * T / 1e3 / tau, T, n_loss


def main():
    os.makedirs(OUT, exist_ok=True)
    res = pickle.load(open(os.path.join(R3, "scaling_heldout.pkl"), "rb"))["results"]
    geo = {(r["N"], r["p"], r["seed"]): r["slm"] for r in res if r["slm"]}
    T = idle_scaling(); pol = load_policy()
    _, named = profiles()
    rows = []
    for tau in CONF["tau_s"]:
        for tn in CONF["aod_timings"]:
            b = named[tn]
            prof = TimeProfile(name=tn, t_pick=b.t_pick, t_drop=b.t_drop, a_max=b.a_max, v_max=b.v_max, shape=b.shape,
                               tau=tau)
            cells = defaultdict(list)
            for r in res:
                cells[(r["model"], r["N"], r["p"])].append(r)
            for (m, N, p), rs in sorted(cells.items()):
                v5, ref, Ts, SL = [], [], [], defaultdict(list)
                for r in rs:
                    if (N, p, r["seed"]) not in geo:
                        continue                              # SLM geometry not computed for this instance
                    a, bref, _ = aod_D(r, prof, T, pol)
                    v5.append(a); ref.append(bref)
                    g = geo[(N, p, r["seed"])]
                    for scn, sc in CONF["slm_scenarios"].items():
                        for sn, s in CONF["slm_survival_per_moved_atom"].items():
                            for scope in CONF["slm_survival_scope"]:
                                d, t_slm, nl = slm_D(g, r["target"], sc, s, scope, tau)
                                SL[(scn, sn, scope)].append(d)
                                if sn == "knottnerus" and scope == "moved":
                                    SL[(scn, "T_ms", "")].append(t_slm)
                                    # break-even survival: SLM D == v5 D
                                    vac = r["target"] * t_slm / 1e3 / tau
                                    SL[(scn, "s_star", "")].append(math.exp(-(a - vac) / nl) if a > vac else 0.0)
                row = dict(tau=tau, timing=tn, model=m, N=N, p=p, atoms=np.mean([r["atoms"] for r in rs]),
                           n=len(v5), v5_D=np.mean(v5), best_aod_ref_D=np.mean(ref))
                for k, v in SL.items():
                    row["|".join(x for x in k if x)] = float(np.mean(v)) if k[1] != "s_star" else float(np.median(v))
                rows.append(row)
    with open(os.path.join(OUT, "slm_compare.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    report(rows)


def report(rows):
    L = ["# M4: AOD planning (AtomSort v5) vs SLM parallel assembly — a MODEL comparison", "",
         "Metric: expected defects in the target after ONE pass, D = −ln P(defect-free) (lower is better), "
         "planning/compute time charged as vacuum loss. NEW held-out scaling instances (30 per cell). "
         "Assumptions: experiments/m4/config.json (`_assumptions`), restated in plain language at the end.", ""]
    for tau in CONF["tau_s"]:
        L += [f"## τ = {tau:.0f} s, P model, p = 0.55", "",
              "| AOD timing | atoms | v5 D | best AOD ref D | SLM constant-time (57 ms) D: 0.996 moved / 0.9931 moved / 0.996 all | "
              "SLM frame-limited D (T ms) | break-even SLM survival s* (constant / frame) |",
              "|---|---|---|---|---|---|---|"]
        for tn in CONF["aod_timings"]:
            for r in [r for r in rows if r["tau"] == tau and r["timing"] == tn and r["model"] == "P" and r["p"] == 0.55]:
                L.append(f"| {tn} | {r['atoms']:.0f} | {r['v5_D']:.1f} | {r['best_aod_ref_D']:.1f} | "
                         f"{r['lin_constant|knottnerus|moved']:.1f} / {r['lin_constant|hoare|moved']:.1f} / "
                         f"{r['lin_constant|knottnerus|all_target']:.1f} | "
                         f"{r['frame_limited|knottnerus|moved']:.1f} ({r['frame_limited|T_ms']:.0f}) | "
                         f"{r['lin_constant|s_star']:.4f} / {r['frame_limited|s_star']:.4f} |")
        L.append("")
    # regime summary
    L += ["## When to use which (in this model)", ""]
    for tau in CONF["tau_s"]:
        for m in "UP":
            win = defaultdict(list)
            for r in rows:
                if r["tau"] != tau or r["model"] != m:
                    continue
                slm_opt = min(r["lin_constant|knottnerus|moved"], r["frame_limited|knottnerus|moved"])
                slm_pes = min(r["lin_constant|hoare|all_target"], r["frame_limited|hoare|all_target"])
                tag = "AOD (v5)" if r["v5_D"] < slm_opt else ("SLM" if r["v5_D"] > slm_pes else "depends on SLM loss")
                win[tag].append(f"{r['timing']}·{int(r['atoms'])}")
            L.append(f"- τ = {tau:.0f} s, {m} model: " + "; ".join(f"**{k}**: {len(v)} cells" for k, v in win.items()))
    L += ["", "AOD (v5) = v5 beats even the optimistic SLM setting (0.996 per moved atom only); SLM = SLM beats v5 even "
          "in its pessimistic setting (0.9931 for every target atom); otherwise the answer depends on the SLM's "
          "per-atom loss, and s* is the break-even value.", "",
          "## Interpretation (read with the assumptions)", "",
          "- **In this model SLM parallel assembly has fewer expected target defects than AOD planning (AtomSort v5 "
          "included) in every cell**, even with the pessimistic SLM loss (0.9931 applied to every target atom).",
          f"- Break-even: SLM would lose to AtomSort only if its survival per moved atom fell below s* = "
          f"{min(r['lin_constant|s_star'] for r in rows if r['atoms'] < 1400):.3f}–{max(r['lin_constant|s_star'] for r in rows if r['atoms'] < 1400):.3f} "
          "at ≈500–1300 atoms (lower for larger arrays). Published SLM values are 0.996 (Knottnerus) and 0.9931 (Hoare).",
          "- Why: in the AOD model every moved atom pays two hand-offs (0.995 each, the problem specification) plus "
          "transport and the sort time; the SLM model pays one per-atom factor and a short, size-independent time.",
          "- The model leans towards SLM: no transfer between SLM and AOD traps, per-atom loss independent of the "
          "distance and of the number of hologram frames (Lin et al.'s step-size-dependent loss is in their "
          "supplement, which we could not read), no heating, and Lin et al.'s two-GPU hologram pipeline assumed. "
          "It also leans against AOD: our hand-off survival (0.995) is below the best reported AOD transfers "
          "(99.81% one-way, Manetsch 2025).",
          "- What still favours AOD planning: machines without a fast SLM (most current AOD rearrangement setups), "
          "repair of the few holes left after an SLM pass (a hybrid), and zoned architectures that shuttle atoms "
          "with AODs. These are not modelled here.",
          "- Honest conclusion: **this comparison does not support a claim that AOD planning beats SLM assembly.** "
          "AtomSort's claim is limited to AOD-based rearrangement.", "",
          "## Assumptions in plain language", ""] + [f"- {a}" for a in CONF["_assumptions"]]
    open(os.path.join(OUT, "SLM_COMPARISON.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    figure(rows)


def figure(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    cols = {"spec": "#003134", "darmstadt": "#007173", "barredo": "#3CCB9A"}
    for ax, m in zip(axes, "UP"):
        for tn, c in cols.items():
            rs = sorted([r for r in rows if r["tau"] == 30.0 and r["timing"] == tn and r["model"] == m and r["p"] == 0.55],
                        key=lambda r: r["atoms"])
            x = [r["atoms"] for r in rs]
            ax.plot(x, [r["v5_D"] for r in rs], "o-", color=c, label=f"AtomSort v5, {tn} timing")
        rs = sorted([r for r in rows if r["tau"] == 30.0 and r["timing"] == "spec" and r["model"] == m and r["p"] == 0.55],
                    key=lambda r: r["atoms"])
        x = [r["atoms"] for r in rs]
        ax.fill_between(x, [min(r["lin_constant|knottnerus|moved"], r["frame_limited|knottnerus|moved"]) for r in rs],
                        [min(r["lin_constant|hoare|all_target"], r["frame_limited|hoare|all_target"]) for r in rs],
                        color="#888888", alpha=0.25, label="SLM model (optimistic … pessimistic loss)")
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("atoms loaded")
        from matplotlib.ticker import NullFormatter, ScalarFormatter
        ax.xaxis.set_minor_formatter(NullFormatter()); ax.set_xticks([500, 1000, 2000, 5000]); ax.xaxis.set_major_formatter(ScalarFormatter()); ax.set_title(f"{m} model, p = 0.55, τ = 30 s")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("expected target defects after one pass (−ln P)")
    axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_m4_regimes.png"), dpi=150)


if __name__ == "__main__":
    main()
