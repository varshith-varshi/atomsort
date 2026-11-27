# Q1 gate decision (2026-11-27)

Data: `results/q1/GATE.md` (all tables), `results/q1/gate_*.json`, figure `results/q1/fig_gate_pareto.png`.
Validation: `results/q1/validate_perrin.md`.

## 1. Validation status (honest)
- Loss model + loss-aware MWPM, realistic decoder (loss gate unknown, spread over candidates): loss threshold ≈ 1.4–1.6%
  per atom per gate. Perrin et al. report ≈ 2.6%.
- With the loss location known exactly (decoder upper bound): ≈ 2.2–2.5%.
- Diagnosis: the gap comes from correlated "hook" errors left by ancillas lost mid-round, which our matching decoder
  receives as independent marks. Perrin et al. also use a different circuit (Z checks, then X checks; verbatim).
- Zero-loss check: our pipeline equals plain Stim + PyMatching (test).
- Every gate conclusion below holds for both decoders.

## 2. Where the cycle time goes (rounded, from GATE.md)

| profile | d | refill share of cycle (H_T) | moves only | row-parallel (PAR) closes | Aoyama block closes | error cost of refill |
|---|---|---|---|---|---|---|
| slow (Atom Computing, cited) | 3–11 | 6–11% | 0.7–2.0% | 0–4% | 1–26% | not significant |
| fast (Bluvstein round + Sharma steps, cited) | 3–7 | 3–12% | 0.6–3.9% | ≤ 1% | ≤ 11% | not measurable (ε ≈ 0) |
| fast + Atom Computing loss (SCENARIO) | 3–7 | 6–20% | 1.4–8.5% | ≤ 3% | ≤ 25% | not significant |
| same scenario | 9 / 11 | **25.5% / 31.0%** | **13.8% / 20.0%** | 5% / 7% | **39% / 52%** | not significant |

Deferral (LAZY-k) saves 1–11% of cycle time but raises ε by roughly 10–180%, consistently.

## 3. "Software latency": what the sources say (verbatim only)

- **Atom Computing (arXiv:2506.09936, App. B):**
  - "a software service identifies the locations of the remaining atoms in the SZ and lost atoms in the MZ. The
    service then streams real-time instructions to individually move the necessary atoms … The latency … is
    consistently below 10 ms."
  - "a full refilling of the SZ typically takes about 120 ms, including the software latency from the move
    compilation."
  - arXiv:2606.04079 Suppl.: refill "takes approximately 90 ms, which includes the software processing time and a
    sequence buffer time of ∼20 ms"; SZ→MZ "∼30 ms".
  - **Split between computation and streaming: not stated. Remaining ~20 ms of the SZ→MZ block: not explained.**
- **Bluvstein et al. (arXiv:2506.20661, Ext. Data Figs. 1, 3):**
  - "waveforms are calculated on-the-fly using a desktop computer and sent to the Rearrangement AWG operated in
    first-in first-out (FIFO) mode"; "cooling and re-sorting takes 13.3-ms (≈7-ms latency for mid-circuit data
    processing)"; "Due to latency bottlenecks associated with desktop-computer-based processing of images and
    rearrangement waveforms, we do not attempt here to optimize any speeds"; "Future work will benefit significantly
    from improved waveform streaming."
  - **Split between image processing, move planning and waveform computation: not stated.**
- **Dadpour et al. (arXiv:2504.06528)**, the only source with a split: problem solving 0.18 ms, waveform synthesis
  0.64 ms, streaming 8.5 ms (image acquisition 46.3 ms). Computation is about 2% of the software path.

## 4. Could a ms-scale planner (AtomSort v4-rt class) remove much?

- **Upper bound,** assuming the *entire* stated latency were planning computation (not supported by any source):
  - Atom Computing: ≤ 10 − 1 = 9 ms of a 150–660 ms cycle, i.e. ≤ 1.4–6%;
  - Harvard deep-circuit loop (13.5 + 4 + 10 + 13.3 + 1.1 ≈ 42 ms [derived]): ≤ 7 − 1 = 6 ms, i.e. ≤ 14%.
- **Realistic:** the only measured split (Dadpour) puts computation at 0.18 ms. Planning a refill of a few holes takes
  microseconds with any algorithm; AtomSort's speed matters for thousand-atom rearrangements, not here.
- **Conclusion: option (b) "real-time refill compilation" is not supported by verbatim evidence.**

## 5. Decision

1. **Cited platforms today (slow, d ≤ 11; fast, d ≤ 7): NO-GO for scheduling gains.**
   - Replacement costs 3–12% of the cycle, dominated by latency and fixed overhead that no move scheduler touches.
   - Better moves can address ≤ 4%, and deferral hurts.
   - We will write this up as a short negative-result section.
2. **Narrow GO, labelled as a scenario study: large codes (d ≥ 9) on fast-cycle hardware with today's loss levels.**
   - Moves are 14–20% of the cycle.
   - Row-parallel refill (what Harvard does) recovers only 5–7%; Aoyama & Ino's one-block-per-cycle method recovers
     39–52%.
   - Q3 asks whether a transport-aware 2D batcher plus loss-priority (BDB) can recover more than the strongest
     baseline (Aoyama) without its costs: extra re-placed atoms (≈ 3× atoms per round) and deferral of holes
     outside the block.
   - Upper bound for any move scheduler: IDEAL-MOVES (real latency, zero move time), added in Q3.
3. **Deferral as a design choice is rejected by the data** (BDB's budgeted deferral is kept only as an ablation).
