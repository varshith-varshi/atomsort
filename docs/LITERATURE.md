# LITERATURE — atom rearrangement in optical-tweezer arrays (v5 review)

Milestone 0, 2026-11-27. This file supersedes the root `LITERATURE.md` (v1–v4 notes, kept unchanged for history).
Older entries were re-checked against those notes; new 2024–2026 entries were read in this session.

**Read status** (honest, per paper):
- **FULL**: main text and methods read (supplement noted separately).
- **PARTIAL**: named sections read verbatim; the rest unread or summary-only.
- **[S]**: only a summary or abstract was seen. Numbers from [S] parts are context only and are never used in sweeps or claims.
- **NOT READ**: inaccessible, with the reason.

**Relation to AtomSort:**
- **C** = competitor or baseline;
- **I** = idea source;
- **P** = parameter source;
- **X** = context.

Idea IDs refer to `docs/IDEA_BANK.md`; parameter use refers to `PARAMETERS.md`.

Ten most relevant papers, read in full or nearly: #2, #5, #6, #8, #12, #14, #19, #22, #24, #26 (see also docs/READING_LIST.md in M8).

---

## 1. Rearrangement algorithms (AOD, single tweezer and parallel)

### 1. Endres et al. 2016 — 1D atom-by-atom assembly
M. Endres et al., "Atom-by-atom assembly of defect-free one-dimensional cold atom arrays", *Science* 354, 1024 (2016). arXiv:1607.03044. https://arxiv.org/abs/1607.03044 — **PARTIAL** (main text, part of supplement). **C/P**
- One multi-tone AOD makes 100 tweezers. Empty traps are switched off and all occupied tweezers sweep together to one side.
- The first demonstration of fast parallel 1D sorting. Each tone has its own displacement (our "P" move model).
- **Numbers:** 2.6 µm spacing; 3 ms sweep; 50 ms rearrangement; >50 atoms defect-free in <400 ms; vacuum lifetime 6–12 s.
- **Relation:** the origin of the P-model compaction baseline (`endres`).

### 2. Barredo et al. 2016 — 2D atom-by-atom assembler
D. Barredo et al., "An atom-by-atom assembler of defect-free arbitrary two-dimensional atomic arrays", *Science* 354, 1021 (2016). arXiv:1607.03042. https://arxiv.org/abs/1607.03042 — **FULL** (main + supplement). **C/P/I**
- An SLM static array with one moving AOD tweezer. Atoms move one at a time, shortest moves first.
- If an atom O blocks the path S→T, the plan becomes O→T then S→O (the "domino"/obstacle rule).
- **Numbers:** ≈0.3 ms ramps; ≈10 nm/µs transport; transfer 0.993(1); τ ≈ 10 s; planning <1 ms.
- **Relation:** the obstacle rule is the root of our relay repair. Its timing is the slow extreme (a_max ≈ 100 m/s² equivalent; the M1 "Barredo" setting).

### 3. Lee, Kim, Ahn 2017 — Hungarian matching
W. Lee, H. Kim, J. Ahn, "Defect-free atomic array formation using the Hungarian matching algorithm", *Phys. Rev. A* 95, 053424 (2017). arXiv:1704.07074 — **FULL**. **C/I**
- Hungarian assignment with cost d^α (α > 1 discourages crossings), with SLM holographic moves.
- An explicit success model: P = e^(−t/τ) · e^(−βN_frame d²) · P_cross.
- **Numbers:** τ = 18 s; 7×7 → 3×3 target, success 24% → 61% over nine iterations.
- **Relation:** the `hungarian` baseline. An early loss-aware objective.

### 4. Schymik et al. 2020 — enhanced assembly
K.-N. Schymik et al., "Enhanced atom-by-atom assembly of arbitrary tweezer arrays", *Phys. Rev. A* 102, 063107 (2020). arXiv:2011.06827 — **PARTIAL** (≈75% verbatim). **C/P**
- Compares shortest-move-first, centre-out compression and LSAP (Hungarian) with one tweezer. Compression wins above ≈300 sites.
- **Numbers:** ≈50 µs per 5 µm (a_eq ≈ 8000 m/s²); transfer 0.98–0.99; τ ≈ 20 s.
- **Relation:** the `rt_schymik_2020` profile.

