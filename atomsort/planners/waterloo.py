"""
Waterloo family of reconfiguration algorithms (REFERENCE planners, not ours), re-implemented from the papers (no public
code; "available upon reasonable request"):

  * exact 1D  — B. Cimring et al., PRA 108, 023107 (2023), arXiv:2212.03885, App. A: on a chain, atoms are assigned
    order-preservingly to the target traps with the minimum total number of unit displacements; one
    extraction-displacement-implantation (EDI) sequence per chain.
  * red-rec   — same paper, Alg. 1: solve neutral columns with exact 1D; then repeatedly take the closest pair of a
    donor (surplus) and a receiver (deficit) column: reconfigure the donor while moving redistributed atoms (those
    farthest from the target first) onto distribution rows (storage rows with no atom between the two columns),
    displace them horizontally in one parallel step to the receiver column, and reconfigure the receiver with exact 1D;
    finally solve the remaining columns with exact 1D.
  * bird      — F. Afiouni et al., arXiv:2504.06182, Alg. 2: solve columns with non-negative surplus with exact 1D;
    then, for the leftmost column C with negative surplus, map every reservoir token of the other columns onto C
    (a token at row h of column C' at horizontal distance d is equivalent to a token at row h - d above / h + d below
    C), choose the best tokens with the generalized exact 1D algorithm, and execute the moves; repeat.
  * batching  — same paper, Alg. 4: elementary unit steps of different paths are merged into one batch when they
    commute; the deployed constraint is "same column (row), same direction".

Mapping to our move model (DEVIATIONS.md, "Waterloo"): an EDI sequence on one column (all atoms displaced along the
column) is one AOD move with per-tone displacements (P model) or equal-displacement groups (U model, as for PSCA); the
parallel horizontal redistribution of red-rec is one multi-row AOD move (uniform); a bird token path (horizontal, then
vertical) is two moves (our original model drops the atom at the end of every straight move). The paths are also
recorded in the papers' native form (``info['paths']``: one EDI per entry, list of cells per atom) so the reproduction
can use the papers' own counting of transfer and displacement operations.
The planners never read the time profile.
"""
from __future__ import annotations
import time
import numpy as np

from ..config import Config, DEFAULT
from ..model.move import Move, Plan
from ..model.legality import check_move, apply_move
from .base import register
from .psca import split_line, column_targets


def _bbox(target):
    rr, cc = np.nonzero(target)
    r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
    if not target[r0:r1 + 1, c0:c1 + 1].all() or target.sum() != (r1 - r0 + 1) * (c1 - c0 + 1):
        raise ValueError("red-rec/bird: rectangular (center-compact) targets only")
    return int(r0), int(r1), int(c0), int(c1)


class _Sim:
    def __init__(self, occ, cfg):
        self.O = np.asarray(occ, bool).copy()
        self.cfg = cfg
        self.uniform = bool(cfg.uniform_displacement)
        self.moves = []
        self.edis = []                  # native record: list of EDIs, each a list of atom paths (lists of cells)

    def apply(self, mv):
        ok, why = check_move(self.O, mv, self.cfg)
        if not ok:
            raise RuntimeError(f"illegal move ({mv.tag}): {why}")
        self.O = apply_move(self.O, mv, self.cfg, check=False)
        self.moves.append(mv)

    def column(self, c, xs, ys, tag):
        """One EDI on column c: rows xs -> ys (order-preserving)."""
        xs = np.asarray(xs, int); ys = np.asarray(ys, int)
        k = xs != ys
        xs, ys = xs[k], ys[k]
        if xs.size == 0:
            return
        o = np.argsort(xs); xs, ys = xs[o], ys[o]
        self.edis.append([[(int(a), c), (int(b), c)] for a, b in zip(xs, ys)])
        for g in split_line(xs, ys, 10 ** 9, self.uniform):
            dv = ys[g] - xs[g]
            self.apply(Move(tuple(int(r) for r in xs[g]), (int(c),), int(dv[0]) if self.uniform else tuple(int(v) for v in dv),
                            0, tag))


def exact_1d(col, lo, hi):
    """Exact 1D (min total unit displacements, order-preserving) of one column onto the contiguous target [lo, hi]."""
    xs = np.flatnonzero(col)
    T = np.arange(lo, hi + 1)
    if xs.size < T.size:
        return None
    ys = column_targets(xs, T, col.size)
    return xs, ys


def _solve_column(S, c, r0, r1, tag):
    res = exact_1d(S.O[:, c], r0, r1)
    if res is not None:
        S.column(c, res[0], res[1], tag)
        return True
    return False


