"""Paper table for HiPARS vs v6 (test set 2, P model) from results/m7/hipars_grid.csv and hipars_scaling.csv.
  .venv/bin/python paper/scripts/paper_hipars.py   -> paper/generated/tab_hipars.tex"""
import csv, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
M7 = os.path.join(ROOT, "results", "m7")
NM = {"spec": "fast (spec)", "darmstadt": "Darmstadt-like", "barredo": "Barredo-like", "psca_atlas": "PSCA/ATLAS-like"}
G = [r for r in csv.DictReader(open(os.path.join(M7, "hipars_grid.csv"))) if r["named"] == "True" and r["p"] == "0.55" and r["profile"] in ("spec", "darmstadt", "barredo")]
S = [r for r in csv.DictReader(open(os.path.join(M7, "hipars_scaling.csv"))) if r["p"] == "0.55" and r["timing"] in ("spec", "barredo")]
L = [r"\begin{tabular}{llr rr l r}", r"\hline",
     r"timing & $N$ & atoms & $E_\mathrm{ch}$ v6 & HiPARS & $\Delta$ v6 vs HiPARS (\%) & HiPARS planning (ms) \\", r"\hline"]
for r in G:
    L.append(f"{NM[r['profile']]} & 46 & 1164 & {float(r['E_v6']):.2f} & {float(r['E_hip']):.2f} & "
             f"${float(r['rel']):+.1f}$ [{float(r['lo']):+.1f}, {float(r['hi']):+.1f}] & 5 \\\\")
L.append(r"\hline")
for r in S:
    L.append(f"{NM[r['timing']]} & {r['N']} & {float(r['atoms']):.0f} & {float(r['E_v6']):.1f} & {float(r['E_hip']):.1f} & "
             f"${float(r['rel']):+.1f}$ [{float(r['lo']):+.1f}, {float(r['hi']):+.1f}] & {float(r['hip_ms']):.0f} \\\\")
L += [r"\hline", r"\end{tabular}"]
open(os.path.join(ROOT, "paper", "generated", "tab_hipars.tex"), "w").write("\n".join(L) + "\n")
print("wrote tab_hipars.tex")
