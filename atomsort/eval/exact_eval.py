"""Tiny-grid ground truth: every planner vs the exhaustive optimum (U model)."""
from __future__ import annotations
from multiprocessing import Pool
import numpy as np

from ..config import Config
from ..model import random_occupancy, centered_square, validate_plan, analyse_plan
from ..bounds.exact import exact_min_moves, exact_min_time
from ..planners import REGISTRY

PLANNERS = ["endres", "tetris", "shuttle", "hungarian", "parhungarian", "hung-batch",
            "lr1-loss", "lr1-contig", "lr1"]
CASES = [(4, 2, 0.6), (5, 3, 0.6), (6, 3, 0.55)]


def _one(job):
    n, L, p, seed = job
    cfg = Config()
    rng = np.random.default_rng([seed, n, 99])
    occ = random_occupancy(n, p, rng)
    tgt = centered_square(n, L)
    if occ.sum() < tgt.sum() or tgt[occ].all() and occ[tgt].all():
        return []
    if occ[tgt].all():
        return []
    em = exact_min_moves(occ, tgt, cfg, max_states=1_500_000)
    et = exact_min_time(occ, tgt, cfg, max_states=300_000)
    rows = []
    for name in PLANNERS:
        plan = REGISTRY[name](occ, tgt, cfg)
        v = validate_plan(occ, plan, cfg, tgt)
        assert v["legal"]
        a = analyse_plan(occ, plan, tgt, cfg, check=False)
        rows.append(dict(N=n, L=L, p=p, seed=seed, planner=name, filled=a["filled"],
                         moves=a["n_moves"], opt_moves=em["moves"], opt_moves_exact=em["exact"],
                         gap_moves=a["n_moves"] - em["moves"] if a["filled"] else np.nan,
                         time_us=a["sort_time"] * 1e6, opt_time_us=et["time"] * 1e6,
                         opt_time_exact=et["exact"],
                         time_ratio=(a["sort_time"] / et["time"]) if (a["filled"] and et["exact"]) else np.nan))
    return rows


def run_exact(seeds=40, procs=8):
    jobs = [(n, L, p, s) for (n, L, p) in CASES for s in range(seeds)]
    out = []
    with Pool(procs) as pool:
        for r in pool.imap_unordered(_one, jobs):
            out.extend(r)
    return out
