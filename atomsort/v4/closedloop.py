"""
v4 closed-loop simulator: image -> plan -> execute -> re-image -> repair,
with imaging errors and stochastic losses (DECISION_LOG V4-5).

Physics / measurement model (every number from the hardware profile; the
loss-on-unseen-atom rules below are ASSUMPTIONS, chosen conservative):
  * imaging: each real atom is lost with p_loss_image, then each site is
    misread: atom -> "empty" with p_false_neg, empty -> "atom" with p_false_pos.
    Imaging takes t_image; vacuum loss exp(-t/tau) applies to every waiting atom.
  * the planner sees ONLY the measured image.  Its plan is legal for that
    image, not necessarily for the true grid:
      - a "ghost" (false positive) at a tweezer intersection: nothing moves;
      - an unseen real atom at an intersection is carried along (it IS picked);
      - an unseen stationary atom within the clearance of any moving tweezer
        path (loaded, or empty if empty_tweezer_clearance) is LOST (ASSUMPTION:
        heating / accidental drag treated as loss);
      - an atom dropped onto an occupied site: BOTH atoms are lost (ASSUMPTION:
        light-assisted collisions in one trap).
    Transport survival per moved atom s_handoff^2 * s_site^dist, as everywhere.
  * planning time is wall clock of the planner and charged as vacuum loss.
  * stop rule: stop when the measured image shows a full target, or after
    ``max_rounds`` rearrangement rounds.  TRUE success = the real target is
    full at the end; "declared" success = the final image says so.

Continuous reloading (``reload_cycles``): after each experiment a fraction
``p_exp_loss`` of target atoms is lost (ASSUMPTION: e.g. readout loss), the
reservoir outside the target is re-loaded (each empty non-target site filled
with p_load, taking t_reload), and the loop repairs the target again instead
of re-sorting from scratch.
"""
from __future__ import annotations
import math
import time
import numpy as np

from ..model.legality import path_offsets


def image(true, rng, im):
    true = true & (rng.random(true.shape) >= im["p_loss_image"])
    r = rng.random(true.shape)
    meas = np.where(true, r >= im["p_false_neg"], r < im["p_false_pos"])
    return true, meas


def execute_true(true, moves, cfg, rng):
    """Execute a plan on the TRUE grid (see module doc).  Returns (grid, T, events)."""
    cur = true.copy()
    n, m = cur.shape
    T = 0.0
    ev = dict(swept_lost=0, collision_lost=0, transport_lost=0)
    ln_vac = None
    for mv in moves:
        R = np.asarray(mv.rows); C = np.asarray(mv.cols)
        dR = np.asarray(mv.dr); dC = np.asarray(mv.dc)
        rc = np.zeros(cur.shape, bool); rc[np.ix_(R, C)] = True
        picked = cur & rc
        static = cur & ~rc
        # sweeping over stationary atoms
        for i, r in enumerate(R):
            for j, c in enumerate(C):
                a, b = int(dR[i]), int(dC[j])
                if a == 0 and b == 0:
                    continue
                if not cfg.empty_tweezer_clearance and not picked[r, c]:
                    continue
                for (orr, occ_) in path_offsets(a, b, cfg.clearance_sites):
                    rr, cc = r + orr, c + occ_
                    if (rr, cc) == (r + a, c + b):
                        continue                          # landing handled below
                    if 0 <= rr < n and 0 <= cc < m and static[rr, cc]:
                        static[rr, cc] = False; cur[rr, cc] = False; ev["swept_lost"] += 1
        new = cur & ~rc
        for i, r in enumerate(R):
            for j, c in enumerate(C):
                if not picked[r, c]:
                    continue
                d = math.hypot(dR[i], dC[j])
                if rng.random() >= cfg.s_handoff ** 2 * cfg.s_transport_per_site ** d:
                    ev["transport_lost"] += 1
                    continue
                rr, cc = r + dR[i], c + dC[j]
                if new[rr, cc]:
                    new[rr, cc] = False; ev["collision_lost"] += 2
                else:
                    new[rr, cc] = True
        cur = new
        t = cfg.t_pick + cfg.t_drop + 2 * math.sqrt(mv.dist_sites * cfg.spacing / cfg.a_max)
        T += t
        cur &= rng.random(cur.shape) < math.exp(-t / cfg.tau_vacuum)
    return cur, T, ev


