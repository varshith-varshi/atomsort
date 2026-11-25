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
