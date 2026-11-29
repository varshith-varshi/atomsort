# New reference planners (task after v6): plan and per-paper notes

Status file for Part 1 of the post-v6 task. Every planner: summary, hardware model, code availability, implementation
route, reproduction target (a headline number under the paper's own assumptions; investigate if > ~15 % off), and how
it enters the benchmark (our AOD model, its own model, or the SLM track). Benchmark set: v6 test set 2 (no tuning).

| # | planner | paper | hardware model | code | route | reproduction target |
|---|---|---|---|---|---|---|
| 19 | ATLAS | Savola & Paler 2025, arXiv:2511.16303 | crossed AOD, row/column batches (parallel moves per row or column), trapezoidal velocity (a = 2750 m/s², v ≤ 0.13 m/s), 60 µs transfers, 5 µm pitch | "open source" but link removed for review; none found | faithful re-implementation of the 7 planning subroutines + the parallel-merge refinement (6 AOD rules) | moves ∝ M^0.55 (sites, p = 0.5/0.7); retention r ≈ 0.89 on 20×20 at p = 0.75; fill > 99 % within 6 iterations |
| 20 | red-rec | Cimring et al. 2023 (PRA 108, 023107), arXiv:2212.03885 | unit-step displacement of chains (sub-rows/sub-columns), transfers per atom; t_α = 15 µs, t_ν = 67 µs, p_α = p_ν = 0.985, τ = 60 s | none found | faithful re-implementation (exact 1D algorithm + donor/receiver redistribution) and their Monte-Carlo benchmarking module | 256 atoms in 512 traps: p̄ = 0.913(2); 1024 in 2048: p̄ = 0.21(1) |
| 21 | aro | El Sabeh et al. 2023, arXiv:2212.05586 | general graphs, unit-step tokens; same loss model | none found | assignment (min-cost) + rerouting + ordering; O(n⁴) per paper III, so small sizes only | Paper III: 32×32 in 32×64, p̄ = 0.65 (unbatched) |
| 22 | bird (+ batching) | Afiouni et al. 2025, arXiv:2504.06182 | as red-rec; batching merges unit steps of the same column/row moving in the same direction | none found (GPU code not released) | faithful re-implementation of bird (generalized exact 1D) and the batching routine (Alg. 4); CPU only (GPU = runtime only, not loss) | 32×32 in 32×64: p̄ = 0.54 (bird), 0.30 (red-rec) |
| 23 | HiPARS | Winklmann & Schulz 2025, arXiv:2509.12083 | crossed AOD with transport in the gaps between rows/columns (half-site diagonal shifts) | **yes**, github.com/jonaswinklmann/resorting (LGPL) | authors' code, built unchanged (`external/resorting`) | n_t = 400, f = 0.75: ≈ 5.5 ms execution (t_m = 120 µs + d/0.13 µm/µs). Ours 7.08 ms (+29 %), see results/m7/HIPARS_REPRODUCTION.md |
| 24 | PCA | Zhu et al. 2022/2024, arXiv:2212.03047 | crossed AOD parallel compression | to check | faithful re-implementation | headline in paper |
| 25 | HCA | Sheng et al. 2021, arXiv:2011.10390 | single mobile tweezer, moves along paths through empty traps | none | faithful re-implementation | N_m ≈ N defect sites; move counts vs HPFA/ASA (Fig.) |
| 26 | HCOA | Tao et al. 2022, arXiv:2203.11890 | single mobile tweezer, dual species (articulation points) | github.com/YLG-WHU/ (to check) | authors' code if usable; single-species reduction for our benchmark | success > 97 %, extra-move ratio |
| S1 | Lin et al. 2025 | arXiv:2412.14647 | SLM (holographic), AI-enabled, constant ~60 ms | none | SLM track model (results/m4 SLM model) with their timing/loss numbers | < 60 ms for 10³–10⁴ atoms |
| S2 | Knottnerus et al. 2025 | arXiv:2501.01391 | SLM, linear phase interpolation | to check | SLM track | per-tweezer success 0.996 per cycle |
| S3 | Zhang et al. 2026 | arXiv:2604.08669 | **SLM** (GNN path planning + auction decoder + WGS holograms); listed as tier 1 but its hardware is holographic | none | SLM track; the GNN needs the authors' trained weights — if not obtainable, the assignment is approximated by an exact LSAP of the same objective and stated as such | ~5 ms inference, 0.5 ms per frame, 10⁴ atoms |

Common rules: no tuning on test set 2; every plan that is executed in our AOD model passes our legality checker; plans
that need another hardware model (HiPARS gap transport; SLM track) are evaluated with our loss and time models where
the physics is shared and are labelled "different hardware model".
