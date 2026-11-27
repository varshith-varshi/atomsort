# JUDGE Q&A — the 25 hardest questions an expert would ask (and honest answers)

Numbers refer to `results/q3/RESULTS_Q4.md` (held-out, fixed-pairing simulator) and `results/q1/GATE_DECISION.md`.
"Scenario" = FAST_ACLOSS (fast timing + Atom Computing loss rates): not a measured machine.

## A. Is the problem real and new?

**1. Hasn't atom replacement during QEC already been done?**
Yes, in hardware: Atom Computing refill ancillas every cycle and reload their storage zone every 10th cycle (up to 90
toric-code cycles); Harvard refill rows in parallel. What nobody had done is decide *which* holes to refill, *when*
and *with which parallel AOD moves* under a transport-time model, and measure the effect with a loss-aware decoder.
Our contribution is that measurement, and the main answer is "on today's hardware it matters little".

**2. Your headline is a small number. Why is this a paper?**
Because it is a quantified negative result with a map of where it stops being negative. Experiments spend 6–31% of the
cycle on replacement; we show that on cited platforms ≤ 2–6% of the cycle is addressable by any move scheduler (the
rest is software latency, imaging and fixed overhead), that deferring refills never pays, and that move time becomes
a first-order cost (13–53% of the cycle, d = 9–25) only for fast cycles with high loss. That tells hardware groups to
fix latency first and tells planner authors where their work matters.

**3. What did the latest literature check find?**
Re-checked on 2026-11-27 (NOVELTY.md addendum). Closest new items: QPerfect's single-AOD rearrangements for logical
gates (2607.28149, physical metrics only, no refill) and a QEC system-stack white paper (2605.30765) that names
reservoir-replacement scheduling as a scheduler responsibility without an algorithm. Neither closes the gap.

## B. Simulation correctness

**4. How do you put atom loss into Stim, which only does Pauli errors?**
Gate-cancellation picture: gates on a missing atom do nothing. In the Pauli frame this equals known Pauli errors —
erasures on data, random ancilla outcomes, and partial-stabiliser "hooks" for ancillas lost mid-round. Every effect is
computed exactly (one noiseless Stim run per injection point) and checked to be graph-like. See HOW_IT_WORKS.md §2.

**5. Your decoder reaches a 1.4–1.6% loss threshold, Perrin et al. report 2.6%. Why trust anything?**
The gap is diagnosed: with exact loss locations we reach 2.2–2.5%, so it is how mid-round hook errors are handed to a
matching decoder (plus a different gate order). Every policy is decoded identically, the gate conclusions held with
both decoders, and our claims are *comparative*. Absolute logical error rates are pessimistic; we say so.

**6. You found a bug late. What was it and what changed?**
Policy-dependent coins (refill failure, state-transfer noise, random priorities) were drawn one at a time from the
main random stream, which shifted every later loss and Pauli draw. Policies were therefore only weakly paired (PAR
and SEQ, which refill identically, shared ~1/3 of failing shots) and some cells showed noise-level inversions, e.g. the
free ORACLE looking worse than SEQ. Fix: fixed-shape coin arrays per round, a separate policy stream. Now ≥ 99.5% of
failures coincide. Dev selection and the held-out run were repeated; cycle times did not change; the old results are
archived (results/q3/weakpair_secondpass/). Conclusions about T did not change; ε comparisons became much sharper.

**7. Isn't re-running the held-out set a form of tuning on it?**
No parameter was changed after seeing held-out data: the budget B was re-selected on dev with the rule fixed in
advance (it came out the same, B = 3), the shot counts are the pre-registered ones, and the change is a correctness
fix to random-number bookkeeping found by a dev-seed diagnostic. Both runs are logged.

**8. Are shot counts enough?**
For ε differences between move schedulers: yes, because pairing is now exact — PAR and BATCH2D fail on *identical*
shots as SEQ in all 11 held-out configurations (zero discordant shots; IDEAL-MOVES ≤ 1, ORACLE ≤ 3), so the claim
"no ε difference" is exact for these seeds, not a weak non-rejection. For deferral policies the occupancies diverge, so those tests are ordinary paired
tests with 2000–4000 shots; we report CIs.

**9. Why surface-code memory only?**
It is the setting of the replacement experiments we model. Logical gates, multiple patches and transversal moves would
add transport demand; we list this as a limitation, not a result.

## C. Parameters

**10. Where do the timings come from?**
SLOW: Atom Computing Table S1 and Ext. Data Fig. S1 (verbatim), software latency "< 10 ms" (Muniz et al.). FAST:
Bluvstein's 4.45-ms round with Sharma et al.'s step times (verbatim) because Bluvstein gives no refill duration, and
Dadpour's 0.82-ms software split. All in PARAMETERS.md with [derived] marks.

**11. 18 ms of Atom Computing's 30-ms refill block is "unattributed". Doesn't that decide your result?**
It is charged identically to every policy except ORACLE/IDEAL-MOVES, so it cannot create a difference between
schedulers; it only shrinks the share of the cycle that moves can address. The IDEAL-MOVES column shows the best any
move scheduler could do regardless.

**12. Is your scenario (fast timing + high loss) realistic?**
It is a what-if, labelled as such everywhere. Its loss rates are measured (Atom Computing), its timing is measured
(Harvard + Sharma); no machine has both today. It is the regime where scheduling matters, which is why we show it.

