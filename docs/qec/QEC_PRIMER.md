# QEC PRIMER — quantum error correction for an AtomSort developer

You know Python, algorithms and (from AtomSort) how atoms are moved in tweezer arrays. This primer builds up, step by
step, everything needed to understand the "loss-aware atom replacement" project. No prior quantum error correction
(QEC) is assumed. Words in **bold** are terms you will meet in papers; each is defined where it first appears.

---

## 1. Why error correction at all

A **qubit** is a two-level quantum system (states |0⟩ and |1⟩, and any superposition). In our hardware each qubit is
one atom in one tweezer. Physical qubits fail: about 1 in 100 to 1 in 1000 operations goes wrong. Useful algorithms
need billions of operations without a failure. The only known way to get there is to spread one **logical qubit**
over many **physical qubits** and keep detecting and correcting errors as they happen. That is QEC.

The classical analogy is the **repetition code**: store a bit three times (000 or 111). If one copy flips (010) you
can still read the majority (0). Quantum mechanics adds two complications:

1. You may not look at the data directly (measuring a qubit destroys its superposition).
2. There are two kinds of errors, **bit flips (X)** and **phase flips (Z)** (and their combination Y).

## 2. Stabilizers: checking without looking

Instead of reading the data qubits, we measure **parities**: e.g. "are qubits 1 and 2 equal?" (the operator Z₁Z₂).
A parity tells you whether an error happened *between* two qubits without revealing the stored value. Such a parity
check is a **stabilizer**. Its outcome (+1 = fine, −1 = something flipped) is a **syndrome bit**.

To measure a stabilizer we use an extra **ancilla** (helper) qubit:
1. reset the ancilla to |0⟩;
2. apply two-qubit gates (**CNOT** or **CZ**) between the ancilla and each data qubit in the check;
3. measure the ancilla. Its result is the parity.

One full pass over all stabilizers is a **QEC cycle** (also **round** of **syndrome extraction**). Cycles repeat as
long as the logical qubit must live. Between cycles nothing is read from the data qubits.

**Detectors.** A single syndrome bit can be −1 because of an old error that is still there. What really signals a
*new* error is a *change* of a syndrome bit from one round to the next. Such a change is called a **detection event**
(or a fired **detector**).

## 3. The surface code

The workhorse of real experiments is the **surface code**: data qubits on a d × d grid (d = **code distance**), with
ancillas in between measuring 4-body X-parities and Z-parities in a checkerboard pattern ("**rotated surface code**":
d² data + d² − 1 ancillas = 2d² − 1 atoms; d = 3 → 17 atoms, d = 5 → 49, d = 7 → 97).

- The **distance d** is the smallest number of physical errors that can corrupt the logical qubit without being
  detected. A distance-d code corrects any ⌊(d−1)/2⌋ errors.
- A **logical error** is an error chain that stretches from one boundary to the opposite one: the syndrome looks
  clean but the logical value has flipped.
- The **toric code** (Atom Computing 2026) is the same idea on a doughnut-shaped (periodic) lattice.

## 4. Decoders and thresholds

The **decoder** is classical software that reads all detection events and guesses the most likely errors. The
standard one is **minimum-weight perfect matching (MWPM)**: detection events come in pairs at the ends of error
chains; the decoder pairs them up so that the total "length" (weighted by error probabilities) is minimal. The
standard library is **PyMatching**. Others: union-find, belief propagation, maximum-likelihood (MLE, slow), neural
networks.

**Threshold.** If the physical error rate p is below a **threshold** p_th, making the code bigger (larger d) makes the
logical qubit *better*: the logical error per cycle falls roughly as (p / p_th)^((d+1)/2). Above threshold, bigger is
worse. The **suppression factor Λ** is how much the logical error falls when d grows by 2 (Google: Λ ≈ 2.1; Harvard
neutral atoms 2025: Λ ≈ 2.14).

**Simulation.** We do not simulate full quantum states (impossible for 100 qubits). Because the relevant circuits are
**Clifford** circuits with Pauli noise, a **stabilizer simulator** samples them extremely fast. The standard tool is
**Stim** (Gidney): you write the circuit with noise channels, Stim samples millions of shots of detection events, and
PyMatching decodes them.

## 5. Erasures: errors you know about

An **erasure** is an error at a *known location*: you don't know what happened to the qubit, but you know *which*
qubit is bad. Erasures are much easier to correct: a distance-d code can survive d − 1 erasures (vs about d/2
unknown errors), and the erasure threshold is much higher: 50% for the surface code in the idealised "code capacity"
setting (perfect syndrome measurement), against about 10% for unknown bit flips in the same setting; with realistic
circuits both drop (to a few percent for erasures and about 1% for Pauli noise). Decoders exploit erasures by giving the affected edges weight zero (or
probability ½). Hardware groups engineer errors to become erasures (**erasure conversion**).

## 6. Atom loss — the error at the heart of this project

In neutral atoms, an atom can simply **disappear** from its tweezer: background-gas collisions (vacuum lifetime τ),
heating, imperfect transport, or decay during the Rydberg gates. Recent experiments report atom loss as a dominant
error source (one paper: over 40% of physical errors).