def _pack_into_target(S, c, r0, r1):
    """Receiver with a remaining deficit: move all its atoms into target sites (order-preserving, min displacement),
    so its storage rows stay free for later redistribution (paper: the receiver is reconfigured after each exchange)."""
    xs = np.flatnonzero(S.O[:, c])
    k, L = xs.size, r1 - r0 + 1
    if k == 0 or k > L:
        return
    INF = 1 << 60
    sites = np.arange(r0, r1 + 1)
    f = np.full((k + 1, L + 1), INF, np.int64); f[0, :] = 0
    for i in range(1, k + 1):
        for j in range(i, L + 1):
            f[i, j] = min(f[i, j - 1], f[i - 1, j - 1] + abs(int(xs[i - 1]) - int(sites[j - 1])))
    ys = np.empty(k, int); j = L
    for i in range(k, 0, -1):
        while f[i, j] == f[i, j - 1]:
            j -= 1
        ys[i - 1] = sites[j - 1]; j -= 1
    S.column(c, xs, ys, "receiver-pack")


# ------------------------------------------------------------------------------------------------ red-rec
def plan_redrec(occ, target, cfg: Config = DEFAULT, name="red-rec"):
    t0 = time.perf_counter()
    occ = np.asarray(occ, bool); target = np.asarray(target, bool)
    r0, r1, c0, c1 = _bbox(target)
    nr, nc = occ.shape
    S = _Sim(occ, cfg)
    need = target.sum(0)
    if S.O.sum() < target.sum():
        return _done(S, target, name, t0, failed="too few atoms")
    solved = np.zeros(nc, bool)
    imb = S.O.sum(0) - need
    for c in range(nc):                                   # neutral columns (and columns with no target) first
        if imb[c] == 0 and need[c] > 0:
            solved[c] = _solve_column(S, c, r0, r1, "neutral")
    storage = ~target
    guard = 0
    while True:
        imb = S.O.sum(0) - need
        recv = [c for c in range(nc) if imb[c] < 0]
        don = [c for c in range(nc) if imb[c] > 0]
        if not recv or not don or guard > 4 * nc * nc:
            break
        guard += 1
        # closest pair; tie-break: the pair that can exchange the most atoms
        best = None
        for cr in recv:
            for cd in don:
                lo, hi = min(cd, cr), max(cd, cr)
                drows = [r for r in range(nr) if storage[r, cr] and not S.O[r, lo + 1:hi].any() and not S.O[r, cr]]
                k = min(imb[cd], -imb[cr], len(drows))
                if k <= 0:
                    continue
                key = (hi - lo, -k)
                if best is None or key < best[0]:
                    best = (key, cd, cr, drows, k)
        if best is None:
            break
        _, cd, cr, drows, k = best
        # donor: target sites + k distribution rows nearest the target region (balanced above/below)
        up = sorted([r for r in drows if r < r0], reverse=True)
        dn = sorted([r for r in drows if r > r1])
        chosen = []
        while len(chosen) < k and (up or dn):
            if up and (len(chosen) % 2 == 0 or not dn):
                chosen.append(up.pop(0))
            elif dn:
                chosen.append(dn.pop(0))
        k = len(chosen)
        xs = np.flatnonzero(S.O[:, cd])
        T = np.array(sorted(set(range(r0, r1 + 1)) | set(chosen))) if need[cd] > 0 else np.array(sorted(chosen))
        # order-preserving map of the donor column onto T (extra atoms stay idle on non-T sites), min displacement;
        # the redistributed atoms are those that land on distribution rows
        ys = column_targets(xs, T, nr)
        if ys is None:
            break
        S.column(cd, xs, ys, "donor")
        # parallel horizontal redistribution: all redistributed atoms in one move (same displacement)
        rows = tuple(sorted(r for r in chosen if S.O[r, cd]))
        if rows:
            S.edis[-1]  # native: the redistributed atoms' donor-column and horizontal legs are one EDI in the paper
            S.edis.append([[(r, cd), (r, cr)] for r in rows])
            S.apply(Move(rows, (cd,), 0, cr - cd, "redistribute"))
        imb = S.O.sum(0) - need
        solved[cd] = imb[cd] == 0
        if imb[cr] >= 0:
            solved[cr] = _solve_column(S, cr, r0, r1, "receiver")
        else:
            _pack_into_target(S, cr, r0, r1)
    for c in range(nc):
        if need[c] > 0 and not S.O[r0:r1 + 1, c].all():
            _solve_column(S, c, r0, r1, "final")
    return _done(S, target, name, t0)


