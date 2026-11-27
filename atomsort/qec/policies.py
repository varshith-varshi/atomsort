"""
Replacement policies for the Q1 gate. A policy sees, at the end of each round, the DETECTED empty data sites and empty
ancilla sites of one shot, and returns (data sites to refill, ancilla sites to refill, time spent[, disturbed sites]).

Time model (profiles.py): one refill event costs t_soft (software/latency) + t_fixed (other per-event overhead) + the
move time; a move (or a parallel batch) costs pick + drop + transit from the reservoir row (bang-bang, a_max).
The reservoir is a row of sites above the patch (y < 0) and is never empty (its reloading is charged separately,
profiles.sz_reload_*).

ORACLE  free, instantaneous replacement of every detected vacancy (the assumption of the theory papers).
SEQ     every detected vacancy every round, one move per atom ("individually move the necessary atoms",
        Atom Computing, arXiv:2506.09936 App. B, verbatim).
PAR     every detected vacancy every round, one parallel AOD step per target row, all atoms of a step from one
        reservoir row ("target rows are refilled sequentially with one parallel step per row", Bluvstein et al.,
        arXiv:2506.20661 Methods, verbatim).
AOYAMA  one parallel reloading step per round on the block R x C chosen by Aoyama & Ino's method (arXiv:2609.38939;
        Python port of the authors' MIT-licensed C++ code, github.com/kotamanegi/defect-aware-parallel-atom-reloading,
        src/solution/greedy.cpp + proposed.cpp): greedy row/column addition then hill climbing on
        f(R, C) = #vacancies in R x C - p_op |R||C|. Occupied sites inside the block are re-placed too (their
        protocol transfers the state with CZ-H-CZ); we charge each re-placed atom the refill failure probability as
        loss and ignore the state-transfer gate error (favourable to AOYAMA).
LAZY-k  PAR, but only every k-th round; vacancies wait as known erasures in between.
"""
from __future__ import annotations
import numpy as np


class Policy:
    name = "policy"
    free = False

    def geometry(self, sim):
        if getattr(self, "_geo", None) is sim:
            return
        self._geo = sim
        p = sim.prof
        unit = p.site_um / 2.0                        # Stim coordinates: neighbouring data qubits are 2 units apart
        self.dy = {}
        for q, (x, y) in sim.coords.items():
            self.dy[q] = y
        self.tmove = {}
        for q, (x, y) in sim.coords.items():
            dist = p.reservoir_gap_um + y * unit
            self.tmove[q] = 2 * p.t_pick + p.t_transit(dist)

    def overhead(self, sim):
        return sim.prof.t_soft + sim.prof.t_fixed

    def sites(self, sim, vd, va):
        return [sim.data[i] for i in vd] + [sim.anc[i] for i in va]


class Oracle(Policy):
    name, free = "ORACLE", True

    def decide(self, sim, s, r, vd, va, rng):
        return vd, va, 0.0


class Seq(Policy):
    name = "SEQ"

    def decide(self, sim, s, r, vd, va, rng):
        if not vd and not va:
            return [], [], 0.0
        self.geometry(sim)
        t = self.overhead(sim) + sum(self.tmove[q] for q in self.sites(sim, vd, va))
        return vd, va, t


class Par(Policy):
    name = "PAR"

    def decide(self, sim, s, r, vd, va, rng):
        if not vd and not va:
            return [], [], 0.0
        self.geometry(sim)
        rows = {}
        for q in self.sites(sim, vd, va):
            y = self.dy[q]
            rows[y] = max(rows.get(y, 0.0), self.tmove[q])
        return vd, va, self.overhead(sim) + sum(rows.values())


class Lazy(Par):
    def __init__(self, k):
        self.k = k
        self.name = f"LAZY-{k}"

    def decide(self, sim, s, r, vd, va, rng):
        if (r + 1) % self.k != 0:
            return [], [], 0.0
        return Par.decide(self, sim, s, r, vd, va, rng)


