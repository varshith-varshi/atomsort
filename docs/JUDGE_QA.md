# JUDGE Q&A — the 30 hardest questions, with short honest answers

Every number is from `results/` (file named in brackets) and is listed in `results/UIP_NUMBERS.md` with its exact
condition. "N = 46" means a 46 × 46 grid with a 28 × 28 target and about 1000–1300 atoms.

## A. The problem and the idea

**1. What problem does AtomSort solve, in one sentence?**
Turning a randomly half-filled grid of single atoms into a perfectly filled block, while losing as few atoms as
possible, by planning which laser tweezer moves to make.

**2. Why does it matter?** Neutral-atom quantum computers need defect-free arrays of hundreds to thousands of atoms
before every computation. Every move and every millisecond costs atoms; losses force repeats and limit how big an
array can be used.

**3. What is new compared with Tetris, Hungarian and the other planners?**
(a) We count the *planner's own computing time* as atom loss, so planners are ranked by what reaches the hardware;
(b) a planner built to minimise hand-offs (reservoir supply + compiled relay repair), (c) new in v5: merging
independent relay hops into shared AOD moves (S2), and a cheap selector that adapts the strategy to the hardware's
per-move overhead (T2/S1). Two-phase row/column sorting itself is not new (Tetris, PSCA) and we say so
(`docs/POSITIONING.md`).

**4. Isn't the selector just "use Tetris when Tetris is better"?** No: it never picks Tetris on our held-out data.
When moves are expensive it picks lr1, our own earlier planner that makes few moves but still fewer pick-ups than
Tetris [results/m3/M3_FIXES_HELDOUT.md, S1 table].

## B. Is the result real?

**5. Is the 11–17% real at realistic acceleration?** It depends on the hardware, and we publish it as a table, not one
number. On fast hardware (15 µs ramps): U −15 to −17%, P −11 to −15%. With realistic 175–400 µs ramps: U −9 to −18%,
P −10 to −12% at loading 0.6 but only −2 to −5% at loading 0.5–0.55 [results/m3/heldout_grid.csv, named rows]. The
frozen v4 version *lost* to Tetris on slow P-model hardware (up to +42%, M1); v5 fixed that.

**6. Acceleration specifically: a_max = 6400 m/s² looks unrealistic.** The literature spans about 100 to 15 000 m/s²
(bang-bang equivalent, `PARAMETERS.md`). We swept 80–15 000. The bigger effect is the fixed pick/drop ramp time
(15 vs 60–400 µs), which we also swept. v5 wins in all 192 grid settings × 6 cells [M3].

**7. You tuned on the test set?** No. Tuning used a dev set (seeds 200 000+). Final numbers come from a separate
held-out set (seeds 300 000+) used once. The older held-out set (100 000+) was never used for tuning
(`experiments/seedsets.json`, verified disjoint).

**8. Best of 17 references — isn't that padding with weak baselines?** The best reference is always Tetris or Tetris
with our repair added. The atommovr algorithms lose by much more. We say "the best of 17, which is always Tetris or
Tetris + repair". Choosing the best reference *after* seeing results makes the comparison harder for us, not easier.

**9. How do you know plans are legal?** Every plan of every planner is replayed through one reference checker (no
tone crossing, ≥1 site tone spacing, no tweezer — even an empty one — passing within half a site of an atom, every atom
at an intersection moves). Compiled checkers and the batcher are fuzz-tested against it (`tests/`).

**10. The loss numbers are a model. Does a Monte Carlo agree?** Yes for the plans themselves: with perfect imaging
the simulated first-round loss matches the analytic value in all 90 groups (within 2.5 standard errors). With 0.1%
imaging errors and up to 3 repair rounds, AtomSort still loses significantly fewer atoms in 15 of 18 settings
(5–19%), but on the slowest P-model hardware (Barredo-like) it only **ties** Tetris, and at loading 0.6 its fill
success there is lower (0.08 vs 0.18) [results/m3/closedloop_check.md, section C]. So on very slow per-tone hardware we
claim parity, not an advantage.

**11. Why charge planning time at all? Real systems overlap planning with camera readout.** It is conservative: it
penalises us (our planner is slower than Tetris). If planning overlaps readout, results change by ≤ 0.8 points (M1, T3).

**12. Fill success — do you actually get more defect-free arrays?** Not significantly at N = 46 with 200 paired trials
(old headline: 0.54–0.62 vs 0.48–0.66). Expected loss is lower; the success difference is below what 200 trials can
resolve. We say so.

## C. Limits

**13. Why only simulation?** We have no access to an atom-array lab. The code exports AOD frequency schedules
(`atomsort/v4/rf.py`) so a lab can test it; that is the next step, and the main limitation.

