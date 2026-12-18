"""
FCFS, SJF and SRTF schedulers.

Module owner: Florence Ankomah (Module 1)

* FCFS - First-Come, First-Served. Non-preemptive: processes run in arrival
  order, each to completion.
* SJF  - Shortest Job First. Non-preemptive: whenever the CPU is free, the
  ready process with the smallest burst runs to completion.
* SRTF - Shortest Remaining Time First. Preemptive SJF: at every time unit
  the ready process with the least remaining time runs, so a newly arrived
  short job can preempt a longer one.

Ties: arrival time first, then the order in the input file. In SRTF the
running process keeps the CPU on a tie, so no needless context switch.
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
        tl.idle_until(p.arrival)                 # CPU waits if nothing has arrived
        tl.dispatch(p.pid, f"(arrived t={p.arrival}, burst {p.burst})")
        tl.run(p.pid, p.burst)                   # runs to completion
        tl.finish(p.pid)
    return tl.result("FCFS", processes)


@register("SJF", owner=OWNER)
def sjf(processes: list[Process], params: Params) -> Result:
    order = input_order(processes)
    tl = Timeline(params.cs_cost)
    waiting = sorted(processes, key=lambda p: (p.arrival, order[p.pid]))
    while waiting:
        ready = [p for p in waiting if p.arrival <= tl.time]
        if not ready:
            tl.idle_until(waiting[0].arrival)
            continue
        shortest = min(ready, key=lambda p: (p.burst, p.arrival, order[p.pid]))
        others = ", ".join(f"{p.pid}={p.burst}" for p in ready)
        tl.dispatch(shortest.pid, f"(shortest burst among ready: {others})")
        tl.run(shortest.pid, shortest.burst)
        tl.finish(shortest.pid)
        waiting.remove(shortest)
    return tl.result("SJF", processes)


@register("SRTF", owner=OWNER)
def srtf(processes: list[Process], params: Params) -> Result:
    order = input_order(processes)
    tl = Timeline(params.cs_cost)
    remaining = {p.pid: p.burst for p in processes}
    arrival = {p.pid: p.arrival for p in processes}
    running: str | None = None

    while remaining:
        ready = [pid for pid in remaining if arrival[pid] <= tl.time]
        if not ready:
            tl.idle_until(min(arrival[pid] for pid in remaining))
            continue
        # Least remaining time; on a tie keep the running process, then FCFS.
        best = min(ready, key=lambda pid: (remaining[pid], pid != running, arrival[pid], order[pid]))
        if running is not None and best != running and running in remaining:
            tl.note(f"{best} (remaining {remaining[best]}) preempts {running} (remaining {remaining[running]})")
        tl.dispatch(best, f"(remaining {remaining[best]})")
        running = best
        tl.run(best, 1)                          # re-decide after every time unit
        remaining[best] -= 1
        if remaining[best] == 0:
            del remaining[best]
            tl.finish(best)
    return tl.result("SRTF", processes)
