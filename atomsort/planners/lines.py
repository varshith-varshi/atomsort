"""
Line phases: the engine shared by the two-phase planners (Endres-style,
Tetris-style and our method).

A *line phase* moves atoms only along one axis (rows = horizontal phase,
columns = vertical phase).  It has two halves:

1. ASSIGNMENT  -- for every line, an order-preserving map from current atom
   positions x_1 < ... < x_k to final positions y_1 < ... < y_k.  Order
   preservation is what makes every line executable without collisions:
   for right-movers i < j we have y_i < y_j, so the front atom j never has
   to wait for i, and no stationary atom ever lies on a mover's path
   (proof in LEARNING_GUIDE.md section 4).
   The result is stored as a "pending displacement" matrix D (0 = no move).

2. EXECUTION  -- turn D into legal AOD moves.  Each move is a rectangle
   R x C with one displacement per column tone (``dv``):
     * U model: dv is constant  -> Boolean rank-1 block of equal-delta atoms
     * P model: dv may differ per column tone (all pending atoms of a line
       can move at once, as in Endres/Tetris)
   ``multi=True`` lets one move carry many lines (rows) whose required
   displacements agree: the displacement-labelled rank-1 cover (our method).
   ``multi=False`` = one line per move (the published baselines).

Only horizontal phases are implemented; vertical phases transpose the
problem (``axis=1``).  Requires clearance_sites < 1 so that an axis-aligned
tweezer only interacts with sites of its own line.
"""
from __future__ import annotations
import math
import numpy as np

from ..config import Config
from ..model.move import Move
from ..model.legality import check_move, apply_move


# --------------------------------------------------------------------------
# 1. assignment helpers
# --------------------------------------------------------------------------
def line_map(xs, S, n, w_move=0.0, max_tries=6):
    """Dispatch: compiled version if numba is available (identical result)."""
    if USE_FAST:
        from .lines_nb import HAVE_NUMBA, line_map_nb
        if HAVE_NUMBA:
            y = line_map_nb(np.asarray(xs, np.int64), np.asarray(S, np.int64), int(n), float(w_move), int(max_tries))
            return None if y[0] == -(10 ** 9) else y
    return line_map_py(xs, S, n, w_move, max_tries)


def line_map_py(xs: np.ndarray, S: np.ndarray, n: int, w_move: float = 0.0, max_tries: int = 6):
    """Order-preserving map of sorted atom positions ``xs`` onto sorted slots ``S``.

    A window of m = len(S) consecutive atoms is mapped onto S; atoms before
    the window are packed (minimal moves) just below S[0], atoms after it
    just above S[-1].  Cost = w_move * (#atoms that move) + total |delta|.
    Returns y (same length as xs) or None if infeasible.
    """
    k, m = len(xs), len(S)
    if m == 0:
        return xs.copy()
    if m > k:
        raise ValueError("more slots than atoms")
    W = k - m + 1
    idx = np.arange(W)[:, None] + np.arange(m)[None, :]
    diff = np.abs(xs[idx] - S[None, :])
    cost = diff.sum(1) + w_move * (diff > 0).sum(1)
    best_y, best_c = None, math.inf
    for w in np.argsort(cost, kind="stable")[:max_tries]:
        y = np.empty(k, int)
        y[w:w + m] = S
        lim, ok = S[0] - 1, True
        for i in range(w - 1, -1, -1):
            y[i] = min(xs[i], lim)
            lim = y[i] - 1
        if w > 0 and y[0] < 0:
            ok = False
        lim = S[-1] + 1
        for i in range(w + m, k):
            y[i] = max(xs[i], lim)
            lim = y[i] + 1
        if w + m < k and y[-1] > n - 1:
            ok = False
        if not ok:
            continue
        d = np.abs(y - xs)
        c = d.sum() + w_move * (d > 0).sum()
        if c < best_c:
            best_y, best_c = y, c
    return best_y


