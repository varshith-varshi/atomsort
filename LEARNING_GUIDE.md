# LEARNING GUIDE

This guide is for studying the project from scratch. It assumes Python and some RL
background, and no quantum hardware or combinatorial-optimisation background. Read it
top to bottom once, then use it as a map while reading the code. Section numbers are
referenced from code comments.

---

## 1. The big picture in plain language

**The hardware.** A neutral-atom quantum computer stores qubits in single atoms held
by tightly focused laser beams called *optical tweezers*. A *spatial light modulator*
(SLM) makes a fixed 2D grid of static tweezers, like an egg carton. Loading is random:
each trap ends up with exactly one atom with probability p ≈ 0.5–0.6, otherwise it is
empty. A quantum program needs a defect-free pattern, for example a full L×L block in
the middle. So we must *move* atoms into the holes.

**The mover.** Atoms are moved with a second set of tweezers made by two crossed
*acousto-optic deflectors* (AODs). Each AOD is driven by a sum of radio-frequency
tones; each tone deflects light to one row (or column). Two crossed AODs with row
tones R and column tones C produce a tweezer at every intersection R×C. That is a
"rank-1" pattern: an outer product of a row vector and a column vector. Ramping the
tones moves the whole grid of tweezers at once. The constraints:

* every atom at an intersection is picked up, whether you want it or not
  (*spectators*);
* tones must not cross (two tones at the same frequency would merge); and
* a moving tweezer must not fly over or land on an atom that stays behind.

**The question.** Given the random initial grid, find a short sequence of these
rank-1 moves that fills the target. It should be:

* (a) fast to *execute* — atoms are slowly lost to the vacuum while we work;
* (b) gentle — every pick-up and drop loses an atom with ≈0.5% probability; and
* (c) fast to *compute* — we have milliseconds between taking the image and acting.

**What this repo does.**
1. `model/` defines the rules precisely and checks them (the legality checker is
   the referee).
2. `planners/` contains published methods and ours.
3. `simulate/` plays a plan with random losses and re-plans after re-imaging.
4. `bounds/` says how good *any* plan could possibly be.
5. `eval/` runs thousands of random instances and makes tables and plots.

**The one-sentence version of our method (lr1).** Do the rearrangement in two sweeps
(rows, then columns) like the Tetris and PSCA algorithms. Assign atoms so that as few
as possible move and each moves at most once per sweep. Then pack as many rows as
possible into each AOD move by solving a small "rectangle cover" problem. Patch any
remaining holes with a batched Hungarian step. In the feedback rounds, when only a
few holes are left, choose between that plan and a pure batched-Hungarian plan by
predicted success probability.

---

## 2. Module by module

### 2.1 `config.py` — every number is an assumption
All parameters in one frozen dataclass. `Config(uniform_displacement=False)` switches
to the per-tone ("P") move model. **Why one file:** you will get real hardware numbers
later. Changing one line must change every planner, the simulator and the bounds
consistently. The DECISION_LOG explains each default and what changes if it is wrong.

### 2.2 `model/` — the physics as code
* `move.py` — a move is `(rows, cols, dr per row tone, dc per column tone)`. In the
  spec's U model all dr are equal and all dc are equal.
* `legality.py` — **read this file first.** Rules L1–L6 are in PROBLEM_SPEC §3. Key
  concepts:
  * *Rank-1 structure*: tweezers = rows × cols. This is why "which atoms move together"
    is a Boolean-matrix question.
  * *Clearance*: a straight segment must keep 0.5 sites away from atoms that stay.
    `path_offsets(dr, dc)` lists the lattice sites near a segment, so checking a move
    is just "look up these sites".
  * *Monotonicity*: deleting atoms never makes a legal move illegal. That is why a
    plan remains executable when atoms are lost (simulator) and why re-planning works.
* `timing.py` — bang-bang motion: accelerate for half the way, decelerate for the
  rest. Distance d = ½·a·(t/2)²·2 ⇒ t = 2√(d/a). Time grows like √d. So **one long
  move is cheaper than several short ones**, and the fixed 30 µs pick+drop overhead
  punishes many small moves.
* `loss.py` — independent per-atom survival. Because events are independent and
  moves stay legal, `P(success) = Π survival of the atoms that end in the target`.
  This is exact, and much cheaper than Monte Carlo.
  *Learn more:* product of independent probabilities; log-probabilities turn
  products into sums (that is what `fastscore.py` does).

