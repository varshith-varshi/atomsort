# DEVIATIONS — where our re-implementations of published methods differ from the original

## PSCA (Tian, Wee, Qu, Lim, Datla, Koh, Loh, PRApplied 19, 034048 (2023); arXiv:2209.08038 v2)

Implementation: `atomsort/planners/psca.py` (readable reference) and `atomsort/planners/psca_nb.py` (compiled twin with
identical plans, checked in `tests/test_psca.py`). Fidelity check: `results/m4/PSCA_REPRODUCTION.md`. Benchmark:
`results/m4/PSCA_BENCHMARK.md`. All choices below were fixed before any benchmark data were looked at, using only the
paper and the paper-reproduction runs (own seed namespace, disjoint from every dev and held-out set).

| # | paper | ours | why |
|---|---|---|---|
| D1 | Triangular lattice, 4.49 µm pitch, static and mobile AOD pairs at 60° | Square lattice (our framework), 4 µm pitch in the three standard presets; 4.49 µm only in the extra `psca_paper` preset | In lattice coordinates the two AOD axes of the triangular lattice play the same role as rows and columns, so move *counts* are unchanged; only physical distances differ. |
| D2 | Row sorting described in words: rows nearest half-filled first; each row sort "aims to help the columns most in need"; afterwards "each column has the same number of atoms as required" | Default `psca`: each row sort moves one atom (through an order-preserving shift of the row) into the column with the largest deficit, plus exact balance (surplus atoms of target columns are pushed into reservoir columns). Rows are swept repeatedly (nearest half-filled first) until every target column holds exactly its need or no row can help | The paper does not say how many transfers a row sort makes or how donors are chosen. Of four readings we implemented, only this one reproduces the paper's Fig. 2c move counts within 15 % at every DOP (−13 % at DOP 2, −9 % at DOP 15). The others give 20–31 % fewer moves than the paper. |
| D3 | Fig. 2a (toy kagome example) shows one row sort (t₃) with two transfers | Variant `psca-multi`: every transfer a row allows, deficits only (no exact balance) | The figure is compatible with multi-transfer row sorts. This variant needs ~30 % fewer moves than the paper reports, i.e. it is *stronger* than the paper's algorithm under our models. It is benchmarked alongside the default, and "PSCA best" is the best of both readings. |
| D4 | Donor choice not specified | Donors: largest surplus first, then nearest to the receiving column | Shortest shifts; a plausible choice that cannot make PSCA look worse. |
| D5 | Column compression "moves the atoms column-by-column into their target positions" | Order-preserving assignment of the column's atoms to its target sites with minimal total displacement (exact DP; compiled window map for contiguous targets); spare atoms pushed just outside the target span; an under-supplied column fills a centred subset of its sites | Standard, minimal-movement reading. |
| D6 | One move = all atoms of one line, each tone with its own displacement (Fig. 2a) | Same in the P (per-tone) model. In the U model (one shared displacement per move, our problem spec) a line is executed as groups of equal displacement, front-most atoms first, still ≤ DOP atoms per move | Per-tone moves do not exist in the U model; this is the closest legal execution. |
| D7 | DOP: a line with n movers becomes ⌈n/DOP⌉ moves (7 at DOP 4 → 4 + 3) | Same. Order of sub-moves: right-movers nearest the right end and left-movers nearest the left end first (always legal; proof in `tests/test_psca.py`) | Not specified in the paper; any legal order gives the same move count. |
| D8 | Optimal DOP 7, set by intermodulation and tone-number-dependent trap depth (Fig. 4) | Our loss model has no tone-count-dependent loss, so a larger DOP only removes moves and DOP ∞ is optimal | Model limitation, stated in the benchmark. We report DOP 7 (paper-faithful) and the best DOP under our models. |
| D9 | Multi-cycle correction: re-image and repeat | Our closed-loop harness (`experiments/m3/closedloop_check.loop`): image → plan on the image → execute → re-image, up to 3 rounds, identical for every planner | Same procedure. The paper used up to 10 cycles; we keep our harness's 3 for every planner. |
| D10 | Hardware: 60 µs ramps, 130 µm/ms constant speed, τ = 33 s, 99.55 % survival per image | Optional extra time preset `psca_paper` (60 µs ramps, v = 0.13 m/s with effectively unlimited acceleration, 4.49 µm, τ = 33 s) for the analytic comparison; our three presets unchanged. Imaging survival is not applied (the closed loop uses our standard imaging model on the three standard presets) | As requested; the closed-loop executor's time model is exact only for uncapped bang-bang profiles. |
| D11 | Per-move loss not reported | Our loss model (`s_handoff` per pick-up and drop, `s_transport_per_site`, vacuum) | As requested. |
| D12 | Planning time up to 1.5 ms (15 × 15 from 20 × 20, desktop) | Compiled (numba) planner, 0.3–2.5 ms at N = 46; charged as vacuum loss like every planner | A Python-only implementation would have been charged 10–40 ms of interpreter overhead, which would be unfair to PSCA. |
| D13 | Base-array size for the scaling sweeps (Fig. 2b, 3a) not given | Fig. 2b: base side round(4L/3) (the 20 : 15 ratio of the main example). Fig. 3a: several 2 : 1 geometries, including the MTA1 layout (target on alternate rows) | Assumption, reported with each result. |

