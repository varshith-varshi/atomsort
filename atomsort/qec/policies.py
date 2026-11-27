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


class AoyamaST(Aoyama):
    """AOYAMA with the state transfer of re-placed occupied DATA atoms charged (QEC-faithful variant, added after the
    first held-out run showed AOYAMA's speed comes from re-placing occupied atoms for free).

    Re-placing an occupied data atom discards its quantum state unless it is transferred to the fresh atom (the
    CZ-H-CZ transfer of Aoyama & Ino's protocol). Charged here [derived]:
      time  : one gate layer of the profile's own syndrome-extraction round, once per cycle with any data transfer
              (FAST: 4.45 ms / 4; SLOW: SE stage of t_core / 4);
      error : the Pauli channel of two CX gates on the data qubit (X: IX + ZX, Z: ZI + ZX, per gate);
      loss  : either atom lost in either of two gates, 1 - (1 - p_loss_gate)^4.
    Re-placed ANCILLAS are free (they are reset anyway)."""
    name = "AOYAMA-ST"

    def st_noise(self, sim):
        p = sim.prof
        cx = p.cx_pauli
        px1 = cx.get("IX", 0) + cx.get("ZX", 0) + cx.get("XI", 0); pz1 = cx.get("ZI", 0) + cx.get("ZX", 0) + cx.get("IZ", 0)
        return 1 - (1 - p.p_loss_gate) ** 4, 1 - (1 - px1) ** 2, 1 - (1 - pz1) ** 2

    @staticmethod
    def gate_layer_time(sim):
        p = sim.prof
        if p.sz_reload_every:                    # SLOW: t_core = SE + moves + 33.7 ms MCM block
            return (p.t_core(sim.d) - 33.7e-3) / 4
        return 4.45e-3 / 4                       # FAST: Bluvstein round / 4 gate layers

    def decide(self, sim, s, r, vd, va, rng):
        fd, fa, t, disturbed = Aoyama.decide(self, sim, s, r, vd, va, rng)
        st = [sim.di[q] for q in disturbed if q in sim.di]
        if st:
            t += self.gate_layer_time(sim)
        return fd, fa, t, disturbed, st          # data in `st` also keep the fresh-atom placement failure (res[3])


def gate_policies():
    return [Oracle(), Seq(), Par(), Aoyama(), Lazy(2), Lazy(3), Lazy(5)]


# =========================================================================================== Q2 / Q3 policies
class NoRefill(Policy):
    """Q2 baseline: never refill (holes accumulate as erasures)."""
    name = "NONE"

    def decide(self, sim, s, r, vd, va, rng):
        return [], [], 0.0


class AncOnly(Par):
    """Q2 baseline: refill only ancilla sites (row-parallel); empty data sites stay empty (fixed-role architectures)."""
    name = "ANC-ONLY"

    def decide(self, sim, s, r, vd, va, rng):
        return Par.decide(self, sim, s, r, [], va, rng)


class IdealMoves(Policy):
    """Q3 bound: refill every detected vacancy every round with the real per-event overhead (software + fixed) but
    ZERO move time. No move scheduler, however clever, can beat this on cycle time."""
    name = "IDEAL-MOVES"

    def decide(self, sim, s, r, vd, va, rng):
        if not vd and not va:
            return [], [], 0.0
        return vd, va, self.overhead(sim)


def batch_cover(sim, targets, order=None):
    """Greedy cover of target sites by legal 2D AOD batches.

    A batch is a row set R and column set C (AOD tones); tweezers sit at every intersection. With the reservoir laid
    out as a mirror copy of the code lattice directly above the patch (columns aligned; per-tone vertical displacements
    map reservoir rows to target rows in order, P model), a batch is legal here iff every intersection of R x C is
    either a target of the batch or a NON-site of the code lattice (empty, so nothing is dropped on an atom and the
    mirrored reservoir has no atom there to carry). In the rotated surface code data sites are (odd, odd) and ancillas
    (even, even), so e.g. one data row and one ancilla row always combine. Transit-path clearance over the array is
    not modelled (same for every policy)."""
    coords = sim.coords
    sites = {(x, y) for (x, y) in coords.values()}
    todo = list(order) if order is not None else sorted(targets, key=lambda q: (coords[q][1], coords[q][0]))
    left = set(todo)
    batches = []
    for seed in todo:
        if seed not in left:
            continue
        B = [seed]; left.discard(seed)
        rows = {coords[seed][1]}; cols = {coords[seed][0]}
        tset = {coords[seed]}
        for q in todo:
            if q not in left:
                continue
            x, y = coords[q]
            nr, nc = rows | {y}, cols | {x}
            ok = True
            for yy in nr:
                for xx in nc:
                    p = (xx, yy)
                    if p in sites and p not in tset and p != (x, y):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                B.append(q); left.discard(q); rows, cols = nr, nc; tset.add((x, y))
        batches.append(B)
    return batches


