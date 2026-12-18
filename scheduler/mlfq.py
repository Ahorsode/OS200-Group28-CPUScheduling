"""
Multi-Level Feedback Queue (MLFQ) scheduler.

Module owner: Benjamin Delali Ahorsode (Module 3)

Rules:
1. A new process enters the top queue (Q0).
2. The CPU runs a process from the highest non-empty queue.
3. Each upper level has a time allotment (its quantum). When a process has
   used its whole allotment at a level, it moves down one level.
4. The lowest level has no quantum: it runs first-come, first-served.
"""
from __future__ import annotations

from collections import deque

from .core import Params, Process, Result, Timeline, input_order
from .registry import register

OWNER = "Benjamin Delali Ahorsode"


@register("MLFQ", owner=OWNER)
def mlfq(processes: list[Process], params: Params) -> Result:
    quanta = list(params.mlfq_quanta)          # allotment of Q0, Q1, ...
    levels = len(quanta) + 1                   # plus the FCFS bottom level
    queues: list[deque[str]] = [deque() for _ in range(levels)]

    order = input_order(processes)
    pending = sorted(processes, key=lambda p: (p.arrival, order[p.pid]))
    remaining = {p.pid: p.burst for p in processes}
    level: dict[str, int] = {}
    used: dict[str, int] = {}                  # time used at the current level

    tl = Timeline(params.cs_cost)
    running: str | None = None
    finished = 0

    def admit() -> None:
        while pending and pending[0].arrival <= tl.time:
            p = pending.pop(0)
            level[p.pid], used[p.pid] = 0, 0
            queues[0].append(p.pid)
            tl.note(f"{p.pid} arrives -> Q0")

    def highest_ready() -> int | None:
        return next((i for i, q in enumerate(queues) if q), None)

    while finished < len(processes):
        admit()

        if running is None:
            top = highest_ready()
            if top is None:
                tl.idle_until(pending[0].arrival)
                continue
            running = queues[top].popleft()
            tl.dispatch(running, f"from Q{top}")

        tl.run(running, 1)
        remaining[running] -= 1
        used[running] += 1

        if remaining[running] == 0:
            tl.finish(running)
            finished += 1
            running = None
        elif level[running] < levels - 1 and used[running] >= quanta[level[running]]:
            level[running] += 1
            used[running] = 0
            queues[level[running]].append(running)
            tl.note(f"{running} used its Q{level[running] - 1} allotment -> Q{level[running]}")
            running = None

    return tl.result("MLFQ", processes, label=describe(params))


def describe(params: Params) -> str:
    return "q=" + "/".join(str(q) for q in params.mlfq_quanta) + "/FCFS"
