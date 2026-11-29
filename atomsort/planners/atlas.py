"""
ATLAS (REFERENCE planner, not ours): O. Savola and A. Paler, "ATLAS: Efficient Atom Rearrangement for Defect-Free
Neutral-Atom Quantum Arrays Under Transport Loss", arXiv:2511.16303 (2025).  The paper says the code is open source,
but the link is removed for review and no repository could be found (2026-11-29), so this is a re-implementation from
the paper's text (Sec. 3.1, Fig. 2).

Planning phase (paper Sec. 3.1), on a virtual copy of the array:
  1. target zone: the L x L block (our benchmark fixes the target; ATLAS's loss-aware sizing is implemented in
     ``atlas_target_size`` and used only by the reproduction script);
  2. row-wise centering: every target row is split at its centre; defects are processed from the centre outward,
     each paired with the closest still-unused atom on its side (it may lie outside the target columns); all moves
     of a row form one batch;
  3. column-wise centering: the same for every target column, columns processed from the left edge to the right;
  4. spread-and-squeeze (up to 4 cycles, until nothing moves): in every row above and below the target band the
     atoms whose column lies in the band's span are slid outward (left half towards the left edge column of the
     target zone, right half towards the right edge column), one batch per row; then a column-wise centering;
  5. corner blocks: the four delta x delta corner blocks are shifted inward (horizontally) by delta in one batch if
     that is legal, else upper/lower or left/right pairs, else single blocks; then a column-wise centering;
  6. a second, shorter spread-and-squeeze (up to 3 cycles);
  7. defect repair: each remaining defect gets the nearest available atom outside the target band, moved along a
     direct, L-shaped or BFS (shortest, A*-equivalent on a unit grid) collision-free path, one atom at a time.
Optional (paper Sec. 4.6, "parallel ATLAS", variant ``atlas-par``): steps are iterated until no improvement and
recorded moves are merged greedily into larger AOD batches when the merged move is legal (the paper's six AOD rules;
here our legality checker, which is at least as strict) and commutes with the moves it overtakes.

Mapping to our model (see DEVIATIONS.md, "ATLAS"):
  * a batch = one AOD move per line with per-tone displacements (P model); in the U model each line batch is executed
    as equal-displacement groups (the same rule as for PSCA, ``psca.split_line``);
  * a multi-segment repair path is one straight move per segment (our original model has no corner moves);
  * the spread direction and the inward direction of corner blocks are not fully specified in the text; we use the
    reading consistent with Fig. 2(d)-(g) (atoms are spread towards the target zone's left/right edge columns, corner
    blocks move horizontally so that the final column-wise centering can pull them in);
  * rectangular targets only (ATLAS assembles an L x L block).
The planner never reads the time profile.
"""
from __future__ import annotations
import heapq
import math
import time
from collections import deque
import numpy as np

from ..config import Config, DEFAULT
from ..model.move import Move, Plan
from ..model.legality import check_move, apply_move
from .base import register
from .psca import split_line


# ------------------------------------------------------------------------------------------- helpers
def _bbox(target):
    rr, cc = np.nonzero(target)
    r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
    if target[r0:r1 + 1, c0:c1 + 1].sum() != target.sum() or not target[r0:r1 + 1, c0:c1 + 1].all():
        raise ValueError("ATLAS: rectangular targets only")
    return int(r0), int(r1), int(c0), int(c1)


class _Sim:
    """Virtual array + recorded moves; every emitted move is checked by our legality checker."""

    def __init__(self, occ, cfg):
        self.O = np.asarray(occ, bool).copy()
        self.cfg = cfg
        self.uniform = bool(cfg.uniform_displacement)
        self.moves = []

    def line(self, axis, idx, xs, ys, tag):
        """Order-preserving map of one line (axis 0 = row idx, axis 1 = column idx): xs -> ys."""
        xs = np.asarray(xs, int); ys = np.asarray(ys, int)
        keep = xs != ys
        if not keep.any():
            return 0
        o = np.argsort(xs)
        xs, ys = xs[o], ys[o]
        n = 0
        for g in split_line(xs, ys, 10 ** 9, self.uniform):
            src = xs[g]; dv = ys[g] - xs[g]
            mv_d = int(dv[0]) if self.uniform else tuple(int(v) for v in dv)
            if axis == 0:
                mv = Move((int(idx),), tuple(int(c) for c in src), 0, mv_d, tag)
            else:
                mv = Move(tuple(int(r) for r in src), (int(idx),), mv_d, 0, tag)
            self.apply(mv)
            n += 1
        return n

    def apply(self, mv, check=True):
        if check:
            ok, why = check_move(self.O, mv, self.cfg)
            if not ok:
                raise RuntimeError(f"ATLAS produced an illegal move ({mv.tag}): {why}")
        self.O = apply_move(self.O, mv, self.cfg, check=False)
        self.moves.append(mv)

    def legal(self, mv):
        return check_move(self.O, mv, self.cfg)[0]


