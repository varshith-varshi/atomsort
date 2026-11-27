# HOW IT WORKS — the QEC replacement co-simulator, step by step

Read `docs/qec/QEC_PRIMER.md` first if words like *stabilizer*, *detector* or *erasure* are new.

## 1. What we simulate

One **logical qubit** (a rotated surface code of distance d = 3…11, i.e. 17…241 atoms) kept alive for many QEC
cycles (rounds = max(3d, 10)). Every cycle:

```
  1. syndrome extraction: 4 layers of two-qubit gates, measure the ancillas      (Stim circuit, Pauli noise)
  2. atoms are lost along the way: at gates, during measurement/reset, idling    (our loss process)
  3. the camera image shows which sites are empty                                 (detection model)
  4. a POLICY decides which empty sites to refill, and how (AOD moves)            (atomsort/qec/policies.py)
  5. the refill takes time: software + fixed overhead + moves                     (atomsort/qec/profiles.py)
  6. that time is idle time for every other atom (dephasing, background loss)
```

At the end the data qubits are measured; a **decoder** (PyMatching, minimum-weight matching) uses all detection events
**plus** what we know about losses, and decides whether the logical qubit survived.

## 2. Modelling atom loss inside a Stim simulation (the key trick)

Stim simulates Pauli errors on qubits that are always present. A lost atom is not a Pauli error, but in the standard
"gate cancellation" picture (gates on a missing atom do nothing) its effect on the measured stabilisers is exactly
that of known Pauli errors:

| physical event | what we inject | why it is equivalent |
|---|---|---|
| data atom lost after gate layer k | a random Pauli (erasure) on that data qubit right after layer k | later stabilisers simply miss that atom; a random but common Pauli reproduces their joint statistics |
| site stays empty for more rounds | an erasure at the start of every such round | the stabilisers around an empty site then measure a random product (a "supercheck") |
| fresh atom inserted in \|0⟩ | one more erasure | the new atom is uncorrelated with the code |
| ancilla missing in a round | its measurement is flipped with probability ½ | its result is garbage |
| ancilla lost after k gates | the partial stabiliser it had applied, with probability ½ ("hook") | the atom carried away entanglement; tracing it out dephases the data it touched |

All effects are computed exactly per location (one noiseless Stim run with one injected Pauli per shot) and are
graph-like (≤ 2 detectors), which is checked.

**Worked example (d = 3).** The data atom at the centre is lost after its 2nd gate in round 4. We inject a random
Pauli there; the two Z-checks that still had to touch it in round 4 now fire with probability ½ each, but always
together (a common random value). The camera sees the empty site at the end of round 4 (immediate detection) or round
5 (role swap). If the policy refills it for round 6, round 5 also gets an erasure (empty site), and round 6 gets one
more (fresh atom). The decoder is told: "this site was erased in rounds 5 and 6, and somewhere in round 4 (spread over
the 6 gates where loss can happen)".

## 3. The decoder

PyMatching on the circuit's detector error model (Pauli noise). Per shot we re-weight the edges that our loss
knowledge touches: a certain erasure becomes probability ½ (weight 0), an uncertain one gets the posterior
probability (the same idea as Perrin et al. and Atom Computing). Correctness check: with no loss our pipeline gives
the same logical error as plain Stim + PyMatching (test).

**Known weakness (honest).** Our decoder reproduces only ≈ 1.5% of Perrin et al.'s ≈ 2.6% loss threshold; with the
loss location known it reaches ≈ 2.2–2.5%. The gap is how hook errors from ancillas lost mid-round are handed to a
matching decoder. Every policy is decoded the same way, and the Q1 gate conclusions held with both decoders.

## 4. Time

A cycle lasts `T = T_core(d) + refill time (+ reservoir reload every 10th cycle on the slow profile)`.

- **SLOW profile (Atom Computing, cited):** T_core from the measured SE circuit (80 ms at 32 atoms, 150 ms at 64,
  interpolated) + moves to/from the measurement zone + the 33.7 ms measurement block; a refill event costs software
  ≤ 10 ms + ~18 ms unexplained fixed overhead + the moves (1 ms handoff each way + transit).
- **FAST profile (cited):** 4.45 ms round (Bluvstein et al.) + 0.5 ms measurement + 0.2 ms reset (Sharma et al.); a
  refill event costs 0.82 ms software (Dadpour et al.) + moves (50 µs pickup and drop + transit).
- **FAST_ACLOSS:** a scenario: fast timing with Atom Computing's loss rates.

Move time: one AOD step = pickup + drop + bang-bang transit from the reservoir row (AtomSort's time model).

## 5. The policies

| policy | what it does | role |
|---|---|---|
| NONE | never refill | shows why refill is needed |
| ANC-ONLY | refill only ancillas | fixed-role machines |
| ORACLE | refill everything, instantly, free | what theory papers assume (lower bound on T) |
| IDEAL-MOVES | refill everything with real software/overhead but zero move time | best any move scheduler could do |
| SEQ | one move per atom (Atom Computing, verbatim) | today's baseline |
| PAR | one parallel step per target row (Harvard, verbatim) | today's best published practice |
| AOYAMA | one block R×C per cycle (Aoyama & Ino, faithful port) | strongest published algorithm |
| LAZY-2 | refill every 2nd cycle | deferral baseline |
| **BATCH2D** | refill everything with the fewest legal 2D AOD batches | ours (a): batching |
| **BDB** | BATCH2D under a budget of B batches, holes ranked by how much they shorten the code distance | ours (b)+(c): priority + budget |

**BATCH2D in one picture.** Data sites are at (odd, odd) coordinates, ancillas at (even, even). An AOD move with
rows R and columns C puts tweezers at all R×C intersections. With a reservoir that mirrors the code lattice, the move
is legal when every intersection is a hole we want to fill or an empty lattice point. So a data hole and an ancilla
hole always share a move (their cross points are empty lattice points), and holes in one row or one column do too.
Five random holes need about 2.4 moves instead of 4.5 row steps.

**BDB's priority.** For the current set of empty data sites, the effective distance is the shortest logical error
path on the decoder's own graph when empty sites cost nothing. A hole's priority is how much the effective distance
would recover if we filled it. Ancilla holes get a fixed middle priority.

## 6. What "better" means

Two numbers per policy: logical error per cycle ε and cycle time T, i.e. a point on a trade-off plot. A policy wins if
it is faster at no significant error cost (or more accurate at equal time). We test error differences with an exact
McNemar test on the same simulated shots (common random numbers).

## 7. Common random numbers (how policies are compared fairly) — and a bug we fixed

Every policy is run on the **same simulated shots**. For this to mean anything, shot s of policy A and shot s of
policy B must see the same random events wherever their states agree: the same atom lost at the same gate, the same
Pauli errors, the same refill failing. The simulator therefore draws:
- all loss, Pauli, erasure and idle coins as fixed-shape arrays (one number per shot × site) every round, whether or
  not the policy will use them;
- refill-failure and state-transfer coins also as fixed-shape arrays (one per shot × site per round);
- policy randomness (the "random" priority) from a separate stream.

An earlier version drew refill-failure coins one at a time, only for the atoms actually moved. That shifted every
later random number, so after the first refill two policies saw unrelated losses. Tests were still valid but had
little power, and noise produced odd results (the free ORACLE looking worse than SEQ). After the fix, policies that
refill the same sites (SEQ, PAR, BATCH2D, IDEAL-MOVES) fail on **exactly** the same held-out shots. That is the
evidence for the statement "faster moves do not change the logical error": not a failure to reject, but zero
disagreeing shots out of 2000–4000.
