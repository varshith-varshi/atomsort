"""atomsort: a research-grade atom rearrangement planner for AOD + SLM tweezer arrays.

Package map (read in this order when learning):
    config.py      all physical / algorithmic parameters (default ASSUMPTIONS)
    model/         grid, targets, moves, legality checker (ground truth), time & loss models
    simulate/      Monte Carlo executor with stochastic loss + image/re-plan feedback
    planners/      baselines + the proposed method, all with plan(grid, target, cfg)
    bounds/        lower bounds and exact search for tiny grids
    eval/          benchmark harness -> CSV tables and plots
    viz/           before/after figures and move-by-move GIFs
"""
from .config import Config, DEFAULT  # noqa: F401