### Differences between the task statement and the paper (followed the paper)

- **Scaling exponent.** The task asked for "≈ N^0.39 for compact arrays at 75 % loading". In the paper, N^0.388(2) is
  PSCA in the MTA1 comparison (55 % loading, Ebadi et al. 2021 geometry, Fig. 3a). For compact arrays at 75 % loading
  (Fig. 2b) the paper reports N^0.48(2). Fitting the paper's own Fig. 3a points (read off the figure) with a pure power
  law gives 0.51, and with a power law plus offset gives 0.39. So the quoted exponents come from the offset form, and we
  compare with the same procedure.
- **"Up to 20 mobile tweezers" / "up to 15".** The Fig. 2b sweep says PSCA "invokes up to 15 simultaneous mobile
  tweezers", but its N = 400 point (≈ 35 moves) is only reachable without splitting 20-atom columns. We report both
  DOP 15 and unlimited.

### Known residual mismatch

Fig. 3a (55 % loading, MTA1 geometry): our move counts are 10 % (N = 400) to 24 % (N = 16) below the paper's, and the
offset-fit exponent is 0.47 vs 0.39. The paper does not specify this geometry; our four guesses give 0.47–0.94. Fig. 2c
and Fig. 2b, which correspond to the compact-target regime of our benchmark, agree within 13 % and 11 %.

## ATLAS (Savola & Paler 2025, arXiv:2511.16303) — reference planner #19 (`atlas`, `atlas-par`)

No public code could be found (the paper's link is "removed for review"); re-implemented from the text in
`atomsort/planners/atlas.py`. Reproduction (`results/m7/ATLAS_REPRODUCTION.md`): move count ∝ M^0.56 / M^0.53 for
p_occ = 0.5 / 0.7 (paper M^0.55), mean target 266.7 atoms on 20 × 20 at p_occ = 0.75 (paper 267), fill 1.0 without loss
(paper 1.0).

Choices where the paper is not specific:
1. **Spread direction.** "Slide atoms within the band span outward" is read as in Fig. 2(d): left-half atoms of each row
   above/below the target band are packed towards the target zone's left edge column, right-half atoms towards the right
   edge column (order-preserving), so the following column-wise centering pulls them into the edge regions, where row
   centering leaves the deficits.
2. **Corner blocks** shift horizontally inward by the side margin δ (so the final column-wise centering can pull them in,
   Fig. 2(f)-(g)); all four in one batch when legal, else pairs, else single blocks. In the U model blocks moving in
   opposite directions cannot share a move.
3. **Defect repair** routes each remaining defect to the nearest spare (spares outside the target band preferred) with a
   shortest-path search; atoms on the path are relayed (each steps to the next atom's site, the one nearest the hole
   first), so every single-atom move travels over empty sites only. An L-shaped or multi-segment path is one straight
   move per segment (our original move model has no corner moves).
4. **Batches → AOD moves.** One row/column batch = one AOD move with per-tone displacements (P model). In the U model a
   batch is split into equal-displacement groups with the same rule as PSCA (`psca.split_line`).
5. **Target sizing** (the paper's loss-aware choice of L) is used only in the reproduction; the benchmark fixes the target.
6. **Parallel ATLAS** (`atlas-par`, Sec. 4.6): steps iterated (up to 3 rounds) and later moves merged into earlier ones
   when the merged move passes our legality checker (at least as strict as the paper's six rules), picks exactly the
   union of the two moves' atoms and touches no site used by the moves it overtakes.
7. Rectangular targets only.