### 5. Wang et al. 2023 — Tetris
S. Wang et al., "Accelerating the assembly of defect-free atomic arrays with maximum parallelisms", *Phys. Rev. Applied* 19, 054032 (2023). arXiv:2210.10364 — **PARTIAL** (verbatim through Sec. III and Table I). **C (strongest reference)**
- A multi-tone AOD moves one row (or column) per step, each atom with its own displacement.
- A row-wise assignment fills column demand, then the columns are compressed. Implemented on an FPGA.
- **Numbers:** sim. assumptions 30 µs per site and 35 µs per transfer; camera 835 µs; planning 60 µs on FPGA. Moves ∝ L.
- **Relation:** `tetris` / `tetris-repair` is the best reference in every headline cell. It needs few steps, so it gains when fixed per-move costs grow.

### 6. Tian et al. 2023 — PSCA
W. Tian et al., "Parallel assembly of arbitrary defect-free atom arrays with a multitweezer algorithm", *Phys. Rev. Applied* 19, 034048 (2023). arXiv:2209.08038 — **FULL** (incl. App. A). **C/P/I**
- Row sorting and then column compression with mobile tweezers. Moves with equal timing run in parallel, and a "degree of parallelism" (DOP) caps the number of tones.
- **Numbers:**
  - 60 µs ramps; 130 µm/ms transport; spacing 4.49 µm; τ = 33(1) s; survival after imaging 99.55%; planning ≤1.5 ms.
  - Defect-free 225-atom arrays: 1.5% → 33% over 10 cycles.
  - DOP optimum 7, because more tones mean shallower traps and more loss. Heating 0.9(1) Hz per crossed site.
- **Relation:** parameter source (ramp time, v_max, tone-count loss → IDEA R4).

### 7. Zhu et al. 2022 — PCA
S. Zhu, Y. Long, M. Pu, X. Luo, "Parallel compression algorithm for fast preparation of defect-free atom arrays", arXiv:2212.03047 — **FULL**. **C**
- Concentric-layer compression with one 2D AOD sweeping four sides. Simulation only.
- **Numbers:** T = (C+R)t₁ + D t₂, t₁ = 15–60 µs, v = 75–130 µm/ms; N = 400 → ≈27 ms (5.8 ms optimised).

### 8. Harle, Chen, Bao, Bernien 2026 — atommovr
N. K. Harle, B.-Y. Chen, B. Bao, H. Bernien, "atommovr: An open-source simulation framework for rearrangement in atomic arrays", *Quantum* 10, 2177 (2026). arXiv:2508.02670. https://quantum-journal.org/papers/q-2026-07-29-2177/ — **FULL** (arXiv v1 main + supplement VI.1–3; published version not re-read). **C (framework + 10 baselines)**
- A Monte Carlo benchmark framework: Hungarian, ParallelHungarian, ParallelLBAP, Balance&Compact, BCv2, GeneralizedBalance, and InsideOut (dual species).
- Gives a bottleneck-assignment lower bound on time.
- **Main finding:** Hungarian is preferable when handoff error dominates; Balance & Compact when vacuum loss dominates.
- **Numbers:** handoff error swept 0.01–0.32%; time fits N^1.47 (Hungarian), N^1.1 (B&C); "no algorithm has been proven to be time-optimal".
- **Relation:** AtomSort's references include atommovr's algorithms run from source (commit cca2553).
- **Citing papers:** a search found no indexed 2026 papers citing atommovr. INSPIRE/Scholar citation lists were not accessible from this session. A May 2026 LMU thesis "A Guide to Rearranging Neutral Atoms" lists atommovr as a keyword; it was **NOT READ**.

### 9. Sheng et al. 2021 — HCA
C. Sheng et al., "Efficient preparation of two-dimensional defect-free atom arrays with near-fewest sorting-atom moves", *Phys. Rev. Research* 3, 023008 (2021). arXiv:2011.10390 — **FULL**. **C/I**
- A single tweezer routes atoms through empty traps. Holes farthest from the outside are filled first, and obstacles are moved to open closed regions.
- **Numbers:** moves ≈ defects; 1 ms per grid step; 30×30 planning 6.7–9.6 s.
- **Relation:** the idea behind relay routing and the farthest-first order (v2).

### 10. Tao et al. 2022 — HCOA (dual species)
Z.-J. Tao et al., "Efficient two-dimensional defect-free dual-species atom arrays rearrangement algorithm with near-fewest atom moves", *Chin. Phys. Lett.* 39, 083701 (2022). arXiv:2203.11890 — **FULL**. **C/I**
- An empty-site graph. Moves are chosen so that the empty region stays connected (articulation points).
- **Numbers:** <1 ms for N < 700; ≈60 ms for 100×100 (C++).

