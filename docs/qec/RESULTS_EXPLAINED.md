# RESULTS EXPLAINED — what we found, in plain English

Source tables: `results/q3/RESULTS_Q4.md` (held-out co-simulation, d = 5–11) and `results/q4/scaling.md` (timing-only,
d = 5–25). All held-out numbers come from seeds that were never used for any choice. "Scenario" = fast cycle timing
combined with Atom Computing's loss rates; no machine has both today.

## 1. The question

During repeated error correction atoms get lost. Experiments refill the holes from a reservoir every cycle. Refilling
takes time, which slows the logical clock. We asked: how much time does it take, how much of that time could a better
move scheduler save, and does any smarter choice (refilling fewer holes, or the most harmful ones first) pay off?

## 2. Five findings

**(1) Refilling is necessary: every lost atom must be replaced, quickly.**
Without refilling, the logical qubit is lost almost surely within 1000 cycles in every lossy setting (NONE: 100%
failure). Refilling only ancillas (ANC-ONLY) is still 100%. Refilling every hole every cycle (SEQ) brings ε per cycle
down 5–360× (slow d = 9: 4.10% → 0.067%).

**(2) The time spent refilling costs (almost) no logical error.**
ORACLE (free, instantaneous refill) and SEQ (today's one-at-a-time refill, 6–31% of the cycle) fail on the same shots
(at most 3 different shots out of 2000–4000). Idling a few extra ms barely hurts, because neutral-atom errors come from
operations, not from waiting. So the *only* thing a better scheduler can buy is a faster clock, not a lower ε.

**(3) On cited hardware, better moves save very little time.**
Our BATCH2D (fewest legal 2D AOD moves) beats Harvard-style row-by-row refill (PAR) by 0.2–0.7% of the cycle on the
Atom Computing profile and 0.2–1.0% on the fast profile, with identical failing shots. The reason: moves are only
1.2–6% of the cycle; software latency, imaging and fixed overhead dominate. Even a perfect move scheduler
(IDEAL-MOVES) would save only 1.2–6% over PAR there.

**(4) Deferring refills never pays.**
Leaving some holes for later saves time but costs much more error: LAZY-2 (refill every second cycle) is significantly
worse in 7 of 8 lossy cells (up to 2× ε); our budgeted BDB with 1 batch is 4–16× worse; with 2 batches it is
significantly worse at scenario d = 11; with 3 batches (chosen on dev) it equals BATCH2D. Which hole is filled first
(distance-aware, data-first, ancilla-first, boundary-first, random) makes no significant difference. Conclusion: the
experiments' "refill everything, every cycle" is the right policy; the remaining freedom is only *how* to move.

**(5) Scheduling matters where moves dominate: fast cycles, many holes.**
In the scenario, BATCH2D saves 2.3/4.4/6.9% of the cycle at d = 7/9/11 (held-out, identical failing shots). The
timing-only model (validated against the co-simulation within 1.3%) extends this: at d = 25 PAR's moves are 34% (fast)
and 53% (scenario) of the cycle, and BATCH2D saves 8.5% and 24.4%. Sensitivity at scenario d = 9: slower transport
or a farther reservoir raise the saving to 6–8%, doubled loss to 8.8%, an FPGA control stack to 5.0%; slow waveform
streaming shrinks it to 2.0%.

## 3. Versus the best published approach

Aoyama & Ino's parallel reloading (AOYAMA, ported faithfully) is the fastest scheduler at large d, but only because it
re-places occupied atoms inside its block move for free. In a code patch that destroys the data atom's state unless
the state is moved to the fresh atom. Charging that transfer (AOYAMA-ST: one gate layer of time plus two CZ gates of
error) makes it slower than BATCH2D on the Atom Computing profile at every d (752 vs 655 ms at d = 11) and in the
scenario up to d = 13, and significantly worse in ε in 4 of 11 cells. It stays 0–1.2% faster on the fast profile
and in the timing model is faster than BATCH2D at every fast-profile distance and from scenario d = 15 on. A block planner that avoids re-placing
occupied data atoms is the natural next step.

## 4. What this means

- For experimentalists: on today's machines, cut software latency and fixed overhead first; move scheduling is a
  1% effect. Keep refilling every hole every cycle.
- For planner designers: AOD batching becomes a first-order lever (10–25% of the cycle) only once cycles are a few ms
  and tens of holes appear per cycle (large codes, high loss).
- For theorists: modelling refill as instantaneous is safe for the logical error rate per cycle; it is not safe for
  the logical clock rate.

## 5. How much to trust it

Comparisons are exact-paired (same random numbers), held-out, and decoded identically. Absolute ε values are
pessimistic because our matching decoder reaches a 1.4–1.6% loss threshold vs Perrin et al.'s 2.6%. The fast-profile
refill timing comes from an architecture study, not a measured refill. See the paper's Limitations and JUDGE_QA.md.
