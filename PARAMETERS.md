# PARAMETERS — every physics parameter, its default, and its literature range

Status: Milestone 0 (2026-11-27). Defaults are the frozen v4-baseline values (`atomsort/config.py`,
`atomsort/v4/profiles/spec_default.json`). **The defaults are problem-spec assumptions, not measured values.**
The "literature" columns give measured or reported values with their source (full citations in
`docs/LITERATURE.md`). "Sweep" is the range used, or proposed, for Milestones 1–2.

Rule for this file: a number appears here only if it was read in the source's text (main text or methods).
Values derived by us (for example an equivalent a_max) are marked **[derived]**, and the arithmetic is shown.

## 1. Time model

The move time is t = t_pick + t_drop + 2·√(d/a_max), where d is the longest displacement in a move. This is a
bang-bang profile with no velocity cap.

| parameter | default | literature values (condition, source) | sweep (M1) | comment |
|---|---|---|---|---|
| site pitch a | 4 µm | 2.6 µm (Endres 2016); 4.49 µm (PSCA, Tian 2023); 3.65 µm MLA sites, 5.16 µm pitch (Sturm 2026); 4.5 µm (Lim 2026); 5 µm (Schymik 2020, ATLAS) | fixed | changes only through d·a/a_max |
| t_pick (SLM→AOD ramp) | 15 µs | ≈300 µs (Barredo 2016); 60 µs (PSCA); 180 µs ramps (Sturm 2026); 100–200 µs (Bluvstein 2024 Methods); 400 µs ML-optimised transfer (Manetsch 2025); 60 µs (ATLAS sim.); 35 µs static↔mobile (Tetris sim.); 6 µs AOD raise (Pagano 2024, optimal control, theory) | 15, 60, 175, 300 µs | **The default is 4–20× shorter than every measured ramp.** This is likely more important than a_max. |
| t_drop | 15 µs | same sources (symmetric ramps) | as t_pick | |
| a_max (bang-bang equivalent) | 6400 m/s² | **[derived]**, a = 4d/t² over the measured move: Barredo 2016, 10 nm/µs over 4 µm → ≈100; Sturm 2026, 128 µs of motion over 3.65 µm → 891; Manetsch 2025, 610 µm in 1.6 ms → 953; Gyger 2024, 54 µm/ms peak → ≈2900; Bluvstein 2022, loss onset at 55 µm in 200 µs → 5500; Schymik 2020, 50 µs per 5 µm → 8000; PSCA, 130 µm/ms at 4.49 µm → ≈15 000; Hwang 2024, STA 12.6 µm in 58.5 µs → ≈14 700. Reported peak value: 5.45×10³ m/s² (Sturm 2026, constant-jerk peak, **not** bang-bang equivalent). ATLAS sim.: 2750 m/s² | **80, 200, 500, 1600, 6400** (+ 15 000) | The literature spans ~100 to ~15 000 m/s². "Realistic" is hardware-specific: 6400 is mid-range for current fast AOD systems, and 80–100 describes the 2016 single-tweezer setups. |
| v_max (velocity cap) | none | 81.8 µm/ms = 0.082 m/s (Sturm 2026); 0.13 m/s (PSCA, ATLAS); "below around 1 m/s" typical (Lu 2026) | none, 0.13, 0.5, 1 m/s | **Missing from our model.** At a_max = 6400 a 40-site move peaks at 1.0 m/s, the edge of the stated typical range. Proposed as a new flag (IDEA T1). |
| motion profile | bang-bang | constant jerk (Sturm 2026, PSCA); cubic (Bluvstein 2024); minimum jerk or STA (Hwang 2024) | bang-bang vs constant-jerk | Constant jerk is ≈1.5–2× slower than bang-bang at equal peak a [derived, standard kinematics]. |
| t_image (one imaging/feedback round) | 20 ms | 50 ms detection + 28.6 ms readout/processing = 78.6 ms (Sturm 2026); camera 835 µs + algorithm 60 µs FPGA (Tetris); ~ms-scale microsecond imaging of Yb (2507.01011, see LITERATURE) | 20, 50, 80 ms | enters the closed loop and reload studies only |
| planning-time charge τ_charge | τ_vacuum = 30 s | — (our metric) | as τ_vacuum | E_ch = E + n·(1 − e^(−t_plan/τ)) |
| control latency (planner → waveform) | 0 (not modelled) | FPGA end-to-end pipeline (Tetris 2023); GPU AWG (2403.15582); low-latency CPU/GPU feedback (Dadpour 2025); see LITERATURE §RT | 0, 1, 5 ms | for idle-timing analysis (M1, Sec. V.C) |