### 11. Savola & Paler 2025 — ATLAS
O. Savola, A. Paler, "ATLAS: Efficient atom rearrangement for defect-free neutral-atom quantum arrays under transport loss", arXiv:2511.16303 — **FULL** (HTML; figures unread). **C/I/P**
- Crossed-AOD batches with six pairwise compatibility rules. A pipeline of centring, spread-and-squeeze, corner blocks and repair.
- Loss enters only through target sizing; the planner itself plans on a lossless copy.
- **Numbers:** 60 µs pick/drop; trapezoidal profile a = 2750 m/s², v = 0.13 m/s, 5 µm pitch; >99% fill in ≤6 iterations; parallel moves ∝ N^0.472.
- **Relation:** the closest competitor in spirit. AtomSort differs by loss-aware batching and by charging planning time. Target sizing → IDEA R3.

### 12. Winklmann & Schulz 2025 — HiPARS
J. Winklmann, M. Schulz, "HiPARS: Highly-parallel atom rearrangement sequencer", *IEEE QCE* 2025. arXiv:2509.12083 — **FULL** (figures not as text). **C/I**
- A greedy planner that scores candidate AOD moves by *target sites filled per unit move time*, then grows them while the score improves.
- **Numbers:** t_m(d) = 120 µs + d/(0.13 µm/µs); 400-site target ≈5.5 ms vs ≈13 ms for a baseline. Run time exceeds execution time above ~700 qubits.
- **Relation:** its time-normalised fitness is the right objective when per-move overhead is large (IDEA T2).

### 13. Aoyama, Tomita, Ino 2026 — √N-time plan
K. Aoyama, T. Tomita, F. Ino, "Square-root time atom reconfiguration plan for lattice-shaped mobile tweezers", arXiv:2604.05317 — **PARTIAL** (Secs. 1–5.1). **C**
- Unit-step shifts of whole AOD sub-lattices, with Gale–Ryser feasibility; O(√N) operations. It assumes no loss.
- **Numbers:** t₁ = 120 µs, t₂ = 35 µs per operation.
- **Relation:** the `shuttle` baseline. It loses badly because atoms are picked up many times.

### 14. Zhang, Li, Zhai, Chen 2026 — GNN planner for 10⁴ atoms
T. Zhang, X. Li, H. Zhai, L. Chen, "An algorithm for fast assembling large-scale defect-free atom arrays", arXiv:2604.08669 — **FULL** (HTML v1; Fig. 4 values unread). **C/I**
- A 6-layer GNN, trained on Hungarian labels, with an auction decoder. SLM straight-line trajectories, and holograms by 5-iteration "P²WGS".
- **Numbers:**
  - ≈5 ms assignment, nearly size-independent, for >10⁴ atoms on one RTX 5090; training took 288 GPU-hours.
  - Max move distance 6% above Hungarian.
  - Hologram ≈0.5 ms per frame at N ≈ 10⁴; ≈18.5 ms (compute-bound) or ≈28.5 ms (1 ms SLM refresh) for 20 frames at N = 10 201.
  - No loss simulation and no experiment.
- **Relation:** an SLM competitor at 10⁴ scale (M4). A learned assignment is high-effort and high-risk for us (IDEA L1).

### 15. Lee & Chae 2024 — RL rearrangement
"Machine learning-enhanced optical tweezers for defect-free rearrangement", arXiv:2401.04893 — **FULL**. **C**
- PPO on 1D unit-step moves matches greedy A* (287±84 vs 284±79 moves at size 100). No loss model; a single agent.
- **Relation:** evidence that RL has not yet beaten classical heuristics. An ETH conference abstract (JSAP 2026) on RL for AOD transport cost is **NOT READ** (abstract only).

### 16. Decataldo, Bianchini, Santi 2026 — AOD-Cover is NP-complete
F. Decataldo et al., "Minimizing AOD trap activations for atom shuttling", ICTCS 2026, CEUR Vol-4269 pp. 413–423 — **PARTIAL** (pp. 1–6). **X/I**
- Covering the atoms that must move with the fewest valid row×column activations is NP-complete (via Boolean matrix factorisation).
- **Relation:** a hardness justification for heuristic rank-1 batching.