**14. Why not SLMs (holographic parallel assembly)?** Honest answer: where a fast SLM exists, it is probably the better
route. In our simplified model (Lin et al. 2025 timing, 0.4–0.7% loss per atom) the SLM has fewer expected defects in
all 300 settings we tried, and would lose only if its per-atom survival dropped below ≈ 0.96–0.99
[results/m4/SLM_COMPARISON.md]. AtomSort is for AOD-based machines (still most rearrangement setups), for repairing the
few holes an SLM pass leaves, and for zoned machines that move atoms with AODs. We do not claim AOD beats SLM.

**15. What happens at 5000+ atoms?** Up to 8630 atoms v5 never loses to Tetris (113 wins, 7 ties of 120), while the
frozen v4 lost 29 times (up to +293%). But for large, sparsely loaded P-model arrays the margin is only 0.3–1.9% or a
tie, and the big U-model margins partly reflect our Tetris implementation's slow planning [results/m3/SCALING.md].

**16. The P model is slower to sort than Tetris — isn't that a problem for throughput?** Yes for v4 (1.2–4.4× slower).
S2 batching cuts the number of moves, and on slow hardware the selector picks lr1, whose sort time is close to Tetris.
State sort time next to loss whenever you quote a loss number.

**17. Heating builds up when an atom is moved many times; does your loss model capture that?** No. That is a known
limitation; relays move atoms one site at a time, so per-atom move counts stay low (mostly 1–2), but a heating model
could change the margin.

**18. Imaging errors?** At 0.1, 1 and 3% read error v5 still loses 6–18% fewer atoms than the best reference, but at
≥ 1% no planner reaches a defect-free array without the Bayesian occupancy tracker: the imaging pipeline is the
bottleneck there, not the planner [results/m2/imaging.md].

**19. Does the result depend on the loss parameters?** Yes, and we show where it breaks. The most influential is the
hand-off survival: if transfers are ~10× better than assumed (0.999 per moved atom), AtomSort loses to Tetris in many
settings, because saving pick-ups is then worth little. Vacuum lifetime is second (τ = 10 s hurts the P model at low
fill). In the U model v5 wins all 144 one-at-a-time combinations; in the P model 122 of 144 [results/m2/].

## D. Engineering

**20. How fast is it?** Core planner 1.3–7 ms median at ~1000 atoms on a laptop CPU (idle), worst case ≈ 10 ms;
batching adds ≈ 3.5 ms (P) — the gate costs 12 µs. Real control stacks spend ≈ 46 ms on camera readout.

**21. Can it run on an FPGA?** Not as is (Python + numba). The supply and column phases are simple array passes; the
relay A* search is the hard part to port. Planned work, not done.

**22. How do you know the batcher (S2) does not break anything?** It only reorders hops whose footprints are disjoint
(so they commute), each merged move must pass the reference checker, and the final plan is replayed; if anything
differs, the original plan is returned. Tests check final state, hand-off count and legality on random grids.

**23. What did not work?** (i) Longer supply chains alone (T2) gave ≤ 3%. (ii) Refreshing the A* heuristic to speed up
the repair gave no speed-up. (iii) A size-based selector rule gave no gain. (iv) Running all three planners and picking the
best is viable (10.8 ms) but on average slightly worse than the 12-µs gate. All are documented (`EXPERIMENT_LOG.md`, `docs/IDEA_BANK.md`).

## E. Impact and next steps

**24. Who would pay for this?** Neutral-atom hardware companies (e.g. QuEra, Pasqal, Atom Computing, Infleqtion) and
lab groups building large arrays. Value: more usable atoms per cycle, faster cycles. Honest caveat: they have in-house
planners; the open benchmark and the selector are the most transferable parts.

**25. Why should a judge believe a student project over published groups' planners?** Because everything is
reproducible: fixed seeds, one command (`reproduce_all.sh`), every plan legality-checked, every claim traced in
`CLAIMS_CHECK.md`, and the negative results are published next to the positive ones.

**26. What is the single biggest risk to the claim?** That real hardware has a per-move cost or heating behaviour that
makes many-move plans worse than our model predicts. The M1 table already shows how strongly the answer depends on
timing.

**27. What would you do with 3 more months?** (1) A hardware test with a lab (RF export exists). (2) A heating-aware
loss model. (3) A compiled (C++/FPGA) relay repair. (4) Loss-aware target sizing and a re-imaging policy (ideas R3, R1).

**28. Is the code open?** Yes, MIT licence, with tests and CI.

**29. How does this relate to atommovr?** atommovr (Bernien Lab) is the open framework we started from; five of its six
algorithms are our references, run from its source. AtomSort adds a stricter legality model, the charged-loss metric,
new planners and a held-out benchmark.

**30. In one line, what is the result?** In simulation at ~1000 atoms, AtomSort v5 loses fewer atoms than the best of
17 reference planners on every hardware timing we tested (analytic) — by 11–17% on fast hardware and by 2–18% on slow
hardware; in a closed-loop simulation the advantage holds except on the slowest per-tone hardware, where it ties Tetris.
