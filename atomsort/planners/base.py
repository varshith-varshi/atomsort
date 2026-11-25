"""Common planner interface.

Every planner is a function  plan(grid, target, cfg) -> Plan .
``grid`` is the boolean occupancy, ``target`` the boolean target mask.
Planners must return LEGAL plans (checked in tests and in every benchmark
run).  If the target cannot be filled (too few atoms, or the heuristic gets
stuck) a planner returns its best partial plan; ``Plan.info['complete']``
says whether the noiseless replay fills the target.
"""
from __future__ import annotations
from typing import Callable, Dict
import numpy as np
from ..config import Config, DEFAULT
from ..model.move import Plan

REGISTRY: Dict[str, Callable] = {}


def register(name: str):
    def deco(fn):
        REGISTRY[name] = fn
        fn.planner_name = name
        return fn
    return deco


def get_planner(name: str) -> Callable:
    if not REGISTRY:
        from . import load_all  # noqa
    return REGISTRY[name]