### 2.3 `simulate/` — Monte Carlo with feedback
`execute_stochastic` samples each atom's fate per move. `run_with_feedback` repeats
plan → execute → image up to 3 times. Test `test_analytic_success_matches_monte_carlo`
shows the analytic formula and the simulation agree. **Why feedback matters:** at
≥1000 atoms no plan succeeds in one shot (P ≈ e⁻¹⁰). The second round only has to fix
the ~10 lost atoms, which is easy.

### 2.4 `planners/` — how plans are made
* **Assignment = matching.** Which atom goes to which hole? Hungarian algorithm
  (`scipy.optimize.linear_sum_assignment`): the minimum-total-cost perfect matching in
  a bipartite graph, O(n³). *Learn more:* "assignment problem", Kuhn–Munkres.
* **Domino rule** (`singles.py`, from Barredo 2016): if A's path to hole T is blocked
  by atom B, let B fill T and let A take B's role. Paths shrink, so it terminates.
  At large N these chains get long. That is Hungarian's weakness here.
* **Line phases** (`lines.py`): rows first, then columns. In a line, map atoms
  x₁<…<x_k to slots y₁<…<y_k **preserving order**. Proof that order preservation
  makes every line executable (§4.1 below).
* **Water filling** (`assign_balanced_rows`): rows give atoms to the target columns
  that currently have the fewest, so every column ends with ≥ H atoms whenever
  possible. *Learn more:* Gale–Ryser theorem (which row/column sums a 0/1 matrix can
  have) — used by Aoyama 2026 for the same feasibility question.
* **Rank-1 batching** (`build`/`_grow`, `lines_nb.py`): choose a seed row and the
  columns its ready atoms occupy. Then add every other row whose cells at those
  columns are either an atom that wants exactly that shift, or an empty site whose
  tweezer path is clear. That is a greedy *biclique cover with don't-cares*.
  Finding the minimum number of rectangles is NP-hard (Boolean rank; AOD-Cover,
  Decataldo 2026), so we use a greedy heuristic (Tan 2024 "row packing").
  *Learn more:* Boolean matrix factorisation (Miettinen & Neumann 2020), bipartite
  dimension.
* **Chain readiness (U model):** an atom can move now if everything on its path is
  empty or is another atom making the same shift that can also move now (they move
  rigidly together). Computed right-to-left in one pass per row.
* **List scheduling + batching** (`reorder_batch`): take a sequential list of single
  moves. A move is *ready* if it is legal now and touches nothing an earlier pending
  move needs; ready moves with the same displacement are packed into rectangles.
  This is the scheduling-with-conflicts idea (MAPF / job-shop) in a very simple form.
* **Adaptive choice** (`plan_lr1`): with many holes (first round) use `lr1-loss`
  directly (fast to plan). With ≤ 120 holes (feedback rounds) run `lr1-loss` and
  `hung-batch` and keep the plan with the best analytic success probability. That
  single number prices both time (vacuum loss) and handling (pick/drop loss).
  Near-full grids need only short domino chains, so batched Hungarian usually wins
  there.

### 2.5 `bounds/` — how good could it be?
* **EMD / optimal transport:** total distance travelled ≥ the minimum-cost matching
  of atoms to target sites. Reduction trick: atoms already on target sites can stay
  (exchange argument). *Learn more:* Peyré & Cuturi, *Computational Optimal
  Transport*, ch. 2–3.
* **Bottleneck bound:** some atom must travel ≥ D* = min over assignments of the max
  distance. Since √ is concave, splitting the trip never helps, so T ≥ overhead +
  2√(D*/a). *Learn more:* linear bottleneck assignment; Hopcroft–Karp matching.
* **Handoff bound:** every hole is finally filled by a different atom that moved at
  least once ⇒ ≥ h pick-ups.
* **Exact search** (`exact.py`): breadth-first / Dijkstra over bitmask states for
  N ≤ 6, with every legal move evaluated by bit operations. Gives the true optimum on
  tiny grids. It shows how loose the general bounds are.

### 2.6 `external/atommovr_adapter.py` — fair comparison
Runs Bernien-lab atommovr's own algorithms and translates each of their parallel
steps into our move format. Each step is re-checked by *our* referee and split into
legal pieces if needed.

