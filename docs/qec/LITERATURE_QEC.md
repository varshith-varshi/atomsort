# LITERATURE (QEC project) — atom loss, replacement and reloading in neutral-atom error correction

Milestone Q0, 2026-11-27. Read status per paper:
- **V** = read verbatim by us or a reader agent (sections named);
- **V+S** = partly verbatim, rest only as a model summary;
- **S** = summary only (numbers marked [S] are never used as parameters);
- **NA** = not accessible.

PDFs of #1 and #2 were also downloaded and text-extracted locally, and their supplements were read by us (Extended
Data Fig. S1, Table S1, App. A–C).

## A. Experiments with replacement during repeated QEC

### 1. Atom Computing and collaborators 2026 — toric code with replacement and reloading
"Quantum error correction with the toric code", arXiv:2606.04079v1 (2 Jun 2026). **V** (main text and supplement,
local PDF).
- **Platform:** ¹⁷¹Yb nuclear-spin qubits. Register, interaction zone, measurement zone (MZ), storage zone (SZ),
  loading zone (LZ) fed from a MOT. Codes: det8 = [[16,1,(4,3)]] and det16 = [[32,1,(6,4)]].
- **Replacement scheme:**
  - Data and ancilla swap roles every cycle, so each atom is measured within two cycles.
  - Lost ancillas are replaced every cycle from the SZ.
  - The SZ is reloaded from the LZ every 10th cycle (every 20th in the repetition code).
  - Refill moves are computed by a software service that "prioritiz[es] the MZ".
- **Timing (Ext. Data Fig. S1, verbatim):**
  - SE circuit ≈ 80 ms (det8) / 150 ms (det16); MOT and transport ≈ 60 ms, run in parallel.
  - LZ→SZ&MZ refill ≈ 90 ms on average, "which includes the software processing time and a sequence buffer time of
    ∼20 ms"; without SZ reload, "SZ to MZ" ≈ 30 ms.
  - MZ↔RZ rearrangement 2.9 / 5.8 ms; MCM image 12.6 ms; LAC 11 ms.
- **Table S1 (verbatim):**
  - CZ Pauli 4.03(1.8)×10⁻³ and CZ loss 9.6(2.0)×10⁻³ per gate; SX Pauli 3.45×10⁻⁴.
  - Idle and move Pauli Z 5.1×10⁻³ s⁻¹; move loss 2.7(1.1)×10⁻² s⁻¹; idle loss 2.3(0.2)×10⁻³ s⁻¹.
  - Per MCM: data X 1.9×10⁻³, data Z 5.4×10⁻³, data loss 3.5(0.7)×10⁻³, reset loss 9.5(4.6)×10⁻³.
  - Readout < 2.0×10⁻³ per image; initial load loss 6.8×10⁻³.
- **Results:**
  - Without reload: ε_cycle Z 0.74% (det8) / 0.56% (det16), Λ_Z = 1.9.
  - With SZ reload every 10 cycles, up to 90 cycles: ε_Z 0.63% / 0.64%, so the larger code no longer wins.
  - Each refill causes a detection-probability bump of a few percent lasting about 3 cycles, and costs 1.6% Ramsey
    contrast.
- **Decoder:** PyMatching on a Stim detector error model, re-weighted per shot around loss events.
- **Limits (verbatim):**
  - The number of cycles "is currently limited by compilation overhead".
  - Larger systems need "flexible parallelization of atom movement—for example with multiple independent sets of
    mobile tweezers".
- **Relation:** **the main experimental baseline.** Its replacement schedule is fixed (every cycle plus every 10th
  cycle) and not optimised; its refill time is a significant fraction of the cycle.

### 2. Muniz et al. 2025 — repeated ancilla reuse (PRX 15, 041040; arXiv:2506.09936)
**V** (main text and appendices, local PDF).
- **Replacement:** ancilla-only replacement every MCM round.
  - The software service "streams real-time instructions to **individually** move the necessary atoms" (latency
    < 10 ms).
  - SZ→MZ move efficiency > 99.6%; full SZ refill ≈ 120 ms; MCM image 7 ms.
- **Losses:** register MCM loss 0.0106(7) per cycle; MZ MCM loss 0.005(2).
- **Repetition code:** d = 3–9, up to 41 rounds; flat detector rate; "evidence of a plateau" in logical failure.
- **Relation:** moves are sequential, so parallel batching of SZ→MZ moves is an open engineering gain.

### 3. Chiu et al. 2025 — continuous operation of a 3,000-qubit system (Nature 646, 1075; arXiv:2506.20660)
**V+S**.
- **Reloading:** bulk reloading of subarrays (one of six every ~80 ms); 300,000 atoms/s into tweezers; 15,000
  qubits/s with rearrangement; extraction < 2.5 ms.
