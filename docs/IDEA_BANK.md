# IDEA BANK — improvement ideas from the literature (Milestone 0, 2026-11-27)

Ranking = expected benefit × probability it survives the dev and held-out test, divided by effort. Expected benefits are
**pre-implementation reasoning, not results**. Each adopted idea goes behind a flag in a new module (v4 is frozen at tag
`v4-baseline`). It is kept only if it improves results on the NEW dev set **and** the NEW held-out set (ground rule 7).
Sources: `docs/LITERATURE.md` entry numbers (#n).

**Diagnosis that drives the ranking.** The existing time-model runs (`results/timemodel_{darmstadt,barredo}_summary.csv`,
10 planners, same 1200 held-out instances) show:
- In the **P model** with realistic ramps (175–300 µs), v4-rt goes from −10.7% to **+8.9%** (Darmstadt) and **+42.3%** (Barredo) vs Tetris at p = 0.5.
- v4-rt executes ≈4× more moves than Tetris (254 vs 62 at p = 0.5). Each move now carries 350–600 µs of fixed ramp time.

The top ideas therefore target **per-move fixed cost** and **choosing the right planner per hardware**.

Effort: **S** < 1 day, **M** 1–3 days, **L** > 3 days.
Risk: the chance it fails to help, or adds a confound.

| rank | id | idea | source(s) | expected benefit | effort | risk | milestone |
|---|---|---|---|---|---|---|---|
| 1 | **T1** | **Realistic time model as flags**: v_max cap, constant-jerk profile, and pick/drop times as separate swept parameters (not just a_max). Evaluation-only; planners receive the same config. | Sturm 2026 #27 (v 81.8 µm/ms, constant jerk, 180 µs ramps); PSCA #6 (130 µm/ms, 60 µs); Lu 2026 #35 (<~1 m/s); Hwang #34 | Not a gain: makes M1 trustworthy. Without it a referee can say the a_max sweep misses the dominant term. | S | low | M1 |
| 2 | **T2** | **Move-overhead-aware planning** (`v5-oh`): give the v4 objective the true fixed cost per move, (t_pick + t_drop)·n_atoms/τ as vacuum loss. Accept a relay or repair move only if its pick-up saving beats its time cost; otherwise merge into line moves or leave the hole to the next round. | HiPARS #12 (fitness = filled sites / move time); ATLAS #11 (batch duration = longest move); atommovr #8 (regime finding: handoff- vs vacuum-dominated) | Recovers most of the P-model loss at realistic timing. Expected to cut v4-rt's P-model step count 2–4× when overhead ≥ 175 µs. | M | medium (may trade pick-ups for time and only tie Tetris) | M2/M3 |
| 3 | **S1** | **Portfolio selector by analytic expected loss**: run Tetris (≈4 ms) and v4-rt (≈6–15 ms), evaluate both plans with the analytic charged loss under the active hardware profile, and execute the better one. Optional cheap-feature gate (n_atoms, fill, profile) to skip the second planner. | atommovr #8 (best algorithm depends on error regime); our profile results (`results/v4_profiles.csv`); Manetsch #24 (Tetris at scale) | Never worse than max(planning) + selection error. Removes the ">2500 atoms in P" and "slow hardware" losses by falling back to Tetris. | S | low; the planning-time charge of running both must be counted honestly | M3 |
| 4 | **S2** | **Parallel relay/repair batching** by conflict-graph MIS or greedy colouring with pairwise compatibility tests. It replaces the serial relay execution that makes the P model 1.2–4.4× slower than Tetris. | Enola, ZAC, DasAtom, PowerMove #17; ATLAS batching rules #11 | P-model sort time −30…−60% (reasoning: relays are mostly disjoint). Fewer moves also helps T2. | M | medium: relays chain through shared holes, so the conflict density is unknown | M3 |
| 5 | **S3** | **Block / quadrant decomposition for >2500 atoms**: plan independent blocks (one per AOD field or quadrant), with a bounded seam exchange. Allows parallel CPU planning and parallel AOD pairs. | Manetsch #24 (Tetris per quadrant, four AOD pairs, 137 vs 522 ms); Lin #19 (block-decomposed Hungarian, ≈5 ms constant) | Planning time grows ∝ atoms^1.5 now; blocks bring it near linear. Addresses the 5000-atom loss. | M | medium: seam defects; four AOD pairs are a hardware assumption that must be stated | M3 |
| 6 | **T3** | **Overlap planning with readout (idle-time model)**: charge only the part of planning that exceeds the image-acquisition/streaming window. Measured stacks plan in 0.2 ms against 8.5 ms streaming and 46 ms acquisition. | Dadpour 2025 #39; Hu 2026 #40; Lin #19 (GPU compute overlapped with SLM refresh) | Reporting fix for §V.C (idle timing), not a planner change. It shrinks the planning charge for all planners. Reported **in addition to** the conservative headline, never instead of it. | S | low (risk is a perceived "metric change": keep both) | M1 |
| 7 | **R1** | **Re-image vs continue policy** in the closed loop: decide per round whether to re-image (cost t_image + imaging loss) or run another repair on the tracked belief, using the Bayes tracker's posterior. | Pause #28 (≤50 detection cycles); Lim #26 (two sorting stages, 0.15% imaging loss); Muzi Falconi #38 (µs imaging, 99.5% survival) | Higher true fill success at 1–3% read error, where naive loops fail (success 0.00–0.20 now). | M | medium | M2 |
| 8 | **R2** | **Reservoir-aware continuous refill**: keep a reservoir band; after a loss event refill only the affected target sites (repair-only rounds) instead of re-sorting. | Chiu #29; Gyger #30; Norcia #31; Li/Thompson #32; Pause #28 | Already 1.8× arrays/s in a dev study (`results/v4_reload.csv`). Formalises it for M2/M5 with literature reload times. | M | low–medium (depends on the assumed reload numbers) | M2 (demo M5) |
| 9 | **R3** | **Loss-aware target sizing**: choose the largest target the loaded atoms can fill with probability ≥ q, given handoff loss and reservoir size. | ATLAS #11 | Better fill success at high loss (M2 corner cases). It changes the task, so it is reported separately. | S | low | M2 |
| 10 | **R4** | **Tone-count-dependent loss**: per-move survival falls with the number of simultaneous tones (shallower traps), with an optional DOP cap. | PSCA #6 (DOP optimum 7); Sturm #27 (≤50 tweezers) | Robustness realism. It penalises large U-model rectangles and may reverse some U gains. Must be tested. | S | medium (no calibrated curve in the literature; the sweep stays a sensitivity, not a claim) | M2 |
| 11 | S4 | Compiled hot paths (numba/C for A* relay search and validation) | Dadpour #39 (0.18 ms planning in C++); Lin #19 | Planning −2…−5× at 5000 atoms. Reduces the planning charge. | M | low | M3 |
| 12 | S5 | Bottleneck (min-max) assignment in the supply phase | Lin #19 ("minimize the longest movement path"); Hoare #21 (bottleneck JV); atommovr LBAP #8; Yan #23 [not read] | In the P model a move lasts as long as its longest shift. Tried in v1 (I-13): ≤1.7%. | S | high (already weak) | M3 (low priority) |
| 13 | T4 | Pipelined execution: plan batch k+1 while batch k executes | Tu & Subhankar #41 (streaming); Lin #19 | Hides planning for multi-batch plans. Overlaps with T3. | M | medium (needs a streaming-capable executor model) | M3 |
| 14 | R5 | Heating-accumulation loss model (per-move heating → loss after k moves) | PSCA #6; Wang 2026 #36; Hwang #34 (heating ∝ t⁻⁴…t⁻⁸) | Realism. Penalises atoms moved many times (relays). | L | high (no loss-vs-temperature calibration) | M2 (sensitivity only) |
| 15 | L1 | Learned (GNN) assignment for ≥10⁴ atoms | Zhang 2026 #14; Lin #19 (CNN holograms) | Constant ~5 ms assignment at huge N, but it needs a GPU, training data and validation. | L | high | not planned |
| 16 | L2 | RL move selection | Lee & Chae #15; ETH abstract [not read] | No evidence that RL beats heuristics yet | L | high | rejected |

## Notes
- **T1, T3** change the evaluation, not the planners. They are applied to all 17 references identically.
- **T2, S1, S2, S3, S4** are planner changes. Each goes in a new module `atomsort/v5/…` behind a flag. Thresholds are tuned on the NEW dev set only.
- **R1–R5** belong to M2 robustness.
- **S1 (selector) and T2 together** are the most likely way to restore the headline at realistic timing. But an honest result may be "AtomSort ties Tetris on slow hardware".

## Status after Milestones 1–3 (2026-11-27)

| id | status | where | what the data said |
|---|---|---|---|
| T1 | done (M1) | `atomsort/v5/timemodel.py` | evaluation flags; exact at spec |
| T3 | done (M1, sensitivity only) | `results/m1/overlap_T3.csv` | changes results by ≤0.8 points (max 0.78); the headline keeps the conservative full charge |
| T2 | done, **small effect alone** | `atomsort/v5/planner.py` (`overhead_ratio`, policy `t2_mc`, `s2_window`) | Longer supply chains (mc) cut at most ~3% at slow timing: the holes come from columns short of atoms, which only relays (or full compression) fill. Kept because it is free and tuned on dev; its main role is to drive S2's window and the S1 gate through κ. |
| S2 | done, **largest single gain in the P model** | `atomsort/v5/batching.py` | P model, p = 0.5: moves 248 → ~171; Darmstadt-timing loss 21.1 → 19.2 atoms (dev). Prior art: aro batching (#42, consecutive adjacent moves only), ATLAS (#11), HiPARS (#12). Ours reorders commuting hops and accepts any checker-legal merge. |
| S1 | done (gate = default); run-all mode implemented and viable with the compiled scorer, but worse on average | `atomsort/v5/planner.py` (`gate_choice`), `policy.json` | The gate picks core or **lr1** (our v1 planner, few moves); it never picks Tetris on dev or held-out. Selection costs ~12 µs. Run-all (compiled scorer, 0.2 ms per plan) also never loses to the best reference, but its ~8 ms extra planning makes it 0.6–0.8% worse than the gate on average (better by >2% in 13 U / 34 P of 576 cells). |
| S1 size rule | tried, **no gain** | `experiments/m3/tune_scaling.py` | On scaling dev (N = 32–120) no 'n_atoms ≥ A' rule lowered the total charged loss: κ already grows with the atom count, so the base gate routes large low-fill arrays to lr1. |
| S4 (M3 a) | tried, **no gain** | `atomsort/v5/fast_repair.py` | Refreshing the A* heuristic during relay repair did not reduce planning time (64 → 62–86 ms at 5000 atoms). Not used. The repair's ~N³ cost remains; documented as a limitation. |
| S3 | not approved | — | — |
| R1, R3 | approved for after M3 | — | not implemented in this release (time); listed as future work |
| R2, R4 | not approved | — | — |