def _done(S, target, name, t0, failed=None):
    plan = Plan(S.moves, name, dict(paths=S.edis))
    plan.info["complete"] = bool(S.O[target].all())
    if failed:
        plan.info["failed"] = failed
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


# ------------------------------------------------------------------------------------------------ bird
def _gen_exact_1d(vpos, slots, must=None):
    """Generalized exact 1D: choose len(slots) of the (virtual) token positions vpos (sorted, duplicates allowed) and
    assign them order-preservingly to the sorted slots with minimum total |v - slot|.  Returns chosen token indices
    (in order) or None.  DP over tokens x slots."""
    m, k = len(vpos), len(slots)
    if m < k:
        return None
    INF = 1 << 60
    v = np.asarray(vpos, np.int64); s = np.asarray(slots, np.int64)
    dp = np.full((m + 1, k + 1), INF, np.int64); dp[:, 0] = 0
    take = np.zeros((m + 1, k + 1), bool)
    for i in range(1, m + 1):
        if must is not None and must[i - 1]:
            dp[i, 0] = INF                                # a mandatory token cannot be skipped
        cost = dp[i - 1, :-1] + np.abs(v[i - 1] - s)
        skip = dp[i - 1, 1:] if (must is None or not must[i - 1]) else np.full(k, INF, np.int64)
        better = cost < skip
        dp[i, 1:] = np.where(better, cost, skip)
        take[i, 1:] = better
    if dp[m, k] >= INF:
        return None
    out, j = [], k
    for i in range(m, 0, -1):
        if j > 0 and take[i, j]:
            out.append(i - 1); j -= 1
    return out[::-1]


def plan_bird(occ, target, cfg: Config = DEFAULT, name="bird"):
    t0 = time.perf_counter()
    occ = np.asarray(occ, bool); target = np.asarray(target, bool)
    r0, r1, c0, c1 = _bbox(target)
    nr, nc = occ.shape
    S = _Sim(occ, cfg)
    need = target.sum(0)
    if S.O.sum() < target.sum():
        return _done(S, target, name, t0, failed="too few atoms")
    res_rows = [r for r in range(nr) if r < r0 or r > r1]
    for c in range(nc):                                   # non-negative surplus columns: exact 1D
        if need[c] > 0 and S.O[:, c].sum() >= need[c]:
            _solve_column(S, c, r0, r1, "self")
    while True:
        neg = [c for c in range(c0, c1 + 1) if S.O[:, c].sum() < need[c] and not S.O[r0:r1 + 1, c].all()]
        if not neg:
            break
        C = neg[0]
        # tokens: own atoms of C (actual row), reservoir atoms of solved / target-free columns (virtual row)
        tok = []                                          # (virtual row, row, column)
        for r in np.flatnonzero(S.O[:, C]):
            tok.append((int(r), int(r), C))
        donors = [c for c in range(nc) if c != C]           # paper: tokens of all the other columns at once
        for c in donors:
            d = abs(c - C)
            for r in res_rows:
                if S.O[r, c]:
                    tok.append((r - d if r < r0 else r + d, r, c))
        if len(tok) < need[C]:
            break
        tok.sort(key=lambda t: (t[0], abs(t[2] - C)))    # same vertex: closest column first
        # only the need[C] nearest tokens above and below can be used (pruning keeps the DP small)
        k = int(need[C])
        above = [t for t in tok if t[0] < r0][-k:]
        inside = [t for t in tok if r0 <= t[0] <= r1]
        below = [t for t in tok if t[0] > r1][:k]
        cand = above + inside + below
        # atoms of C already inside the target stay in the target, so they must be part of the assignment
        must = [t[2] == C and r0 <= t[1] <= r1 for t in cand]
        sel = _gen_exact_1d([t[0] for t in cand], list(range(r0, r1 + 1)), must)
        if sel is None:
            break
        chosen = [cand[i] for i in sel]
        slot = {(t[1], t[2]): r0 + j for j, t in enumerate(chosen)}
        # execution order (all legal by construction): atoms of C already in the target first (one EDI), then the top
        # tokens deepest slot first, then the bottom tokens shallowest slot first; a foreign token is a horizontal leg
        # into C followed by a vertical leg into its slot.
        inside = [(t[1], slot[(t[1], t[2])]) for t in chosen if t[2] == C and r0 <= t[1] <= r1]
        if inside:
            S.column(C, [a for a, _ in inside], [b for _, b in inside], "bird-own")
        top = sorted([t for t in chosen if t[0] < r0], key=lambda t: -slot[(t[1], t[2])])
        bot = sorted([t for t in chosen if t[0] > r1], key=lambda t: slot[(t[1], t[2])])
        for v, r, c in top + bot:
            sl = slot[(r, c)]
            if c == C:
                S.edis.append([[(r, C), (sl, C)]])
                S.apply(Move((r,), (C,), sl - r, 0, "bird-own"))
                continue
            S.edis.append([[(r, c), (r, C), (sl, C)]])
            S.apply(Move((r,), (c,), 0, C - c, "bird-h"))
            if sl != r:
                S.apply(Move((r,), (C,), sl - r, 0, "bird-v"))
    for c in range(c0, c1 + 1):
        if not S.O[r0:r1 + 1, c].all():
            _solve_column(S, c, r0, r1, "final")
    return _done(S, target, name, t0)


