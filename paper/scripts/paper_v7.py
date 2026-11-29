"""Paper table for v7 on gap-transport hardware (test set 3) from results/m7/v7_B.csv -> paper/generated/tab_v7.tex"""
import csv, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NM = {"spec": "fast (spec)", "darmstadt": "Darmstadt-like", "barredo": "Barredo-like", "psca_atlas": "PSCA/ATLAS-like"}
R = list(csv.DictReader(open(os.path.join(ROOT, "results", "m7", "v7_B.csv"))))
f = lambda r, n: f"${float(r[n + '|rel']):+.1f}$ [{float(r[n + '|lo']):+.1f}, {float(r[n + '|hi']):+.1f}]"
L = [r"\begin{tabular}{llr rrr ll rr}", r"\hline",
     r"timing & $N$ & atoms & $E_\mathrm{ch}$ v7 & HiPARS & v6 & $\Delta$ vs HiPARS (\%) & $\Delta$ vs v6 (\%) & plan v7 (ms) & HiPARS (ms) \\", r"\hline"]
for r in R:
    if r["p"] != "0.55" or r["shape"]:
        continue
    if r["set"] == "heldout" or (r["set"] == "scaling" and r["timing"] in ("spec", "barredo") and r["N"] != "46"):
        L.append(f"{NM[r['timing']]} & {r['N']} & {float(r['atoms']):.0f} & {float(r['E|v7']):.1f} & {float(r['E|hipars']):.1f} & "
                 f"{float(r['E|v6']):.1f} & {f(r, 'hipars')} & {f(r, 'v6')} & {float(r['v7_ms']):.1f} & {float(r['hipars_ms']):.1f} \\\\")
L += [r"\hline", r"\end{tabular}"]
open(os.path.join(ROOT, "paper", "generated", "tab_v7.tex"), "w").write("\n".join(L) + "\n")
print("wrote tab_v7.tex", len(L))
