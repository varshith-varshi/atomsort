"""Verify that the seed sets produce disjoint instances (no occupancy grid appears in two sets).
python -m experiments.check_seedsets  -> results/seedsets_check.json"""
import hashlib, json, os
import numpy as np
from atomsort.model import random_occupancy

HERE = os.path.dirname(__file__)
S = json.load(open(os.path.join(HERE, "seedsets.json")))


def grid_hash(seed, N, p, ratio=0.6):
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])
    return hashlib.sha1(np.packbits(random_occupancy(N, p, rng)).tobytes()).hexdigest()


def seeds(name, per_cell=None):
    s = S[name]
    if "seed_max" in s:
        return range(s["seed_min"], s["seed_max"] + 1)
    return range(s["seed_min"], s["seed_min"] + (per_cell or s["seeds_per_cell"]))


def main():
    out = {}
    sets = {k: seeds(k) for k in ("old_dev", "old_heldout", "new_dev", "new_heldout")}
    if "v6_test" in S:                       # v6 final test set (heldout cells + scaling sizes share the generator)
        sets["v6_test"] = range(S["v6_test"]["heldout_N46"]["seed_min"], S["v6_test"]["heldout_N46"]["seed_min"] + 200)
        sets["v6_test_scaling"] = range(S["v6_test"]["scaling"]["seed_min"], S["v6_test"]["scaling"]["seed_min"] + 30)
        sets["m3_scaling_dev"] = range(310000, 310030)
    if "v6_test2" in S:
        sets["v6_test2"] = range(S["v6_test2"]["heldout_N46"]["seed_min"], S["v6_test2"]["heldout_N46"]["seed_min"] + 200)
        sets["v6_test2_scaling"] = range(S["v6_test2"]["scaling"]["seed_min"], S["v6_test2"]["scaling"]["seed_min"] + 30)
    if "v7_test3" in S:
        sets["v7_test3"] = range(S["v7_test3"]["heldout_N46"]["seed_min"], S["v7_test3"]["heldout_N46"]["seed_min"] + 200)
        sets["v7_test3_scaling"] = range(S["v7_test3"]["scaling"]["seed_min"], S["v7_test3"]["scaling"]["seed_min"] + 30)
        sets["v7_dev"] = range(530000, 530020)
    for N in sorted(set(S["cells"]["N"]) | set(S["scaling_cells_M3"]["N"])):
        for p in S["cells"]["p"]:
            hs = {k: {grid_hash(s, N, p) for s in v} for k, v in sets.items()}
            keys = list(hs)
            for i in range(len(keys)):
                for j in range(i + 1, len(keys)):
                    n = len(hs[keys[i]] & hs[keys[j]])
                    out[f"N{N}_p{p}_{keys[i]}&{keys[j]}"] = n
    bad = {k: v for k, v in out.items() if v}
    json.dump(dict(overlaps=bad, n_checks=len(out), ok=not bad), open("results/seedsets_check.json", "w"), indent=1)
    print("seed sets disjoint:", not bad, "checks:", len(out))


if __name__ == "__main__":
    main()