## 2. Loss model

| parameter | default | literature values (condition, source) | sweep (M2) | comment |
|---|---|---|---|---|
| s_handoff (per pick AND per drop) | 0.995 (pair 0.990) | transfer 0.993(1) (Barredo 2016); 0.98–0.99 per transfer (Schymik 2020); 99.81(3)% one-way (Manetsch 2025); moved-atom transfer 98.70% (Lim 2026); ≥99.3% transport efficiency, 98.5% survival per sequence (Sturm 2026); ≤0.1% transfer infidelity (Bluvstein 2024); 0.9998(1) inter-site (Wang 2026, fiber array) | pair survival 0.98, 0.99, 0.995, 0.999 | the dominant lever: at the default about 2/3 of E comes from handoffs |
| s_transport_per_site | 0.999 | 99.953(2)% for 610 µm in 1.6 ms (Manetsch 2025) ≈ 0.99999 per 4 µm [derived]; P = 0.984^n per 51.7 µm shuttle (Hwang 2024) ≈ 0.9988 per 4 µm [derived]; per-step loss 0.3 µm/step → ~9% over 2000 steps (Engel 2026, SLM) | 0.9999, 0.999, 0.998 | |
| p_move per moved atom (aggregate) | ≈1.0–1.2% [derived from defaults] | 99.05% (Lim 2026); 1–2% (Hwang 2024); ~2% (Sheng 2022 dual species) | — | consistency check: our defaults sit inside the measured range |
| τ_vacuum | 30 s | ≈10 s (Barredo 2016); 6–12 s (Endres 2016); ≈20 s (Schymik 2020); 33(1) s (PSCA); 10(1) s static (Sturm 2026); ~30 s (Norcia 2024); ~60 s (Chiu 2025); 22.9 min (Manetsch 2025); ≈2000 s in the loss model, ~5000 s headline (Lim 2026, 4 K); 6050 s (Schymik 2021, 4 K) | **10, 30, 100 s** (+ 1000) | |
| loading probability p | 0.5, 0.55, 0.6 | 51.2% (Manetsch 2025); ~50–60% standard collisional blockade; enhanced loading up to ~80% (cited by Zhang 2026; not read in a primary source) | 0.5–0.6 (+ 0.7 sensitivity) | |
| imaging false pos. / neg. | 0.1% each | detection fidelity 99.8(2)% (Sturm 2026); 99.971(1)%, survival 99.80(5)% (Sr lattice, 2309.04717, [S]); >99.9% fidelity and <0.5% loss (Yb, 2507.01011); 0.99991 fidelity (Sr, 1811.06014, [S]) | **0.1%, 1%, 3%** | 3% is pessimistic: worse than any modern report found |
| imaging loss per image | 0 (not in E) | 0.15(3)% (Lim 2026); 3.8(4)×10⁻⁴ (Zhang/Regal 2412.09780) | 0, 0.15% | |
| heating per move | not modelled | PSCA heating 0.9(1) Hz per crossed site at 130 µm/ms; 0.156 µK per 10 µs in-situ transfer and 0.783 µK per 120 µs inter-site transfer (Wang 2026, fiber array); ΔN ∝ 1/T⁴ (Bluvstein 2022) | not in M2 (no calibrated loss-vs-heating map) | listed as a model limitation |
| tone budget (DOP) | unlimited | DOP optimum 7 (PSCA: more tones → shallower traps → more loss); ≤50 parallel transport tweezers (Sturm 2026) | unlimited, 50, 16, 7 | the Darmstadt profile already uses ≤50 |