def assign_balanced_rows(occ, box, variant="loss", reservoir_first=False, w_move=None):
    """Phase A: horizontal assignment that balances target-column supply.

    Rows are processed by distance to the target rows.  Each row sends a
    window of its atoms to the currently least-supplied target columns
    ("water filling"), so that afterwards every target column holds >= H
    atoms whenever that is achievable.  (Tetris / PSCA idea, see
    LITERATURE A5, A6.)

    variant "tetris": pure water filling, distance-only window choice,
                      every row with spare capacity is used.
    variant "loss"  : (ours) prefers columns where the row already has an
                      atom (that atom need not move), penalises the number of
                      moved atoms, and leaves rows untouched once every target
                      column is saturated.
    reservoir_first: (ours, variant D) process reservoir rows (outside the
                      target) first so that target-row atoms are only moved
                      horizontally if the reservoir cannot saturate a column.
    variant "contig": like "loss" but each row fills a contiguous block of
                      target columns (more equal displacements -> better
                      rank-1 batching, less balanced).
    """
    r0, r1, c0, c1 = box
    H, Wd = r1 - r0, c1 - c0
    nr, nc = occ.shape
    D = np.zeros(occ.shape, int)
    cov = np.zeros(Wd, int)
    dist_row = np.maximum(np.maximum(r0 - np.arange(nr), np.arange(nr) - (r1 - 1)), 0)
    if reservoir_first:
        # reservoir rows (outside the target) nearest-first, target rows last
        in_t = (dist_row == 0).astype(int)
        order = np.lexsort((-occ.sum(1), np.where(in_t == 1, 0, dist_row), in_t))
    else:
        order = np.lexsort((-occ.sum(1), dist_row))
    if w_move is None:
        w_move = 0.0 if variant == "tetris" else 2.0
    band = np.arange(c0, c1)
    for r in order:
        xs = np.flatnonzero(occ[r])
        if xs.size == 0:
            continue
        deficit = cov < H
        if not deficit.any():
            inb = xs[(xs >= c0) & (xs < c1)] - c0
            cov[inb] += 1
            continue
        m = int(min(xs.size, deficit.sum()))
        # distance from each band column to the nearest atom of this row
        pos = np.searchsorted(xs, band)
        left = xs[np.clip(pos - 1, 0, xs.size - 1)]
        right = xs[np.clip(pos, 0, xs.size - 1)]
        near = np.minimum(np.abs(band - left), np.abs(band - right))
        if variant == "contig":
            # window of m consecutive band columns maximising unmet demand, then
            # minimising distance; prefix sums make every window O(1)
            pn = np.concatenate([[0], np.cumsum((H - cov).clip(min=0))])
            pd = np.concatenate([[0], np.cumsum(near)])
            need = pn[m:] - pn[:-m]
            dist = pd[m:] - pd[:-m]
            best = int(np.lexsort((dist, -need))[0])
            S = band[best:best + m]
        else:
            has = (near == 0).astype(int) if variant == "loss" else np.zeros(Wd, int)
            key = np.lexsort((near, -has, cov))      # primary: coverage, then stay, then distance
            S = np.sort(band[key[:m]])
        y = line_map(xs, S, nc, w_move)
        if y is None:                                 # infeasible window: leave row as is
            y = xs.copy()
        inb = y[(y >= c0) & (y < c1)] - c0
        cov[inb] += 1
        D[r, xs] = y - xs
    return D


