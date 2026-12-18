"""
Multi-Level Feedback Queue (MLFQ) scheduler.

Module owner: Benjamin Delali Ahorsode (Module 3)

Rules:
1. A new process enters the top queue (Q0).
2. The CPU runs a process from the highest non-empty queue. If a process
   arrives in a higher queue while a lower-level process runs, the running
   process is preempted and goes to the tail of its own queue.
3. Each upper level has a time allotment (its quantum). When a process has
   used its whole allotment at a level, it moves down one level. The time
   counts across preemptions, so a process cannot stay high just by being
   interrupted.
4. The lowest level has no quantum: it runs first-come, first-served.
5. Priority boost (optional): every `mlfq_boost` time units every process,
   including the running one, moves back to Q0 with a fresh allotment. This
   stops long jobs from starving at the bottom.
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
    boost = params.mlfq_boost
    next_boost = boost if boost > 0 else None

    def admit() -> None:
        while pending and pending[0].arrival <= tl.time:
            p = pending.pop(0)
            level[p.pid], used[p.pid] = 0, 0
            queues[0].append(p.pid)
            tl.note(f"{p.pid} arrives -> Q0")

    def highest_ready() -> int | None:
        return next((i for i, q in enumerate(queues) if q), None)

    def priority_boost() -> None:
        for lower in queues[1:]:
            queues[0].extend(lower)
            lower.clear()
        for pid in level:
            level[pid], used[pid] = 0, 0
        tl.note("priority boost: every process back to Q0")

    while finished < len(processes):
        admit()

        if next_boost is not None and tl.time >= next_boost:
            while next_boost <= tl.time:
                next_boost += boost
            if running is not None or highest_ready() is not None:
                priority_boost()

        if running is not None:
            top = highest_ready()
            if top is not None and top < level[running]:
                queues[level[running]].append(running)
                tl.note(f"{running} preempted by Q{top}, back to tail of Q{level[running]}")
                running = None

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
    text = "q=" + "/".join(str(q) for q in params.mlfq_quanta) + "/FCFS"
    if params.mlfq_boost:
        text += f", boost={params.mlfq_boost}"
    return text
