# NOVELTY — loss-aware atom replacement scheduling for repeated QEC (Milestone Q0)

2026-11-27. Based on the 21 papers in `docs/qec/LITERATURE_QEC.md` (entry numbers #n). Statements about a paper are only
made where it was read verbatim (V); numbers marked [derived] are our own arithmetic from verbatim values.

## 1. Short answer

**The problem is not solved, but its most obvious version is less valuable than it looks.** The open, defensible gap
is narrow and specific:

> Nobody has decided **which** lost sites to refill, **when**, and **with which parallel AOD moves**, under a physical
> transport-time model and a cycle-time budget, and evaluated those decisions at the **logical** level.
> - Experiments refill **every** vacancy **every** cycle, with **individually** streamed moves (#1, #2).
> - Theory assumes replacement is **free and instantaneous** (#6, #7, #8, #9).
> - The only reloading optimiser maximises a storage array's **fill rate** in abstract unit time, with no code and no
>   decoder (#13).
> - The only architecture paper treats reloading as a required **throughput**, not a policy (#14).

Three findings shape the project:
- The objective proposed in the brief (logical error per second) must be changed (Sec. 4).
- On today's slow-cycle hardware the achievable gain is bounded and probably moderate.
- The regime where scheduling should matter most is fast QEC cycles (≈ 1–5 ms) and large codes.

I propose a go/no-go test as the first step of Q1 (Sec. 7) so we do not build a large system on an empty gap.

## 2. What is solved (do not re-do)

| topic | solved by | status |
|---|---|---|
| detecting loss and treating it as (delayed) erasure in the decoder | Perrin et al. #6 (loss-aware MWPM, 2.6% threshold), Baranes et al. #7 (delayed-erasure decoder), Perrin et al. #8 (correlated loss), Liu et al. #9 (envelope MLE), Nishio et al. #11 (LDU-free inference) | mature; we **reuse** (Stim + PyMatching, Perrin-style loss-aware DEM) |
| circuits that turn loss into detectable events and replace atoms as part of SE | standard and teleportation LDUs #6, SWAP-SE and teleportation SE #7, Mid-SWAP #9, role swapping #1 | mature; we take them as given |
| how often to run loss-detecting SE between logical operations | Baranes et al. #7 (~4 logical operations per SE round) | solved at the logical-operation level, **without** physical time |
| replacement during repeated QEC in hardware | Atom Computing #1 (toric code, 90 cycles), #2 (41 rounds) | demonstrated, with a **fixed** schedule |
| continuous reservoir reloading hardware | Chiu et al. #3 (300,000 atoms/s), Li et al. #4 (500 extractions/s) | demonstrated; no QEC |
| where loss risk lands (deposition) | CAST #15 | solved for routing and deposition, not for repair |
| loss-aware layout, routing and AOD tone budgets for FTQC | Sharma et al. #14 | solved for creating less loss; no refill policy |
| which storage-array rows/columns to reload in one parallel AOD step | Aoyama & Ino #13 | solved for **fill rate** in unit time; no QEC |
| evacuating the logical qubit to a fresh array instead of refilling in place | Kobayashi & Nagayama #12 | proposed (space overhead) |

## 3. What is open (with evidence)

1. **Replacement time and AOD parallelism inside the QEC loop.**
   - Every theory paper replaces atoms instantly (#6–#9).
   - Baranes et al. state the trade-off, "frequent replacement reduces logical error … but might extend circuit
     duration", but do not simulate the time cost (#7).
   - Wang et al. list "transport scheduling, zone coordination, and replenishment" as open (#16).
   - The Atom Computing outlook asks for "flexible parallelization of atom movement" (#1).
2. **Sequential refill in today's experiments.** Atom Computing's service streams instructions "to individually move
   the necessary atoms" (#2, V); SZ→MZ refill takes about 30 ms per cycle against an 80–150 ms SE circuit (#1, Ext.
   Data Fig. S1, V).
3. **Which losses to repair first.** CAST shows that where loss lands changes the logical error rate (#15), but nobody
   prioritises *repair* by logical damage. Today all vacancies are filled (Atom Computing prioritises "the MZ" over
   the SZ, not one lost qubit over another).
4. **No time-aware logical metric for replacement.** Results are per cycle (#1, #6, #7) or per program (#14). Nobody
   reports error together with throughput as a function of the replacement policy.

## 4. A correction to the brief: "logical error per second" is the wrong objective on its own

For a memory, the logical lifetime in seconds is T_cycle / ε_cycle. In today's neutral-atom systems errors are
dominated by **operations**, not by idle time (#1, Table S1, V: idle loss 2.3×10⁻³ s⁻¹ and idle Z 5.1×10⁻³ s⁻¹,
against 9.6×10⁻³ loss per CZ gate). A policy that simply *slows the cycle down* therefore **lowers** the logical error
per second and **lengthens** the lifetime in seconds, while doing less error correction. Atom Computing exploit exactly
this: an interleaved 0.5 s wait per cycle in the repetition code gives a tens-of-seconds memory (#1).

**Proposed objective.**
- Report the pair (ε_cycle, T_cycle), i.e. logical error per QEC cycle and the time per cycle, as a Pareto front.
- Use one of two scalar summaries fixed in advance:
  - (i) for a computation of N logical cycles: failure probability 1 − (1 − ε_cycle)^N **and** wall time N·T_cycle;
  - (ii) the "logical clock rate at a target error": the largest 1/T_cycle with ε_cycle ≤ ε*.
- Also report lifetime in cycles and the overhead (time and reservoir atoms per cycle).
- Report logical error per second only alongside the cycle rate.

A policy only "wins" if it moves the Pareto front: lower error at the same cycle time, or a faster cycle at the same
error.

## 5. How much is there to gain? (honest prior, before any simulation)

All numbers here are [derived] from verbatim values in #1, #2, #5, #14:
- **Vacancies per cycle** ≈ λ·(2d² − 1), with λ ≈ 2–4% atom loss per atom per cycle (4 CZ per atom at
  9.6×10⁻³ per gate, plus MCM loss 0.35–0.95%):
  - d = 5: 1–2; d = 7: 2–4; d = 11: 5–10; d = 15: 9–18.
- **Sequential refill time** ≈ vacancies × (pick + drop + transit) ≈ vacancies × 0.2–1 ms (pickup about 50 µs in #14;
  handoff about 200 µs [S, #19]; transit from AtomSort's time model).
- **Slow-cycle hardware** (Atom Computing, SE circuit 80–150 ms, refill about 30 ms including software):
  - parallel batching can remove at most the move part of the 30 ms, so the cycle time falls by roughly 5–25%;
  - the error per cycle barely changes (idle error during 25 ms ≈ 10⁻⁴ per atom, against ≈ 10⁻² of gate error per atom
    per cycle);
  - **expected gain: modest and mostly in throughput.**
- **Fast-cycle hardware** (Harvard-style 4.45 ms rounds with 2.57 ms transport [S, #5]; sub-ms targets in #10):
  - sequential refill of 2–18 vacancies costs 1–18 ms, comparable to or larger than the cycle itself;
  - here batching, deferral and prioritisation can change the cycle time by tens of percent or more;
  - **expected gain: large, if deferred holes do not hurt the logical error too much.**
- **Deferral risk.** Holes are erasures. With λ = 2–4% per cycle, holes left unfilled accumulate quickly. Deferring
  a hole costs error in every cycle it stays open, and Kobayashi & Nagayama (#12) show that accumulating erasures
  destroy the threshold. "Fill everything every cycle, but in parallel" may be near-optimal. That would itself be a
  publishable, useful negative result, and it is the first thing the Q1 gate tests.

## 6. Candidate ideas, compared with the published pipelines

| # | idea | better than the literature? | verdict |
|---|---|---|---|
| I1 | **Budgeted, distance-aware, batched replacement (BDB).** Each cycle: (a) compute each hole's logical damage as the drop in **effective code distance** (shortest logical path in the decoding graph with erased qubits at weight 0, a cheap graph computation); (b) choose which holes to fill within a time budget, most damaging first, deferring holes that do not shorten the distance; (c) execute the chosen refills as **parallel AOD batches** from the reservoir with AtomSort's planner and legality checker; (d) give deferred holes to the loss-aware decoder as known erasures. Tuned on dev; evaluated on (ε_cycle, T_cycle). | Yes, if the gate passes. It adds the three things missing everywhere: a physical time model, AOD parallelism and logical-damage priority. Unlike #13 it optimises the logical qubit, not a fill rate; unlike #15 it prioritises *repair*; unlike #1/#2 it batches and can defer; unlike #6/#7 it pays for time. | **Recommended.** |
| I2 | Parallel AOD batching of SZ→MZ refill moves only (I1 part c). | Yes over #1/#2 (sequential); overlaps #13 (parallel reloading of a storage array). | Keep as the **strongest simple baseline** and as a component; not a paper on its own. |
| I3 | Adaptive SZ reload cadence (when to reload the reservoir from the MOT), accounting for the refill "bumps". | Small: #1 shows reloading every 10 cycles has no significant logical cost. | Low priority, folded into I1's time budget. |
| I4 | Evacuation by code deformation (#12). | Already proposed. | Not ours; a possible comparison only. |
| I5 | Lookahead / MPC or learned policy on top of I1. | Only if I1 shows headroom that a greedy rule cannot capture. | Optional, Q3 (d). |
| I6 | New loss-aware decoder. | No: #6–#9 are strong; the brief's rule 3 says reuse. | Rejected. |
| I7 | Risk deposition and routing. | Done by #15 and #14. | Rejected. |

**Why I1 and not something more ambitious.**
- I1 is the only idea that is both open (Sec. 3) and directly built on what AtomSort does well: legal, parallel,
  loss-aware AOD planning with a calibrated time model.
- Its priority signal (drop in effective distance) is cheap, explainable and code-agnostic. I found no paper using it
  to schedule replacement.

**What would make I1 fail, and how we would know:**
- deferral never pays (holes too costly), so the best policy is "fill all, in parallel" (= I2);
- refill time is dominated by imaging, software and cooling, not by moves (Li et al. #4: LAC, imaging and cooling are
  "over 90% of the cycle time"; Atom Computing's refill includes a ~20 ms software buffer #1), so better moves barely
  change T_cycle.

## 7. Proposed plan change: a go/no-go gate at the start of Q1

Before building the full co-simulator (Stim + loss process + AtomSort transport + policies), run a **headroom test**
on a rotated surface code (d = 3, 5, 7) with Table S1 noise (#1) and a loss-aware MWPM decoder (Perrin-style), at two
time profiles: slow (Atom Computing, 80–150 ms SE) and fast (Harvard-like, about 5 ms).

| policy | meaning |
|---|---|
| ORACLE | free, instantaneous replacement every cycle (the theory assumption) |
| SEQ-ALL | refill every vacancy every cycle with sequential moves (today's experiments) |
| PAR-ALL | refill every vacancy every cycle with parallel AOD batches (I2) |
| LAZY-k | refill every k cycles (k = 2, 3, 5), holes kept as erasures meanwhile |

**Go** if, in some realistic regime, the space between SEQ-ALL and ORACLE on the (ε_cycle, T_cycle) plane is large
(e.g. ≥ 20% in cycle time at equal error, or ≥ 20% lower error at equal cycle time) **and** PAR-ALL does not already
close most of it. Otherwise **stop** and report "simple parallel refill is near-optimal", per rule 5.

## 8. Scope and validation commitments for Q1 (if go)

- **Codes:** repetition code (sanity check), rotated surface code d = 3–7 (then 9–11 if the gate passes).
- **Validation:** reproduce Perrin et al.'s ≈ 2.6% loss threshold at zero depolarizing noise with our loss model and
  decoder before any policy result.
- **Parameters:** Table S1 of #1 (verbatim), Sharma et al. #14 timings, AtomSort `PARAMETERS.md` transport. Every
  value is cited; derived values are marked.
- **Seeds:** dev ≥ 500,000, held-out ≥ 600,000 (to be fixed in `experiments/seedsets_qec.json`).
- **New code:** `atomsort/qec/` only; v5.0 untouched.

## 9. What I could not read

- arXiv:2609.20549 ("Scalable logical qubits"): HTTP 404.
- For #3, #5, #7, #9 and #11 some sections came only as summaries. Their [S] numbers are not used as parameters.
- The PRX published version of #2 was not compared with arXiv v1.
- Perrin et al.'s code link (Zenodo) is unverified.

## Addendum (2026-11-27): novelty re-check before writing the paper (user decision 6)

Searched for work since September 2026 on atom replacement / refill scheduling during QEC (three broad web searches;
two new candidates read from the arXiv HTML by a reader agent, quotes checked against the abstract pages):

| paper | what it does | closes our gap? |
|---|---|---|
| Hartweg, Piñeiro Orioli, Perrin, Crew (QPerfect), arXiv:2607.28149, "Efficient atom rearrangements for QEC primitives with a single AOD" (Jul/Aug 2026) | AOD "stroke" schedules (shear/rotate/reflect) that implement logical gates (transversal H, fold-transversal S) on the rotated surface code; O(log d) strokes, O(d^{1/3}) constant-jerk time | **No.** No lost atoms, no refill, no logical error rate (physical move metrics only). Useful related work for AOD stroke parallelism. |
| Chen et al., arXiv:2605.30765, "Real-Time QEC System Stack" (May 2026, white paper) | six-layer architecture; says a frame manager should track occupancy and decide "whether the logical scheduler should request atom replacement from a reservoir region" | **No.** An interface/position statement; no algorithm, its benchmarks explicitly omit atom loss. Supports the claim that the scheduling layer is recognised but unaddressed. |

No paper found (search index up to late Nov 2026) that schedules refill moves under an AOD time model and evaluates
the result with a loss-aware decoder. The gap stated above stands. Caveat: web search indexes lag arXiv by weeks;
a direct listing scan of quant-ph Oct–Nov 2026 was not possible from this environment.

## Addendum 2 (2026-11-27): arXiv quant-ph listing scan, 1 Oct – 27 Nov 2026

Method: arXiv API, `cat:quant-ph` with `submittedDate:[20261001 TO 20261127]`, nine keyword queries (atom loss, atom
replacement, reloading, replenish*, refill*, lost atoms, reservoir+atom, rearrangement+error correction,
leakage+neutral atom+erasure) plus one broad query (neutral atom / Rydberg / tweezer × error correction / logical /
surface code / rearrangement / transport / shuttling); 32 unique papers, abstracts read; titles filtered by loss /
reload / refill / reservoir / vacancy / rearrangement in the abstract.

| paper | topic | relevance |
|---|---|---|
| Murri, arXiv:2610.38283 | maximal-matching mixture decoder for correlated atom loss, [[144,12,12]] Gross code | decoding (solved layer); cited in related work |
| Bi et al. (Puri), arXiv:2611.28219 | foliated surface codes optimal against skip-gate leakage/loss | loss-detecting circuits; cited |
| Hou & Ravi, arXiv:2611.26173 ("Ellis") | exact Pauli-frame simulation under loss and **reloading** (per-shot masks) | supports our simulation method; cited in Model |
| Cheng & Liang, arXiv:2611.19994 (NEAT) | AOD transport compilation between storage and entanglement zones | gate routing, not refill; cited |
| arXiv:2610.21609, 2610.27053 | fast parallel SLM rearrangement (assembly, 2078-site array) | initial assembly; not QEC refill |
| arXiv:2611.06613 | cryogenic suppression of correlated (avalanche) loss | reduces loss rates; context |
| arXiv:2611.12098 | globally driven dual-species FT architecture | no loss/refill scheduling |
| arXiv:2611.17652 (QDPU) | FPGA rearrangement unit | already cited (murali2026) |

**Conclusion:** no new work schedules which vacancies to refill, when, and with which AOD moves during repeated QEC, or
evaluates refill timing at the logical level. The gap stated above stands. Limitation: keyword search over the arXiv
API; papers that use none of the keywords in their abstract could be missed.