def assign_min_rows(occ, box, lam: float = 0.5, max_pass: int = 6):
    """Phase A, minimal-move version (ours, variant "min").

    Only the actual supply deficit of each target column is fixed:
    deficit(c) = max(0, H - #atoms already in column c).  One unit of
    deficit at the empty site (r, c) is filled by a CHAIN transfer along row
    r: the nearest valid donor atom a (outside the target band, or in a column
    with surplus > H) and the k atoms between a and c each shift by one atom
    slot towards c (the last one lands on c).  Intermediate columns keep
    their count, c gains one, the donor column loses one; the row order is
    preserved and the cost is k+1 pick-ups.  The cheapest chain by
    (k + 1) + lam * (row distance to the target rows) is taken greedily.
    Atoms are moved at most once (chains may not pass already-moved atoms).
    This is a greedy solution of a small transportation problem.
    """
    r0, r1, c0, c1 = box
    H = r1 - r0
    nr, nc = occ.shape
    O = occ.copy()
    D = np.zeros(occ.shape, int)
    moved = np.zeros(occ.shape, bool)
    cnt = O.sum(0)
    dist_row = np.maximum(np.maximum(r0 - np.arange(nr), np.arange(nr) - (r1 - 1)), 0).astype(float)
    cols = np.arange(nc)
    in_band = (cols >= c0) & (cols < c1)
    for _ in range(max_pass):
        progress = False
        deficit = np.where(in_band, H - cnt, 0)
        for c in np.argsort(-deficit, kind="stable"):
            need = H - cnt[c]
            if not in_band[c] or need <= 0:
                continue
            donor_col = (~in_band) | (cnt > H)
            V = O & ~moved & donor_col[None, :]
            P = _prefix(O)
            Pm = _prefix(moved)
            cand = []
            empty = ~O[:, c]
            if c > 0:
                has = V[:, :c].any(1)
                a = c - 1 - np.argmax(V[:, :c][:, ::-1], axis=1)
                ok = empty & has
                rr = np.flatnonzero(ok); aa = a[rr]
                k = P[rr, c] - P[rr, aa + 1]
                clean = (Pm[rr, c] - Pm[rr, aa]) == 0
                rr, aa, k = rr[clean], aa[clean], k[clean]
                cand += list(zip((k + 1 + lam * dist_row[rr]).tolist(), rr.tolist(), aa.tolist()))
            if c < nc - 1:
                has = V[:, c + 1:].any(1)
                a = c + 1 + np.argmax(V[:, c + 1:], axis=1)
                ok = empty & has
                rr = np.flatnonzero(ok); aa = a[rr]
                k = P[rr, aa] - P[rr, c + 1]
                clean = (Pm[rr, aa + 1] - Pm[rr, c + 1]) == 0
                rr, aa, k = rr[clean], aa[clean], k[clean]
                cand += list(zip((k + 1 + lam * dist_row[rr]).tolist(), rr.tolist(), aa.tolist()))
            cand.sort()
            used = set()
            for cost, r, a in cand:
                if need <= 0:
                    break
                if r in used or O[r, c] or not O[r, a] or moved[r, a]:
                    continue
                if in_band[a] and cnt[a] <= H:
                    continue
                lo, hi = (a, c) if a < c else (c, a)
                seg = np.flatnonzero(O[r, lo:hi + 1]) + lo      # donor + chain atoms (sorted)
                if moved[r, seg].any():
                    continue
                if a < c:
                    new_pos = np.append(seg[1:], c)
                else:
                    new_pos = np.insert(seg[:-1], 0, c)
                O[r, seg] = False
                O[r, new_pos] = True
                D[r, seg] = new_pos - seg
                moved[r, new_pos] = True
                cnt[a] -= 1; cnt[c] += 1
                need -= 1
                used.add(r)
                progress = True
        if not progress:
            break
    return D