### 17. Tan, Ping, Cong 2024 / Enola 2025 / related compilers
D. B. Tan et al., DATE 2024, arXiv:2401.13807 (**FULL**); Enola, ASP-DAC 2025, arXiv:2405.15095 (**PARTIAL**, §1–5); ZAC arXiv:2411.11784; Stade et al. arXiv:2505.22715 and 2512.13790; NALAC arXiv:2405.08068; PowerMove arXiv:2411.12263; DasAtom arXiv:2409.03185 (**PARTIAL**, see root LITERATURE §G, §L). **I**
- Compilers pack AOD moves by maximal independent sets or greedy colouring of a conflict graph, using O(log n) pairwise compatibility tests.
- **Numbers:** 17–28% fewer routing steps (circuit routing, not rearrangement).
- **Relation:** the source of IDEA S2 (parallel relay batching).

### 18. Constantinides et al. 2024 — optimal routing protocols
arXiv:2411.05061 — **PARTIAL** (main text). **X**
- Treats a grid step as an in-order swap of two rectangles; O(√N log N) steps for worst-case permutations. No occupancy or loss.

## 2. Parallel SLM / hologram assembly (Milestone 4)

### 19. Lin et al. 2025 — AI-enabled constant-time assembly (USTC)
R. Lin, H.-S. Zhong, Y. Li, …, M.-C. Chen, C.-Y. Lu, J.-W. Pan (18 authors), "AI-enabled rapid assembly of thousands of defect-free neutral atom arrays with constant-time-overhead", *Phys. Rev. Lett.* 135, 060602 (2025). arXiv:2412.14647. https://journals.aps.org/prl/abstract/10.1103/2ym8-vs82 — **FULL main text** (arXiv PDF, read locally). **Supplemental Material NOT READ** (not in the arXiv PDF). **C/P**
- ⁸⁷Rb in SLM tweezers (1 kHz SLM, 0.55 NA).
- **Method:**
  - Matching: Hungarian with a block decomposition, cost Σd², "optimized to avoid path-collisions and minimize the longest movement path".
  - The path is split into "~20 small steps", with position and phase linearly interpolated.
  - A CNN computes each step's hologram on two GPUs. Computation and SLM refresh run simultaneously.
- **Numbers (verbatim):**
  - Loading ≈65%; imaging fidelity 99.92%; SLM response T ~1 ms.
  - Timing: "path matching, the hologram computation on the two GPUs, and the SLM refresh … costs 5 ms, 52 ms, and 20 ms"; "less than 60 ms", "constant for different atom array size from 1,000 to 10,000".
  - Results: largest array 2024/2025 atoms (45×45); fill 99.0(2)% after one round, 99.6(2)% after two; 3D arrays (trilayer) 97.9(5)%.
  - Moves are restricted to within layers in 3D.
- **Per-atom move survival:** not given in the main text (it is in Fig. S4 / the supplement).
- **Relation:** the main SLM comparison for M4. Model: T ≈ 5 ms + max(52, 20) ms ≈ 60 ms, constant in N.

### 20. Knottnerus et al. 2025 — SLM linear phase interpolation
I. Knottnerus et al., "Parallel assembly of neutral atom arrays with an SLM using linear phase interpolation", *SciPost Phys.* 19, 118 (2025). arXiv:2501.01391 — **FULL**. **C/P**
- All atoms move in parallel by interpolating tweezer positions and phases; holograms are updated every few ms.
- **Numbers:** per cycle 2.736(6) ms, roughly independent of tweezer number up to ≥2400; per-tweezer success 0.996(2) per rearrangement cycle.
- It notes that an AOD+SLM handover adds non-zero loss per move.
- **Relation:** the per-atom SLM loss parameter for M4.

### 21. Hoare et al. 2026 — superpositions of elementary holograms (3D)
arXiv:2610.21609 (Imperial/Hannover, ⁸⁷Rb) — **PARTIAL** (abstract, intro, methods verbatim; later sections [S]). **C/P**
- **Numbers:**
  - GPU hologram 0.284 ms per frame (RTX 5090) vs SLM refresh 0.696 ms; max step 0.5 µm.
  - [S] 20.78 frames on average, total [S] 18.23 ms, "under 20 ms" for 100 atoms (16×16 → 10×10).
  - Survival 99.31(12)% per atom vs 97.01(8)% no-move baseline over the same 50 ms; heating 9(3) µK at 480 µK depth.
  - Bottleneck-aware Jonker–Volgenant assignment.
- **Relation:** a frame-time parameter source for M4.

### 22. Engel et al. 2026 — omnidirectional dynamic holograms
arXiv:2610.27053 (Harvard, ¹⁷⁴Yb) — **PARTIAL** (main text verbatim; timing breakdown [S]). **C/P**
- **Numbers:**
  - SLM T_min ≈ 0.7 ms; radial step d₀ = 0.53 µm per frame; critical step ≈0.78 µm.
  - Loss ≈9% after ≈2000 steps of 0.3 µm.
  - 2071/2078 kagome (99.7% best, 99.0% mean over 195 shots) in ≈56 ms median ([S] 8.9 ms planning + 28.1 ms transit).
  - One rearrangement round only.
