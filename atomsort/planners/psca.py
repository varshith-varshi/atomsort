"""
PSCA: Parallel Sort-and-Compression Algorithm (REFERENCE planner, not ours).

    W. Tian, W. J. Wee, A. Qu, B. J. M. Lim, P. R. Datla, V. P. W. Koh, H. Loh,
    "Parallel assembly of arbitrary defect-free atom arrays with a multitweezer algorithm",
    Phys. Rev. Applied 19, 034048 (2023); arXiv:2209.08038 (v2).

What the paper specifies (Sec. III A-B, Fig. 2a) and how it is implemented here:

1. Target and reservoir.  The target is a user mask (the centre of the base array in the paper); every
   other site is reservoir.  Each column c needs ``need[c]`` = number of target sites in it.
2. Row sorting.  Rows are sorted one at a time, rows closest to half-filled first ("they can both give and
   receive atoms").  Sorting a row redistributes its atoms among columns so that columns with a deficit
   (fewer atoms than ``need``) gain atoms and columns with a surplus give them; the columns "most in need"
   are served first.  The atoms of a row keep their order (order-preserving map old -> new positions),
   so no atom passes another and the line is collision-free.
3. Column compression.  Every column with target sites maps its atoms, order-preserving, onto its target
   sites (spare atoms are pushed to non-target sites outside the target span).
4. Parallelism.  One move = one line (row or column): ALL atoms of that line that must move are carried
   simultaneously, each AOD tone with its own displacement (Fig. 2a: one time label t_i per line, atoms of
   one line moving towards each other at t_3).  Lines are independent of each other.
5. Degree of parallelism (DOP).  At most ``dop`` mobile tweezers per move; a line with n movers becomes
   ceil(n / dop) moves (paper: 7 atoms at DOP 4 -> moves of 4 and 3).
6. Multi-cycle correction.  PSCA is one cycle; re-imaging and repeating is done by the closed-loop harness,
   which re-plans on the new image exactly as for every other planner.

Choices the paper leaves open (all listed in DEVIATIONS.md, "PSCA"):
  * which donor/receiver columns a row uses when several qualify: receivers by largest deficit, donors by
    largest surplus, then by distance (shorter shifts);
  * row passes: one pass in the paper's description; if deficits remain and another pass can still help,
    up to ``passes`` passes are made (default 3; ``passes=1`` = strict single pass);
  * column window: order-preserving assignment of minimal total displacement (exact dynamic programme);
  * sub-move order within a split line: the right-movers nearest the right end and the left-movers
    nearest the left end go first; this is always legal (proof in tests/test_psca.py docstring).
  * U model (one shared displacement per move, our problem spec): PSCA's per-tone moves do not exist there,
    so each line is executed as groups of equal displacement (front-most atoms first), still <= dop atoms.
  * square lattice instead of the paper's triangular lattice (60 deg AODs).

The planner is time-profile independent (it never reads t_pick, a_max, tau).
"""
from __future__ import annotations
import math
import time
import numpy as np

from ..config import Config, DEFAULT
from ..model.move import Move, Plan
from .base import register
from .lines import line_map

UNLIMITED = 10 ** 9


# --------------------------------------------------------------------------------------------------
# 1-D helpers
# --------------------------------------------------------------------------------------------------
def column_targets(xs: np.ndarray, T: np.ndarray, n: int):
    """Order-preserving map of sorted atom positions ``xs`` onto final positions that contain every site
    of ``T`` (sorted target sites of the line) with the remaining atoms on non-target sites; minimal total
    displacement (ties: fewer atoms moved).  Exact DP, O(k n).  Returns y or None if infeasible
    (more atoms than sites).  If len(xs) < len(T) the caller passes a subset of T."""
    k = len(xs)
    if k > n:
        return None
    is_t = np.zeros(n, bool)
    is_t[T] = True
    if k < len(T):
        return None
    INF = math.inf
    # f[i][j]: first i atoms placed on sites < j, every target site < j used.
    f = np.full((k + 1, n + 1), INF)
    f[0, 0] = 0.0
    for j in range(1, n + 1):
        site = j - 1
        if not is_t[site]:
            f[:, j] = f[:, j - 1]                     # site j-1 unused
        cost = np.abs(xs - site) + 1e-6 * (xs != site)
        f[1:, j] = np.minimum(f[1:, j], f[:-1, j - 1] + cost)
    if not np.isfinite(f[k, n]):
        return None
    y = np.empty(k, int)
    i, j = k, n
    while i > 0:
        site = j - 1
        c = f[i - 1, j - 1] + abs(xs[i - 1] - site) + 1e-6 * (xs[i - 1] != site)
        if abs(f[i, j] - c) <= 1e-9:
            y[i - 1] = site
            i -= 1
        j -= 1
    return y