def assign_centered_rows(occ, box):
    """Endres-style (unbalanced): every row compacts ALL its atoms into a
    contiguous block centred on the target band."""
    r0, r1, c0, c1 = box
    nr, nc = occ.shape
    centre = (c0 + c1) // 2
    D = np.zeros(occ.shape, int)
    for r in range(nr):
        xs = np.flatnonzero(occ[r])
        k = xs.size
        if k == 0:
            continue
        start = int(np.clip(centre - k // 2, 0, nc - k))
        D[r, xs] = start + np.arange(k) - xs
    return D


def assign_columns(occ, box, w_move=2.0):
    """Phase B: every target column compresses a window of H atoms onto the
    target rows (spares pushed just outside).  Columns with < H atoms are
    compressed onto the centre of the target rows (partial fill).
    Returns the VERTICAL pending displacement matrix."""
    r0, r1, c0, c1 = box
    H = r1 - r0
    nr, nc = occ.shape
    D = np.zeros(occ.shape, int)
    for c in range(c0, c1):
        ys = np.flatnonzero(occ[:, c])
        k = ys.size
        if k == 0:
            continue
        if k >= H:
            S = np.arange(r0, r1)
        else:
            s0 = r0 + (H - k) // 2
            S = np.arange(s0, s0 + k)
        y = line_map(ys, S, nr, w_move)
        if y is None:
            continue
        D[ys, c] = y - ys
    return D


# --------------------------------------------------------------------------
# 2. execution: displacement-labelled rank-1 rectangles
# --------------------------------------------------------------------------
def _prefix(mat):
    P = np.zeros((mat.shape[0], mat.shape[1] + 1), np.int32)
    np.cumsum(mat, axis=1, out=P[:, 1:])
    return P


def _path_counts(P, C, dv):
    """#marked cells on each tweezer path (c, c+dv] (or [c+dv, c)), all rows at once."""
    lo = np.where(dv > 0, C + 1, C + dv)
    hi = np.where(dv > 0, C + dv, C - 1)
    return P[:, hi + 1] - P[:, lo]


def chain_ready(O, D, delta):
    """U model: atoms with pending displacement ``delta`` that can move NOW,
    possibly together with a chain of same-delta atoms in front of them."""
    A = (D == delta) & O
    while True:
        B = O & ~A
        P = _prefix(B)
        rr, cc = np.nonzero(A)
        if rr.size == 0:
            return A
        dv = np.full(cc.size, delta)
        lo = np.where(dv > 0, cc + 1, cc + dv)
        hi = np.where(dv > 0, cc + dv, cc - 1)
        bad = (P[rr, hi + 1] - P[rr, lo]) > 0
        if not bad.any():
            return A
        A[rr[bad], cc[bad]] = False


def rows_valid(O, D, C, dv, cfg: Config):
    """Vectorised legality of rows for the column set C with per-column
    displacement dv: which rows r could be in R?

    Row r is valid iff (i) every atom of row r at a column of C is pending
    with exactly that displacement (otherwise it would be a spectator moved
    by mistake), (ii) no tweezer of row r (empty ones too, if
    empty_tweezer_clearance) sweeps over / lands on a stationary atom of
    row r, and (iii) the row actually contributes an atom.
    """
    inC = np.zeros(O.shape[1], bool)
    inC[C] = True
    picked = O[:, C]
    okpick = (~picked) | (D[:, C] == dv[None, :])
    S = O & ~inC[None, :]
    blocked = _path_counts(_prefix(S), C, dv) > 0
    if not cfg.empty_tweezer_clearance:
        blocked &= picked
    return okpick.all(1) & ~blocked.any(1) & picked.any(1)


def _tone_filter(R, seed, cfg):
    """Respect min tone separation / budget for the row tones (greedy, keeps seed)."""
    sep, cap = cfg.min_tone_sep_sites, cfg.max_row_tones
    if sep <= 1 and (cap is None or len(R) <= cap):
        return R
    keep = [seed]
    for r in sorted(R, key=lambda r: abs(r - seed)):
        if r != seed and all(abs(r - k) >= sep for k in keep):
            keep.append(r)
        if cap is not None and len(keep) >= cap:
            break
    return np.array(sorted(keep))


def _col_order_ok(C, dv, cfg):
    e = C + dv
    return C.size < 2 or (np.diff(C).min() >= cfg.min_tone_sep_sites and np.diff(e).min() >= cfg.min_tone_sep_sites)


def _time(dmax, cfg):
    return cfg.t_pick + cfg.t_drop + 2 * math.sqrt(abs(dmax) * cfg.spacing / cfg.a_max)


def _candidates(O, D, cfg, multi, n_delta=4, n_seed=3):
    """Yield candidate (R, C, dv) rectangles for the current state (horizontal)."""
    pend = (D != 0) & O
    if cfg.uniform_displacement:
        vals, cnts = np.unique(D[pend], return_counts=True)
        found = 0
        for delta in vals[np.argsort(-cnts)]:
            if found >= n_delta:
                break
            A = chain_ready(O, D, delta)
            per_row = A.sum(1)
            if per_row.max() == 0:
                continue                      # nothing of this delta can move yet; try the next
            found += 1
            for seed in np.argsort(-per_row)[:n_seed]:
                if per_row[seed] == 0:
                    break
                C = np.flatnonzero(A[seed])
                yield seed, C, np.full(C.size, delta), A
    else:
        per_row = pend.sum(1)
        for seed in np.argsort(-per_row)[:n_seed]:
            if per_row[seed] == 0:
                break
            C = np.flatnonzero(pend[seed])
            yield seed, C, D[seed, C], None


def build_move(O, D, cfg: Config, multi: bool):
    """Pick the best rectangle (atoms moved per unit move time -- HiPARS-style fitness)."""
    best = None
    for seed, C, dv, A in _candidates(O, D, cfg, multi):
        if multi:
            valid = rows_valid(O, D, C, dv, cfg)
            valid[seed] = True
            R = np.flatnonzero(valid)
            # one extension round: add columns that the chosen rows also need
            if cfg.uniform_displacement:
                C2 = np.flatnonzero(A[R].any(0))
                dv2 = np.full(C2.size, dv[0])
            else:
                sub = D[R]
                pend = (sub != 0) & O[R]
                agree = []
                for c in np.flatnonzero(pend.any(0)):
                    v = np.unique(sub[pend[:, c], c])
                    if v.size == 1:
                        agree.append((c, v[0]))
                C2 = np.array([a for a, _ in agree], int)
                dv2 = np.array([b for _, b in agree], int)
            cand = [(R, C, dv)]
            if C2.size > C.size and _col_order_ok(C2, dv2, cfg):
                v2 = rows_valid(O, D, C2, dv2, cfg)
                if v2.any():
                    cand.append((np.flatnonzero(v2), C2, dv2))
        else:
            cand = [(np.array([seed]), C, dv)]
        for R, Cc, dvc in cand:
            R = _tone_filter(R, seed if seed in R else R[0], cfg)
            n_mv = int(O[np.ix_(R, Cc)].sum())
            if n_mv == 0:
                continue
            score = n_mv / _time(np.abs(dvc).max(), cfg)
            if best is None or score > best[0]:
                best = (score, R, Cc, dvc)
    return best


def _emit(O, Dm, R, C, dv, cfg, tag, check):
    uni = bool(np.all(dv == dv[0]))
    dvv = int(dv[0]) if uni else tuple(int(v) for v in dv)
    mv = Move(tuple(int(r) for r in R), tuple(int(c) for c in C), 0, dvv, tag)
    if check:
        ok, why = check_move(O, mv, cfg)
        if not ok:
            raise RuntimeError(f"internal: built illegal move: {why}")
    O = apply_move(O, mv, cfg, check=False)
    Dm[np.ix_(R, C)] = 0
    return O, mv


def _col_filter(O, Dm, seed, C, dv, cfg):
    """Tone-separation / column-budget repair for the seed row (only used when
    min_tone_sep_sites > 1 or max_col_tones is set).  Greedily keeps columns
    (front-most movers first) such that start AND end tone gaps stay >= sep and
    the seed row remains a legal move.  The front-most mover alone is always
    legal, so the result is never empty."""
    sep, cap = cfg.min_tone_sep_sites, cfg.max_col_tones
    order = np.argsort(np.where(dv > 0, -C, C), kind="stable")
    keep = []
    for i in order:
        if cap is not None and len(keep) >= cap:
            break
        if any(abs(C[i] - C[j]) < sep or abs(C[i] + dv[i] - C[j] - dv[j]) < sep for j in keep):
            continue
        trial = sorted(keep + [i])
        if rows_valid(O, Dm, C[trial], dv[trial], cfg)[seed]:
            keep = trial
    keep = sorted(keep)
    return C[keep], dv[keep]


def _needs_col_filter(cfg):
    return cfg.min_tone_sep_sites > 1 or cfg.max_col_tones is not None


def _grow(O, Dm, seed, C, dv, A, cfg, multi):
    """Rows (and one round of extra columns) that can join the seed row's move."""
    if not multi:
        return np.array([seed]), C, dv
    valid = rows_valid(O, Dm, C, dv, cfg)
    valid[seed] = True
    R = np.flatnonzero(valid)
    best = (int(O[np.ix_(R, C)].sum()), R, C, dv)
    if A is not None and not _needs_col_filter(cfg):    # U model: extend by columns
        C2 = np.flatnonzero(A[R].any(0))
        if C2.size > C.size:
            dv2 = np.full(C2.size, dv[0])
            v2 = rows_valid(O, Dm, C2, dv2, cfg)
            R2 = np.flatnonzero(v2)
            if R2.size:
                n2 = int(O[np.ix_(R2, C2)].sum())
                if n2 > best[0]:
                    best = (n2, R2, C2, dv2)
    _, R, C, dv = best
    return _tone_filter(R, seed if seed in R else R[0], cfg), C, dv


def execute_line_phase(occ, D, cfg: Config, axis: int = 0, multi: bool = True, tag: str = "",
                       check: bool = False, max_moves: int | None = None):
    """Execute pending displacements D (along rows if axis=0, columns if axis=1).

    Round-based greedy:
      U model -- for each displacement value delta (most frequent first),
        take a snapshot of the chain-ready delta-atoms and cover it with
        rectangles: seed row = row with most ready atoms, R = all rows that
        can join (rows_valid), optionally extended by more columns.
        Same-delta rectangles of one snapshot never block each other
        (a mover's chain partners are always in its own rectangle), and every
        rectangle is re-validated on the current grid anyway.
      P model -- every row's pending atoms move together (per-tone
        displacements); rows with compatible displacement patterns share a move.
    Returns (moves, final_occ).  Moves are legal by construction
    (``check=True`` additionally runs the ground-truth checker on each).
    """
    if clearance_bad(cfg):
        raise ValueError("line phases assume clearance_sites < 1")
    O = occ.T.copy() if axis else occ.copy()
    Dm = (D.T.copy() if axis else D.copy()) * O
    if USE_FAST and not _needs_col_filter(cfg) and cfg.max_row_tones is None and not check:
        from .lines_nb import execute_phase_fast, HAVE_NUMBA
        if HAVE_NUMBA:
            raw, Of = execute_phase_fast(O, Dm, cfg.uniform_displacement, multi, cfg.empty_tweezer_clearance)
            moves = []
            for R, C, V in raw:
                Rt, Ct, Vt = tuple(R.tolist()), tuple(C.tolist()), tuple(V.tolist())
                Zr = (0,) * len(Rt)
                if axis:
                    moves.append(Move.fast(Ct, Rt, Vt, Zr, tag))
                else:
                    moves.append(Move.fast(Rt, Ct, Zr, Vt, tag))
            return moves, (Of.T.copy() if axis else Of)
    moves = []
    limit = max_moves or 10 * O.size
    while (Dm != 0).any():
        n_before = len(moves)
        pend = (Dm != 0) & O
        if cfg.uniform_displacement:
            vals, cnts = np.unique(Dm[pend], return_counts=True)
            for delta in vals[np.argsort(-cnts, kind="stable")]:
                A = chain_ready(O, Dm, delta)
                while A.any():
                    per_row = A.sum(1)
                    seed = int(np.argmax(per_row))
                    C = np.flatnonzero(A[seed])
                    dv = np.full(C.size, delta)
                    if _needs_col_filter(cfg):
                        C, dv = _col_filter(O, Dm, seed, C, dv, cfg)
                    if C.size == 0 or not rows_valid(O, Dm, C, dv, cfg)[seed]:
                        A[seed] = False                  # stale snapshot entry: retry next round
                        continue
                    R, Cc, dvc = _grow(O, Dm, seed, C, dv, A, cfg, multi)
                    O, mv = _emit(O, Dm, R, Cc, dvc, cfg, tag, check)
                    A[np.ix_(R, Cc)] = False
                    moves.append(mv)
                if not multi and len(moves) > n_before:
                    break                                 # one line at a time: re-snapshot
        else:
            done = np.zeros(O.shape[0], bool)
            for seed in np.argsort(-pend.sum(1), kind="stable"):
                if done[seed] or not ((Dm[seed] != 0) & O[seed]).any():
                    continue
                C = np.flatnonzero((Dm[seed] != 0) & O[seed])
                dv = Dm[seed, C]
                if _needs_col_filter(cfg):
                    C, dv = _col_filter(O, Dm, seed, C, dv, cfg)
                if C.size == 0 or not rows_valid(O, Dm, C, dv, cfg)[seed]:
                    continue
                R, Cc, dvc = _grow(O, Dm, seed, C, dv, None, cfg, multi)
                O, mv = _emit(O, Dm, R, Cc, dvc, cfg, tag, check)
                done[R] = True
                moves.append(mv)
        if len(moves) == n_before:
            raise RuntimeError("line phase stuck (should be impossible for order-preserving maps)")
        if len(moves) > limit:
            raise RuntimeError("line phase did not terminate")
    if axis:
        moves = [Move(m.cols, m.rows, m.dc, m.dr, m.tag) for m in moves]
    return moves, (O.T.copy() if axis else O)


USE_FAST = True          # set False to force the readable numpy reference implementation


def clearance_bad(cfg):
    return cfg.clearance_sites >= 1.0