- **Relation:** SLM transit time scales with the *longest distance* (d_max / 0.53 µm frames), not with N. This is the key structural difference from AOD planners.

### 23. Yan, Wang, Yan 2026 — unsupervised hologram generation (AAAI)
G. Yan, Y. Wang, J. Yan, "Towards real-time neutral atom array assembly via unsupervised hologram generation and path optimization", *AAAI* 40(32), 27486–27493 (2026). https://ojs.aaai.org/index.php/AAAI/article/view/39967 — **NOT READ** (the PDF host returned an anti-bot block). From the abstract page only [S]: a min-longest-path matching and a Fourier U-Net (FNO) for WGS-free holograms, up to 1000 atoms. **C** (no numbers used)

## 3. Large-scale experiments, reservoirs, continuous operation

### 24. Manetsch et al. 2025 — 6100-atom array (Caltech)
H. J. Manetsch et al., "A tweezer array with 6,100 highly coherent atomic qubits", *Nature* 647, 60 (2025). arXiv:2403.12021 — **PARTIAL** (main to Fig. 6, SI I, II.1–2, III.2). **P/X**
- **Numbers:**
  - Transport 99.953(2)% for 610 µm in 1.6 ms (a_eq ≈ 950 m/s²); ML-optimised SLM↔AOD transfer 99.81(3)% one-way (400 µs).
  - τ = 22.9 min; loading 51.2%.
  - Simulated Tetris per quadrant: 119 steps, 235 µs planning, ≈137 ms (four AOD pairs) or ≈522 ms (sequential).
  - Defect-free assembly at this scale "has not yet been achieved".
- **Relation:** the strongest single source for handoff survival, and for quadrant decomposition (IDEA S3).

### 25. Pichard et al. 2024 — 2000-site array, 4 K (Pasqal)
G. Pichard et al., *Phys. Rev. Applied* 22, 024073 (2024). arXiv:2405.19503 — **FULL**. **P/X**
- One sequential tweezer; 300 µs ramps; 10 µm/ms; ≈800 moves; cycle ≈1.65 s (calc ≈150 ms, upload ≈500 ms); 828-trap target ≈95% filled.

### 26. Lim et al. 2026 — thousand-atom defect-free at 4 K (Pasqal/IOGS)
D. Lim et al., "Defect-free arrays at the thousand-atom scale in a 4-K cryogenic environment", *PRX Quantum* 7, 033032 (2026). arXiv:2604.07205 — **FULL main text** (appendix A partial). **P/C**
- One tweezer with an LSAP2 move list, two sorting stages.
- **Numbers:** 2070 traps → 1024 target; 1014 then 135 moves; p_move 99.05%; moved-atom transfer 98.70%; τ ≈ 2000 s in the loss model; imaging loss 0.15%; defect-free 1024 in >10% of shots.
- **Relation:** the `cryo_pasqal_2026` profile.

### 27. Sturm et al. 2026 — 1024-qubit register (TU Darmstadt)
L. Sturm, M. Mittenbühler, …, M. Schlosser, G. Birkl, arXiv:2608.12021 — **PARTIAL** (Secs. II.1, III.1 verbatim; rest [S]). **P/C**
- Microlens arrays with ≤50 parallel transport tweezers. Alternating row/column passes with greedy order-preserving assignment.
- **Numbers:** constant-jerk, peak a 5.45×10³ m/s², v_max 81.8 µm/ms; 180 µs ramps; single pitch 478 µs total (128 µs motion → a_eq 891); τ = 10 s; detection 99.8%; median rearrangement 9.6 ms parallel vs 88.1 ms sequential; fill 99.3%.
- **Relation:** the M1 "Darmstadt" setting and `darmstadt_mla_2026` profile.

### 28. Pause et al. 2024 — supercharged 2D array (TU Darmstadt)
L. Pause et al., "Supercharged two-dimensional tweezer array with more than 1000 atomic qubits", *Optica* 11, 222 (2024). arXiv:2310.09191 — **FULL**. **P/I**
- Tiles two microlens arrays driven by separate lasers. The secondary array is a reservoir that refills the main one. Transport is sequential, atom by atom.
- **Numbers:** 200 µs extraction and delivery ramps; transfer 89% intra-array, 78% insertion; residence time 10 s; ≤50 cycles of ≈126 ms; detection 99.8(2)%; 1167(46) atoms; 441-atom defect-free cluster at 95(1)% after 5 cycles.
- The authors state that size is "bounded by the finite residence time and the sequential nature of the atom transport".
- **Relation:** support for reservoir refill (IDEA R2); a worst-case transfer value for M2.

