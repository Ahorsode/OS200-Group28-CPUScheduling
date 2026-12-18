"""
Algorithm registry: each module registers its algorithms here, so the CLI,
the GUI and the comparison table pick them up automatically.

Module owner: Benjamin Delali Ahorsode (shared code)

A module adds an algorithm like this:

    @register("FCFS", owner="Member name")
    def fcfs(processes: list[Process], params: Params) -> Result: ...

A module that has not been merged yet is simply skipped.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Callable

from .core import Params, Process, Result

# Module 1, Module 2, Module 3, in the order they appear in tables and charts.
MODULES = (
    "scheduler.fcfs_sjf",      # Module 1: FCFS, SJF, SRTF
    "scheduler.rr_priority",   # Module 2: Round Robin, Priority with aging
    "scheduler.mlfq",          # Module 3: MLFQ (+ context-switch cost analysis)
)


@dataclass(frozen=True)
class Algorithm:
    name: str
    func: Callable[[list[Process], Params], Result]
    owner: str
    module: str


_ALGORITHMS: dict[str, Algorithm] = {}


def register(name: str, owner: str):
    def decorator(func):
        _ALGORITHMS[name] = Algorithm(name, func, owner, func.__module__)
        return func
    return decorator


def load_algorithms() -> tuple[list[Algorithm], list[str]]:
    """Import every module that exists. Returns (algorithms, missing modules)."""
    missing = []
    for module in MODULES:
        try:
            importlib.import_module(module)
        except ModuleNotFoundError as error:
            if error.name != module:   # a real import error inside the module
                raise
            missing.append(module)
    rank = {m: i for i, m in enumerate(MODULES)}
    algorithms = sorted(_ALGORITHMS.values(), key=lambda a: rank.get(a.module, len(rank)))
    return algorithms, missing


def run_algorithms(processes: list[Process], params: Params,
                   names: list[str] | None = None) -> list[Result]:
    """Run the chosen algorithms (all of them by default) on the same input."""
    params.validate()
    algorithms, _ = load_algorithms()
    if names is not None:
        wanted = {n.upper() for n in names}
        unknown = wanted - {a.name.upper() for a in algorithms}
        if unknown:
            raise ValueError(f"unknown algorithm(s): {', '.join(sorted(unknown))}")
        algorithms = [a for a in algorithms if a.name.upper() in wanted]
    return [a.func(list(processes), params) for a in algorithms]