- **Coherence:** neighbouring subarrays "are unaffected by adjacent qubit reloading".
- **QEC:** none run. Projection: 15,000 qubits/s would replenish about 10,000 physical qubits.
- **Limit (verbatim):** "the ultimate circuit depth is directly limited by atomic reservoir depletion".

### 4. Li, Bao, Peper, Li, Thompson 2025 — fast continuous coherent atom replacement (arXiv:2506.15633)
**V+S**.
- **Replacement:** ¹⁷¹Yb metastable qubits; reservoir several hundred µm away; up to 500 extraction cycles/s;
  transport to the computation zone in 1 ms. Replacement is stochastic, not targeted at vacant sites.
- **Losses and coherence:** 2.5% of atoms lost per reuse; qubit coherence is unchanged by reloading.
- **Cycle time:** "light assisted collisions, non-destructive imaging and cooling now account for over 90% of the
  cycle time."
- **QEC:** none.

### 5. Bluvstein et al. 2025 — architectural mechanisms (Nature 649, 39; arXiv:2506.20661)
**V+S** (loss and timing parts only).
- **Reservoir:** up to 196 atoms; depth "limited by a depleting atomic reservoir"; refill "target rows …
  sequentially with one parallel step per row" [S].
- **Timing [S]:** QEC round 4.45 ms, of which 2.57 ms is ancilla transport.
- **Losses:** readout loss 0.24(2)%.
- **Relation:** a fast-cycle regime in which transport time is a large fraction of the cycle.

## B. Theory: loss-aware decoding and loss-detection circuits

### 6. Perrin, Jandura, Pupillo 2025 — QEC resilient against atom loss (Quantum 9, 1884; arXiv:2412.07841v3)
**V+S**.
- **Model:** loss per CZ p_l, depolarizing p_d; standard and teleportation-based LDUs; loss-aware MWPM (Stim +
  PyMatching).
- **Threshold:** ≈ 2.6% at p_d = 0, with a linear threshold line in (p_l, p_d).
- **Replacement:** a lost data atom is replaced by a fresh |0⟩ atom at the LDU — **instantaneously, with no transport
  or time model**.
- **Code:** Zenodo 14865271 [S, unverified].
- **Relation:** Q1 validation target; their replacement assumption is exactly what we relax.

### 7. Baranes et al. 2026 — leveraging qubit loss detection (PRX 16, 011002; arXiv:2502.20558v3)
**V+S**.
- **Method:** delayed-erasure decoder; compares SWAP-SE, teleportation SE and direct conversion.
- **Thresholds:** 1.5–2.5% (L = 0.5); about 7.2% for direct conversion with perfect information.
- **Scheduling:** about 4 logical operations per SE round is optimal.
- **Replacement cost (verbatim):** "frequent replacement reduces logical error by halting loss propagation, but might
  extend circuit duration due to feed-forward control". The time cost is **not simulated**, so the thresholds are
  upper bounds [S].
- **Relation:** names the trade-off we want to quantify, in units of logical operations, not physical transport time.

### 8. Perrin, Roger, Pupillo 2026 — correlated loss as a resource (arXiv:2603.24237v2)
**V+S**.
- **Method:** decoder exploiting correlated two-atom loss; threshold rises from 3.2% to 4%.
- **Replacement:** each data atom is replaced after every LDU, assumed free. "Background-gas collisions and atom
  transport are not included."

### 9. Liu et al. 2026 — Mid-SWAP / Pauli envelope (arXiv:2603.04156v3)
**V+S**.
- **Method:** a shuttling step after the first CNOT, and an Envelope-MLE (MILP) decoder; effective loss distance d.
- **Results:** loss "over 40% of physical errors" in recent experiments; experimental Λ 2.14 → 2.24.
- **Replacement:** timing not modelled [S].

### 10. Pecorari, Brennen, Kondov, Pupillo 2026 — loss-biased FTQC (arXiv:2604.21876)
**V**.
- **Method:** convert Rydberg errors to loss by autoionization; targets sub-ms QEC cycles.
- **Replacement:** "qubit replenishment is delayed at the end of the QEC cycle"; replacement timing is not modelled.

### 11. Nishio et al. 2026 — loss inference without LDUs (arXiv:2607.29603v2)
**V+S**.
- **Reload latency:** defines reload protocols by latency: P1 reloads immediately, P2 after d_LDU + l, P3/P4 after
  W + l.
- **Bottleneck (verbatim):** "atom replacement has historically been a practical bottleneck for deep circuits".
- **Relation:** the closest theory treatment of reload *latency*, but there is no physical transport or batching
  model.

### 12. Kobayashi & Nagayama — erasure tolerance (arXiv:2404.12656v4)
**V+S**.
- **Problem (verbatim):** "A challenge in achieving erasure tolerance with the surface code is refilling vacant spots
  with reservoir atoms"; "atom transport possibly causes adverse effects such as decoherence or repulsion"; without
  refill "accumulated erasures can destroy the code".