### 29. Chiu et al. 2025 — continuous 3000-qubit operation (Harvard/MIT)
N.-C. Chiu et al., *Nature* 646, 1075 (2025). arXiv:2506.20660 — **PARTIAL** (main text; Methods [S]). **X/I**
- A lattice conveyor reservoir feeds a preparation zone and then storage. >30 000 qubits/s unsorted; 15 000 qubits/s sorted into defect-free batches of 600; storage 98.5% filled; >2 h operation.
- **Relation:** sorting time is on the critical path even when vacuum loss is small (IDEA R2).

### 30. Gyger et al. 2024 — continuous lattice operation (MPQ)
F. Gyger et al., *Phys. Rev. Research* 6, 033104 (2024). arXiv:2402.04994 — **FULL**. **P/X**
- One tweezer, "moves favor corridors between lattice sites", ≈1 µm clearance; 54 µm/ms peak; 400 µs ramps; >1000 atoms stored; resorting ≈700 ms per cycle.

### 31. Norcia et al. 2024 — iterative assembly of ¹⁷¹Yb (Atom Computing)
M. A. Norcia et al., arXiv:2401.16177 — **PARTIAL** (main text). **X/I**
- Reservoir → target with one tweezer, ~45 atoms per 300 ms cycle; vacuum loss between images dominates (τ ≈ 30 s).

### 32. Li, Bao, Peper, Li, Thompson 2025 — fast continuous replacement (Princeton)
arXiv:2506.15633 — **PARTIAL**. **X**
- Up to 500 extraction cycles/s; 2.5% loss per reuse. Reloading does not disturb the coherence of the metastable qubits; loading time 90 ms.

### 33. Bluvstein et al. 2022 / 2024 — zoned processors (Harvard)
D. Bluvstein et al., *Nature* 604, 451 (2022), arXiv:2112.03923 (**PARTIAL**); *Nature* 626, 58 (2024), arXiv:2312.03982 (**PARTIAL**, transport Methods verbatim). **P/X**
- AOD rows and columns never cross; cubic profiles; ≈200 µs moves; SLM→AOD 100–200 µs ramps; transfer infidelity ≤0.1%; zones (storage / entangling / readout).
- Loss onset at 55 µm in 200 µs (a_eq ≈ 5500 m/s²).
- **Relation:** supports our no-crossing legality model and the realism of a_max = 6400.

## 4. Transport physics, heating and imaging (parameter sources)

### 34. Hwang et al. 2025 — fast and reliable transport (KAIST)
S. Hwang et al., "Fast and reliable atom transport by optical tweezers", *Optica Quantum* 3, 64 (2025). arXiv:2410.22627 — **PARTIAL** (first ≈60% verbatim; Model III [S]). **P**
- Shortcut-to-adiabaticity (STA) trajectories versus constant velocity and constant jerk. ⁸⁷Rb, U₀ = 0.8 mK, ω₀ = 2π×90 kHz.
- **Numbers:**
  - 12.6 µm in 58.5 µs: STA success 0.98(1) vs 0.80(2) constant velocity; heating 27 → 36 µK.
  - Shuttle 51.7 µm: P_s(n) = 0.984ⁿ.
  - Max speed ≈0.88 m/s over 78 µm in 87 µs; trap bound a_max = U₀/(md) ≈ 10⁵ m/s² [derived].
  - Heating scales as t_f^−4 for constant jerk and t_f^−6 for STA.
- **Relation:** the fast end of the a_max sweep. The trajectory shape matters as much as a_max (IDEA T1).

### 35. Lu et al. 2026 — astigmatism-free 3D-AOD control (Berkeley)
Y.-H. Lu et al., *Optica Quantum* (2026). arXiv:2510.11451 — **PARTIAL**. **P**
- "experiments use relatively slow transport speeds, empirically found to be below around 1 m/s"; tweezer peak velocity >4.2 m/s; Monte Carlo predicts −70% long-range transport time once acoustic lensing is compensated.
- **Relation:** the v_max cap value (IDEA T1).

