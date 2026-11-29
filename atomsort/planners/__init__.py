"""All planners share   plan(grid, target, cfg) -> Plan   (see base.py).

Baselines (strongest published ideas, re-implemented in our move model):
  endres        Endres 2016-style compression, row then column, one line per move
  hungarian     Lee 2017 Hungarian + Barredo 2016 domino rule, sequential singles
  parhungarian  hungarian + atommovr ParHungarian-style consecutive grouping
  tetris        Tetris/PSCA-style balanced row sort + column compression, one line per move
  shuttle       Aoyama 2026-style unit lattice shuttling (simplified two-step)
Ours:
  lr1           Loss-aware Rank-1 batching (portfolio of the variants below)
  lr1-loss      variant A: loss-aware balanced assignment + labelled rank-1 multi-line moves + repair
  lr1-contig    variant B: contiguous-block balancing (more equal displacements) + same execution
  hung-batch    variant C: Hungarian singles + reorder/rank-1 batching (no two-phase structure)
"""
from .base import REGISTRY, register, get_planner  # noqa: F401
from . import planners as _planners  # noqa: F401  (registers everything)
from . import psca as _psca  # noqa: F401  (PSCA reference, Tian et al. 2023)
from . import atlas as _atlas  # noqa: F401  (ATLAS reference, Savola & Paler 2025)
from . import waterloo as _waterloo  # noqa: F401  (red-rec, bird, batching; Waterloo 2023-2025)


def load_all():
    return REGISTRY