# ------------------------------------------------------------------------------------------------ red-rec (improved)
def plan_redrec2(occ, target, cfg: Config = DEFAULT, name="red-rec-2025"):
    """Improved red-rec (Afiouni et al. 2025, Sec. III C, Alg. 1): zero-surplus columns solved first; best pair = adjacent
    donor/receiver with only solved columns between, maximising the exchangeable tokens, then fewest columns between,
    then receiver closest to saturation; the redistribution is a 1D problem on the path (receiver target region +
    donor reservoirs); delayed moves: a donor that cannot saturate the receiver marks its excess tokens, which move
    only when the receiver is saturated, so every token moves at most once (here: one donor-column leg, one parallel
    horizontal leg, one receiver-column leg)."""
    t0 = time.perf_counter()
    occ = np.asarray(occ, bool); target = np.asarray(target, bool)
    r0, r1, c0, c1 = _bbox(target)
    nr, nc = occ.shape
    S = _Sim(occ, cfg)
    need = target.sum(0)
    if S.O.sum() < target.sum():
        return _done(S, target, name, t0, failed="too few atoms")
    res_rows = np.array([r for r in range(nr) if r < r0 or r > r1])
    sig = S.O.sum(0) - need
    solved = np.zeros(nc, bool)
    for c in range(nc):
        if sig[c] == 0:
            if need[c] > 0:
                _solve_column(S, c, r0, r1, "neutral")
            solved[c] = True
    pending = {c: [] for c in range(nc)}          # receiver -> list of (donor column, donor reservoir rows marked)
    guard = 0
    while (sig < 0).any() and guard < 4 * nc:
        guard += 1
        best = None
        for j in np.flatnonzero(sig < 0):
            for step in (-1, 1):                  # nearest unsolved column on each side must be a donor
                i = j + step
                while 0 <= i < nc and solved[i] and sig[i] == 0:
                    i += step
                if not (0 <= i < nc) or sig[i] <= 0:
                    continue
                k = min(sig[i], -sig[j])
                key = (-k, abs(i - j), -sig[j])
                if best is None or key < best[0]:
                    best = (key, int(i), int(j), int(k))
        if best is None:
            break
        _, i, j, k = best
        # tokens to redistribute: the donor's reservoir tokens nearest the receiver's target region (1D problem on the
        # path receiver-target + donor reservoirs; horizontal distance is common to all and ignored)
        mk_i = {rr for lst in pending.values() for (ii, rows) in lst if ii == i for rr in rows}
        lo_, hi_ = min(i, j), max(i, j)
        tgt_i = need[i] > 0
        def usable(r):
            if not S.O[r, i] or r in mk_i or S.O[r, lo_ + 1:hi_].any():
                return False
            if r0 <= r <= r1:                     # a target-row token: only from a column without target sites,
                return (not tgt_i) and not S.O[r, j]   # straight into a hole of the receiver
            return True
        avail = [r for r in range(nr) if usable(r)]
        if len(avail) < k:
            # 2023 red-rec donor step (Cimring et al., Fig. 2c (1)-(3)): move surplus atoms of the donor vertically onto
            # free distribution rows (storage rows of the receiver with no atom between the two columns)
            drows = [r for r in res_rows if not S.O[r, lo_ + 1:hi_].any() and not S.O[r, j] and not S.O[r, i]]
            drows.sort(key=lambda r: (r0 - r) if r < r0 else (r - r1))
            extra = drows[:k - len(avail)]
            if extra:
                xs = np.flatnonzero(S.O[:, i])
                keep = set(range(r0, r1 + 1)) if tgt_i else set()
                T = np.array(sorted(keep | set(extra) | set(r for r in avail) | set(mk_i)))
                if xs.size >= T.size:
                    ys = column_targets(xs, T, nr)
                    fixed_ok = ys is not None and all(int(y) == int(x) for x, y in zip(xs, ys) if int(x) in mk_i)
                    if fixed_ok:
                        S.column(i, xs, ys, "donor")
                avail = [r for r in range(nr) if usable(r)]
        avail.sort(key=lambda r: 0 if r0 <= r <= r1 else ((r0 - r) if r < r0 else (r - r1)))
        take = avail[:k]
        if not take:
            break
        pending[j].append((i, take))
        sig[i] -= len(take); sig[j] += len(take)
        if sig[i] == 0:
            solved[i] = True
        if sig[j] >= 0:
            donors_here = [ii for ii, _ in pending[j]]
            _deliver(S, j, pending[j], r0, r1)
            pending[j] = []
            solved[j] = True
            # a donor is solved (exact 1D) once all of its marked tokens have left
            for ii in donors_here:
                still = any(ii == i2 for lst in pending.values() for (i2, _) in lst)
                if sig[ii] == 0 and not still and need[ii] > 0 and not S.O[r0:r1 + 1, ii].all():
                    _solve_column(S, ii, r0, r1, "donor")
    for c in range(nc):
        if need[c] > 0 and not S.O[r0:r1 + 1, c].all():
            _solve_column(S, c, r0, r1, "final")
    return _done(S, target, name, t0)