### 36. Wang et al. 2026 — fiber-array transfer
arXiv:2604.07862 — **PARTIAL** (appendices [S]). **P**
- **Numbers:** in-situ swap 10 µs, heating 0.156(9) µK per cycle; inter-site 5.6 µm transfer in 120 µs, fidelity 0.9998(1), 0.783 µK; heating ∝ t^−8.5 (measured).
- **Relation:** the best-case handoff survival (s_pair ≈ 0.9998) for the M2 sweep.

### 37. Pagano et al. 2024 — optimal-control transport
A. Pagano et al., *Phys. Rev. Research* 6, 033282 (2024). arXiv:2402.17831 — **FULL**. **P**
- 3 µm in ≈11 µs with optimal control vs 20 µs piecewise-quadratic; AOD raise time 6 µs (theory).

### 38. Muzi Falconi et al. 2025 — microsecond imaging of Yb
"Microsecond-scale high-survival and number-resolved detection of ytterbium atom arrays", *Phys. Rev. Lett.* 135, 203402 (2025). arXiv:2507.01011 — **PARTIAL** (main text verbatim; counting fidelities [S]). **P**
- **Numbers:** 6.3 µs imaging at fidelity 99.96(4)% and survival 99.52(7)%; 3.6 µs at 99.0(9)% / 99.77(6)%; discrimination >99.9%. False positive/negative split not reported.
- **Relation:** the low end of the imaging-error sweep, and a short t_image.

Other imaging values (**[S]**, snippet only; not used numerically): Sr lattice 99.971(1)% fidelity at 99.80(5)% survival (arXiv:2309.04717, *PRL* 133, 013401); Sr clock-magic 0.99991 (arXiv:1811.06014); Rb at 1010 G 99.6(3)% (arXiv:2509.12124).

## 5. Real-time control systems (idle timing, M1 §V.C)

### 39. Dadpour et al. 2025 — low-latency feedback control
"Low-latency control system for feedback experiments with optical tweezer arrays", arXiv:2504.06528 (2025; no journal reference or DOI on arXiv as of 2026-11-27 — an earlier version of this entry wrongly said *Phys. Rev. Applied*). — **FULL**. **P/I**
- An open-source CPU/GPU control stack with RDMA.
- **Cycle breakdown (32×64 grid, Table 1):**
  - exposure 20 ms, acquisition 46.3 ms, image processing 0.28 ms;
  - **problem solving 0.18 ms**;
  - waveform synthesis 0.64 ms, streaming 8.5 ms; total 55.8 ms.
- "The primary timing bottleneck is image acquisition." GPU only pays off above ~1764 traps. OS jitter prevents deterministic timing.
- **Relation:** planning (0.2 ms) is ≪ streaming (8.5 ms) ≪ acquisition (46 ms). Planning only costs time if it is not overlapped with readout/streaming (IDEA T3). Our 6–15 ms planning would be the second-largest item in that budget.

### 40. Hu et al. 2026 — FPGA-only feedback (USTC)
arXiv:2607.08687 — **FULL**. **P**
- An FPGA+ARM pipeline: 282(19) µs total feedback latency for 24 traps (1D); planning 0.89 µs; a counter-card transfer of 262 µs dominates.
- Projected (not measured): <35 µs for 64 atoms and ≈400 µs for 1000 atoms.

### 41. Tu & Subhankar 2025 — GPU arbitrary waveform generation (JQI)
J. Tu, S. Subhankar, "Fast real-time arbitrary waveform generation using graphic processing units", *IEEE Trans. Signal Process.* 73, 2368 (2025) (Crossref, checked 2026-11-27). arXiv:2403.15582 — **FULL** (arXiv version). **P**
- Worst-case intrinsic streaming latency 2.6 ms; ~1 ms per 2¹⁸-sample chunk at 280 MS/s. Waveform compute must stay ahead of playback.
- **Relation:** a ms-scale floor on the control path, independent of the planner.


## 5b. Milestone 2–4 targeted search (2026-11-27, appended)

Searches: parallel batching of AOD moves / per-tone displacements; algorithm selection by array size; SLM per-frame
loss and refresh. Hits already covered: ATLAS #11 (six batching rules), HiPARS #12 (multi-tone greedy, >50% time
reduction), Tian 2022/PSCA #6, Knottnerus #20, Hoare #21, Engel #22, Lin #19, atommovr #8. One new paper:

### 42. El Sabeh et al. 2023 — assignment-rerouting-ordering (aro), with a batching subroutine
R. El Sabeh, J. Bohm, Z. Ding, S. Maaz, N. Nishimura, I. El Hajj, A. E. Mouawad, A. Cooper, "Efficient algorithms to
solve atom reconfiguration problems. II. The assignment-rerouting-ordering (aro) algorithm", arXiv:2212.05586 (v2 2025);
the arXiv page links *Phys. Rev. A* 108, 023108 (2023) [journal page not checked]. — **PARTIAL** (abstract, Secs. I–III.2
and Algorithms 1–2 verbatim; Appendix G (batching) verbatim from the PDF text; Secs. IV–VI only as a summary [S]). **C/I**
- aro exactly minimises displacement operations; rerouting is heuristic. Model: tokens on a grid graph,
  extraction-displacement-implantation (EDI) cycles. [S] loss model: 60 s lifetime, 0.985 per elementary operation.
- **Batching (App. G, verbatim):** "a batch is a maximal sequence of consecutive displacements, each of which displaces a
  distinct atom, such that the displacements' sources are adjacent along a row/column, and the displacements' targets
  are adjacent along the same row/column"; O(n³). No reordering. [S] no batching numbers are reported; the benchmark
  results are without batching.
- [S] limitations: O(n⁸) implementation on uniform grids, not optimised for runtime; red-rec preferred for real time.
- **Relation:** prior art for IDEA S2. AtomSort's S2 differs: it reorders commuting segments (disjoint footprints),
  is not limited to adjacent sources/targets, and accepts any merge the ground-truth checker passes (including the
  empty-tweezer sweep rule L5). We cite aro and HiPARS/ATLAS as the sources of the batching idea.

### Search notes (no new paper adopted)
- No paper found that selects a rearrangement algorithm per instance from cheap features (S1). The closest statement
  is atommovr #8: the best algorithm depends on the error regime. S1 is therefore presented as engineering, not novelty.
- SLM papers report frame times (0.7–3 ms) and per-cycle survival (0.996, #20; 99.31% per atom, #21) but no loss-per-frame
  curve in their main texts; M4 uses those two numbers as stated in PARAMETERS.md.

## 6. Tools and methods (cited for methods)
Kuhn 1955 (Hungarian); Hart, Nilsson, Raphael 1968 (A*); Russell & Wefald 1991 (metareasoning / value of computation);
Okumura PIBT (arXiv:1901.11282) and LaCAM (arXiv:2211.13432); Bansal et al. parallel token swapping (arXiv:2411.18581);
Efron & Tibshirani 1993 (bootstrap); Holm 1979; McNemar 1947; Wilcoxon 1945; Lam et al. 2015 (Numba).
Verified metadata: `paper/refcheck/REFCHECK.md`.

## 7. Not accessible (honest list)
- Lin et al. 2025 Supplemental Material (per-step loss vs step size, Fig. S4): not in the arXiv PDF.
- Yan, Wang, Yan, AAAI 2026: anti-bot block on the PDF host.
- LMU thesis "A Guide to Rearranging Neutral Atoms" (2026): found by search, not opened.
- MDPI Photonics 12(2):117 parallel compression filling: HTTP 403 (v2 session).
- Ohmori group (IMS) 1024-atom poster: no text layer.
- A list of papers citing atommovr: not available from the sources reachable here.

## 8. What the literature says about our headline (synthesis)
1. **Every measured system loses ≈0.5–2% per moved atom.** Pick-ups dominate the loss, so AtomSort's focus on fewer pick-ups is well founded (#24, #26, #27, #34).
2. **Per-move fixed time is 60–400 µs in every experiment that reports it** (#2, #6, #24, #25, #27, #28, #33), against our 15 µs. With realistic ramps a plan with many serial steps pays heavily. This is the main threat to the P-model headline. It is already visible in `results/timemodel_*` (Milestone 1).
3. **a_max = 6400 m/s² is not unrealistic.** Bang-bang-equivalent values from experiments span ≈100 (2016 single tweezer) to ≈15 000 m/s² (PSCA, KAIST STA). The missing piece is a velocity cap (≈0.1–1 m/s).
4. **SLM assembly is now constant-time** (≈20–60 ms for 10²–10⁴ atoms; #19–#22) with ≈0.4–0.7% per-atom loss. AOD planners keep an advantage only where sort time is short (≲20–50 ms at ~1000 atoms) or where SLM per-atom loss is high.
5. **Planning is usually not on the critical path in real control stacks** (#39–#41: 0.2 ms planning vs 8.5 ms streaming and 46 ms acquisition). Charging the *whole* planning time as vacuum loss is conservative for us. A referee may ask whether it is also *unfair to the baselines*, which plan faster.
