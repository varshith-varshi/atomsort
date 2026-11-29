# New reference planners: status at v6.1

Work on new reference planners was stopped at the user's request (2026-11-29). Only planners that are complete,
reproduced and working in the benchmark are benchmarked; everything else is listed as future work.

## Benchmarked

| # | planner | code | reproduction | benchmark |
|---|---|---|---|---|
| 23 | **HiPARS** (Winklmann & Schulz 2025, arXiv:2509.12083) | authors' code, unchanged (`external/resorting`, commit 6322030, LGPL-2.1) | **our runs are 29 % slower than the paper's reported execution time** (7.08 vs ≈ 5.5 ms, n_t = 400, f = 0.75); success rate and planning time match (`HIPARS_REPRODUCTION.md`) | `HIPARS_BENCHMARK.md` (test set 2, P model) |

HiPARS uses a different hardware model (traps move half a site into the gaps between rows and columns of static traps);
its plans are evaluated with our loss and time models but checked by its own code. In the U model it is not applicable.

## Not benchmarked (future work)

| planner | state |
|---|---|
| ATLAS (Savola & Paler 2025) | re-implemented (`atomsort/planners/atlas.py`, no public code); reproduction of the paper's move scaling (M^0.56 vs M^0.55), target size (266.7 vs 267 atoms) and fill (1.0) in `ATLAS_REPRODUCTION.md`; not yet benchmarked |
| bird (Afiouni et al. 2025) | re-implemented (`atomsort/planners/waterloo.py`); reproduction 0.49 vs 0.54 mean success (−9 %); fails on 2 of 38 benchmark-geometry arrays (atoms beside the target band are not usable); not benchmarked |
| red-rec (Cimring et al. 2023; improved version Afiouni et al. 2025) | re-implemented; 2023 version reproduces 256 atoms in 512 traps (0.925 vs 0.913) but not 1024 in 2048 (0.00 vs 0.21); improved version 0.045 vs 0.30; unresolved, not benchmarked |
| aro (El Sabeh et al. 2023) | not implemented |
| Zhang et al. 2026 | not implemented (SLM hardware: GNN path planning + hologram generation; belongs to the SLM track) |
| PCA (Zhu et al. 2022), HCA (Sheng et al. 2021), HCOA (Tao et al. 2022) | not started |
| SLM track: Lin et al. 2025, Knottnerus et al. 2025 | not started |
