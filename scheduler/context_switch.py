"""
Context-switch cost analysis.

Module owner: Benjamin Delali Ahorsode (Module 3)

A context switch happens when the CPU stops one process and loads a different
one: the kernel saves the old process's registers into its PCB and restores
the new one's. No user work is done during that time. The Timeline charges
`cs_cost` time units for every switch. This module measures how much that
overhead costs each algorithm, and sweeps the cost to show the trend:
algorithms that switch often (Round Robin with a small quantum, MLFQ, SRTF)
lose the most as the cost grows.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .core import Params, Process, Result
from .registry import run_algorithms


@dataclass
class OverheadRow:
    algorithm: str
    cs_cost: int
    switches: int
    overhead: int          # time units spent switching
    avg_waiting: float
    avg_turnaround: float
    efficiency: float      # % of busy CPU time doing real work


def overhead_of(result: Result) -> OverheadRow:
    busy = result.busy_time + result.cs_overhead
    efficiency = 100.0 * result.busy_time / busy if busy else 100.0
    return OverheadRow(result.algorithm, result.cs_cost, result.switches, result.cs_overhead,
                       result.avg_waiting, result.avg_turnaround, efficiency)


def cost_sweep(processes: list[Process], params: Params, costs: list[int],
               names: list[str] | None = None) -> list[OverheadRow]:
    """Run every algorithm once per context-switch cost."""
    rows = []
    for cost in costs:
        for result in run_algorithms(processes, replace(params, cs_cost=cost), names):
            rows.append(overhead_of(result))
    return rows


def sweep_table(rows: list[OverheadRow]) -> str:
    headers = ["Algorithm", "CS cost", "Switches", "Overhead", "Avg WT", "Avg TAT", "Efficiency %"]
    body = [[r.algorithm, r.cs_cost, r.switches, r.overhead,
             f"{r.avg_waiting:.2f}", f"{r.avg_turnaround:.2f}", f"{r.efficiency:.1f}"]
            for r in sorted(rows, key=lambda r: (r.algorithm, r.cs_cost))]
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *body)]
    line = lambda cells: "  ".join(str(c).ljust(w) for c, w in zip(cells, widths))
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in body])


def sweep_summary(rows: list[OverheadRow]) -> str:
    """One line per algorithm: how much the average turnaround grew over the sweep."""
    lines = []
    for name in dict.fromkeys(r.algorithm for r in rows):
        mine = sorted((r for r in rows if r.algorithm == name), key=lambda r: r.cs_cost)
        low, high = mine[0], mine[-1]
        lines.append(f"{name}: {high.switches} switches at cost {high.cs_cost}; avg turnaround "
                     f"{low.avg_turnaround:.2f} -> {high.avg_turnaround:.2f}, "
                     f"efficiency {high.efficiency:.1f}%")
    return "\n".join(lines)
