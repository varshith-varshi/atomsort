"""Example figures / GIFs for the docs:  python -m atomsort.eval.examples"""
import os
from ..config import Config
from ..model import random_occupancy, centered_square
from ..planners import REGISTRY
from ..viz import before_after, animate_plan

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "figures")


def main():
    os.makedirs(OUT, exist_ok=True)
    occ = random_occupancy(16, 0.55, 3)
    tgt = centered_square(16, 10)
    for model, cfg in (("U", Config()), ("P", Config(uniform_displacement=False))):
        for name in ("lr1-loss", "tetris", "hungarian", "shuttle"):
            p = REGISTRY[name](occ, tgt, cfg)
            before_after(occ, p, tgt, os.path.join(OUT, f"example_{model}_{name}.png"), cfg)
            if name in ("lr1-loss", "tetris"):
                animate_plan(occ, p, tgt, os.path.join(OUT, f"example_{model}_{name}.gif"), cfg, fps=3)
    print("examples in", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