- **Scheme:** code deformation shifts the logical qubit to a fresh array, which is repaired offline. Erasure detection
  is assumed immediate.
- **Relation:** a different answer to the same problem, at a cost of space (extra arrays).

## C. Architecture, compilers and reloading optimisation

### 13. Aoyama & Ino 2026 — defect-aware parallel atom reloading (arXiv:2609.38939v1)
**V** (full HTML).
- **Problem:** choose the row and column sets I×J of a storage array to reload in one parallel AOD step (tone
  bounds), maximising the fill rate. It is NP-hard; they solve it with an MILP and a greedy + hill-climbing
  heuristic (< 0.37 ms).
- **Model:** "1 unit time regardless of the number of atoms"; loss detected "instantaneously and accurately"; **no QEC,
  no logical metric**. Code: github.com/kotamanegi/defect-aware-parallel-atom-reloading [unverified].
- **Relation:** **closest algorithmic prior art** for parallel, defect-aware AOD reloading. It targets the storage
  array's fill rate, not the logical qubit; time and AOD motion are abstracted away.

### 14. Sharma et al. 2026 — loss-correcting FTQC architecture (arXiv:2609.10079v1)
**V** (full HTML).
- **Contributions:** loss-aware layout, router (AOD tone budgets, Eq. 1), transfer-deferred scheduling, delayed-erasure
  decoder (Stim + PyMatching); loss per SE round reduced 1.25× on average.
- **Reload rates:** needs 2×10⁴–1.5×10⁷ atoms/s; "Reloading throughput is the parameter that must improve by orders of
  magnitude."
- **Gap:** **no refill policy** and no refill during SE.
- **Parameters:** pickup loss 2×10⁻³; pickup 50 µs; measurement 500 µs; reset 200 µs.
- **Relation:** the closest architecture work. It minimises loss creation (routing); we would schedule loss repair.

### 15. Li, Peng, Wang 2026 — CAST, decoder-aware risk deposition (arXiv:2608.17913v1)
**V**.
- **Method:** decides *where* loss risk lands (route shaping, role rebinding, seam cooling) using a geometric
  decoder-sensitivity map; beats a scalar-exposure baseline in 35/48 settings, by up to 5.3×.
- **Gap:** **no replacement modelled.**
- **Relation:** prior art for "not all losses are equal" (priority); we would apply that idea to *repair*, not to
  deposition.

### 16. Wang et al. 2026 — three-layer FTQC architecture (arXiv:2606.22418)
**V+S**. Lists "transport scheduling, zone coordination, and replenishment" as **open challenges**.

### 17. Zhu et al. 2026 — FTQC compiler survey (arXiv:2609.17465)
**V+S** (intro). Compilers must account for "erasure information and atom reloading" [S].

### 18. Ismail et al. 2026 — transversal megaquop architecture (arXiv:2509.18294v2)
**V+S**. Loss modelled as YY errors; no replacement.

### 19. Kobayashi et al. 2026 — dual-isotope Yb surface codes (arXiv:2608.27568v2)
**V+S**. Stim heralded erasures, but flags not given to the decoder; "We ignore transportation noise associated with
replenishment".

### 20. Rines et al. 2026 — Infleqtion logical architecture (arXiv:2509.13247v2)
**V+S**. Postselection on loss; no replacement.

### 21. "Scalable logical qubits" (arXiv:2609.20549)
**NA** (HTTP 404). Not used.

## E. Novelty re-check (papers since Sept 2026; done before writing the Q5 paper)

### 22. Murali et al. 2026 — Quantum Data Processing Unit (arXiv:2611.17652v1, 13 Nov 2026)
**V+S** (abstract to Sec. 5.1 verbatim; later sections summary only; appendices unread).
- **System:** an FPGA pipeline (Zynq RFSoC) "that performs occupancy detection and rearrangement scheduling in FPGA
  logic".
- **Latencies:** matched-filter detection 12.5 µs for a 50×50 array; a cited FPGA rearrangement engine ≈ 1 µs; a
  learned qLDPC decoder kernel 50.5 µs; a host software loop assumed at 150 ms round trip (all verbatim).
- **Scope:** "The present work addresses the initial array-assembly pipeline"; refill during QEC, batching or
  prioritisation of refills is **not** addressed in the parts read.
- **Relation:** no overlap with our gap. It supports the view that refill *computation* latency can be removed by
  engineering (µs on FPGA), which makes the remaining **move time** the larger share of refill time. That is the
  regime our Q3 policies target (sensitivity t_soft = 0 in Q4).

Other searches (Oct–Nov 2026) found no paper on replacement scheduling or batching during QEC.

## D. Tools
- Stim 1.16 and PyMatching 2.4: installed and importable in our environment (checked).
- Perrin et al. use Stim + PyMatching with loss-aware DEMs; Baranes et al. use Stim with an MLE inner decoder (da
  Silva et al.).
