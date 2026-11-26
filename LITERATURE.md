# Literature review — atom rearrangement in optical-tweezer arrays

**How this was compiled (read this first).** Papers were located with web search and
read from arXiv / ar5iv HTML (or the PDF where noted) during this project. For every
entry the *Read status* line says what was actually read. Numbers are quoted only when
they appeared in the text that was read; "not stated" means the read text did not give
it. Where a reading was partial, claims that came from an automated summary of unread
sections are marked *(unverified)*. Nothing here is from memory alone. Two items could
not be accessed at all and are listed at the end.

Notation used below: **U-move** = one common displacement for every tweezer of a 2D AOD
move (the model in our PROBLEM_SPEC); **P-move** = per-tone displacements (each AOD
row/column tone ramps to its own frequency, order preserved).

---

## A. Rearrangement papers

### A1. Endres et al. 2016 — 1D atom-by-atom assembly (Science 354, 1024; arXiv 1607.03044)
- **Read status:** arXiv HTML v1, main text verbatim + part of supplement (rest from summary). arXiv title "Cold Matter Assembled Atom-by-Atom".
- **Move model:** one RF-driven AOD makes 100 tweezers (2.6 µm spacing). Empty traps are switched off and **all occupied tweezers sweep simultaneously** to stack on one side (a 1D P-move: each tone has its own displacement, order preserved).
- **Cost/loss:** sweep 3 ms (piecewise quadratic); total rearrangement 50 ms, cycle 200 ms. Losses "depend on the distance that the atoms move" (no formula). Vacuum lifetime ≈6–12 s.
- **Algorithm:** image → switch off empty traps → one compaction sweep → re-image. No optimisation step.
- **Results:** defect-free arrays of "over 50 atoms in less than 400 ms"; occupation 0.988(3) after rearrangement; p30 = 0.75(1), p50 = 0.53(1).
- **Ignores / weak:** 1D only; no assignment optimisation; limited by AOD bandwidth.

### A2. Barredo et al. 2016 — 2D atom-by-atom assembler (Science 354, 1021; arXiv 1607.03042)
- **Read status:** full text (main + supplement) via ar5iv.
- **Move model:** SLM static array (≤100 traps) + **one** moving tweezer from a 2D AOD; sequential single-atom moves. Moves either pass *between* rows (needs spacing ≥5 µm) or along lattice links. **Obstacle rule:** S→T blocked by O becomes O→T then S→O (the "domino" idea reused below).
- **Cost/loss:** ramp ≈0.3 ms, transport ≈10 nm/µs, transfer success 0.993(1); τ_vac ≈10 s.
- **Algorithm:** list all source→target moves sorted by length, greedily pick, apply obstacle rule. ≈N/2 moves; not distance-optimal.
- **Complexity / results:** planning "<1 ms"; filling up to 98%; 5×5 defect-free ≈40%.
- **Ignores / weak:** sequential; heuristic; compact arrays scale ≈N^1.4 in time.

### A3. Lee, Kim, Ahn 2017 — Hungarian matching (PRA 95, 053424; arXiv 1704.07074)
- **Read status:** full text (arXiv HTML v1).
- **Move model:** holographic SLM traps, all matched atoms move simultaneously (15 SLM frames). Cost d^α with α>1 discourages path crossings; relay paths A→B→C.
- **Cost/loss model:** P = P_time·P_moving·P_cross with P_time = exp(−t/τ), τ = 18 s; P_moving = exp(−β N_frame d²), β = 0.0076/a²; P_cross = 1 − exp(−γ d_min²), γ = 80/a².
- **Algorithm:** image → cost matrix d^α (α = 1.5 in experiment) → Hungarian assignment → collision-free relay paths → move → re-image (≤9 iterations).
- **Complexity:** Hungarian O(N³).
- **Results:** 7×7 → 3×3 target: success 24% after one relocation, 50% after two, 61% after nine; ">50% higher success probability than the heuristic shortest-move method".
- **Ignores / weak:** tiny demonstration (N = 9); no move-time model; SLM- not AOD-based.

### A4. Schymik et al. 2020 — enhanced assembly of arbitrary arrays (arXiv 2011.06827)
- **Read status:** ar5iv, ≈75% verbatim (to Sec. VI / Fig. 9); end from summary.
- **Move model:** single moving tweezer (2D AOD), moves along lattice links; LSAP2 postpones a move if its target is occupied, its path is blocked, or its target lies on another move's path.
- **Cost:** τ_vac ≈20 s; ≈100 nm/µs; ≈50 µs per 5 µm; per-transfer success ≈0.98–0.99.
- **Algorithms compared:** shortest-moves-first (O(N²)); *compression* (fixed centre-outward fill, each atom moved at most once, ≈7 ms at N = 100); LSAP1/LSAP2 (Hungarian with Σl or Σl² cost, ≈4 ms at N = 100). Compression beats LSAP2 for N > ≈300.
- **Results:** 10×10 compact array, defect-free probability "from 2% to 20%" using a 225-atom reservoir and a second cycle.
- **Ignores / weak:** sequential single tweezer.

