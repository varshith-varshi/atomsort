# atomsort v4 — one-page summary for labs and companies

**What it is.** atomsort is an open Python/numba planner that turns a camera image of a partly loaded tweezer array
into a sequence of crossed-AOD moves, each picking a row set × column set, that fills a target pattern. It also exports
that sequence as an AOD RF tone schedule (JSON/CSV). Everything is **simulation-validated only**.

**Why it is different.**
- **It optimises what you actually lose.** Loss counts pick-ups, distance, vacuum during sorting, *and the vacuum cost of the planning time itself*.
- **It is checked against strict physical rules:** no crossing tones, no spectator pickups, no flying over atoms, empty tweezers kept clear. Every plan is replayed through a ground-truth checker before it is returned.
- **It handles imperfect imaging.** A per-site Bayesian occupancy tracker stops the planner from dropping atoms onto atoms it failed to see.

**Headline numbers** (simulation, 200 held-out seeds per cell, ~1060–1270 atoms, 28×28 target, default assumptions):
- **−14.7% to −17.2% expected atom loss vs a Tetris-style parallel planner** (U move model; −10.7% to −15.0% in the P model), counting planning time as loss. Paired 95% CIs are ±0.5 points.
- Median planning time is 3–15 ms on a *fully loaded* laptop CPU. The idle-machine measurement is pending.
- Fill success within 3 imaging rounds is not significantly different from the best reference (point estimates −0.07 to +0.10).
- **Imaging errors** (0.3% per site): success 10% → 47%, and collision losses −95%, with the Bayes tracker.
- **Single-tweezer machines:** 30–60% lower loss than Hungarian, lr1 or Tetris sequencing, with planning time 30–55 ms instead of 0.6–2 s.
- **Arbitrary or zoned targets** (rings, checkerboards, multiple zones): supported. Our Tetris and lr1 implementations handle only rectangles (a limitation of our code, not of the Tetris algorithm).
- **Continuous reloading** (repair and refill instead of re-sorting): ≈1.8× more defect-free arrays per second under the stated assumptions.

**Where it is NOT better (honest limits).**
- In the per-tone (P) move model above ~2500 atoms, a simple Tetris planner wins.
- In the P model at ~1000 atoms the loss gain comes with a longer sort time.
- Planning time grows roughly as atoms^1.8, about 150 ms at 5000 atoms on a laptop CPU.

**What you plug in.**
- A hardware profile JSON for your machine: pitch, transfer ramps, acceleration, survival numbers, lifetime, AOD tone limits, imaging error rates and AOD calibration. Each value needs a source.
- 5 example profiles ship with it. The cryo profile follows Lim et al. 2026, the microlens-array profile follows Sturm et al. 2026, and the room-temperature profiles follow Barredo 2016 and Schymik 2020. All unsourced values are marked ASSUMPTION.
- One call: `plan(occupancy, target, profile)` → moves, statistics and the RF schedule. A CLI is included.
- Exports: AOD RF schedule; Pulser `Register` on a layout; Bloqade `ListOfLocations` with the defect mask.

**What you must verify on your machine** (RESULTS.md §4):
1. the loss model and survival numbers;
2. the motion profile and ramp times;
3. the clearance rule;
4. the AOD frequency map, amplitude calibration and intermodulation;
5. the imaging error model;
6. planning time on your controller.

**Get started:** `pip install -e .` → `atomsort plan --grid random:46,0.55,1 --target center:28 --json s.json`.
Then see INTEGRATION.md and `examples/*.ipynb`.