### 2.7 `eval/` and `viz/`
`benchmark.py` defines the suites and seeds (development seeds < 1000, held-out seeds
≥ 100000). `report.py` does paired bootstrap comparisons; `plots.py` makes the
figures; `viz/animate.py` draws moves with the AOD tone lines, so you can *see* the
rank-1 rectangles.

---

## 3. Key concepts — short explanations

| Concept | One-paragraph explanation | Where |
|---|---|---|
| Bipartite matching | Two sets (atoms, holes); pick pairs, each used once; Hungarian finds the cheapest full set of pairs in O(n³). | singles.py, bounds |
| Boolean rank | Smallest number of all-ones rectangles whose OR equals a 0/1 matrix. One AOD move = one rectangle, so it lower-bounds moves *for a fixed pick pattern*. | lines.py |
| Biclique cover with don't-cares | Same, but empty sites may be covered or not (“*”). Still NP-hard. | lines.py, singles.py |
| Order-preserving maps | Monotone x→y maps on a line; never need atoms to pass each other. | lines.py |
| MAPF | Multi-agent path finding: many agents, no collisions. Our moves are "agents in formation", which is much more constrained. | singles.py (scheduling) |
| Loss probability | Independent survival ⇒ product; small losses ⇒ expected lost atoms ≈ Σ(1−sᵢ). | loss.py |
| Concavity of √ | 2√(a)+2√(b) ≥ 2√(a+b): splitting a trip into moves never saves time. Used in the time bound. | bounds/lower.py |
| Bootstrap CI | Resample seeds with replacement to get a confidence interval of a mean difference. | eval/report.py |

---

## 4. Proofs you should be able to reproduce

**4.1 Order-preserving line maps are always executable (U and P).** Take right-movers
i < j (x_i < x_j, y_i < y_j). A stationary atom k between x_i and y_i would need
x_k = y_k with x_i < x_k < y_i < y_j, but then order forces y_i < y_k, a
contradiction. So no stationary atom is on any mover's path. A right-mover and a
left-mover have disjoint path intervals, since x_i < y_i < y_j < x_j. The front-most
right-mover's path contains only empty sites, so it is ready. Induction ⇒ the line
empties its pending set. (P model: all movers of a line move at once; tones keep
order because the map is monotone.)

**4.2 Same-displacement rectangles from one snapshot never block each other.** Suppose
atom a (rectangle 1) and atom b (rectangle 2, same row, same δ > 0) are both ready. If
a lands inside b's path, then x_b < x_a + δ ≤ x_b + δ, so x_b lies on a's path. a's
readiness then required b to be a same-δ chain partner, and chain partners always
end up in the same rectangle (a row in R takes all its ready columns in C). So the
assumption is impossible.

**4.3 EMD reduction.** If atom a on target site t is sent to t' while atom b fills t,
re-route: a stays, b → t'. The cost changes from d(a,t') + d(b,t) to
d(b,t') ≤ d(b,t) + d(t,t') (triangle inequality), where d(t,t') = d(a,t').

**4.4 Monotonicity of legality.** All rules only forbid *existing* stationary atoms
near paths. Removing atoms removes constraints. (L4 "at least one atom picked" is the
only rule that can flip; the simulator then executes an empty move.)

---

## 5. The 5 weakest points / open problems

1. **The two-phase structure moves many target atoms twice** (≈300 of ~800 at 1000
   atoms). The theoretical handoff bound h is ~3× lower, and on tiny grids the true
   optimum is close to h. A planner that fills interior holes without double moves
   (needs multi-segment or half-pitch trajectories) is the biggest open gain.
2. **U-model execution time.** With one displacement per move, compaction needs
   ~380 moves at 1000 atoms. Unit-step shuttling needs only ~150, but with 25× the
   pick-ups. We sit at the low-loss end of the trade-off. A planner that dominates
   both ends is unknown to us.
3. **Rectangle cover is greedy.** No optimality guarantee. Exact covers (SMT/ASP,
   Tan 2024 / Decataldo 2026) could quantify the gap on small instances.
4. **Physical model simplifications:** straight segments only, a fixed clearance,
   independent losses, no heating accumulation, no AOD bandwidth / field-of-view
   limits, no SLM–AOD alignment error. Real hardware numbers may reorder the methods.
5. **No non-trivial lower bound on the number of parallel steps** for general N, and
   exact optima only up to 6×6. Claims about "optimality gaps" in steps rest on the
   tiny-grid search.

