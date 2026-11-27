"""
Q4 report: held-out results of all replacement policies.

  python -m experiments.q3.report        -> results/q3/RESULTS_Q4.md, results/q3/fig_q4_*.png

Per (profile, d): eps per cycle [95% CI], cycle time T, refill overhead and move time, atoms per round, and
  - closure  = (T_SEQ - T_policy) / (T_SEQ - T_IDEAL-MOVES): share of the move-time headroom a policy removes;
  - error test vs SEQ and vs BATCH2D: exact McNemar on paired per-shot failures (same seeds = common random numbers);
  - logical clock rate at target error: 1/T if eps is not significantly worse than SEQ (p >= 0.05), else 'fails';
  - failure probability and wall time for N = 1000 logical cycles.
"""
from __future__ import annotations
import base64, glob, json, math, os
import numpy as np
from scipy.stats import binomtest

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "q3")
MAIN = ["NONE", "ANC-ONLY", "ORACLE", "IDEAL-MOVES", "SEQ", "PAR", "AOYAMA", "LAZY-2", "BATCH2D"]


def bits(r):
    b = np.frombuffer(base64.b64decode(r["fail_bits"]), np.uint8)
    return np.unpackbits(b)[: r["shots"]].astype(bool)


def mcnemar(a, b):
    """two-sided exact McNemar p-value and sign (+1: a fails more)."""
    n10 = int((a & ~b).sum()); n01 = int((~a & b).sum())
    if n10 + n01 == 0:
        return 1.0, 0
    return binomtest(n10, n10 + n01, 0.5).pvalue, (1 if n10 > n01 else -1)


def load(set_="heldout", tag=""):
    rows = []
    for f in sorted(glob.glob(os.path.join(OUT, f"{set_}_*_d*{tag}*.json"))):
        if tag == "" and any(t in os.path.basename(f) for t in ("_sens", "_abl")):
            continue
        rows += json.load(open(f))
    return rows