def split_line(xs: np.ndarray, ys: np.ndarray, dop: int, uniform: bool):
    """Split one line's order-preserving map xs -> ys into sub-moves of <= dop atoms, in a legal order.

    Returns a list of index arrays (into xs).  P model: ceil(#movers / dop) groups, each a suffix of the
    pending right-movers plus a prefix of the pending left-movers.  U model: groups of equal displacement,
    front-most first (an atom joins only if every atom on its path is in the same group)."""
    d = ys - xs
    right = [i for i in np.flatnonzero(d > 0)[::-1]]       # front (right end) first
    left = [i for i in np.flatnonzero(d < 0)]              # front (left end) first
    groups = []
    if not uniform:
        while right or left:
            g = right[:dop]
            right = right[len(g):]
            room = dop - len(g)
            if room > 0:
                g = g + left[:room]
                left = left[room:]
            groups.append(np.array(sorted(g), int))
        return groups
    pos = xs.copy()
    pending = d != 0
    k = len(xs)

    def ready_for(sign):
        """ready[i] (as a member of a same-displacement group): every atom on i's path is a pending atom with
        the same displacement that is itself ready.  Blockers of i are the consecutive atoms in front of it,
        and every blocker of i is also a blocker (or the front neighbour) of i's front neighbour, so one
        front-to-back pass suffices."""
        ready = np.zeros(k, bool)
        idx = range(k - 1, -1, -1) if sign > 0 else range(k)
        for i in idx:
            if not pending[i] or np.sign(d[i]) != sign:
                continue
            j = i + sign                                   # front neighbour
            if j < 0 or j >= k or (pos[j] - (pos[i] + d[i])) * sign > 0:
                ready[i] = True                            # path clear
            else:
                ready[i] = bool(pending[j] and d[j] == d[i] and ready[j])
        return ready

    while pending.any():
        best = None
        for sign in (1, -1):
            r = ready_for(sign)
            if not r.any():
                continue
            vals, cnt = np.unique(d[r], return_counts=True)
            dv = vals[np.argmax(cnt)]
            cand = np.flatnonzero(r & (d == dv))
            cand = cand[::-1][:dop] if sign > 0 else cand[:dop]   # front-most first (blockers included)
            if best is None or len(cand) > len(best):
                best = cand
        if best is None:                                    # cannot happen for order-preserving maps
            raise RuntimeError("PSCA: no executable sub-move")
        best = np.sort(best)
        pos[best] += d[best]
        pending[best] = False
        groups.append(best)
    return groups


# --------------------------------------------------------------------------------------------------
# phases
# --------------------------------------------------------------------------------------------------
def _row_sort_one(row: np.ndarray, deficit: np.ndarray, need: np.ndarray | None = None, transfer: str = "one"):
    """New occupancy of one row.  Receivers = empty sites in deficit columns (largest deficit first),
    donors = atoms in surplus columns (largest surplus first, then nearest to the receivers).

    If ``need`` is given ("exact" balancing, the paper's literal wording: every column ends with exactly
    the number of atoms its target sites need), surplus atoms of TARGET columns that are not used to fill
    a deficit are also pushed into empty sites of reservoir columns (need = 0) in the same row sort."""
    n = row.size
    cols = np.arange(n)
    centre = (n - 1) / 2.0
    new = row.copy()
    recv = cols[(~row) & (deficit > 0)]
    if transfer == "one" and recv.size:
        # serve only the single column most in need (ties: nearest the array centre)
        recv = recv[np.lexsort((np.abs(recv - centre), -deficit[recv]))][:1]
    don = cols[row & (deficit < 0)]
    t = min(recv.size, don.size)
    if t:
        recv = recv[np.lexsort((np.abs(recv - centre), -deficit[recv]))][:t]
        dist = np.abs(don[:, None] - recv[None, :]).min(1)
        don = don[np.lexsort((dist, deficit[don]))][:t]       # deficit < 0: most negative = largest surplus
        new[don] = False
        new[recv] = True
    if need is not None:
        don2 = cols[new & row & (deficit < 0) & (need > 0)]
        recv2 = cols[(~new) & (need == 0)]
        t2 = min(don2.size, recv2.size)
        if t2:
            dist = np.abs(don2[:, None] - recv2[None, :]).min(1)
            don2 = don2[np.lexsort((dist, deficit[don2]))][:t2]
            d2 = np.abs(recv2[:, None] - don2[None, :]).min(1)
            recv2 = recv2[np.argsort(d2, kind="stable")][:t2]
            new[don2] = False
            new[recv2] = True
    return new