### A5. Tetris — Wang et al. 2023 (Phys. Rev. Appl. 19, 054032; arXiv 2210.10364)
- **Read status:** ar5iv verbatim through Sec. III and Table I; the scaling-fit tail from summary *(unverified)*.
- **Move model:** 2D AOD, multi-tone X-AOD and single-tone Y-AOD → one **row** (or one column) moves per step, **each atom with its own displacement** (P-move), collisions avoided by an order-preserving permutation.
- **Cost:** adjacent-site move 30 µs, static↔mobile transfer 35 µs (simulation assumptions); measured pipeline latencies: camera 835 µs, algorithm 60 µs on FPGA MicroBlaze, etc. Loss per move: not stated.
- **Algorithm:** row-by-row: for each reservoir row assign its atoms to target columns so that column demand is satisfied (a sorting permutation, "tetrimino construction"), then compress columns.
- **Scaling:** number of moves ∝ L (array side); Hungarian ∝ L³. Fits (50% loading): N^1.6 (Hungarian) vs N^1.03 (Tetris compact) *(fits partly unverified)*.
- **Ignores / weak:** one line per move (no multi-row parallelism), no explicit loss model.

### A6. PSCA — Tian et al. 2023 (Phys. Rev. Appl. 19, 034048; arXiv 2209.08038)
- **Read status:** full body verbatim (ar5iv).
- **Move model:** mobile tweezers (separate AOD pair); row sorting and column compression move atoms within one row/column at a time, order preserved; moves with equal timing run simultaneously; a "DOP" caps tweezers per move. Spectators only discussed via heating measurements.
- **Cost:** ramp 60 µs up / 60 µs down; 130 µm/ms transport; spacing 4.49 µm; post-imaging survival 99.55(1)%; lifetime 33(1) s.
- **Algorithm:** occupancy → row sorting (rows chosen by closeness to half-filled) → column compression → repeat cycles.
- **Results:** planning ≤1.5 ms (15×15 from 20×20); 225-atom target: defect-free 1.5(3)% → 16.9(8)% (cycle 2) → 33(1)% after 10 cycles. Move-count scaling N^0.48 (PSCA) vs N^1.16 (LSAP).
- **Ignores / weak:** loss per move not modelled in planning; one line at a time.

### A7. PCA — Zhu, Long, Pu, Luo (arXiv 2212.03047 v3)
- **Read status:** full text.
- **Move model:** concentric layers / four triangular sectors; one 2D AOD sweeps the four sides; straight collision-free paths that do not cross occupied traps; single-turn post-processing.
- **Cost:** T = (C+R)·t1 + D·t2, t1 = 15–60 µs, t2 = l/v, v = 75–130 µm/ms.
- **Scaling:** moves M ≈ 0.35N + 1.44√N; T ≈ (0.5t1 + 1.4t2)N + 4.6 t1 √N; N = 400 → T ≈ 27 ms (optimised 5.8 ms). Planning ≈1.8 ms (14×14).
- **Ignores / weak:** simulation only; no loss/success model.

