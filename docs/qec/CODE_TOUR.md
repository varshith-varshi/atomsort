# CODE TOUR — the QEC replacement project (`atomsort/qec/`)

New code only; AtomSort v5.0 (tag `v5.0`) is untouched. Reading order: 1 → 5 (about two hours).

## 1. `atomsort/qec/profiles.py` — the hardware, in numbers
`Profile` holds every physical and timing parameter, each with its source in a comment (verbatim or [derived]).
- `SLOW`: Atom Computing toric-code apparatus (Table S1, Ext. Data Fig. S1 of arXiv:2606.04079; software latency from
  arXiv:2506.09936).
- `FAST`: Harvard round time (Bluvstein et al.) with Sharma et al.'s step times and Bluvstein's ancilla move loss.
- `FAST_ACLOSS`: scenario (fast timing + Atom Computing losses).
Functions to know: `Profile.t_transit` (bang-bang transit), `_slow_core(d)` (how the cycle time grows with code size).

## 2. `atomsort/qec/code.py` — the code patch and where loss can act
- `QecCode`: builds Stim's standard rotated surface-code memory circuit, replaces its noise with ours, and cuts it into
  segments at every **injection point** (`('data', round, layer)`, `('anc', round)`, `('final',)`).
- `effects()`: for every injection point and qubit, which detectors and observable an X, a Z or a measurement flip
  there would flip. Computed exactly with one noiseless Stim `FlipSimulator` run (one injected Pauli per shot).
- `anc_partners(a)`: the data qubits an ancilla touches, in gate order (needed for hook errors).

## 3. `atomsort/qec/sim.py` — the co-simulator
- `Simulator.run(policy, shots, seed)`: the cycle loop. Per round: sample losses (vectorised over shots), run the
  round's circuit segments in a `FlipSimulator`, injecting erasures / measurement flips / hooks; detect losses; ask
  the policy what to refill; charge the time; carry idle noise into the next round.
- `Simulator.marks(...)`: what the decoder knows about losses in one shot (certain erasures, uncertain loss locations
  with posterior weights, hooks).
- `Simulator.decode(...)`: per-shot re-weighting of the PyMatching graph, decode, restore.
- Diagnostic switches: `exact_slot` (decoder knows exact loss locations), `no_hooks`.
- Random numbers: one main stream consumed in a policy-independent order (fixed-shape coin arrays per round, including
  refill-failure and state-transfer coins) plus a separate `rng_pol` stream passed to `policy.decide`; this keeps
  policies paired shot by shot (HOW_IT_WORKS.md §7).

## 4. `atomsort/qec/policies.py` — the decisions
- Baselines: `Oracle`, `NoRefill`, `AncOnly`, `IdealMoves`, `Seq`, `Par`, `Lazy`, `Aoyama` (with `aoyama_block`, a
  line-by-line port of Aoyama & Ino's MIT-licensed C++; 299/300 identical outputs).
- Ours: `batch_cover` + `Batch2D` (legal 2D AOD batches on the checkerboard lattice), `DistanceOracle` (effective
  distance with empty sites on the decoder graph), `BDB` (priority + batch budget; priorities 'distance',
  'data-first', 'ancilla-first', 'boundary-first', 'random' for the ablation).
Every policy implements `decide(sim, shot, round, empty_data, empty_ancillas, rng) -> (data to refill, ancillas to
refill, time[, re-placed occupied sites])`.

## 5. Experiments and results
| script | milestone | output |
|---|---|---|
| `experiments/q1/validate_perrin.py` | Q1 validation | `results/q1/validate_perrin.md` |
| `experiments/q1/gate.py`, `run_gate.sh`, `run_gate_ext.sh`, `report_gate.py` | Q1 go/no-go | `results/q1/GATE.md`, `GATE_DECISION.md` |
| `experiments/q3/run.py`, `run_dev.sh`, `select_budget.py` | Q3 tuning (dev seeds) | `results/q3/dev_*.json`, `budget_selection.md` |
| `experiments/q3/run_heldout.sh`, `run_heldout_aoyst.sh`, `report.py` | Q4 held-out, ablations, sensitivity | `results/q3/RESULTS_Q4.md`, `fig_q4_pareto.png` |
| `experiments/q4/scaling.py` | Q4 timing-only regime map, d 5–25 | `results/q4/scaling.md`, `fig_scaling.png` |
Seeds: `experiments/seedsets_qec.json`. Tests: `tests/test_qec.py`.