def _center_line(vals, lo, hi):
    """Paper step 2/3 on one line: target span [lo, hi]; returns (xs, ys) of the moves."""
    v = vals.copy()
    mid = (lo + hi + 1) // 2                      # left half lo..mid-1, right half mid..hi
    xs, ys = [], []
    # left half: defects from the centre towards the left edge, each takes the nearest atom to its left
    src = None
    for d in range(mid - 1, lo - 1, -1):
        if v[d]:
            continue
        a = d - 1
        while a >= 0 and not v[a]:
            a -= 1
        if a < 0:
            break
        v[a] = False; v[d] = True
        xs.append(a); ys.append(d)
    for d in range(mid, hi + 1):
        if v[d]:
            continue
        a = d + 1
        while a < len(v) and not v[a]:
            a += 1
        if a >= len(v):
            break
        v[a] = False; v[d] = True
        xs.append(a); ys.append(d)
    # each atom moves at most once and the map is order-preserving (shown in the module docstring of tests)
    return xs, ys


def _row_centering(S, r0, r1, c0, c1, tag="row-center"):
    n = 0
    for r in range(r0, r1 + 1):
        xs, ys = _center_line(S.O[r], c0, c1)
        n += S.line(0, r, xs, ys, tag)
    return n


def _col_centering(S, r0, r1, c0, c1, tag="col-center"):
    n = 0
    for c in range(c0, c1 + 1):
        xs, ys = _center_line(S.O[:, c], r0, r1)
        n += S.line(1, c, xs, ys, tag)
    return n


def _spread(S, r0, r1, c0, c1):
    """Rows above and below the band: atoms in the band's column span slide outward (left half packed towards the
    left edge column c0, right half towards c1), order-preserving, one batch per row."""
    nr = S.O.shape[0]
    mid = (c0 + c1 + 1) // 2
    n = 0
    for r in list(range(0, r0)) + list(range(r1 + 1, nr)):
        row = S.O[r]
        xs, ys = [], []
        left = [c for c in range(c0, mid) if row[c]]            # ascending
        for k, c in enumerate(left):
            xs.append(c); ys.append(c0 + k)
        right = [c for c in range(mid, c1 + 1) if row[c]]
        for k, c in enumerate(reversed(right)):
            xs.append(c); ys.append(c1 - k)
        n += S.line(0, r, xs, ys, "spread")
    return n


def _spread_squeeze(S, box, cycles):
    r0, r1, c0, c1 = box
    for _ in range(cycles):
        if S.O[r0:r1 + 1, c0:c1 + 1].all():
            return
        a = _spread(S, *box)
        b = _col_centering(S, *box, tag="squeeze")
        if a + b == 0:
            return


def _corner_blocks(S, box):
    """Shift the corner blocks inward (horizontally by delta) in as few batches as legality allows."""
    r0, r1, c0, c1 = box
    nr, nc = S.O.shape
    top, bot = list(range(0, r0)), list(range(r1 + 1, nr))
    left, right = list(range(0, c0)), list(range(c1 + 1, nc))
    dl, drt = c0, nc - 1 - c1                       # inward shift = width of the side margin (delta)
    if not (top or bot) or not (left or right):
        return 0
    blocks = {}
    for vn, R in (("T", top), ("B", bot)):
        for hn, C, d in (("L", left, dl), ("R", right, -drt)):
            if R and C and S.O[np.ix_(R, C)].any():
                blocks[vn + hn] = (R, C, d)

    def mk(keys):
        R = sorted(set(r for k in keys for r in blocks[k][0]))
        cols, dcs = [], []
        for k in keys:
            for c in blocks[k][1]:
                if c not in cols:
                    cols.append(c); dcs.append(blocks[k][2])
        o = np.argsort(cols)
        cols = [cols[i] for i in o]; dcs = [dcs[i] for i in o]
        # all rows of the union get tones: every block row x every chosen column is an intersection
        if S.uniform and len(set(dcs)) > 1:
            return None
        # rows that only belong to other blocks would pick their atoms too; require the union to be the product
        prod = set((r, c) for r in R for c in cols)
        want = set((r, c) for k in keys for r in blocks[k][0] for c in blocks[k][1])
        if prod != want:
            return None
        return Move(tuple(R), tuple(cols), 0, dcs[0] if S.uniform else tuple(dcs), "corner")

    done, n = set(), 0
    options = [tuple(blocks)] + [("TL", "BL"), ("TR", "BR"), ("TL", "TR"), ("BL", "BR")] + [(k,) for k in blocks]
    for keys in options:
        keys = tuple(k for k in keys if k in blocks and k not in done)
        if not keys:
            continue
        mv = mk(keys)
        if mv is not None and S.legal(mv):
            S.apply(mv); n += 1; done.update(keys)
    return n