### A8. atommovr — Harle, Chen, Bao, Bernien 2025 (arXiv 2508.02670; Quantum 10, 2177 (2026) per README)
- **Read status:** arXiv v1 main text + supplement VI.1–VI.3 verbatim; GitHub README. Repo source **not** read; published Quantum version not read.
- **Move model:** two crossed AODs = movable rectilinear grid; an "AOD move" displaces atoms by **one site**. A composite move is accepted if parallel application equals sequential application. Tone rules and spectators not written out explicitly.
- **Cost/loss model:** vacuum P = exp(−t/t_v), handoff ("tweezer") error swept 0.01–0.32%; no acceleration/pick/drop times in the formulae.
- **Algorithms:** library has Parallel Sorting, Balance & Compact, Hungarian, **ParHungarian** (Hungarian + "domino" sub-paths + greedy O(M²) parallelisation of first moves), InsideOut (dual species).
- **Lower bound:** linear bottleneck assignment (min over assignments of the max distance), t_LB = s·d_minmax/v; scales ≈N^0.48–0.49. Paper: "no algorithm has been proven to be time-optimal".
- **Key result for us:** Hungarian is preferable when per-handoff error dominates; Balance & Compact when vacuum loss dominates (14×14, 10×10 target). Time-scaling fits: Hungarian N^1.47, ParHungarian N^1.27, Balance & Compact N^1.1.
- **Ignores / weak:** unit-step moves only; no real time model; greedy parallelisation not optimal (authors' statement).
- **Integration decision:** we did **not** vendor atommovr's code (repo source not inspected in this session; see DECISION_LOG D14); we re-implemented ParHungarian-style parallelisation as a baseline from the paper's description.

### A9. Manetsch et al. — 6100-atom tweezer array (Endres lab; arXiv 2403.12021; Nature 647, 60 (2025))
- **Read status:** partial (main text to Fig. 6, SI I, II.1–II.2, III.2).
- **Rearrangement:** Tetris adapted per quadrant (AOD field of view too small for the full array). Simulation of a half-filled 12,000-site quadrant into 1,445 targets: **119 steps** on average, ≈23 atoms per step, longest distance ≈159 µm per step. Tetris computation 235 µs per quadrant (C++). Projected total ≈137 ms (four AOD pairs in parallel) or ≈522 ms (sequential).
- **Hardware numbers:** transport fidelity 99.953(2)% for a 610 µm move in 1.6 ms; machine-learned SLM↔AOD transfer 99.81(3)% one-way (400 µs); vacuum lifetime 22.9 min; loading 51.2%.
- **Ignores:** defect-free rearrangement at this scale "has not yet been achieved" (SI).

### A10. Pichard et al. — 2000-site cryogenic array (arXiv 2405.19503; PR Applied 22, 024073 (2024))
- **Read status:** full text.
- **Move model:** sequential single moving tweezer (Barredo style); hardware could do 16 tweezers but not used.
- **Numbers:** 300 µs ramps, 10 µm/ms; ≈800 moves; cycle ≈1.65 s (calculation ≈150 ms, upload ≈500 ms, execution <1 s); 828-trap target ≈95% filled; lifetime ≈100 s at the time; vacuum loss dominated defects.

### A11. HiPARS — Winklmann & Schulz 2025 (IEEE QCE 2025; arXiv 2509.12083)
- **Read status:** full text (figures' values not available as text).
- **Move model:** two AODs with n_h × n_v tones; traps at the full Cartesian product incl. empty sites; "all atoms that have both their row and column selected are moved simultaneously"; per-tone, per-substep distances; "we do not cross over any occupied sites".
- **Cost:** t_m(d) = 120 µs + d/(0.13 µm/µs). Loss model: not stated.
- **Algorithm:** greedy — generate candidate moves (row/column compaction, lateral and lengthwise half-step moves, complex multi-row/column moves), score by **fitness = target sites filled / move time**, then grow the move by adding compatible rows/columns while fitness improves, execute, repeat.
- **Results:** 400-site target at 75% fill: ≈5.5 ms vs ≈13 ms for a baseline; "as little as around 20 moves"; but run time "exceeds our simulated execution time for above around 700 qubits".
- **Ignores / weak:** no loss model; slow planning at scale.

### A12. Aoyama, Tomita, Ino 2026 — square-root-time plan (arXiv 2604.05317)
- **Read status:** verbatim Secs. 1–5.1; rest from summary *(unverified)*.
- **Move model:** two-axis AOD lattice; operation Left/Right/Up/Down(I, J) moves **every atom in I × J by one site** (a U-move with |d| = 1); only constraint "each site may contain at most one atom after a tweezer operation".
- **Cost:** F = |p|(t1 + t2), t1 = 120 µs, t2 = 35 µs; **explicitly assumes no atom loss**.
- **Algorithm:** 1D task primitive: LeftAlign (for x = n−1…1: shift every row with a hole at x left by one over columns > x) then RightDeliver to the desired pattern; ≤ 2n−2 operations for *all rows at once*. Feasibility by **Gale–Ryser**; decomposer with grid / two-step / three-step (row balancing) strategies; ≤ 6n−6 operations total → **O(√N) time**.
- **Results:** at N = 2×10⁵ cost ≈1/83 (linear model) and ≈1/7 (sqrt model) of the PSC algorithm.
- **Ignores / weak:** each atom can be moved O(n) times — unacceptable when every pick/drop costs survival; distance not in cost; no hardware demo.

### A13. Decataldo, Bianchini, Santi 2026 — minimising AOD trap activations (ICTCS 2026, CEUR Vol-4269 pp. 413–423)
- **Read status:** pp. 1–6 of the PDF read directly (formalisation, NP-completeness); ASP experiments section not read.
- **Model:** matrix M ∈ {1, 0, ∗}: 1 = atom that must move, 0 = atom that must stay, ∗ = empty. An activation (R, C) is valid iff it covers no 0-entry. **AOD-Cover:** cover all 1s with the fewest valid activations.
- **Result:** k-AOD-Cover is NP-complete (reduction from Boolean matrix factorisation); reverse reduction to BMF, so BMF solvers can be reused; ASP encoding for exact small instances.
- **Ignores:** displacements, destinations, paths, clearance and ordering — it is only the *pick-up* sub-problem.

### A14. Tan, Ping, Cong 2024 — depth-optimal rectangular addressing (DATE 2024; arXiv 2401.13807)
- **Read status:** full text v2.
- **Problem:** partition the 1-entries of a binary matrix into the fewest 1-monochromatic rectangles (exact BMF) — for gate addressing, not transport. Vacancies ("don't cares") left as future work.
- **Algorithm:** row-packing heuristic (O(n³k)) + SMT refinement; NP-complete, hard to approximate.
- **Results:** row packing with ≥100 trials finds the optimum on almost all 10×10 random instances.

### A15. Holographic / SLM-based parallel rearrangement (context, different hardware)
- **Knottnerus et al. 2025 (arXiv 2501.01391; read essentially in full):** SLM moves all atoms in parallel by phase interpolation; per-cycle time 2.736(6) ms, roughly independent of tweezer number up to ≥2400; per-atom survival ≈0.996(2) per cycle.
- **Zhang, Li, Zhai, Chen 2026 (arXiv 2604.08669; full text):** GNN + auction decoder approximating Hungarian on GPU, ≈5 ms nearly size-independent planning for 101×101 targets; max move distance 6% above Hungarian; no loss model; SLM straight-line trajectories.
- **Lin et al. 2024 (arXiv 2412.14647) — NOT READ** (page returned 404). Only known second-hand via HiPARS: claims <60 ms for 1000–10000 qubits, experiment up to 2024 atoms.

### A16. Other context read
- **Bluvstein et al. 2024 (Nature 626, 58; arXiv 2312.03982), Methods on transport read verbatim:** "The AOD array creates rectangular grids (but not all sites need to be filled)"; "atoms move in rows and columns, and rows and columns never cross"; cubic motion profile, ≈200 µs typical move; SLM→AOD transfer: ramp 100–200 µs then 1–2 µm move over 50–100 µs; transfer infidelity ≤0.1%; three zones (storage / entangling / readout). This supports our row×column tweezer model, the no-crossing rule, and P-moves.
- **Kim, Kim, Ahn 2025 "Blinking optical tweezers" (arXiv 2502.04612; partial):** time-sharing a tweezer over M sites; hardware technique, not a planner.
- **Recent listings seen (titles only, not read):** arXiv 2611.17652 (FPGA rearrangement scheduling), 2610.27053 and 2610.21609 (holographic parallel rearrangement), 2607.28149 (rearrangement with a single AOD for QEC primitives).

---

## B. Ideas from outside quantum

| Topic | Source actually read | Transferable idea |
|---|---|---|
| Boolean matrix factorisation | Miettinen & Neumann, arXiv 2012.03127 (abstract only) | A set of R×C moves = Boolean sum of rank-1 rectangles; minimum moves for a fixed pick pattern = Boolean rank (with don't-cares). NP-hard ⇒ greedy/heuristic covers. |
| Biclique cover / bipartite dimension | Wikipedia "Bipartite dimension" | Same as above in graph language; NP-complete, hard to approximate within \|V\|^{1−ε} ⇒ justify greedy. |
| Optimal transport | Peyré & Cuturi arXiv 1803.00567 (abstract + ToC + ~first 40k chars) | Unit-mass discrete OT = assignment (EMD) ⇒ exact lower bound on total displacement. |
| Bottleneck assignment | Wikipedia "Linear bottleneck assignment problem", "Hopcroft–Karp" | min-max distance assignment via binary search + max bipartite matching ⇒ time lower bound (also used by atommovr). |
| Edge colouring / open-shop / Birkhoff | Wikipedia "Kőnig's theorem", "Open-shop scheduling", "Birkhoff algorithm" | Matching-based decompositions schedule "one item per row and column" per step; our moves are bicliques, so these apply only as contrast / for single-tone special cases. |
| Multi-agent path finding (CBS) | **Not accessed** (ScienceDirect 403). | Conflict-based ordering of moves is used only informally (dependency ordering in our scheduler); no claims taken from the paper. |
| Mesh sorting (Shearsort) | **Not accessed** (page 404). | Row/column alternating sorts motivate the two-phase (rows then columns) structure, which we take from Tetris/PSCA instead. |

---

## C. Synthesis

### C1. State of the art (as far as read)
1. **Sequential, distance-optimal:** Hungarian/LSAP (Lee 2017; Schymik 2020) with obstacle
   ("domino") handling (Barredo 2016). Fewest handoffs per filled hole, but one atom per
   move ⇒ time grows ≈ N^1.5 (atommovr fit 1.47).
2. **Line-parallel, two-phase (row sort → column compression):** Tetris, PSCA, PCA. One
   row or column per AOD move with per-tone displacements; moves ∝ L; this is what the
   6100-atom work plans to use (119 steps for 1,445 targets).
3. **Fully 2D-parallel:** greedy multi-row/column moves (HiPARS, fitness = targets/time)
   and the lattice-shaped √N-time plan (Aoyama et al. 2026, unit steps over whole I×J
   blocks). Both ignore atom loss; the √N plan moves atoms O(n) times each.
4. **Theory:** picking a prescribed atom set with fewest R×C activations is NP-complete
   (Decataldo et al. 2026); best known time lower bound is the bottleneck-assignment bound
   (atommovr), which ignores AOD constraints and is not tight.

### C2. Best ideas worth combining
- Two-phase row/column structure with column-demand balancing (Tetris/PSCA) → each atom
  moves at most twice, long moves, predictable.
- Feasibility of the balancing via row/column sums (Gale–Ryser, Aoyama et al.).
- Rectangle (rank-1) covers with don't-care empty sites (AOD-Cover/BMF) → put several
  rows into one move whenever their displacement patterns agree.
- Fitness = useful work per unit move time to choose the next move (HiPARS).
- Hungarian + domino for residual holes, greedily parallelised (atommovr ParHungarian).
- Loss accounting that distinguishes handoff loss vs vacuum loss (atommovr Fig. 3 finding).

### C3. Gaps our method targets
1. **Loss-aware planning.** The fastest parallel planners (√N plan, HiPARS) ignore loss;
   with 0.995 survival per pick and per drop, the number of handoffs dominates success
   probability for hundreds of atoms. We optimise an analytic success probability that
   contains handoff, transport and vacuum (time) losses in one number.
2. **Spectators and empty tweezers made explicit.** AOD-Cover formalises spectator
   avoidance for pick-up only; we extend the cover to *displacement-labelled* rectangles
   with path-clearance and chain-closure constraints, under both U and P move models.
3. **Multi-row parallelism inside the two-phase scheme.** Tetris/PSCA move one line per
   step; we batch rows (or columns) whose required displacements are compatible.
4. **Honest bounds.** We report gaps to EMD (total displacement), bottleneck (time) and
   handoff-count (loss) lower bounds, plus exhaustive optimum on tiny grids.

---

# Part 2 (v2 literature push) — added sources

Same rules as Part 1: *Read status* says what was actually read; [S] = from an
automated summary of an unread section (unverified); numbers quoted only when they
appeared in the read text. **Transfer** lines are our own analysis.

## D. Large arrays, reservoirs, continuous reloading

### D1. Lim et al. 2026 — defect-free arrays at the thousand-atom scale at 4 K (Pasqal/IOGS; arXiv 2604.07205; PRX Quantum 7, 033032)
- **Read:** full main text; appendix A [S].
- **Moves:** 2070 SLM traps → 1024-trap target. One moving tweezer (crossed AODs, FPGA); LSAP2 move list. "The mean number of moves is 1014 during the first rearrangement step and decreases to 135 during the second step."
- **Loss numbers:** p_move = (99.05±0.05)%; transfer of moved atoms p_t = (98.70±0.02)%; fixed atoms (99.75±0.03)%; τ ≃ 2000 s; detection loss (0.15±0.03)% per image.
- **Results:** defect-free 1024-atom arrays in >10% of realisations; mean defect rate 0.3%.
- **Transfer:** a measured per-moved-atom loss of ~1.3% (vs our 1.0% + 0.1%/site) confirms that **pick-ups dominate**; a second sorting stage only touches residual defects.

### D2. Sturm, Mittenbühler, Gollerthan, Schlosser, Birkl 2026 — 1024-qubit register (TU Darmstadt; arXiv 2608.12021)
- **Read:** partial (to mid Sec. III.2; rest [S]).
- **Moves:** two interleaved microlens arrays (43×43 each); one crossed-AOD transport tweezer grid; "deterministic, alternating passes" of parallel 1D transport along rows and columns; per pass "a greedy nearest-assignment algorithm maps available atoms to empty target sites ... while preserving order"; trajectories stretched to the longest path; reservoir bands around the target; up to 12 repeated sequences at 1024 sites.
- **Numbers:** transported-atom survival per sequence 98.5(3)%; transport efficiency ≥ 99.3(3)%; τ_static = 10(1) s; median parallel rearrangement 9.6 ms vs sequential 88.1 ms (1024 sites); single-pitch transport 478 µs total, 128 µs of motion; constant-jerk profile, max velocity 81.8 µm/ms; fill 99.3(0.2)%.
- **Transfer:** this is the hardware-validated version of our two-phase P model (order-preserving per-line passes, parallel lines). Repeating cheap passes is an alternative to one perfect plan.

### D1/D2 addendum (v4, verbatim re-check of the HTML full texts, Nov 2026)
- **2608.12021 (Sturm et al.):** "more than 3500 trap sites with 3.65(3) µm spacing" (Sec. II.1); MLA pitch 5.16(3) µm; constant-jerk transport, "maximum acceleration to 5.45×10^3 µm ms^-2 and the maximum velocity to 81.8 µm ms^-1" (Sec. III.1); "Within the initial and the final 180 µs" ramps; "t0 = 78.6(1) ms phase of atom detection (50 ms), image readout, data processing and experimental waits"; detection "average fidelity of 99.8(2) %"; abstract: "up to 50 parallelized transport tweezers"; Sec. III.2: "up to 38 tweezers for all target pattern sizes". No AOD MHz calibration stated.
- **2604.07205 (Lim et al.):** "46×45 traps with a spacing of 4.5 µm" (Sec. II.2); vacuum-limited lifetimes "around 5000 s" (abstract), τ ≃ 2000 s used in the loss model; p_det-loss = (0.15 ± 0.03)% between two images; transport speed, ramp time, imaging time and AOD calibration not stated. Appendix A only partly read.
- Used for the v4 hardware profiles (atomsort/v4/profiles/*.json); every unstated value is marked ASSUMPTION there.

### D3. Chiu, ..., Bluvstein, ..., Lukin 2025 — continuous operation of a coherent 3000-qubit system (arXiv 2506.20660; Nature 646, 1075)
- **Read:** main text full; Methods [S].
- **Moves:** lattice conveyor reservoir → 120×12 AOD extraction (<2.5 ms) → SLM preparation zone (1440 sites) → storage (3240 sites), refilled per subarray every ~80 ms; [S] "Each row takes about 700 μs to sort".
- **Numbers:** >30,000 qubits/s without sorting, 15,000 qubits/s sorted into defect-free batches of 600; storage 98.5% filled on average; tweezer lifetime "~60 s".
- **Transfer:** sorting time is on the critical path (it halves the flux), so time matters even when loss is small.

### D4. Gyger et al. 2024 — continuous operation in optical lattices (MPQ; arXiv 2402.04994; PRR 6, 033104)
- **Read:** full main text.
- **Moves:** Sr-88 lattice; one moving tweezer from crossed AODs; **"moves favor corridors between lattice sites"**; minimum clearance from a stored atom ≈ 1 µm; peak velocity 54 µm/ms; 400 µs ramps.
- **Numbers:** >1000 atoms stored (up to 1247); resorting ≈700 ms per cycle; cycle loss ≈10%.
- **Transfer:** hardware evidence for **routing between sites (corridors)**, with a ~1 µm clearance.

### D5. Li, Bao, Peper, Li, Thompson 2025 — fast continuous atom replacement (Princeton; arXiv 2506.15633; Science)
- **Read:** main text + part of App. A. No rearrangement performed; extraction at up to 500 cycles/s; 2.5% loss per reuse. Transfer: reservoir extraction rate independent of array size.

### D6. Norcia et al. 2024 — iterative assembly of 171Yb arrays with cavity-enhanced lattices (Atom Computing; arXiv 2401.16177)
- **Read:** main text; appendices [S].
- **Moves:** a single mobile tweezer drags atoms from reservoir to target; 1225-site target; ~45 atoms added per cycle; 300 ms cycle. The largest loss is vacuum loss in the 300 ms between images (≈30 s lifetime).
- **Transfer:** shorter sorting reduces vacuum loss directly. A second rearrangement into a slightly smaller sub-array is suggested.

### D7. Ohmori group (IMS) poster on 1024-atom rearrangement — **NOT READ** (PDF had no extractable text).

## E. Theory transferable to move planning

### E1. Okumura et al. — PIBT (arXiv 1901.11282)
- **Read:** partial.
- **Content:** a per-timestep greedy with priority inheritance and backtracking. Reachability guaranteed on graphs where adjacent nodes lie on cycles; not complete or optimal for one-shot MAPF; "in at most 5 seconds" for 1000 agents.
- **Transfer:** a reservation + backtracking ordering of candidate moves; no move-count results.

### E2. Okumura — LaCAM (arXiv 2211.13432, AAAI-23)
- **Read:** partial.
- **Content:** two-level lazy search over configurations with PIBT as the successor generator; complete, sub-optimal.
- **Transfer:** a configuration-level search template; its state space is too large for 1000 atoms within 10 ms.

### E3. Bansal, Günlük, Shapley — parallel token swapping (arXiv 2411.18581)
- **Read:** partial.
- **Content:** odd–even transposition on lines; constant-factor approximations on cycles, stars and grids ("2OPT+2h" for h×n grids). The distance lower bound can have unbounded stretch.
- **Transfer:** row/column/row phase structure for grids, analogous to our two-phase plan. A third phase is the standard way to make the decomposition always feasible.

### E4. Banerjee, Richards — routing via matchings (arXiv 1706.09355)
- **Read:** partial. Computing the routing number is NP-complete for k ≥ 3; cut-style lower bounds Ω(n/h).

### E5. McManamon, Yu — makespan bounds for synchronous pebble motion (arXiv 2611.05839)
- **Read:** partial.
- **Content:** "A path shift is one round regardless of its length". Distance, cut and counting lower bounds.
- **Transfer:** a cut bound template for parallel steps.

### E6. Not accessible in Part 2
CBS AIJ 2015 (author PDF 404). Mesh routing technical reports (UT Austin TR94-29, Suel/NYU): PDFs without a text layer.

## F. Rearrangement algorithms (Part 2)

### F1. Savola & Paler 2025 — ATLAS: rearrangement under transport loss (arXiv 2511.16303)
- **Read:** full HTML (figures unread).
- **Move model:** crossed AODs, rows/columns keep order; 60 µs pick + trapezoidal transport (a_max = 2750 m/s², v_max = 0.13 m/s, 5 µm pitch) + 60 µs drop. Batch duration = longest move. Six pairwise batching rules (static-atom blocking, no crossing, unique endpoints, no path intersection, order within and across lines).
- **Loss model:** per-move loss p_loss (an L-path costs two). **The planner itself is not loss-aware** (plans on a lossless copy); loss only enters target sizing.
- **Algorithm:** row-wise centring → column-wise centring → spread-and-squeeze (≈4×) → corner blocks → second spread-and-squeeze → defect repair (direct / L-shaped / A* single moves).
- **Results:** "fill rates above 99% within six iterations"; parallel move scaling ≈N^0.472 (lossless); 100×100 at p_occ 0.7, p_loss 0.05: fill 0.998. Absolute batch counts and planning times: figures only.
- **Transfer:** pairwise batch-compatibility rules; loss charged per segment ⇒ minimise segments per atom. ATLAS does not optimise this; we do.

### F2. Sheng et al. 2021 — HCA, near-fewest sorting-atom moves (arXiv 2011.10390; PRR 2021)
- **Read:** full main text.
- **Move model:** single mobile tweezer that "moves at the speed of 1 ms/grid ... across void tweezers to the target site". One pick-up per filled defect; obstacles are moved into closed regions to "convert the close-regions to open-regions".
- **Algorithm:** classify empty target sites as open/closed; fill "the site with the longest distance from the outside-region filled first"; obstacle search around open regions. Variants: ASA (A*-like), HPFA.
- **Results:** "N_m ≈ N" (moves ≈ defects); 5×6 defect-free 98.4(7)% filling; "less than 80 ms" for 5×6; 30×30 simulations take ASA/HCA/HPFA 6.7/8.2/9.6 s.
- **Transfer:** (i) farthest-first filling keeps the empty network open; (ii) evidence that one pick-up per defect is achievable when one pick-up may follow a path through empty traps (extended model in our terms).

### F3. Tao et al. 2022 — HCOA, dual species (arXiv 2203.11890)
- **Read:** full main text.
- **Content:** empty-site graph; partition numbers and articulation points to choose moves that keep empty regions connected; "approximate O(N²)"; "less than 1 ms for ... N<700 and around 60ms for 100×100" (C++).
- **Transfer:** connectivity-preserving choice of which hole to fill next.

### F4. Lee & Chae 2024 — RL (PPO) rearrangement (arXiv 2401.04893)
- **Read:** full text.
- **Content:** 1D unit-step moves; PPO matches greedy A* (e.g. 287±84 vs 284±79 moves at size 100); no loss model.
- **Transfer:** little; RL did not beat the greedy baseline.

### F5. Constantinides et al. 2024 — optimal routing protocols for reconfigurable atom arrays (arXiv 2411.05061)
- **Read:** main text.
- **Content:** a grid step = in-order swap of two rectangles; O(√N log N) steps with grid transfers, O(log N) with selective transfers; worst-case permutations, no occupancy/loss.
- **Transfer:** rectangle-swap view of AOD steps (matches our rank-1 view).

### F6. Not accessible: MDPI Photonics 12(2):117 (HTTP 403); inspirehep "A Fast Rearrangement Method for Defect-Free Atom Arrays" (PDF without text layer).

## G. Neutral-atom compilers (AOD movement packing)

| source (read status) | AOD model | packing method | reported effect |
|---|---|---|---|
| Enola, Tan/Lin/Cong, arXiv 2405.15095 (§1–5 verbatim) | pairwise rules: shared source row ⇒ shared destination row; order preserved | greedy maximal independent set of the move-conflict graph, peeled repeatedly; sortIS: longest move sets time | 3.7× fewer stages, 5.9× fidelity vs OLSQ-DPQA |
| OLSQ-DPQA, arXiv 2306.03487 (partial) | SMT; rows/cols keep order | exact SMT, iterate stage count | 90 qubits/day; exact only small |
| ZAC, arXiv 2411.11784 (algorithmic sections) | multiple AODs, min_sep, non-stacking | Enola MIS for jobs; longest job → earliest free AOD | 2nd AOD +10% fidelity, 3rd/4th +2% |
| Stade et al., routing-aware placement, arXiv 2505.22715 (full) | ghost spots, row/col preservation | O(log n) compatibility test with two ordered maps; A* placement with cost Σ√d_max | "number of rearrangement steps is reduced by 17%" |
| Stade et al., IDS, arXiv 2512.13790 (full) | non-crossing, no split/merge, ghost spots | iterative diving search; relaxed routing | −28.1% rearrangement overhead |
| NALAC, arXiv 2405.08068 (full) | 4 constraints incl. ghost spots | degree-ordered greedy MIS + order-preserving edge colouring | ms runtime; ~4× routing time cut |
| Hybrid mapping, arXiv 2311.14164 (partial) | ghost spots avoided by offset moves | time-aware greedy (free if loaded in parallel) | qualitative |
| ARGON, arXiv 2607.21216 (§1–4) | rows/cols move in tandem, never cross | greedy colouring of trajectory-intersection graph | fidelity only |

**Transfer:** two cheap packing loops (MIS peeling, greedy colouring) plus a pairwise / O(log n)
compatibility oracle. Our rank-1 rectangle cover is the same problem with displacement
labels and clearance; their reported step reductions (≈17–28%) are for circuit routing,
not for rearrangement.

## H. Transport physics and timing

| source (read status) | key measured / simulated numbers | transfer |
|---|---|---|
| **Hwang et al. (KAIST) 2024, "Fast and reliable atom transport by optical tweezers", arXiv 2410.22627** (partial, main results verbatim) | AOD (AA DTSXY-400-820) + SLM. STA quintic profile: 12.6 µm in 58.5 µs P = 0.98(1) vs 0.80(2) constant speed; **concatenated segments** (12.6 µm each, 31.5 µs) P = 0.99(1); **90° rotation** R = 25.2 µm in 93.7 µs P = 0.98(1); **S-shape** P = 0.99(1); shuttle 51.7 µm P_s(n) = 0.984(4)^n; AOD trap velocity ≤ 66 m/s | **evidence that one pick-up can follow multi-segment / curved paths** at ≈1–2% loss, i.e. comparable to a straight move |
| Pagano et al., arXiv 2402.17831 (full) | optimal control: 3 µm in t_min ≈ 11 µs vs 20 µs piecewise quadratic; AOD raise time 6 µs | transport time per segment can be ~µs-scale; our 50 µs/site is conservative |
| Morandi et al., arXiv 2501.10494 (main sections) | 10 µm in 7.36 µs; bound t_lim = 2√((d/2)/a_M); final T 0.64 mK vs 0.1 mK at longer t | time–heating trade-off |
| Samoylenko et al., arXiv 2001.02979 (full) | SLM steps < 1.6 µm without excess loss; 120 ms switching | SLM-specific |
| Stuart & Kuhn, arXiv 1708.06672 (full) | DMD flicker heating 44 µK per settling event | avoid switching transients |
| Schymik et al., arXiv 2106.07414 (main text) | lifetime 6050 s at 4 K; footnote: N-atom configuration lifetime τ/N | vacuum loss becomes negligible at 4 K |
| Zhang et al. (Regal), arXiv 2412.09780 (partial) | 3000 s lifetime; imaging loss 3.8(4)×10⁻⁴ per image; "1 ms rearrangement per row" in their assembly simulation | at cryogenic lifetimes, handoffs dominate even more |

## I. Holographic / mixed species (context)

- **Engel et al. 2026, arXiv 2610.27053 (partial):** SLM omnidirectional, 2071/2078 kagome
  (99.7%), ~56 ms total; step-size onset of loss (0.3 µm/step ⇒ ~9% loss over 2000 steps).
- **Hoare et al. 2026, arXiv 2610.21609 (partial):** SLM, "rearrangement survival
  probability of 99.31(12)% per atom", 100 atoms in under 20 ms, bottleneck-aware
  Jonker–Volgenant assignment.
- **Sheng et al. 2022, arXiv 2106.06144 (full):** dual-species AOD sorting; moves
  "along the path between adjacent atom rows" [S]; transport efficiency "typically about
  98%"; innermost-first filling.
- **Barredo et al. 2018, arXiv 1712.02727 (full):** 3D assembly; moving tweezer effect
  negligible beyond ~17 µm axially; ~50 ms sorting per plane.
- **Anand et al. 2024, arXiv 2401.10325 (partial):** dual-species Rydberg array; no
  rearrangement content.
- **Lin et al. 2025, arXiv 2412.14647:** abstract only (PDF exceeded the size limit):
  SLM, 2024 atoms, constant 60 ms.
- **JST Moonshot (Ohmori) pages:** no rearrangement numbers; the IMS posters are unreadable.

## J. Move-type physics (realism evidence for v2 move types)

| source (read status) | what was found | bearing on v2 |
|---|---|---|
| Rines et al. (Infleqtion) 2026, arXiv 2509.13247 (partial) | "translating and stretching a 6-qubit block through interstitial lanes"; spacing "6μm, allowing qubits to be moved between sites"; **no transport cost numbers** | lanes used qualitatively at 6 µm pitch; no cost model |
| PSCA (Tian et al.), arXiv 2209.08038 (full incl. App. A) | mobile tweezers "traverse the static tweezers" along rows/columns; constant jerk while passing other traps gave "a lower rearrangement fidelity ... parametric heating"; heating 0.9(1) Hz for a mobile tweezer crossing one site at 130 µm/ms; atom next to a column with a moving tweezer: "no statistical increase in the atom temperature"; DOP optimum 7 (more tones ⇒ shallower traps ⇒ more loss) | passing EMPTY static traps on grid lines is fine; passing occupied ones is unmeasured; tone budgets matter |
| Cicali et al. 2024, arXiv 2412.15173 (partial) | simulation: capture/transport/release between traps 7 µm apart; STA reaches infidelity 10⁻⁴ fastest; "5 μm ... in 160 μs" | per-move overhead model |
| Lu et al. (Stamper-Kurn) 2026, arXiv 2510.11451 (partial; Optica Quantum 4, 241) | 3D-AOD; demo of an **L-shaped path of a 4×4 array (three 160 μs segments)**; "velocities exceeding 4.2 m/s"; atom results Monte Carlo only | multi-segment AOD paths are hardware-feasible |
| Wang et al. 2026 (fiber array), arXiv 2604.07862 (partial) | inter-site transfer fidelity 0.9998(1), 120 µs; residual static potential is the main heating source during extraction | handoff cost ≪ our 0.5% assumption on best hardware |
| Spence et al., arXiv 2205.09457 (partial) | single merge; hybrid min-jerk profiles [S] | low relevance |
| Liu et al. (Ni), arXiv 1902.03935 (partial) | 2.95 µm in 7.6 ms; hybrid min-jerk/constant-velocity "is more robust against parametric heating" | trajectory shaping |
| Bluvstein et al. 2022, arXiv 2112.03923 (partial; Nature 604, 451) | AOD rows/cols never cross; positions at successive gate sites with **cubic interpolation (multi-waypoint paths)**; loss onset at 55 µm in 200 µs; ΔN ∝ 1/T⁴ | multi-segment trajectories with one AOD load are standard in this architecture |

### Realism verdict used in IDEAS.md / Phase 2
- **Multi-segment single-pick-up trajectories through empty space** (stop at each corner):
  SUPPORTED by KAIST 2410.22627 (concatenated, 90°, S-shape at P = 0.98–0.99),
  Bluvstein 2112.03923 (multi-waypoint cubic paths), Lu 2510.11451 (L-shaped AOD path),
  HCA 2011.10390 ("across void tweezers").
- **Half-pitch / interstitial lanes at our 4 µm pitch:** NOT SUPPORTED. Only qualitative
  mentions at 6 µm pitch, no cost numbers, and Barredo 2016 needed ≥ 5 µm pitch.
- **Flying over occupied static traps:** NOT SUPPORTED. No measurement; PSCA reports
  heating when passing traps at speed.
- **3D overhead transport:** NOT SUPPORTED for our hardware (Monte Carlo only, special optics).

## K. Synthesis (Part 2)

1. **State of the art (2025–2026).** Experiments at ~1000 atoms use either
   - (a) parallel row/column passes repeated many times (Darmstadt 1024-qubit:
     9.6 ms median rearrangement; Harvard 3000-qubit: rows sorted in ~700 µs), or
   - (b) single-tweezer LSAP with ~1 move per defect (Pasqal 4 K, 1014 moves).

   Every measured number says **each moved atom costs ~1–2% survival** (Pasqal 1.3%,
   Darmstadt 1.5%, KAIST 1–2%, Sheng ~2%). **Fewer pick-ups** is therefore the dominant
   lever, as v1 found.
2. **Best ideas.**
   - one pick-up per defect via paths through empty traps (HCA), physically supported
     as multi-segment trajectories (KAIST, Bluvstein, Lu);
   - farthest-first / connectivity-preserving fill order (HCA, HCOA);
   - MIS / colouring packing with cheap pairwise tests (Enola, ZAC, Stade);
   - order-preserving parallel line passes (Darmstadt, PSCA, Tetris);
   - loss charged per segment (ATLAS).
3. **Gaps.**
   - No published planner combines parallel AOD batching with explicit per-pick-up loss
     minimisation; ATLAS plans on a lossless copy.
   - No source quantifies the cost of interstitial lanes or of fly-over.

## L. v3 reading: packing many moves into parallel AOD steps (all partial reads; [S] = summary-only parts)

| source | grouping / batching method | reported numbers (as read) | transfer to v3 |
|---|---|---|---|
| Parallax, arXiv 2409.04578 | no batching; one move-into-range per parallel layer | "25%" fewer high-error ops, "28%" higher success | — |
| PowerMove, arXiv 2411.12263 | Coll-Moves: sort moves by distance, first-fit into groups with no x/y order conflict; multi-AOD blocks | "1.71x to 3.46x" execution time; "8.90x" fidelity | first-fit grouping by order compatibility |
| Atomique, arXiv 2311.15123 | greedy maximal legal set from a DAG frontier; rejected items pushed back | "5.6×, 3.4×, 3.5×, 2.8×" 2Q-gate reduction | frontier-based greedy (≈ our list scheduling) |
| ONEX, arXiv 2608.20164 | SMT depth-optimal 1D steps + MILP compaction [S] | 4.0–5.0 steps vs 14.4–42.5 (Enola/Xu); MILP "under 100 ms" | exact compaction possible only for small problems |
| Nakaji et al., RL compiler, arXiv 2506.05536 | conflict graph (crossing, many-to-one) + vertex colouring (Δ+1 colours); cost J = αDN + βM | 6.66–10.33% cost reductions | colouring bound for batching |
| Piqasso (3D compiler), arXiv 2608.01316 | "frame" = column tones × row tones with atoms at intersections (our rectangle model); greedy legalisation into non-crossing frames; lift-and-hop detours | "2.1×" transport distance, "0.54×" rounds | detours (in 3D) are its relay analogue |
| DasAtom, arXiv 2409.03185 | conflict graph + maximal independent set; longest move sets the time [S] | "415.8x" fidelity vs Enola (QFT-30) | MIS batching |

No paper in this batch reports step counts for relay chains.