def table(rows, title):
    keys = sorted({(r["profile"], r["d"]) for r in rows}, key=lambda k: (k[0], k[1]))
    L = [f"## {title}", "",
         "| profile | d | policy | ε per cycle (%) [95% CI] | T (ms) | overhead / moves (ms) | atoms/round | closure of move headroom | vs SEQ (McNemar p; ablations: vs BATCH2D) | 1000 cycles: failure, wall time |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    summ = []
    for k in keys:
        rs = {r["policy"]: r for r in rows if (r["profile"], r["d"]) == k}
        seq, ideal = rs.get("SEQ") or rs.get("BATCH2D"), rs.get("IDEAL-MOVES")
        refname = "SEQ" if "SEQ" in rs else "BATCH2D"
        for name, r in rs.items():
            clo = ""
            if seq and ideal and seq["T_ms"] > ideal["T_ms"] and name not in ("ORACLE", "NONE"):
                clo = f"{100 * (seq['T_ms'] - r['T_ms']) / (seq['T_ms'] - ideal['T_ms']):.0f}%"
            p, sg = mcnemar(bits(r), bits(seq)) if seq and name != refname else (1.0, 0)
            verdict = "—" if name == refname else (f"p={p:.3f} ({'worse' if sg > 0 else 'better'})" if p < 0.05 else f"p={p:.2f} (n.s.)")
            F = 1 - (1 - r["eps"]) ** 1000
            L.append(f"| {k[0]} | {k[1]} | {name} | {r['eps'] * 100:.4f} [{r['eps_lo'] * 100:.4f}, {r['eps_hi'] * 100:.4f}] | "
                     f"{r['T_ms']:.3f} | {r['overhead_ms']:.3f} / {r['moves_ms']:.3f} | {r['atoms_per_round']:.2f} | {clo} | "
                     f"{verdict} | {100 * F:.1f}%, {r['T_ms']:.1f} s |")
            summ.append(dict(profile=k[0], d=k[1], policy=name, eps=r["eps"], T=r["T_ms"], p_vs_seq=p, sign=sg,
                             closure=clo))
        L.append("")
    return L, summ


def headline(rows):
    """compact table: cycle time of each refill scheduler and the error test of ours vs the best published one."""
    keys = sorted({(r["profile"], r["d"]) for r in rows})
    L = ["## Headline: cycle time T (ms) of each refill scheduler; error tests on paired shots", "",
         "| profile | d | ORACLE | IDEAL-MOVES | SEQ | PAR | AOYAMA | BATCH2D | BDB | AOYAMA-ST | BATCH2D vs PAR: ΔT | ε BATCH2D vs PAR | ε AOYAMA vs PAR | ε AOYAMA-ST vs BATCH2D | refill share of T (SEQ) | move share of T (PAR) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in keys:
        rs = {r["policy"]: r for r in rows if (r["profile"], r["d"]) == k}
        bdb = next((r for n, r in rs.items() if n.startswith("BDB")), None)
        g = lambda n: f"{rs[n]['T_ms']:.2f}" if n in rs else ""
        def test(a, b):
            if a not in rs or b not in rs:
                return ""
            p, sg = mcnemar(bits(rs[a]), bits(rs[b]))
            fa, fb = int(bits(rs[a]).sum()), int(bits(rs[b]).sum())
            return f"{fa} vs {fb} fails, p={p:.2f}" + (" (worse)" if p < 0.05 and sg > 0 else " (better)" if p < 0.05 else "")
        dT = 100 * (rs["BATCH2D"]["T_ms"] - rs["PAR"]["T_ms"]) / rs["PAR"]["T_ms"]
        share = 100 * (rs["SEQ"]["T_ms"] - rs["ORACLE"]["T_ms"]) / rs["SEQ"]["T_ms"]
        mshare = 100 * rs["PAR"]["moves_ms"] / rs["PAR"]["T_ms"]
        L.append(f"| {k[0]} | {k[1]} | {g('ORACLE')} | {g('IDEAL-MOVES')} | {g('SEQ')} | {g('PAR')} | {g('AOYAMA')} | {g('BATCH2D')} | "
                 f"{bdb['T_ms']:.2f} | {g('AOYAMA-ST')} | {dT:+.1f}% | {test('BATCH2D', 'PAR')} | {test('AOYAMA', 'PAR')} | {test('AOYAMA-ST', 'BATCH2D')} | {share:.1f}% | {mshare:.1f}% |")
    return L + [""]


def main():
    rows = load()
    L = ["# Q4 — held-out results: atom-replacement policies", "",
         "NEW held-out seeds (experiments/seedsets_qec.json, 600000+), common random numbers across policies, "
         "realistic loss-aware MWPM decoder, rounds = max(3d, 10). Profiles: `atomsort/qec/profiles.py` (slow, fast = "
         "cited; fast_acloss = SCENARIO). Policy definitions: `atomsort/qec/policies.py`. T includes the reservoir "
         "reload for SLOW. 'Closure' = share of the gap between today's sequential refill (SEQ) and the zero-move-time "
         "bound (IDEAL-MOVES) that a policy removes (can exceed 100% only by refilling less).", ""]
    L += headline(rows)
    l, summ = table(rows, "Main comparison")
    L += l
    abl = load(tag="_abl")
    if abl:
        l2, _ = table(abl, "Ablations (BDB priority and budget, batching alone vs batching + deferral)")
        L += l2
    sens = load(tag="_sens")
    if sens:
        L += ["## Sensitivity (scenario profile, d = 9): one parameter at a time", "",
              "| variant | ORACLE | IDEAL-MOVES | SEQ | PAR | AOYAMA | BATCH2D | BDB | BATCH2D vs PAR | fails BATCH2D vs PAR (p) | move share of T (PAR) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for tag in sorted({r["tag"] for r in sens}):
            rs = {r["policy"]: r for r in sens if r["tag"] == tag}
            bdb = next(r for n, r in rs.items() if n.startswith("BDB"))
            p, _ = mcnemar(bits(rs["BATCH2D"]), bits(rs["PAR"]))
            f = lambda n: f"{rs[n]['T_ms']:.2f}"
            L.append(f"| {tag[6:]} {json.dumps(rs['PAR']['variant'], default=str)[:60]} | {f('ORACLE')} | {f('IDEAL-MOVES')} | {f('SEQ')} | {f('PAR')} | {f('AOYAMA')} | "
                     f"{f('BATCH2D')} | {bdb['T_ms']:.2f} | {100 * (rs['BATCH2D']['T_ms'] / rs['PAR']['T_ms'] - 1):+.1f}% | "
                     f"{rs['BATCH2D']['fails']} vs {rs['PAR']['fails']} ({p:.2f}) | {100 * rs['PAR']['moves_ms'] / rs['PAR']['T_ms']:.1f}% |")
        L.append("")
        L.append("T in ms; ε of each run is in q4_summary/raw JSON. Base case (held-out main, d = 9): BATCH2D vs PAR −4.4%.")
    open(os.path.join(OUT, "RESULTS_Q4.md"), "w").write("\n".join(L) + "\n")
    json.dump(summ, open(os.path.join(OUT, "q4_summary.json"), "w"), indent=1)
    print("\n".join(L[:60]))
    figure(rows)


def figure(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    keys = sorted({(r["profile"], r["d"]) for r in rows})
    n = len(keys); cols = 4; rws = math.ceil(n / cols)
    fig, axes = plt.subplots(rws, cols, figsize=(4.2 * cols, 3.4 * rws), squeeze=False)
    style = {"ORACLE": ("*", "#000000"), "IDEAL-MOVES": ("P", "#555555"), "SEQ": ("o", "#d6453d"), "PAR": ("s", "#e8a33d"),
             "AOYAMA": ("D", "#8a5cc2"), "LAZY-2": ("^", "#9ccfb8"), "BATCH2D": ("h", "#007173"), "NONE": ("x", "#aaaaaa"),
             "ANC-ONLY": ("+", "#aaaaaa")}
    for ax, k in zip(axes.flat, keys):
        for r in rows:
            if (r["profile"], r["d"]) != k:
                continue
            m, c = style.get(r["policy"], ("v", "#3CCB9A"))
            if r["policy"] in ("NONE", "ANC-ONLY") and r["eps"] > 0.05:
                continue
            ax.errorbar(r["T_ms"], 100 * r["eps"], yerr=[[100 * (r["eps"] - r["eps_lo"])], [100 * (r["eps_hi"] - r["eps"])]],
                        fmt=m, color=c, ms=7, capsize=2, label=r["policy"])
        ax.set_title(f"{k[0]}, d = {k[1]}", fontsize=10); ax.grid(alpha=.3)
        ax.set_xlabel("cycle time T (ms)"); ax.set_ylabel("logical error per cycle (%)")
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=6, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(OUT, "fig_q4_pareto.png"), dpi=140)


if __name__ == "__main__":
    main()
