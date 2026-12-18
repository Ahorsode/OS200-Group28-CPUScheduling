"""
Round Robin and Priority (with aging) schedulers.

Module owner: Stephen Kwasi Asenso (Module 2)

* Round Robin - each process runs for at most one time quantum, then goes to
  the back of the ready queue. Processes that arrive during a time slice join
  the queue before the process that was just preempted.
* Priority with aging - preemptive. The ready process with the best (lowest)
  priority number runs. To stop starvation, every `aging_interval` time units
  a process spends waiting in the ready queue, its priority number drops by
  `aging_step` (it never goes below 0). Aging is turned off with interval 0.

Ties: arrival time first, then input order. In Priority the running process
keeps the CPU on a tie, so no needless context switch.
"""
from __future__ import annotations

from collections import deque

from .core import Params, Process, Result, Timeline, input_order
from .registry import register

OWNER = "Stephen Kwasi Asenso"


@register("RR", owner=OWNER)
def round_robin(processes: list[Process], params: Params) -> Result:
    quantum = params.quantum
    order = input_order(processes)
    pending = deque(sorted(processes, key=lambda p: (p.arrival, order[p.pid])))
    remaining = {p.pid: p.burst for p in processes}
    ready: deque[str] = deque()
    tl = Timeline(params.cs_cost)

    def admit() -> None:
        while pending and pending[0].arrival <= tl.time:
            ready.append(pending.popleft().pid)

    while pending or ready:
        admit()
        if not ready:
            tl.idle_until(pending[0].arrival)
            continue
        pid = ready.popleft()
        tl.dispatch(pid, f"(remaining {remaining[pid]}, queue: {', '.join(ready) or 'empty'})")
        slice_ = min(quantum, remaining[pid])
        tl.run(pid, slice_)
        remaining[pid] -= slice_
        admit()                       # arrivals during the slice go first
        if remaining[pid] == 0:
            tl.finish(pid)
        else:
            tl.note(f"{pid} used its quantum ({quantum}), back of the queue with {remaining[pid]} left")
            ready.append(pid)
    return tl.result("RR", processes, label=f"q={quantum}")


@register("Priority", owner=OWNER)
def priority_aging(processes: list[Process], params: Params) -> Result:
    interval, step = params.aging_interval, params.aging_step
    order = input_order(processes)
    arrival = {p.pid: p.arrival for p in processes}
    remaining = {p.pid: p.burst for p in processes}
    effective = {p.pid: p.priority for p in processes}   # priority after aging
    waited = {p.pid: 0 for p in processes}               # waiting time since last aging
    tl = Timeline(params.cs_cost)
    running: str | None = None

    while remaining:
        ready = [pid for pid in remaining if arrival[pid] <= tl.time]
        if not ready:
            tl.idle_until(min(arrival[pid] for pid in remaining))
            continue
        best = min(ready, key=lambda pid: (effective[pid], pid != running, arrival[pid], order[pid]))
        if running is not None and best != running and running in remaining:
            tl.note(f"{best} (priority {effective[best]}) preempts {running} (priority {effective[running]})")
        start = tl.time
        tl.dispatch(best, f"(priority {effective[best]})")
        running = best
        waited[best] = 0                 # it has the CPU, so it is no longer waiting
        tl.run(best, 1)
        remaining[best] -= 1
        if remaining[best] == 0:
            del remaining[best]
            tl.finish(best)

        if interval:
            # Everyone else in the ready queue waited during this step
            # (including any context-switch time).
            for pid in remaining:
                if pid == best or arrival[pid] >= tl.time:
                    continue
                waited[pid] += tl.time - max(start, arrival[pid])
                while waited[pid] >= interval:
                    waited[pid] -= interval
                    if effective[pid] > 0:
                        effective[pid] = max(0, effective[pid] - step)
                        tl.note(f"aging: {pid} priority -> {effective[pid]}")

    label = f"aging every {interval}" if interval else "no aging"
    return tl.result("Priority", processes, label=label)