def _emit_line(O, axis, line, xs, ys, dop, uniform, tag, moves):
    for g in split_line(xs, ys, dop, uniform):
        src = xs[g]
        dv = tuple(int(v) for v in (ys[g] - xs[g]))
        C = tuple(int(c) for c in src)
        if uniform:
            dv = dv[0]
        if axis == 0:
            mv = Move((int(line),), C, 0, dv, tag)
        else:
            mv = Move(C, (int(line),), dv, 0, tag)
        if axis == 0:
            O[line, src] = False
            O[line, ys[g]] = True
        else:
            O[src, line] = False
            O[ys[g], line] = True
        moves.append(mv)
    return O


def _plan_py(occ, target, dop, uniform, passes, balance, transfer):
    """Readable reference implementation (psca_nb.plan_psca_nb is its compiled twin)."""
    nr, nc = occ.shape
    need = target.sum(0)
    O = occ.copy()
    moves: list = []
    # ---- 1. row sorting (rows nearest half-filled first; up to `passes` passes) ----
    n_row_lines = 0
    for _ in range(max(1, passes)):
        progress = False
        k = O.sum(1)
        order = np.lexsort((np.abs(np.arange(nr) - (nr - 1) / 2.0), np.abs(k - nc / 2.0)))
        done = False
        for r in order:
            deficit = need - O.sum(0)
            if not (deficit > 0).any() and (balance == "deficit" or not ((deficit < 0) & (need > 0)).any()):
                done = True
                break
            new = _row_sort_one(O[r], deficit, need if balance == "exact" else None, transfer)
            if np.array_equal(new, O[r]):
                continue
            xs, ys = np.flatnonzero(O[r]), np.flatnonzero(new)
            O = _emit_line(O, 0, r, xs, ys, dop, uniform, "psca-rows", moves)
            n_row_lines += 1
            progress = True
        if done or not progress:
            break
    n_row_moves = len(moves)
    # ---- 2. column compression ----
    n_col_lines = 0
    for c in np.flatnonzero(need > 0):
        xs = np.flatnonzero(O[:, c])
        if xs.size == 0:
            continue
        T = np.flatnonzero(target[:, c])
        if xs.size < T.size:                       # under-supplied column: fill a centred subset of its sites
            s0 = (T.size - xs.size) // 2
            T = T[s0:s0 + xs.size]
        ys = None
        if T.size and T[-1] - T[0] + 1 == T.size:          # contiguous: compiled window map (same optimum)
            ys = line_map(xs, T, nr, 1e-6)
            if ys is not None:
                ys = np.asarray(ys, int)
        if ys is None:
            ys = column_targets(xs, T, nr)
        if ys is None or np.array_equal(xs, ys):
            continue
        O = _emit_line(O, 1, c, xs, ys, dop, uniform, "psca-cols", moves)
        n_col_lines += 1
    return O, moves, n_row_lines, n_col_lines, n_row_moves


def _fast_ok():
    from .psca_nb import HAVE_NUMBA
    return HAVE_NUMBA


