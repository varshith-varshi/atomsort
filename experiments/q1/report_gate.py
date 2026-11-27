"""
Q1 gate report: (eps_cycle, T_cycle) comparison and the go/no-go decision (criteria fixed in docs/qec/NOVELTY.md §7).

  python -m experiments.q1.report_gate      -> results/q1/GATE.md, results/q1/fig_gate_pareto.png

Headroom quantities per (profile, d, decoder):
  H_T   = (T_SEQ - T_ORACLE) / T_SEQ         cycle-time share spent on replacement today
  H_eps = (eps_SEQ - eps_ORACLE) / eps_SEQ   error cost of replacement today (CI from the binomial)
  moves share = time of the moves themselves / T_SEQ (what better move scheduling can address)
  closed_by_PAR / closed_by_AOYAMA = fraction of the time headroom removed by parallel batching
  deferral: does any LAZY-k point beat PAR on both axes (within CIs)?
GO if, in some regime with a cited (non-scenario) profile, H_T >= 20% or H_eps >= 20% AND the batching baselines
leave at least half of that headroom open; otherwise NO-GO (simple baselines near-optimal).
"""
from __future__ import annotations
import glob, json, os
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "q1")
ORDER = ["ORACLE", "SEQ", "PAR", "AOYAMA", "LAZY-2", "LAZY-3", "LAZY-5"]


def load():
    rows = []
    for f in sorted(glob.glob(os.path.join(OUT, "gate_*_d*_*.json"))):
        rows += json.load(open(f))
    return rows


def main():
    rows = load()
    keys = sorted({(r["profile"], r["d"], r["decoder"]) for r in rows}, key=lambda k: (k[2], k[0], k[1]))
    L = ["# Q1 GATE — is there headroom for smarter atom-replacement scheduling?", "",
         "Rotated surface-code memory, rounds = max(3d, 10), common random numbers across policies. ε = logical error "
         "per cycle [95% CI]; T = mean cycle time (simulated hardware time, including the reservoir reload every 10th "
         "cycle for SLOW). Profiles: `atomsort/qec/profiles.py` (every value cited). FAST_ACLOSS is a SCENARIO "
         "(fast timing + Atom Computing loss), not a measured platform.", ""]
    summary = []
    for dec in ("realistic", "exact"):
        L += [f"## Decoder: {dec}", "",
              "| profile | d | policy | ε (%) [95% CI] | T (ms) | refill: software / fixed / moves (ms) | atoms per round |",
              "|---|---|---|---|---|---|---|"]
        for (prof, d, dd) in keys:
            if dd != dec:
                continue
            rs = {r["policy"]: r for r in rows if (r["profile"], r["d"], r["decoder"]) == (prof, d, dec)}
            for p in ORDER:
                r = rs.get(p)
                if r is None:
                    continue
                L.append(f"| {prof} | {d} | {p} | {r['eps'] * 100:.3f} [{r['eps_lo'] * 100:.3f}, {r['eps_hi'] * 100:.3f}] | "
                         f"{r['T_ms']:.2f} | {r['soft_ms']:.2f} / {r['fixed_ms']:.2f} / {r['moves_ms']:.2f} | "
                         f"{r['atoms_per_round']:.2f} |")
            o, s, pa, ao = rs["ORACLE"], rs["SEQ"], rs["PAR"], rs["AOYAMA"]
            HT = (s["T_ms"] - o["T_ms"]) / s["T_ms"]
            He = (s["eps"] - o["eps"]) / s["eps"] if s["eps"] > 0 else 0.0
            He_sig = s["eps_lo"] > o["eps_hi"]
            moves = s["moves_ms"] / s["T_ms"]
            gap = s["T_ms"] - o["T_ms"]
            cpar = (s["T_ms"] - pa["T_ms"]) / gap if gap > 0 else 0.0
            caoy = (s["T_ms"] - ao["T_ms"]) / gap if gap > 0 else 0.0
            # deferral: LAZY-k with lower T than PAR and eps not significantly higher; and its eps change
            lz = []
            for k in ("LAZY-2", "LAZY-3", "LAZY-5"):
                z = rs[k]
                lz.append((k, (pa["T_ms"] - z["T_ms"]) / pa["T_ms"], (z["eps"] - pa["eps"]) / pa["eps"] if pa["eps"] else 0,
                           z["eps_lo"] > pa["eps_hi"]))
            summary.append(dict(decoder=dec, profile=prof, d=d, HT=HT, He=He, He_sig=He_sig, moves=moves, cpar=cpar,
                                caoy=caoy, lazy=lz, eps_or=o["eps"], eps_seq=s["eps"]))
        L.append("")
    L += ["## Headroom summary", "",
          "| decoder | profile | d | time headroom H_T | of which moves | closed by PAR | closed by AOYAMA | error headroom H_ε (significant?) | deferral (best LAZY: T change vs PAR, ε change) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for x in summary:
        best = min(x["lazy"], key=lambda t: -t[1] if not t[3] else 1e9)
        L.append(f"| {x['decoder']} | {x['profile']} | {x['d']} | {100 * x['HT']:.1f}% | {100 * x['moves']:.1f}% of T | "
                 f"{100 * x['cpar']:.0f}% | {100 * x['caoy']:.0f}% | {100 * x['He']:+.1f}% ({'yes' if x['He_sig'] else 'no'}) | "
                 f"{best[0]}: T {(-100 * best[1]):+.1f}%, ε {100 * best[2]:+.1f}%{' (significantly worse)' if best[3] else ''} |")
    open(os.path.join(OUT, "GATE.md"), "w").write("\n".join(L) + "\n")
    json.dump(summary, open(os.path.join(OUT, "gate_summary.json"), "w"), indent=1, default=str)
    print("\n".join(L[-(len(summary) + 4):]))
    figure(rows)


def figure(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    profs = ["slow", "fast", "fast_acloss"]
    ds = sorted({r["d"] for r in rows})
    fig, axes = plt.subplots(len(profs), len(ds), figsize=(4.2 * len(ds), 3.4 * len(profs)), squeeze=False)
    mk = {"ORACLE": ("*", "#000000"), "SEQ": ("o", "#d6453d"), "PAR": ("s", "#007173"), "AOYAMA": ("D", "#8a5cc2"),
          "LAZY-2": ("^", "#3CCB9A"), "LAZY-3": ("v", "#3CCB9A"), "LAZY-5": ("<", "#3CCB9A")}
    for i, pf in enumerate(profs):
        for j, d in enumerate(ds):
            ax = axes[i][j]
            for r in rows:
                if r["profile"] != pf or r["d"] != d or r["decoder"] != "realistic":
                    continue
                m, c = mk[r["policy"]]
                ax.errorbar(r["T_ms"], r["eps"] * 100, yerr=[[100 * (r["eps"] - r["eps_lo"])], [100 * (r["eps_hi"] - r["eps"])]],
                            fmt=m, color=c, ms=7, capsize=2, label=r["policy"])
            ax.set_title(f"{pf}, d = {d}", fontsize=10)
            ax.set_xlabel("cycle time T (ms)"); ax.set_ylabel("logical error per cycle (%)")
            ax.grid(alpha=.3)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=7, frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(OUT, "fig_gate_pareto.png"), dpi=140)


if __name__ == "__main__":
    main()
