"""
FCFS, SJF and SRTF schedulers.

Module owner: Florence Ankomah (Module 1)
"""
from __future__ import annotations

from .core import Params, Process, Result, Timeline, input_order
from .registry import register

OWNER = "Florence Ankomah"


@register("FCFS", owner=OWNER)
def fcfs(processes: list[Process], params: Params) -> Result:
    order = input_order(processes)
    tl = Timeline(params.cs_cost)
    for p in sorted(processes, key=lambda p: (p.arrival, order[p.pid])):
        tl.idle_until(p.arrival)
        tl.dispatch(p.pid, f"(arrived t={p.arrival}, burst {p.burst})")
        tl.run(p.pid, p.burst)
        tl.finish(p.pid)
    return tl.result("FCFS", processes)