def _plan_fast(occ, target, dop, uniform, passes, balance, transfer):
    from .psca_nb import plan_psca_nb
    ax, ln, off, src, dsp, O, st = plan_psca_nb(np.ascontiguousarray(occ), np.ascontiguousarray(target),
                                               int(min(dop, 2 ** 62)), uniform, int(passes),
                                               balance == "exact", transfer == "one")
    moves = []
    for k in range(ax.size):
        s_, d_ = src[off[k]:off[k + 1]].tolist(), dsp[off[k]:off[k + 1]].tolist()
        line = (int(ln[k]),)
        C = tuple(s_)
        dv = (d_[0],) * len(d_) if uniform else tuple(d_)
        if ax[k] == 0:
            moves.append(Move.fast(line, C, (0,), dv, "psca-rows"))
        else:
            moves.append(Move.fast(C, line, dv, (0,), "psca-cols"))
    return O, moves, tuple(int(x) for x in st)


USE_FAST = True          # False forces the readable reference (_plan_py); tests check both agree


def plan_psca(occ, target, cfg: Config = DEFAULT, dop: int | None = None, passes: int = 100,
              name: str = "psca", repair: bool = False, balance: str = "exact", transfer: str = "one"):
    """PSCA plan (one rearrangement cycle).  ``dop`` = max mobile tweezers per move (None = unlimited).
    balance: "exact" = row sorting makes every target column hold exactly its need (paper wording);
             "deficit" = row sorting only fills deficits (fewer moves; our looser reading, kept as a variant).
    transfer: "one" = each row sort moves one atom into the column most in need (plus exact-balance shedding);
              "all" = each row sort makes every transfer the row allows.
    Default ("exact", "one") is the reading that reproduces the paper's Fig. 2c move counts (results/m4/
    PSCA_REPRODUCTION.md); passes = row-sorting sweeps over all rows, repeated until balanced or no progress."""
    if transfer not in ("one", "all"):
        raise ValueError(transfer)
    if balance not in ("exact", "deficit"):
        raise ValueError(balance)
    t0 = time.perf_counter()
    if cfg.min_tone_sep_sites > 1:
        raise ValueError("PSCA needs min_tone_sep_sites == 1 (adjacent atoms of a line move together)")
    dop = dop or UNLIMITED
    if cfg.max_col_tones is not None:
        dop = min(dop, cfg.max_col_tones)
    if cfg.max_row_tones is not None:
        dop = min(dop, cfg.max_row_tones)
    uniform = bool(cfg.uniform_displacement)
    occ = np.asarray(occ, bool)
    target = np.asarray(target, bool)
    nr, nc = occ.shape
    need = target.sum(0)
    if USE_FAST and _fast_ok():
        O, moves, (n_row_lines, n_col_lines, n_row_moves, _) = _plan_fast(occ, target, dop, uniform, passes,
                                                                         balance, transfer)
    else:
        O, moves, n_row_lines, n_col_lines, n_row_moves = _plan_py(occ, target, dop, uniform, passes, balance,
                                                                    transfer)
    info = dict(dop=None if dop >= UNLIMITED else dop, passes=passes, balance=balance, transfer=transfer, n_row_lines=n_row_lines,
                n_col_lines=n_col_lines, n_row_moves=n_row_moves, n_col_moves=len(moves) - n_row_moves)
    if repair and not O[target].all():
        from .singles import hungarian_singles, reorder_batch
        singles, _ = hungarian_singles(O, target, cfg)
        mv, O = reorder_batch(O, singles, cfg, tag="repair")
        moves += mv
        info["n_repair_moves"] = len(mv)
    plan = Plan(moves, name, info)
    plan.info["complete"] = bool(O[target].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


# --------------------------------------------------------------------------------------------------
# registered variants
# --------------------------------------------------------------------------------------------------
DOPS = (2, 4, 7, 10, 15, 20)


def _make(dop, repair, multi=False):
    nm = "psca" + ("-multi" if multi else "") + (f"-dop{dop}" if dop else "") + ("-repair" if repair else "")
    kw = dict(balance="deficit", transfer="all") if multi else {}

    def fn(occ, target, cfg: Config = DEFAULT):
        return plan_psca(occ, target, cfg, dop=dop, name=nm, repair=repair, **kw)
    fn.__doc__ = (f"PSCA (Tian et al. 2023), DOP = {dop or 'unlimited'}"
                  + (", multi-transfer row sorts (looser reading, fewer moves)" if multi else ", paper-calibrated reading")
                  + (", + our batched repair" if repair else "") + ".")
    register(nm)(fn)
    return fn


for _d in (None,) + DOPS:
    for _m in (False, True):
        _make(_d, False, _m)
        _make(_d, True, _m)
