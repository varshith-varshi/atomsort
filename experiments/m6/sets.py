"""
v6 instance sets. DEV = the former evaluation sets (tuning allowed). TEST = new seeds registered in
experiments/seedsets.json ("v6_test") BEFORE any v6 run; used only for the final numbers.
Generators are the published ones (M3 instance(), M4 target arrays), only the seeds differ.
"""
from __future__ import annotations
import json, os
import numpy as np

from experiments.m3.gen_candidates import instance

HERE = os.path.dirname(__file__)
SEEDS = json.load(open(os.path.join(HERE, "..", "seedsets.json")))
TEST = SEEDS["v6_test"]
TESTS = {"test": SEEDS["v6_test"], "test2": SEEDS.get("v6_test2", SEEDS["v6_test"]), "test3": SEEDS.get("v7_test3")}
SHAPES = ["square28", "rect20x40", "zones2", "ring", "checker"]
SCALING_N = [46, 71, 100, 141, 173, 200]      # ~1k, 2.5k, 5k, 10k, 15k, 20k atoms at p = 0.5


def _scaling_seeds(N, which="test"):
    return TESTS[which]["scaling"]["seeds_per_cell"][str(N)]


def jobs(which, what):
    """List of (what, model, N, p, seed, shape)."""
    out = []
    if what == "heldout":
        off = 300000 if which == "dev" else TESTS[which]["heldout_N46"]["seed_min"]
        n = 200 if which == "dev" else TESTS[which]["heldout_N46"]["seeds_per_cell"]
        for m in "UP":
            for p in (0.5, 0.55, 0.6):
                out += [(what, m, 46, p, off + s, None) for s in range(n)]
    elif what == "scaling":
        if which == "dev":
            for N in (120, 100, 70, 46, 32):
                for m in "UP":
                    for p in (0.5, 0.55, 0.6):
                        out += [(what, m, N, p, 310000 + s, None) for s in range(30)]
        else:
            off = TESTS[which]["scaling"]["seed_min"]
            for N in sorted(SCALING_N, reverse=True):
                for m in "UP":
                    for p in TESTS[which]["scaling"]["p"]:
                        out += [(what, m, N, p, off + s, None) for s in range(_scaling_seeds(N, which))]
    elif what == "frontier":                      # dev only: 10k-20k atoms for tuning in the target range
        assert which == "dev"
        for N in (200, 173, 141):
            for m in "UP":
                for p in (0.5, 0.55, 0.6):
                    out += [(what, m, N, p, 530000 + s, None) for s in range(10)]
    elif what == "targets":
        off = 320000 if which == "dev" else TESTS[which]["targets"]["seed_min"]
        n = 30 if which == "dev" else TESTS[which]["targets"]["seeds_per_shape"]
        for m in "UP":
            for sh in SHAPES:
                out += [(what, m, 46, 0.55, off + s, sh) for s in range(n)]
    return out


def make_instance(what, model, N, p, seed, shape):
    if what == "targets":
        from experiments.m4.psca_gen import target_shapes
        occ = np.random.default_rng([seed, N, int(p * 1000), 777]).random((N, N)) < p
        return occ, target_shapes(N)[shape]
    return instance(p, seed, N, 0.6)
