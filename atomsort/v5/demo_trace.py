"""
M5 demo data: replay a plan move by move with stochastic loss (fixed seed) and record what the demo shows.

Per move: the move (rows, cols, dr, dc), its stage label, the hardware clock after it (time profile), and the cells
where an atom was lost during it. Loss model = the paper's: each carried atom survives s_handoff^2 * s_site^d, every
atom survives exp(-t_move / tau) of vacuum loss per move; the planning time is shown as a separate first step and
charged the same way. Stage labels come from the planners' move tags.
"""
from __future__ import annotations
import math
import numpy as np

STAGES = {"res-supply": "reservoir supply", "cols": "column compression", "seg": "relay repair",
          "seg-batch": "relay repair (batched)", "rows": "row balancing (Tetris-style)",
          "v6-rows": "row phase (line planner)", "v6-cols": "column compression", "": "move"}


def stage_of(tag):
    return STAGES.get(tag, tag or "move")


def trace(occ, moves, cfg, prof, rng, t_plan_s=0.0):
    rng = np.random.default_rng(rng)
    cur = np.array(occ, bool, copy=True)
    out = []
    lost0 = []
    if t_plan_s > 0:                                   # vacuum loss while the planner runs
        dead = cur & (rng.random(cur.shape) >= math.exp(-t_plan_s / prof.tau))
        lost0 = np.argwhere(dead).tolist(); cur &= ~dead
    T = t_plan_s
    for mv in moves:
        R = np.asarray(mv.rows); C = np.asarray(mv.cols); dR = np.asarray(mv.dr); dC = np.asarray(mv.dc)
        sub = cur[np.ix_(R, C)].copy()
        lost = []
        new = cur.copy(); new[np.ix_(R, C)] = False
        for i in range(len(R)):
            for j in range(len(C)):
                if not sub[i, j]:
                    continue
                d = math.hypot(dR[i], dC[j])
                if rng.random() >= cfg.s_handoff ** 2 * cfg.s_transport_per_site ** d:
                    lost.append([int(R[i] + dR[i]), int(C[j] + dC[j])]); continue
                new[R[i] + dR[i], C[j] + dC[j]] = True
        t = prof.t_pick + prof.t_drop + float(prof.motion_time(mv.dist_sites))
        T += t
        vac = new & (rng.random(new.shape) >= math.exp(-t / prof.tau))
        lost += np.argwhere(vac).tolist()
        cur = new & ~vac
        out.append(dict(r=list(map(int, mv.rows)), c=list(map(int, mv.cols)), dr=list(map(int, mv.dr)),
                        dc=list(map(int, mv.dc)), stage=stage_of(getattr(mv, "tag", "")), t=round(T * 1e3, 4),
                        lost=lost))
    return dict(moves=out, lost_planning=lost0, t_plan_ms=t_plan_s * 1e3, final=cur)