def acquire(true, rng, imaging, cfg, n_images=1, fuse="or"):
    """Take n_images images (each t_image, vacuum loss during the exposure,
    then imaging loss, then readout errors) and fuse them per site:
    'or'  -> occupied if ANY image shows an atom  (false negatives ~ p_fn^n),
    'and' -> occupied if ALL images show an atom  (false positives ~ p_fp^n).
    Returns (true, measured, time spent)."""
    meas = None
    for _ in range(n_images):
        true &= rng.random(true.shape) < math.exp(-cfg.t_image / cfg.tau_vacuum)
        true, m = image(true, rng, imaging)
        meas = m if meas is None else ((meas | m) if fuse == "or" else (meas & m))
    return true, meas, n_images * cfg.t_image


def run_closed_loop(occ, target, planner, cfg, imaging, rng=None, max_rounds=3, charge_planning=True,
                    n_images=1, fuse="or", confirm=False):
    """confirm=True: when the fused image shows a full target, take ONE more
    image; declare success only if it is also full, else keep repairing."""
    rng = np.random.default_rng(rng)
    true = occ.copy()
    rounds = 0
    evs = dict(swept_lost=0, collision_lost=0, transport_lost=0)
    plan_ts = []
    true, meas, t_cycle = acquire(true, rng, imaging, cfg, n_images, fuse)
    while True:
        if meas[target].all():
            if not confirm:
                break
            true, m2, dt_im = acquire(true, rng, imaging, cfg, 1)
            t_cycle += dt_im
            if m2[target].all():
                break
            meas = meas & m2 if fuse == "and" else m2 | (meas & ~target)
        if rounds >= max_rounds or meas.sum() < target.sum():
            break
        t0 = time.perf_counter()
        plan = planner(meas, target, cfg)
        dt = time.perf_counter() - t0
        plan_ts.append(dt)
        if charge_planning:
            true &= rng.random(true.shape) < math.exp(-dt / cfg.tau_vacuum)
        true, T, ev = execute_true(true, plan.moves, cfg, rng)
        for k in evs:
            evs[k] += ev[k]
        rounds += 1
        t_cycle += dt + T
        true, meas, dt_im = acquire(true, rng, imaging, cfg, n_images, fuse)
        t_cycle += dt_im
    return dict(success=bool(true[target].all()), declared=bool(meas[target].all()), rounds=rounds,
                cycle_time=t_cycle, plan_time=sum(plan_ts), defects=int((target & ~true).sum()),
                final=true, **evs)


def best_round_count(results_by_k, t_load=0.2):
    """results_by_k: {k: list of run dicts}.  Returns the k maximising the
    rate of TRUE defect-free arrays per second, (P_success / (t_load + E[cycle]))
    with t_load = time to load a fresh array (ASSUMPTION 200 ms), plus the table."""
    tab = {}
    for k, rs in results_by_k.items():
        ps = np.mean([r["success"] for r in rs])
        tc = np.mean([r["cycle_time"] for r in rs])
        tab[k] = dict(p_success=ps, p_declared=np.mean([r["declared"] for r in rs]),
                      false_declared=np.mean([r["declared"] and not r["success"] for r in rs]),
                      cycle_time=tc, rate=ps / (t_load + tc))
    kbest = max(tab, key=lambda k: tab[k]["rate"])
    return kbest, tab


def run_continuous(occ, target, planner, cfg, imaging, rng=None, cycles=10, p_exp_loss=0.02,
                   p_load=0.55, t_reload=0.1, max_rounds=3):
    """Continuous-reloading mode.  Returns per-cycle dicts."""
    rng = np.random.default_rng(rng)
    grid = occ.copy()
    out = []
    for c in range(cycles):
        r = run_closed_loop(grid, target, planner, cfg, imaging, rng, max_rounds)
        out.append({k: v for k, v in r.items() if k != "final"})
        grid = r["final"].copy()
        grid[target] &= rng.random(int(target.sum())) >= p_exp_loss          # the experiment
        empty_res = ~target & ~grid
        grid |= empty_res & (rng.random(grid.shape) < p_load)               # reload reservoir
        out[-1]["t_reload"] = t_reload
    return out