---

## 6. Ten modifications to try yourself (easiest → hardest)

1. Change `s_handoff` to 0.999 and re-run `--suite quick`. Which planner wins now, and
   why? (Hint: compare time vs pick-ups.)
2. Set `empty_tweezer_clearance=False` and measure how many fewer moves lr1 needs.
3. Add a "checkerboard" target (`model/target.py`) and run `hungarian` / `hung-batch`
   on it.
4. Replace the bang-bang time model with `ConstantVelocityTime` and check whether the
   conclusions change.
5. Add `lr1-contig` or `lr1-min` to `LR1_PORTFOLIO` (planners.py) and lower/raise
   `HUNG_BATCH_MAX_HOLES`. Measure the planning-time cost vs the loss gain.
6. Use squared distance (α = 2, Lee 2017) in `hungarian_singles` and compare domino
   chain lengths.
7. Write a random-restart version of the rectangle cover (shuffle seed rows, as in
   Tan's row packing) and measure moves vs planning time.
8. Implement "half-pitch lanes": allow an atom to move between rows by adding a
   two-segment move type to `legality.py` (needs a new clearance rule). Measure the
   loss gain for Hungarian.
9. Train an RL policy (you know RL!) that chooses, at each step, which displacement
   class and seed row to execute, with reward = −(move time) − λ·(pick-ups). Use
   `fastscore.py` for fast rollouts and compare against the greedy `build`.
10. Formulate the optimal plan for 8×8 as an ILP (time-indexed binary variables per
    move) and solve it with an open solver (e.g. HiGHS via scipy.optimize.milp). This
    gives real optimality gaps beyond the 6×6 exhaustive search.

---

## 7. Fifteen self-check questions

1. Why does an AOD move have a "rank-1" structure, and what is a spectator atom?
2. In the U model, why can two moving atoms never collide with each other?
3. Why is a (1,1) diagonal move allowed past occupied neighbours but a (1,2) move is
   not?
4. Why does losing an atom mid-plan never make a later move illegal?
5. Why is P(success) a simple product, and when would that be wrong?
6. Why is one 4-site move faster than four 1-site moves under our time model?
   Compute both.
7. What does the Hungarian algorithm optimise, and why does it become loss-hungry at
   large N here?
8. Explain order-preserving line maps and why they guarantee executability.
9. What is water filling in `assign_balanced_rows` for?
10. Why is finding the minimum number of AOD moves for a fixed set of atoms NP-hard?
11. What does "chain-ready" mean in the U model?
12. Why does lr1 rank candidate plans (in feedback rounds) by analytic P_success instead of by time?
13. Derive the bottleneck time lower bound. Why is it valid even if the atom uses
    several moves?
14. Why does the shuttle baseline execute fast but lose many atoms?
15. Why are development seeds and held-out seeds kept separate?

---

## 8. Answers

1. Tweezers exist at every (row tone, column tone) intersection, i.e. the outer
   product of a row-indicator and a column-indicator vector, a rank-1 Boolean matrix.
   A spectator is an atom sitting at an intersection that the planner did not intend
   to move. It *will* be moved, so planners must choose R, C to avoid it.
2. They translate by the same vector, so their mutual distances never change. (In
   P: they differ in a row or column tone, and those tones stay ≥1 site apart.)
3. Clearance is 0.5 sites. The (1,1) segment passes the two side sites at distance
   1/√2 ≈ 0.71 > 0.5. The (1,2) segment passes (0,1) and (1,1) at 1/√5 ≈ 0.45 < 0.5.
4. Every legality rule only forbids stationary atoms near paths. Fewer atoms ⇒ fewer
   obstacles (monotonicity).
5. Survival events are independent per atom, and legality is monotone, so the
   noiseless final positions are unaffected by other atoms' losses. It would be wrong
   if losses were correlated (e.g. a laser glitch) or if a lost atom changed which
   atoms get picked. It can't, since picking is by position.
6. 4 sites: 30 + 2√(16 µm / 6400 m/s²) = 30 + 100 = 130 µs. Four 1-site moves:
   4 × 80 = 320 µs.
7. Minimum total distance of spare→hole pairs. Straight paths are blocked by target
   atoms, so the domino rule pushes long chains of target atoms. The pick-ups grow
   much faster than the number of holes (1814 for 370 holes at 1000 atoms).
8. Atoms on a line keep their order (monotone map). Then no stationary atom lies on a
   path, and the front-most mover is always free (§4.1). So some move is always
   possible: no deadlocks.
9. To make every target column receive at least H atoms after the row phase, so that
   the column phase can fill the column completely. Rows give to the
   least-supplied columns first.
10. It is exactly AOD-Cover / Boolean matrix factorisation with don't-cares: covering
    the 1-entries with the fewest all-ones rectangles avoiding the 0-entries. Proven
    NP-complete (Decataldo et al. 2026).
11. An atom with pending shift δ whose path contains only empty sites or same-δ atoms
    that are themselves chain-ready, so the whole chain can move rigidly in one move.
12. Because P_success includes both costs in physical units: handling loss per
    pick-up and vacuum loss per microsecond of sorting time. Ranking by time alone
    would favour plans that lose more atoms.
13. Some atom must end ≥ D* away from where it started. Its moves' transport times sum
    to Σ2√(dᵢ/a) ≥ 2√(Σdᵢ/a) ≥ 2√(D*/a) by concavity, plus at least one pick+drop.
    Moves are sequential, so the plan takes at least that long.
14. It only uses 1-site shifts of whole row segments (very parallel, ~150 moves), but
    every atom is picked up once per shift it takes part in: tens of pick-ups per atom.
15. Choosing designs and parameters while looking at the reporting data inflates
    results (overfitting). Held-out seeds give an unbiased final estimate.

---

# Part 2 — Version 2 techniques (read after Part 1)

## 9. What v2 tried to fix, in one paragraph
v1's planner (lr1) moves ≈1.35 atoms per target site. Each move costs ≈1.15% survival
(0.5% pick + 0.5% drop + 0.1%/site). The unavoidable minimum is one move per *hole*
(≈0.47 per target site). So most of v1's loss comes from moves that a cleverer plan
might avoid. v2 looked for those savings in the literature (LITERATURE §D–K), and found
two things:
1. you can save many pick-ups by routing atoms **through empty space** and pushing
   obstacles along (*path-domino*);
2. but under the AOD's rank-1 rule those routes are hard to run in parallel. With a
   30 s vacuum lifetime, the extra time eats most of the saving.

## 10. Percolation: why "just fly through the gaps" stops working
Think of the empty sites as a maze. At p ≈ 0.55 about 45% of sites are empty.
- If an atom may only step up/down/left/right (4-connectivity), empty sites must exceed
  ≈59% to form one connected maze (the site-percolation threshold). So at 45% most
  holes are cut off (we measured 37–57% reachable).
- Our clearance rule also allows **diagonal squeezes** between two occupied
  neighbours (they are 0.707 sites away, more than the 0.5 clearance). With 8 step
  directions the threshold drops to ≈41%, so at 45% almost every hole is reachable
  (90–99% measured).

The catch: every hole you fill removes one empty site from the maze. Soon the empty
fraction drops below 41% and the maze falls apart; after ~half the holes nothing is
reachable. *Learn more:* site percolation on the square lattice (any statistical
physics textbook; Stauffer & Aharony, "Introduction to Percolation Theory").

## 11. Path-domino (relay) — the main v2 algorithm
Instead of insisting on an empty path, allow the path to go *through* occupied sites
and pay for it. If the path from a spare atom S to hole H passes atoms O1, O2, then:
- O2 (nearest the hole) moves along the empty stretch into H,
- O1 moves into O2's old site,
- S moves into O1's old site.

That costs 3 pick-ups instead of the long straight-line chain of Barredo's domino rule.
Finding the cheapest such path is a **shortest-path problem**:
- the graph's nodes are (site, direction) pairs; direction matters because in the
  original model every turn is a new move;
- the edge costs are 1 pick-up per occupied site entered, 1 per turn (original model
  only), and ≈0.1 per site travelled (one pick-up ≈ 10 sites of transport loss, from
  the loss model: 2 ln 0.995 / ln 0.999);
- Dijkstra's algorithm on ~17k states takes ~1 ms in numba.

Holes are filled **farthest from the edge first** (HCA, Sheng 2021), so the corridors
to the deep holes are still open when they are needed.
Code: `planners/v2_paths.py` (`_dijkstra`, `relay_moves`, `route_relay`).

## 12. The extended hardware model X1 and the realism gate
In the original model one move is a straight translation. Real AODs can also follow
several straight segments without dropping the atom (KAIST 2410.22627: concatenated,
90° and S-shaped paths at 98–99% survival; Bluvstein 2022: multi-waypoint paths).
X1 allows this: one pick-up per relay hop, whatever its shape, stopping at each corner.
Every new move type passed a gate:
1. a published experiment shows it;
2. its time and loss are modelled (stops at corners, plus a 0.999 per-corner survival
   factor as a safety margin);
3. its checker is validated against an independent brute-force geometric checker on
   25,000 random moves.

Half-pitch lanes and flying over occupied traps **failed** the gate (no measured cost;
our 4 µm pitch is below the ≥5 µm used for between-row moves). So they were not used.

## 13. Why relays don't parallelise (the rank-1 obstacle again)
One AOD move = all atoms at (row set × column set), shifted together. Relay hops are
short and scattered: hop 1 is in row 12, column 30; hop 2 in row 31, column 9. Putting
both in one move would also grab whatever sits at (12, 9) and (31, 30): spectators.
Only hops that share a row or a column (or happen to line up in a rectangle with
empty cross cells) can share a move. We tried:
- v1's rectangle batching;
- "wave" scheduling (all relays of one round advance together, grouped by row and
  column).

Neither shortened execution: ~850 AOD moves, ~105 ms vs Tetris's 60 ms (U) or 9 ms
(P). That is the trade-off in one line: **parallel line moves are fast but move
atoms twice; relays move atoms once but one at a time.**

## 14. Lifetime decides the winner
Loss = pick-ups·(~1%) + distance·(0.1%/site) + atoms·time/τ.
- With τ = 30 s, 100 ms of sorting costs 1150 × 0.1/30 ≈ 3.8 atoms: as much as ~330
  pick-ups. At that lifetime relays only tie or modestly beat Tetris.
- With a 4 K cryogenic vacuum (τ ≈ 2000 s, Pasqal 2026), time is almost free, and
  relays cut expected loss by ~23% (original model) or ~28% (X1) on development seeds.

The right planner therefore depends on the hardware's vacuum lifetime, and a planner
should optimise the *physical* objective, not "moves" or "time" alone.

## 15. New exercises (v2)
1. Rerun `scratchpad`-style comparisons with τ = 30, 100, 300, 2000 s. Plot the τ at
   which relay overtakes Tetris.
2. Give the relay Dijkstra a cost for *time* (vacuum) per move and see whether it
   chooses fewer, longer hops.
3. Implement HCOA's articulation-point rule: never fill a hole whose removal
   disconnects other holes from the supply. Measure the routed fraction in X1 before
   relays are needed.
4. Try to find relays that share rows: e.g. restrict hops to vertical moves and batch
   them like the column phase (a "relay-flavoured" compaction).

## 16. Self-check questions (v2) — answers below
16. Why does 8-connectivity matter so much more than 4-connectivity at p = 0.55?
17. What does one relay with two obstacles cost in pick-ups in X1, and in the original
    model if its path has one turn between the spare and the first obstacle?
18. Why can't two relay hops in different rows and columns usually share an AOD move?
19. Why did the X1 relay not reach the 15% target at τ = 30 s even though it needs
    ~40% fewer pick-ups?
20. What evidence is required before a new move type may be used?

### Answers (v2)
16. The empty fraction (≈0.45) is below the 4-connected percolation threshold (≈0.59)
    but above the 8-connected one (≈0.41). With diagonals the empty sites form one big
    connected maze; without them they form small islands.
17. X1: 3 pick-ups (the spare and two obstacles each move once). Original model:
    3 + 1 = 4, because the turn splits the spare's trip into two straight moves.
18. A move picks every atom at the intersections of its rows and columns. The two
    extra intersections usually hold atoms (spectators) or would sweep an empty
    tweezer over an atom.
19. Its hops run almost sequentially: ~150 ms of sorting, which at τ = 30 s costs about
    as many atoms as the saved pick-ups.
20. (i) An experimental paper or hardware source showing it; (ii) its time and loss
    modelled in the cost functions; (iii) the strict checker extended and validated
    against brute-force geometry on ≥20,000 random moves; (iv) results reported
    separately as an "extended hardware model".

---

# Part 3 — Version 3 (read after Part 2)

## 17. The v3 idea in one paragraph
v2 showed a trade-off: parallel line moves are fast but move target atoms twice, and
relays move atoms once but one at a time. v3 asks **which atoms actually need the
expensive treatment**:

- **Target-row atoms** only need a vertical shift (the column phase), so they should
  never be moved sideways.
- **Column deficits** (columns with fewer than H atoms) are fixed from the **reservoir
  rows** (rows above and below the target). There, short horizontal chain transfers can
  run all at once: one parallel AOD move per row in the P model.
- **The few holes left** (typically 25–75 of ~360) are fixed by relays.

Result: ~800–960 pick-ups (vs ~1200–1340 for Tetris), while keeping most of the
parallelism.

## 18. Chain transfers, again
To give deficit column c one more atom using reservoir row r: take the nearest "donor"
atom a in that row (one outside the target band, or in a column with surplus). The
atoms between a and c each slide one slot toward c, and the last one lands in column c.
Every intermediate column keeps its count, c gains one, and a's column loses one. With
k atoms in between the cost is k+1 pick-ups, so v3 caps k (the dev sweep chose ≤2 atoms
per chain). All transfers in one row preserve order, so v1's line executor runs them
as one move (P model) or a few rank-1 rectangles (U model). Code:
`planners/v3_fast.py::_supply_nb`.

## 19. Two Dijkstras: exact vs fast
The relay search needs to know when a path turns, because in the original move model a
turn means a new move (one more pick-up).
- **Exact:** states are (site, incoming direction): 8× more states, exact turn costs.
- **Fast:** states are sites only; a turn is charged against the direction of the label
  that settled the site. It is a heuristic: a slightly worse path can block a better
  one. It is ~8× smaller and gave only ~1% more loss.

Both stop as soon as every hole is settled. In one round many holes would like the same
nearest spare; v3 records each path's source and skips holes whose spare was just used,
leaving them for the next round. Code: `_dijkstra_cells`, `cell_relay_repair`.

## 20. Planning time is loss, too (the v2 audit's lesson)
While the computer plans, every atom sits in a trap with lifetime τ. Planning for t
seconds loses about atoms·t/τ atoms: 1150·0.003/30 ≈ 0.1 atoms for 3 ms, but ≈ 100
atoms for 3 s. v2 forgot to charge this, which made its relay planners look better
than they are. v3 reports both:
- execution-only loss (the v1 definition, fair to slow Python baselines);
- execution + planning loss, measured on an idle machine.

## 21. Exercises (v3)
1. Change the chain cap in `_supply_nb` (1, 2, 3, 5). Plot pick-ups and repair holes
   against it.
2. Make the repair P-model aware: group relay hops that share a row into one per-tone
   move (see `_group_heads` in v2) and measure the time saved.
3. Replace farthest-first ordering in `cell_relay_repair` by "fewest alternatives
   first" (holes with only one reachable spare go first).
4. Use the RL idea from your background: learn which hole to repair next with reward
   −(pick-ups + vacuum cost). The fast cell Dijkstra can serve as the environment's
   transition function.

## 22. Self-check (v3) — answers below
21. Why does v3 never move target-row atoms horizontally?
22. What does a chain transfer with 2 atoms in between cost, and which column counts
    change?
23. Why can the fast cell-level Dijkstra miss the best path?
24. Why must planning time be counted as loss, and why do we still report the
    execution-only loss as the primary metric?

### Answers (v3)
21. Every target atom has to be compacted vertically anyway. A horizontal move first
    would cost a second pick-up. Supply can come from the reservoir rows instead.
22. 3 pick-ups. The receiving column gains one atom, the donor's column loses one, and
    the columns in between are unchanged.
23. Each site keeps one label (one incoming direction). A path that arrives at slightly
    higher cost but in a better direction, avoiding a later turn, is discarded.
24. Atoms decay during planning exactly as during moves. But the reference
    implementations are unoptimised Python, so charging their planning time would be
    unfair to them. We report both and only claim the planning-charged result for
    planners that really plan in real time.

---

# Part 4 — Version 4: from algorithm to engine (read after Part 3)

## 23. What changed in one paragraph
v3 had good plans but slow planning. And once you count planning time as loss, a slow good plan is a bad plan:
v3b-x's −15% shrinks to roughly 0% at p = 0.5. v4 keeps the v3 algorithm but makes it fast:
- an A\* relay repair, compiled end to end;
- a faster but output-identical line-phase kernel.

It then wraps the planner in what a lab needs:
- hardware profiles;
- an anytime/portfolio mode that only spends time when it pays;
- a closed loop that survives imaging errors;
- an RF exporter whose output is re-checked;
- an API, a CLI and tests.

## 24. A\*: why a good heuristic makes 50 searches cheap
After the line phases, ~50 holes remain. v3 ran a full multi-source Dijkstra about 13 times.
v4 runs one turn-free "distance from any spare" map, then for each hole an A\* search backwards from the hole that stops at the first spare.
- **The heuristic is close to exact.** The map is computed on the starting grid, and costs only go up as spares get used.
- **Ties matter.** On a grid many paths have equal cost, so ties are broken towards the deeper search node.
- **Lesson:** measure before optimising. The first version spent 80 µs per hole exploring ~350 cells, and profiling showed why.

## 25. Value of computation
An anytime planner is only useful if thinking longer is worth it. With 1100 atoms and τ = 30 s, every extra millisecond
of planning costs 1100·(1 ms/30 s) ≈ 0.037 atoms.
- v4-x saves ~1% of ~15 atoms, i.e. ≈ 0.17 atoms, but needs ~25 ms more (≈ 0.9 atoms). It is not worth running.
- On a 4 K machine (τ = 2000 s) the same 25 ms costs only 0.014 atoms, so it *is* worth it.
- The rule "run a candidate only if expected gain > vacuum cost of its runtime" makes the planner adapt to the machine automatically. The expected gain comes from development seeds, never from held-out data.

## 26. Imaging errors and the Bayes filter
A false negative (an atom you did not see) is dangerous: the planner thinks that site is a hole and drops another atom
onto it, and both are lost. With 0.3% read errors there are a few such sites per image, so a naive loop keeps creating new holes.

The fix is to keep a probability b = P(atom) per site and update it two ways:
- **Predict:** apply the executed moves to b, multiply by survival, and decay for vacuum.
- **Update:** apply Bayes' rule with the imaging likelihoods.

Fill a target site only if b < 2%. Declare success only if b > 99% everywhere.
A first version declared success at b > 50%. That was wrong: a long-confirmed atom that is then lost reads as "50/50" after one empty image.

## 27. Exercises (v4)
1. Re-run `python -m atomsort.v4.calibrate cryo_pasqal_2026` and explain which candidates the anytime planner now runs.
2. Set `img_false_neg` to 0.01 but keep `img_false_pos` at 0.0001. Does the Bayes tracker still help? Why is the asymmetry important?
3. Export a schedule, swap two column-tone start frequencies by hand, and see which check catches it.
4. Find the atom count above which v4-rt loses to Tetris in the P model on your machine. Which part of the planner dominates the time?
5. Write a profile for a machine with 8 row tones and 8 column tones. Check that `_tone_split` keeps plans legal, and measure the loss cost of the budget.

## 28. Self-check (v4) — answers below
25. Why is the U-model phase rewrite allowed to be called "bit-identical", and how is that checked?
26. Why can splitting a horizontal move's *rows* never create an illegal move, while splitting its *columns* can?
27. Why does a bigger anytime budget make the planning-charged loss worse?
28. What is the difference between "declared" and "true" success, and why does the confirmation threshold matter?
29. Which v4 numbers would you NOT trust on your own hardware without re-measuring?

### Answers (v4)
25. Only the bookkeeping changed (counters, which rows get recomputed, the order of cheap rejects). Every
    decision and tie-break is the same. `test_phase_kernel_identical_to_frozen` compares the move lists exactly.
26. With clearance < 1, an atom moving horizontally only interacts with its own row, so any subset of rows behaves
    exactly as before. Splitting columns would leave some atoms of a moving chain behind as stationary obstacles in
    the path of the others.
27. Atoms decay while you think. The extra planning time costs more atoms than the better plan saves, unless τ is long.
28. "Declared" is what the last image (or the belief) says. "True" is the real grid in the simulator. With a 0.5
    threshold, an atom lost after many confirmations still looks likely present, so the run stops early with a hole.
29. Planning time (laptop under load, numba JIT), the frequency map and band, imaging error rates, the
    loss-on-collision and loss-on-sweep assumptions, and every profile value marked ASSUMPTION.