Loss is *worse* than a normal error and *better* than an unknown error:
- worse, because the qubit is gone: every later gate with it does nothing, so the error **spreads** to the checks it
  takes part in, round after round, until it is noticed and fixed;
- better, because loss can be **detected** (take an image, or use a **loss detection unit (LDU)**, a small circuit
  that reveals whether an atom is present) and then treated like an erasure.

**Delayed erasure.** A loss is usually detected *later* than it happened (at the next image or LDU). The decoder knows
"this atom was lost at some time in the last k steps", not exactly when. Special decoders handle this
(**delayed-erasure decoders**, Baranes et al. 2026; adaptive matching, Perrin et al. 2025).

**Thresholds for loss.** Perrin, Jandura & Pupillo (2025) find a loss threshold of about 2.6% per atom per cycle (with
no other noise) for the surface code with LDUs and a loss-aware decoder; the threshold decreases linearly as other
noise is added.

## 7. Replacement — where AtomSort comes in

Detecting a loss is not enough: the site stays **empty**, so the code permanently has a hole. If holes **accumulate**,
the code breaks: Kobayashi & Nagayama (2024) show that without refilling there is no threshold at all. So lost atoms
must be **replaced** with fresh atoms from a **reservoir** (a storage zone of spare atoms), moved in by AOD tweezers —
exactly the kind of move AtomSort plans.

Replacement costs:
- **time**: imaging, moving, cooling and re-initialising the new atom; during this time every other atom idles and
  can decohere or be lost (this is the same "planning/sorting time costs atoms" logic as in AtomSort);
- **disturbance**: moving tweezers near active qubits can heat or dephase them;
- **reservoir atoms**, which run out and must be reloaded from the magneto-optical trap (MOT).

So there is a real **scheduling** question: *which* empty sites to refill, *when* (every cycle? every k cycles?),
*how* (which reservoir atom, which parallel AOD moves), and *how much cycle time to spend* on it.

**What "better" means (the project's objective).** A policy is judged by two numbers together: the **logical error per
cycle** ε_cycle and the **time per cycle** T_cycle. We plot them as a trade-off curve (a Pareto front): a policy wins
only if it gives lower error at the same cycle time, or a faster cycle at the same error. Two summaries:
- the **logical clock rate at a target error**: the fastest cycle (largest 1/T_cycle) with ε_cycle ≤ ε*;
- for a computation of N cycles, the **failure probability** 1 − (1 − ε_cycle)^N together with the **wall time** N·T_cycle.

Why not simply "logical error per second"? In neutral atoms almost all errors come from *operations* (gates,
measurements), very few from waiting. A policy that just waits longer between cycles therefore gets *fewer* errors per
second, while doing less error correction. Atom Computing even use this on purpose: a 0.5 s pause per cycle gives a
memory that lives for tens of seconds. So errors per second, on its own, would reward slowness.

## 8. The words you will see in the papers (glossary)

| term | meaning |
|---|---|
| data qubit / ancilla | qubit storing the code / helper used to measure a stabilizer |
| syndrome, stabilizer | parity check and its ±1 outcome |
| round / cycle | one full syndrome-extraction pass |
| detector / detection event | a syndrome change between rounds = evidence of a new error |
| code distance d | minimal number of errors causing an undetected logical error |
| logical error rate (per round) | probability the logical qubit is corrupted per QEC cycle |
| threshold | physical error rate below which bigger codes help |
| Λ (Lambda) | logical error reduction when d → d + 2 |
| MWPM, PyMatching | the standard matching decoder and its library |
| Stim | fast stabilizer circuit simulator (with `HERALDED_ERASE` etc. for flagged errors) |
| erasure | error at a known location |
| atom loss, LDU | atom disappears; circuit/image to detect it |
| delayed erasure | loss known only some time after it happened |
| reservoir / storage zone (SZ) | region holding spare atoms for replacement |
| MOT | magneto-optical trap: the cold-atom cloud that refills the reservoir |
| mid-circuit measurement (MCM) | measuring some qubits (ancillas) while others keep their state |
| role swap | data and ancilla atoms exchange roles to spread heating/loss |
| logical lifetime | expected number of cycles (or time) until the logical qubit fails; in seconds it can be inflated by slow cycles |

## 9. How this maps to code we will write (preview of Q1)

```
for each cycle:
    Stim: run one round of syndrome extraction with Pauli noise + loss on present atoms
    loss process: atoms disappear (rates from experiments); detection via image/LDU (delayed)
    policy (OURS): choose which empty sites to refill, from which reservoir, with which AOD batch (AtomSort planner),
                   and how long to pause the QEC cycle
    transport model (AtomSort v5 timing): time of the moves + transfer loss + idle noise for everyone else
decoder: PyMatching with erasure-aware weights (loss locations known up to the detection delay)
metrics: (ε_cycle, T_cycle) Pareto front; logical clock rate at a target error; failure probability and wall time
        for N cycles; lifetime in cycles; overhead (refill time, reservoir atoms per cycle)
```

Further reading in order (details in `docs/qec/LITERATURE_QEC.md`): Perrin et al. 2025 (loss + LDU + decoder),
Baranes et al. 2026 (delayed erasure), the Atom Computing repetition-code and toric-code experiments (real replacement
in practice), Chiu et al. 2025 (continuous reloading hardware), Kobayashi & Nagayama (why refill is hard).