# ------------------------------------------------------------------ Bayes filter
class BeliefTracker:
    """Per-site occupancy belief b = P(atom) across rounds (DECISION_LOG V4-5).

    predict: apply the executed plan to b (an atom at an intersection moves
             with its tweezer and survives with s_handoff^2 s_site^d), vacuum
             decay for the elapsed time;
    update : Bayes rule with the imaging error model (p_false_pos/neg, p_loss_image).
    view   : the occupancy handed to the planner.  A target site counts as a
             HOLE only if b < hole_thr (confidently empty); otherwise it is
             treated as occupied, so the planner never drops an atom onto a
             site that may hold an unseen atom (collision = 2 atoms lost),
             at the price of sometimes waiting a round.  Outside the target
             a site is an atom if b > 0.5."""

    def __init__(self, shape, prior, imaging, hole_thr=0.02):
        self.b = np.full(shape, float(prior))
        self.im = imaging
        self.hole_thr = hole_thr

    def update(self, meas):
        fp, fn, pl = self.im["p_false_pos"], self.im["p_false_neg"], self.im["p_loss_image"]
        b = self.b * (1 - pl)
        l1 = np.where(meas, 1 - fn, fn)          # P(meas | atom)
        l0 = np.where(meas, fp, 1 - fp)          # P(meas | empty)
        self.b = b * l1 / np.maximum(b * l1 + (1 - b) * l0, 1e-300)

    def decay(self, t, cfg):
        self.b *= math.exp(-t / cfg.tau_vacuum)

    def predict(self, moves, cfg):
        b = self.b
        for mv in moves:
            R = np.asarray(mv.rows); C = np.asarray(mv.cols)
            dR = np.asarray(mv.dr); dC = np.asarray(mv.dc)
            v = b[np.ix_(R, C)].copy()
            d = np.hypot(dR[:, None], dC[None, :])
            v *= cfg.s_handoff ** 2 * cfg.s_transport_per_site ** d
            b[np.ix_(R, C)] = 0.0
            Re = (R[:, None] + dR[:, None]) * np.ones_like(C)[None, :]
            Ce = np.ones_like(R)[:, None] * (C[None, :] + dC[None, :])
            old = b[Re, Ce]
            b[Re, Ce] = old * (1 - v) + v * (1 - old)        # both present -> both lost (same rule as execute_true)
            t = cfg.t_pick + cfg.t_drop + 2 * math.sqrt(mv.dist_sites * cfg.spacing / cfg.a_max)
            b *= math.exp(-t / cfg.tau_vacuum)
        self.b = b

    def view(self, target):
        return np.where(target, self.b >= self.hole_thr, self.b > 0.5)

    def declared_full(self, target, thr=0.99):
        return bool((self.b[target] > thr).all())


def run_closed_loop_bayes(occ, target, planner, cfg, imaging, rng=None, max_rounds=3, prior=0.5,
                          hole_thr=0.02, charge_planning=True):
    rng = np.random.default_rng(rng)
    true = occ.copy()
    bt = BeliefTracker(occ.shape, prior, imaging, hole_thr)
    evs = dict(swept_lost=0, collision_lost=0, transport_lost=0)
    plan_ts = []
    true, meas, t_cycle = acquire(true, rng, imaging, cfg, 1)
    bt.update(meas)
    rounds = 0
    while not bt.declared_full(target) and rounds < max_rounds:
        view = bt.view(target)
        if view.sum() < target.sum():
            break
        t0 = time.perf_counter()
        plan = planner(view, target, cfg) if not view[target].all() else None
        dt = time.perf_counter() - t0
        plan_ts.append(dt)
        if charge_planning:
            true &= rng.random(true.shape) < math.exp(-dt / cfg.tau_vacuum)
        bt.decay(dt, cfg)
        T = 0.0
        if plan is not None and plan.moves:
            true, T, ev = execute_true(true, plan.moves, cfg, rng)
            for k in evs:
                evs[k] += ev[k]
            bt.predict(plan.moves, cfg)
        rounds += 1
        t_cycle += dt + T
        bt.decay(cfg.t_image, cfg)
        true, meas, dt_im = acquire(true, rng, imaging, cfg, 1)
        t_cycle += dt_im
        bt.update(meas)
    return dict(success=bool(true[target].all()), declared=bt.declared_full(target), rounds=rounds,
                cycle_time=t_cycle, plan_time=sum(plan_ts), defects=int((target & ~true).sum()),
                final=true, **evs)