# ------------------------------------------------------------------------------------------- Aoyama & Ino (port)
def _greedy_with_scores(A, m_r, m_c):
    h, w = A.shape
    rows = np.zeros(h, bool); cols = np.zeros(w, bool)
    D = 1 - A
    gRow = D.sum(1).astype(np.int64); gCol = D.sum(0).astype(np.int64)
    u = np.zeros(h, np.int64); v = np.zeros(w, np.int64)
    rc = cc = 0
    while rc < m_r or cc < m_c:
        add_row = cc == m_c or (rc < m_r and rc * m_c < cc * m_r)
        if add_row:
            score = np.where(rows, -1, u * (w + 1) + gRow)
            best = int(np.argmax(score))
            rows[best] = True; rc += 1
            v += D[best]
        else:
            score = np.where(cols, -1, v * (h + 1) + gCol)
            best = int(np.argmax(score))
            cols[best] = True; cc += 1
            u += D[:, best]
    removed_rows = np.flatnonzero(rows & (u == 0)); removed_cols = np.flatnonzero(cols & (v == 0))
    rows &= u > 0; cols &= v > 0
    for j in removed_cols:
        u -= D[:, j]
    for i in removed_rows:
        v -= D[i]
    return rows, cols, u, v


def _hill_climb(A, rows, cols, m_r, m_c, p_op, u, v):
    D = 1 - A
    rows = rows.copy(); cols = cols.copy(); u = u.copy(); v = v.copy()
    rc, cc = int(rows.sum()), int(cols.sum())
    while True:
        best = (0.0, None)
        for axis, sel, sc, cnt, cap, other in (("r", rows, u, rc, m_r, cc), ("c", cols, v, cc, m_c, rc)):
            add = remove = -1
            for i in range(len(sel)):
                if sel[i]:
                    if remove == -1 or sc[i] < sc[remove]:
                        remove = i
                elif add == -1 or sc[i] > sc[add]:
                    add = i
            cost = p_op * other
            if cnt < cap and add != -1 and sc[add] - cost > best[0]:
                best = (sc[add] - cost, (axis, -1, add))
            if remove != -1 and cost - sc[remove] > best[0]:
                best = (cost - sc[remove], (axis, remove, -1))
            if add != -1 and remove != -1 and sc[add] - sc[remove] > best[0]:
                best = (sc[add] - sc[remove], (axis, remove, add))
        if best[1] is None or best[0] <= 0:
            break
        axis, rem, add = best[1]
        if axis == "r":
            if rem != -1:
                rows[rem] = False; rc -= 1; v -= D[rem]
            if add != -1:
                rows[add] = True; rc += 1; v += D[add]
        else:
            if rem != -1:
                cols[rem] = False; cc -= 1; u -= D[:, rem]
            if add != -1:
                cols[add] = True; cc += 1; u += D[:, add]
    return rows, cols


def aoyama_block(A, m_r, m_c, p_op):
    rows, cols, u, v = _greedy_with_scores(A, m_r, m_c)
    return _hill_climb(A, rows, cols, m_r, m_c, p_op, u, v)


class Aoyama(Policy):
    name = "AOYAMA"

    def __init__(self, p_op=None, max_rows=None, max_cols=None):
        self.p_op, self.max_rows, self.max_cols = p_op, max_rows, max_cols

    def decide(self, sim, s, r, vd, va, rng):
        if not vd and not va:
            return [], [], 0.0, []
        self.geometry(sim)
        ys = sorted({y for (x, y) in sim.coords.values()}); xs = sorted({x for (x, y) in sim.coords.values()})
        yi = {y: i for i, y in enumerate(ys)}; xi = {x: i for i, x in enumerate(xs)}
        A = np.ones((len(ys), len(xs)), np.int64)          # non-sites count as occupied (no vacancy), as in the paper's grid
        vac = set(self.sites(sim, vd, va))
        for q in vac:
            x, y = sim.coords[q]
            A[yi[y], xi[x]] = 0
        m_r = self.max_rows or len(ys); m_c = self.max_cols or len(xs)
        p_op = self.p_op if self.p_op is not None else sim.prof.refill_fail
        rows, cols = aoyama_block(A, m_r, m_c, p_op)
        fd, fa, disturbed = [], [], []
        site_at = {(sim.coords[q][1], sim.coords[q][0]): q for q in sim.coords}
        for i in np.flatnonzero(rows):
            for j in np.flatnonzero(cols):
                q = site_at.get((ys[i], xs[j]))
                if q is None:
                    continue
                if q in vac:
                    (fd if q in sim.di else fa).append(sim.di[q] if q in sim.di else sim.ai[q])
                else:
                    disturbed.append(q)
        if not fd and not fa:
            return [], [], 0.0, []
        t = self.overhead(sim) + max(self.tmove[sim.data[i]] for i in fd) if fd else 0.0
        if fa:
            t = max(t, self.overhead(sim) + max(self.tmove[sim.anc[i]] for i in fa))
        return fd, fa, t, disturbed


def gate_policies():
    return [Oracle(), Seq(), Par(), Aoyama(), Lazy(2), Lazy(3), Lazy(5)]