**13. How sensitive are results to the transport model?**
One-at-a-time sensitivity (scenario d = 9): slower moves (a_max 891 m/s²) and a 100-µm reservoir gap raise BATCH2D's
saving vs PAR to 6–8%; FPGA-class software (t_soft = 0) to 5%; streamed waveforms (9.3 ms) shrink it to 2%; halving
loss to 2%, doubling loss to 9%. The ordering of policies never changes.

## D. Baselines and fairness

**14. Is PAR a straw man?**
No: it is Harvard's published procedure ("one parallel step per row"). SEQ is Atom Computing's ("individually move").
We implemented the strongest published algorithm we could find, Aoyama & Ino's, from the authors' C++ (299/300
identical outputs).

**15. AOYAMA beats your BATCH2D on time. Why is it not the winner?**
Aoyama & Ino optimise a storage array: their block move re-places occupied sites. In a QEC patch re-placing an occupied
data atom destroys its state unless the state is transferred. As ported (re-placement free) it is the fastest at large
d. With the state transfer charged (AOYAMA-ST: one gate layer of time, two CZ of error and loss) it is slower than
BATCH2D on SLOW at every d (up to +15% at d = 11) and in the scenario at d ≤ 11, and its logical error is significantly
worse than BATCH2D's in 4 of 11 held-out cells (slow d = 7/9/11: 121/60/36 vs 112/53/21 fails; scenario d = 7: 89 vs
82). On FAST it is 0–1.2% faster than BATCH2D (few data atoms re-placed, no measurable error there), and in the
timing-only model it is faster than BATCH2D at every fast-profile distance and from scenario d = 15 on. We
report both, and we say that a QEC-aware block planner is a promising direction, not something we have shown.

**16. Why not compare against a learned / RL scheduler?**
The ablations show the remaining decision (which hole to defer) has no payoff: all priorities tie, and any deferral
budget small enough to save time costs significant logical error. A learner cannot extract value that the bound
(IDEAL-MOVES) shows is not there on cited hardware.

## E. Our methods

**17. What exactly is BATCH2D, and is it optimal?**
It covers all holes with the fewest legal row×column AOD steps on the checkerboard lattice (data at odd-odd, ancillas at
even-even coordinates, so a data hole and an ancilla hole always share a step). Minimum AOD cover is NP-complete in
general (Decataldo et al.); we use a greedy cover and report its gap to IDEAL-MOVES (it removes 10–47% of the SEQ→IDEAL-MOVES move time,
the rest is per-step pickup/transit that any step pays).

**18. BDB was the "big idea". It did not work. Why keep it?**
It is the honest test of the idea we proposed in Q0: does it pay to defer low-damage holes? Answer: no. B = 1 saves 0.5–8% time and multiplies logical error 4–16× (held-out); B = 2 saves 0.1–4% and is significantly worse
at scenario d = 11 (p = 0.039) and borderline at slow d = 9 (p = 0.05); B = 3 (chosen on dev) equals BATCH2D within
1–11 discordant shots. The distance priority ties with
data-first, ancilla-first and random. This is a result, so it stays, framed as an ablation.

**19. Why does deferral hurt so much?**
An empty data site is an erasure *every* round it stays empty, and a missing ancilla makes its checks random; a
deferred hole is therefore far more expensive than the time saved, while the refill time itself costs almost nothing
in error (ORACLE, with zero refill time, differs from SEQ by ≤ 3 shots). LAZY-2 (refill every second cycle) is
significantly worse than SEQ in 7 of the 8 lossy held-out cells (e.g. slow d = 11: ε 0.065% vs 0.032%). Atom Computing's per-cycle refill is
already the right policy.

**20. Is the effective-distance priority computed correctly?**
Dijkstra on the decoder's matching graph with edges touching empty sites at zero weight (tests); its ranking differs
from the simple orders, but since no budget that defers anything is safe, the ranking does not matter.

## F. Claims and limits

**21. What is your single headline claim?**
On published neutral-atom hardware, better transport scheduling of atom replacement can shorten the QEC cycle by at
most a few percent (BATCH2D vs PAR: 0.2–1.0% cited; 2.3–6.9% in the scenario at d = 7–11) with no change in logical
error (identical failing shots), the time spent refilling costs no measurable logical error, and no refill-deferral
policy we tried is safe. Latency and fixed overhead, not moves, dominate replacement cost.

**22. When does scheduling matter, then?**
When move time is a large share of the cycle: fast cycles (≈ 5 ms), many holes per cycle (high loss or large d) and
long transport. Timing-only scaling: PAR move share 2→34% (fast) and 4→53% (scenario) from d = 5 to 25, where BATCH2D
saves up to 8.5% and 24.5%.

**23. Why not logical error per second?**
It rewards slowing down: neutral-atom errors come from operations, not idle time, so a slower cycle has fewer errors
per second while doing less correction. We report the (ε per cycle, T) pair, logical clock rate at target error, and
failure probability plus wall time for N cycles.

**24. Could an FPGA control stack change the conclusion?**
It removes software latency (sensitivity "fpga"), which makes moves a larger share and raises BATCH2D's saving vs PAR
(scenario d = 9: 4.4% → 5.0%). It does not create value for deferral.

**25. What would you do next with more time?**
(a) A QEC-aware block planner (Aoyama-style blocks that never re-place occupied data atoms); (b) decoding beyond
d = 11 with a correlated decoder to close the threshold gap; (c) multi-patch workloads with logical gates, where
reservoir contention and transport distance grow.