class Batch2D(Policy):
    """Q3 (a): refill every detected vacancy every round with the fewest legal 2D AOD batches (greedy cover)."""
    name = "BATCH2D"

    def decide(self, sim, s, r, vd, va, rng):
        if not vd and not va:
            return [], [], 0.0
        self.geometry(sim)
        qs = self.sites(sim, vd, va)
        batches = batch_cover(sim, qs)
        t = self.overhead(sim) + sum(max(self.tmove[q] for q in b) for b in batches)
        return vd, va, t


# ------------------------------------------------------------------------------- effective-distance priority
class DistanceOracle:
    """Effective code distance with empty data sites, from the decoder's own graph: shortest boundary-to-boundary path
    with odd logical parity in the single-round X-error graph (and Z-error graph), present data qubit = weight 1,
    empty = weight 0. Damage of a hole h = d_eff(holes without h) - d_eff(holes)."""

    def __init__(self, sim):
        import heapq
        self.heapq = heapq
        self.sim = sim
        self.graphs = []
        for kind in ("X", "Z"):
            edges = []
            for qi, q in enumerate(sim.data):
                dets, ob = sim.eff[(kind, ("data", 1, 0), q)]
                if len(dets) == 0:
                    continue
                u = dets[0]; v = dets[1] if len(dets) > 1 else -1
                edges.append((u, v, qi, ob))
            self.graphs.append(edges)

    def d_eff(self, empty):
        best = 10 ** 9
        for edges in self.graphs:
            adj = {}
            for (u, v, qi, ob) in edges:
                w = 0 if qi in empty else 1
                adj.setdefault(u, []).append((v, w, ob)); adj.setdefault(v, []).append((u, w, ob))
            # Dijkstra from boundary (-1, parity 0) to boundary (-1, parity 1)
            dist = {(-1, 0): 0}
            pq = [(0, -1, 0)]
            while pq:
                dd, n, par = self.heapq.heappop(pq)
                if dist.get((n, par), 1e9) < dd:
                    continue
                if n == -1 and par == 1:
                    best = min(best, dd)
                    break
                for (m, w, ob) in adj.get(n, []):
                    key = (m, par ^ int(ob))
                    if dd + w < dist.get(key, 1e9):
                        dist[key] = dd + w
                        self.heapq.heappush(pq, (dd + w, m, par ^ int(ob)))
        return best

    def damage(self, empty_data):
        base = self.d_eff(set(empty_data))
        return {qi: self.d_eff(set(empty_data) - {qi}) - base for qi in empty_data}


class BDB(Batch2D):
    """Budgeted, distance-aware, batched replacement. Each round: priority of each detected hole, then at most
    `budget` legal 2D batches, seeded by the highest-priority remaining hole and grown greedily; holes not covered wait
    (known erasures). priority in {'distance', 'data-first', 'ancilla-first', 'boundary-first', 'random'}."""

    def __init__(self, budget=1, priority="distance", anc_weight=0.5):
        self.budget, self.priority, self.anc_weight = budget, priority, anc_weight
        self.name = f"BDB-{priority}-B{budget}"
        self._do = None

    def scores(self, sim, vd, va, rng):
        sc = {}
        if self.priority == "distance":
            if self._do is None or self._do.sim is not sim:
                self._do = DistanceOracle(sim)
            dmg = self._do.damage(vd) if vd else {}
            for qi in vd:
                sc[sim.data[qi]] = dmg[qi] + 1e-3 * len(vd)       # every data hole above every ancilla hole of 0 damage
            for ai in va:
                sc[sim.anc[ai]] = self.anc_weight
        elif self.priority == "data-first":
            for qi in vd: sc[sim.data[qi]] = 2.0
            for ai in va: sc[sim.anc[ai]] = 1.0
        elif self.priority == "ancilla-first":
            for qi in vd: sc[sim.data[qi]] = 1.0
            for ai in va: sc[sim.anc[ai]] = 2.0
        elif self.priority == "boundary-first":
            xs = [x for (x, y) in sim.coords.values()]; ys = [y for (x, y) in sim.coords.values()]
            lo_x, hi_x, lo_y, hi_y = min(xs), max(xs), min(ys), max(ys)
            for q in self.sites(sim, vd, va):
                x, y = sim.coords[q]
                sc[q] = -min(x - lo_x, hi_x - x, y - lo_y, hi_y - y)
        else:
            for q in self.sites(sim, vd, va): sc[q] = rng.random()
        return sc

    def decide(self, sim, s, r, vd, va, rng):
        if not vd and not va:
            return [], [], 0.0
        self.geometry(sim)
        sc = self.scores(sim, vd, va, rng)
        order = sorted(sc, key=lambda q: -sc[q])
        batches = batch_cover(sim, order, order=order)[: self.budget]
        chosen = {q for b in batches for q in b}
        fd = [qi for qi in vd if sim.data[qi] in chosen]
        fa = [ai for ai in va if sim.anc[ai] in chosen]
        t = self.overhead(sim) + sum(max(self.tmove[q] for q in b) for b in batches)
        return fd, fa, t


def q3_policies(budgets=(1, 2, 3)):
    pols = [NoRefill(), AncOnly(), Oracle(), IdealMoves(), Seq(), Par(), Aoyama(), Lazy(2), Batch2D()]
    for b in budgets:
        pols.append(BDB(b, "distance"))
    return pols