def _solve_donor(S, c, r0, r1, marked):
    """Exact 1D on the donor's own atoms, keeping marked tokens in place (they leave later in the delayed exchange)."""
    rows = np.flatnonzero(S.O[:, c])
    own = np.array([r for r in rows if r not in marked], int)
    if own.size == 0 or r1 - r0 + 1 == 0:
        return
    ys = column_targets(own, np.arange(r0, r1 + 1), S.O.shape[0]) if own.size >= r1 - r0 + 1 else None
    if ys is None:
        return
    # keep the plan legal: do not move own atoms across or onto marked tokens
    mk = np.array(sorted(marked), int)
    ok = np.ones(own.size, bool)
    for a, b, idx in zip(own, ys, range(own.size)):
        lo, hi = min(a, b), max(a, b)
        if mk.size and ((mk >= lo) & (mk <= hi)).any():
            ok[idx] = False
    if not ok.all():
        return _solve_column(S, c, r0, r1, "donor") if not mk.size else None
    S.column(c, own, ys, "donor")


def _deliver(S, j, lst, r0, r1):
    """Delayed exchange into receiver j: the receiver's reservoir is cleared first (its atoms packed into its target),
    marked tokens leave each donor along free reservoir rows (one parallel horizontal leg per donor), then the receiver
    is solved with exact 1D."""
    _pack_into_target(S, j, r0, r1)
    for i, rows in lst:
        rows = [r for r in rows if S.O[r, i]]
        lo, hi = min(i, j), max(i, j)
        free = [r for r in rows if not S.O[r, lo + 1:hi].any() and not S.O[r, j]]
        if not free:
            continue
        S.edis.append([[(r, i), (r, j)] for r in free])
        S.apply(Move(tuple(sorted(free)), (i,), 0, j - i, "redistribute"))
    _solve_column(S, j, r0, r1, "receiver")


# ------------------------------------------------------------------------------------------------ batching
def batch_moves(occ, moves, cfg, window=256):
    """Batching routine (Alg. 4) in our model: a later move joins the current batch if it commutes with every move it
    overtakes (disjoint footprints) and the merged AOD move is legal and picks exactly the union of both moves'
    atoms; the deployed constraint 'same column (row), same direction' is implied for uniform (U) moves."""
    from .atlas import _merge
    return _merge(occ, moves, cfg, window=window)


def _with_batching(fn, nm):
    def g(occ, target, cfg: Config = DEFAULT):
        t0 = time.perf_counter()
        p = fn(occ, target, cfg, name=nm)
        mv = batch_moves(occ, p.moves, cfg)
        q = Plan(mv, nm, dict(p.info))
        q.info["plan_time_s"] = time.perf_counter() - t0
        return q
    return g


register("red-rec")(lambda occ, target, cfg=DEFAULT: plan_redrec(occ, target, cfg, name="red-rec"))
register("red-rec-2025")(lambda occ, target, cfg=DEFAULT: plan_redrec2(occ, target, cfg, name="red-rec-2025"))
register("bird")(lambda occ, target, cfg=DEFAULT: plan_bird(occ, target, cfg))
register("red-rec-b")(_with_batching(plan_redrec, "red-rec-b"))
register("bird-b")(_with_batching(plan_bird, "bird-b"))