## 3. Notes for a referee

1. The headline uses the spec defaults. With realistic ramps (t_pick ≥ 60 µs) every move gets a large fixed cost.
   That favours plans with **fewer moves (steps)**, and Tetris/lr1 use fewer steps than v4-rt in the P model.
   The existing `results/timemodel_*` runs (10 planners, Barredo and Darmstadt settings) already show the effect;
   see Milestone 1.
2. Every value marked [derived] converts a reported move (distance, time) into the bang-bang a_max that gives the
   same duration. It is not the hardware's real peak acceleration.
3. Sources marked [S] in LITERATURE were read only as a summary or snippet. Their numbers are for context and are not used in sweeps.

## 4. QEC replacement project (`atomsort/qec/profiles.py`, branch `qec`)
Sources: AC = Atom Computing toric code, arXiv:2606.04079 (Table S1, Ext. Data Fig. S1); AC-reuse = arXiv:2506.09936;
B = Bluvstein et al. arXiv:2506.20661; S = Sharma et al. arXiv:2609.10079 (Table II); D = Dadpour et al. (arXiv).
[derived] = our arithmetic from cited values; [assumption] = no source, varied in sensitivity runs.

| parameter | SLOW | FAST | source |
|---|---|---|---|
| CX Pauli (ZI, IX, ZX) | 1.9e-3, 1.9e-3, 1.9e-4 | 1.7e-4 each | AC Table S1 / S Table II (0.05%/3) |
| 1q gate Pauli | 3.45e-4 | 1e-5 | AC / S |
| readout flip | 2.0e-3 | 1.0e-3 | AC / S |
| MCM data X, Z per round | 1.9e-3, 5.4e-3 | 0 | AC |
| idle Z rate | 5.1e-3 /s | 5.1e-3 /s [assumption] | AC |
| loss per atom per CX | 4.8e-3 [derived from 9.6e-3 per gate] | 1e-3 | AC / S |
| MCM data loss per round | 3.5e-3 | 0 | AC |
| ancilla loss at reset/move | 9.5e-3 | 1.24e-2 (1% move + 0.24% readout) | AC / B |
| idle loss rate | 2.3e-3 /s | 2.3e-3 /s [assumption] | AC |
| refill move failure | 0.004 | 0.004 (2 x 2e-3) [derived] | AC-reuse / S |
| core cycle | 80-150 ms SE (interp. in atoms) + moves + 33.7 ms MCM [derived] | 4.45 + 0.5 + 0.2 ms | AC Fig. S1 / B + S |
| software per refill | 10 ms (upper bound of "below 10 ms") | 0.82 ms (0.18 compute + 0.64 synthesis) | AC-reuse / D |
| fixed refill overhead | 30 ms block - software - one move [derived] | 0 | AC Fig. S1 |
| pick/drop | 1.0 ms | 50 us | AC Fig. S1 / S |
| transit | bang-bang, a_max 6400 m/s^2, 4 um pitch, 20 um gap [assumption] | same | AtomSort spec |
| reservoir reload | every 10 cycles, +60 ms [derived], Z 0.008 [derived] | none | AC |

FAST_ACLOSS is a **scenario**, not a platform: FAST timing with SLOW's Pauli and loss rates.
Sensitivity (held-out, fast_acloss d=9): software 0 (FPGA) and 9.3 ms (D's image streaming not overlapped), a_max 891
m/s^2, reservoir gap 100 um, loss x0.5 and x2.