def _bfs_path(O, src, dst_set_mask):
    """Shortest 4-connected path from src through EMPTY sites to any site in dst_set_mask (empty target holes)."""
    nr, nc = O.shape
    prev = {src: None}
    q = deque([src])
    while q:
        u = q.popleft()
        if u != src and dst_set_mask[u]:
            path = [u]
            while prev[path[-1]] is not None:
                path.append(prev[path[-1]])
            return path[::-1]
        r, c = u
        for v in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= v[0] < nr and 0 <= v[1] < nc and v not in prev and not O[v]:
                prev[v] = u
                q.append(v)
    return None


def _segments(path):
    segs, start = [], path[0]
    for a, b, c in zip(path, path[1:], path[2:] + [None]):
        if c is None or (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            segs.append((start, b)); start = b
    return segs


def _repair(S, target, box, max_defects=None):
    """Step 7: each remaining defect is filled by the nearest available atom outside the target band, moved along a
    collision-free (BFS-shortest) path, one straight single-atom move per segment."""
    r0, r1, c0, c1 = box
    band = np.zeros_like(target)
    band[r0:r1 + 1, :] = True
    band[:, c0:c1 + 1] = True
    k = 0
    while True:
        holes = np.argwhere(target & ~S.O)
        if holes.size == 0 or (max_defects is not None and k >= max_defects):
            return
        spares = np.argwhere(S.O & ~target)
        if spares.size == 0:
            return
        # defect closest to any spare first; prefer spares outside the band (paper), else any spare
        best = None
        for (hr, hc) in holes:
            d = np.abs(spares[:, 0] - hr) + np.abs(spares[:, 1] - hc)
            pref = band[spares[:, 0], spares[:, 1]]
            d = d + 10 ** 6 * pref
            i = int(np.argmin(d))
            if best is None or d[i] < best[0]:
                best = (d[i], (int(hr), int(hc)))
        hr, hc = best[1]
        # route: BFS from the hole to the nearest spare; empty sites cost 1, occupied sites are allowed but the path is
        # then executed as an obstacle relay (each atom on the path steps forward to the next atom's site, the one
        # nearest the hole first), so every single-atom move travels over empty sites only.
        goal = S.O & ~target
        nr, nc = S.O.shape
        INF = 10 ** 9
        dist = np.full((nr, nc), INF, int); dist[hr, hc] = 0
        prev = {}
        heap = [(0, hr, hc)]
        found = None
        while heap:
            du, ur, uc = heapq.heappop(heap)
            if du > dist[ur, uc]:
                continue
            if goal[ur, uc] and (ur, uc) != (hr, hc):
                found = (ur, uc)
                break
            for vr, vc in ((ur + 1, uc), (ur - 1, uc), (ur, uc + 1), (ur, uc - 1)):
                if not (0 <= vr < nr and 0 <= vc < nc):
                    continue
                w = 1 if (not S.O[vr, vc] or goal[vr, vc]) else 3        # passing an atom costs a relay hop
                if du + w < dist[vr, vc]:
                    dist[vr, vc] = du + w; prev[(vr, vc)] = (ur, uc)
                    heapq.heappush(heap, (du + w, vr, vc))
        if found is None:
            return
        path = [found]
        while path[-1] != (hr, hc):
            path.append(prev[path[-1]])          # spare -> ... -> hole
        occ_idx = [i for i, q in enumerate(path) if S.O[q]]        # path[0] is the spare
        hops = []                                # (from index, to index), executed hole-side first
        nxt = len(path) - 1
        for i in reversed(occ_idx):
            hops.append((i, nxt)); nxt = i
        for i, j in hops:
            for a_, b_ in _segments(path[i:j + 1]):
                mv = Move((a_[0],), (a_[1],), b_[0] - a_[0], b_[1] - a_[1], "repair")
                if not S.legal(mv):
                    return
                S.apply(mv)
        k += 1


def _swept(m):
    """Every site a tweezer of move m occupies or sweeps (start, path, end), for all row x column intersections."""
    out = set()
    for r, a in zip(m.rows, m.dr):
        for c, b in zip(m.cols, m.dc):
            n = max(abs(a), abs(b))
            for t in range(n + 1):
                out.add((r + (a * t) // n if n else r, c + (b * t) // n if n else c))
    return out


def _merge(occ, moves, cfg, window=64):
    """Parallel refinement (paper Sec. 4.6): merge later moves into earlier ones when the merged AOD move is legal
    and the absorbed move touches no site used by the moves it overtakes (so the plan's effect is unchanged)."""
    out, cur = [], np.asarray(occ, bool).copy()
    pending = list(moves)
    while pending:
        base = pending.pop(0)
        if not isinstance(base, Move) or len(base.rows) * len(base.cols) == 0:
            out.append(base); cur = apply_move(cur, base, cfg, check=False); continue
        R, C = list(base.rows), list(base.cols)
        dR = dict(zip(base.rows, base.dr)); dC = dict(zip(base.cols, base.dc))
        merged = base
        touched = set()
        j = 0
        absorbed = []
        while j < min(len(pending), window):
            m = pending[j]
            fp = _swept(m)
            if fp & touched:
                touched |= fp; j += 1; continue
            ok_tones = all(dR.get(r, a) == a for r, a in zip(m.rows, m.dr)) and all(dC.get(c, b) == b for c, b in zip(m.cols, m.dc))
            if ok_tones:
                nR = sorted(set(R) | set(m.rows)); nC = sorted(set(C) | set(m.cols))
                ndR = {**dR, **dict(zip(m.rows, m.dr))}; ndC = {**dC, **dict(zip(m.cols, m.dc))}
                cand = Move(tuple(nR), tuple(nC), tuple(ndR[r] for r in nR), tuple(ndC[c] for c in nC), merged.tag)
                # picked set must be exactly the union of the two moves' picked atoms (no spectators)
                exp = np.zeros_like(cur)
                for mm in (merged, m):
                    exp[np.ix_(mm.rows, mm.cols)] |= cur[np.ix_(mm.rows, mm.cols)]
                rcm = np.zeros_like(cur); rcm[np.ix_(nR, nC)] = True
                if np.array_equal(cur & rcm, exp) and check_move(cur, cand, cfg)[0]:
                    merged, R, C, dR, dC = cand, nR, nC, ndR, ndC
                    absorbed.append(j)
                    touched |= fp
                    j += 1
                    continue
            touched |= fp
            j += 1
        for i in reversed(absorbed):
            pending.pop(i)
        out.append(merged)
        cur = apply_move(cur, merged, cfg, check=False)
    return out


def atlas_target_size(n_atoms, W, p_loss, W0=30, m0=2, s=0.95):
    """Paper step 1 (loss-aware target sizing): L = floor(sqrt(I (1 - p_loss)^m s)), m = m0 sqrt(W / W0)."""
    m = m0 * math.sqrt(W / W0)
    return int(math.floor(math.sqrt(n_atoms * (1 - p_loss) ** m * s)))


def plan_atlas(occ, target, cfg: Config = DEFAULT, parallel: bool = False, name: str = "atlas"):
    t0 = time.perf_counter()
    occ = np.asarray(occ, bool); target = np.asarray(target, bool)
    box = _bbox(target)
    S = _Sim(occ, cfg)
    full = lambda: bool(S.O[target].all())
    rounds = 3 if parallel else 1                     # "parallel ATLAS": iterate each step until no improvement
    for _ in range(rounds):
        a = _row_centering(S, *box)
        b = _col_centering(S, *box)
        if a + b == 0 or full():
            break
    if not full():
        _spread_squeeze(S, box, 4)
    if not full():
        if _corner_blocks(S, box):
            _col_centering(S, *box, tag="squeeze")
    if not full():
        _spread_squeeze(S, box, 3)
    if not full():
        _repair(S, target, box)
    moves = S.moves
    if parallel:
        moves = _merge(occ, moves, cfg)
    plan = Plan(moves, name, dict(n_batches=len(moves)))
    plan.info["complete"] = full()
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


@register("atlas")
def atlas(occ, target, cfg: Config = DEFAULT):
    """ATLAS (Savola & Paler 2025): row/column centering, spread-and-squeeze, corner blocks, nearest-atom repair."""
    return plan_atlas(occ, target, cfg, parallel=False, name="atlas")


@register("atlas-par")
def atlas_par(occ, target, cfg: Config = DEFAULT):
    """ATLAS with the paper's parallelisation refinement (Sec. 4.6): iterated steps + greedy merging of moves."""
    return plan_atlas(occ, target, cfg, parallel=True, name="atlas-par")
