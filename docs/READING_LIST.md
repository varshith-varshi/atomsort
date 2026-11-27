# READING LIST — the 10 papers to read first (in this order)

Full citations, links and read status are in `docs/LITERATURE.md` (entry numbers #n below). Plan about one evening
per paper. For each: what to focus on, and the one question a judge might ask you about it.

1. **Barredo et al., Science 354, 1021 (2016)** — atom-by-atom assembler (#2).
   *Focus:* Fig. 1 (setup: static SLM array + one moving AOD tweezer), how an atom is transferred and moved, the
   obstacle ("domino") rule, the measured transfer survival 0.993 and ~0.3 ms ramps.
   *Why:* the origin of our relay repair and the slowest timing we test ("Barredo" profile).
   *Judge question:* "Why did early experiments move one atom at a time?"

2. **Endres et al., Science 354, 1024 (2016)** — 1D assembly with a multi-tone AOD (#1).
   *Focus:* how one AOD with several RF tones moves many atoms at once in 1D; why tones must not cross.
   *Why:* the physics of the P move model.

3. **Wang et al., Phys. Rev. Applied 19, 054032 (2023)** — Tetris (#5).
   *Focus:* Sec. II–III: row-wise assignment then column compression, one row per AOD step; their timing assumptions.
   *Why:* Tetris (or Tetris + repair) is the best reference in every one of our comparisons. Know it well.
   *Judge question:* "What exactly is new compared with Tetris?" (answer: fewer hand-offs via reservoir supply +
   relays; batching; overhead-aware selection; planning time charged).

4. **Tian et al., Phys. Rev. Applied 19, 034048 (2023)** — PSCA (#6).
   *Focus:* the "degree of parallelism" limit (more tones = shallower traps), 60 µs ramps, 130 µm/ms speed.
   *Why:* source of the PSCA/ATLAS timing setting and of a limitation we do not model (tone-dependent loss).

5. **Harle, Chen, Bao, Bernien, Quantum 10, 2177 (2026)** — atommovr (#8).
   *Focus:* their loss model and their finding that the best algorithm depends on whether hand-off or vacuum loss
   dominates; the benchmark protocol.
   *Why:* our project is built on atommovr; five of its algorithms are our references. The "best algorithm depends on
   the regime" finding is exactly what our selector (S1) automates.

6. **Sturm et al., arXiv:2608.12021 (2026)** — 1024-qubit register, TU Darmstadt (#27).
   *Focus:* Sec. II.1 and III.1: 180 µs ramps, constant-jerk profile, v_max 81.8 µm/ms, ≤50 parallel tweezers, τ = 10 s.
   *Why:* our "Darmstadt" timing setting, and the clearest modern statement that per-move overhead is hundreds of µs.

7. **Manetsch et al., Nature 647, 60 (2025)** — 6100-atom array, Caltech (#24).
   *Focus:* the transport and transfer survival numbers (99.953% transport, 99.81% transfer), 400 µs transfers,
   51.2% loading, and that they use a Tetris-style two-phase sort at scale.
   *Why:* parameter source; shows where large arrays are heading.

8. **Lin et al., Phys. Rev. Lett. 135, 060602 (2025)** — SLM assembly with constant time overhead (#19).
   *Focus:* how holograms move all atoms at once; the 5 ms + 52 ms + 20 ms timing; why time is constant in N.
   *Why:* the strongest alternative to AOD planning (Milestone 4). *Judge question:* "Why not just use SLMs?"

9. **Savola & Paler, arXiv:2511.16303 (2025)** — ATLAS (#11).
   *Focus:* the six rules for combining moves into one AOD batch; loss-aware target sizing.
   *Why:* closest prior work on batching (our S2) and on loss-aware planning.

10. **Winklmann & Schulz, IEEE QCE 2025** — HiPARS (#12).
    *Focus:* scoring candidate AOD moves by "target sites filled per unit move time" with a 120 µs per-move overhead.
    *Why:* the time-normalised objective is the idea behind our T2 overhead ratio κ.

Optional next: Lim et al. PRX Quantum 2026 (#26, thousand atoms at 4 K), Dadpour et al. 2025 (#39, where planning
sits in a real control loop), Knottnerus et al. SciPost 2025 (#20, SLM per-atom loss 0.996), El Sabeh et al. 2023
(#42, aro + batching subroutine).
