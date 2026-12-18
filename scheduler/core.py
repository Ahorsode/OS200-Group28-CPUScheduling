"""
Shared simulation core for the CPU scheduling simulator.

Module owner: Benjamin Delali Ahorsode (shared code)

Every algorithm builds its schedule through a Timeline, so all modules follow
the same rules for idle time, context switches and metrics:

* Time is counted in whole units, starting at 0.
* A lower priority number means a higher priority.
* A context switch happens whenever the CPU loads a different process from the
  one it ran last. The very first dispatch is free. Each switch costs
  `cs_cost` time units in which no process runs.
* Ties are broken by arrival time, then by the order of the input file.
"""
from __future__ import annotations

from dataclasses import dataclass, field

IDLE = "IDLE"   # the CPU has nothing to run
CS = "CS"       # the CPU is switching between processes


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0


@dataclass
class Segment:
    """One block on the Gantt chart: a process id, IDLE or CS."""
    pid: str
    start: int
    end: int

    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass
class Params:
    """All the settings the user can change while the simulator runs."""
    quantum: int = 4                     # Round Robin time quantum
    cs_cost: int = 0                     # time units lost per context switch
    mlfq_quanta: tuple[int, ...] = (4, 8)  # quanta of the upper MLFQ levels; the last level is FCFS
    mlfq_boost: int = 0                  # MLFQ priority boost period (0 = off)
    aging_interval: int = 5              # Priority: waiting time before priority improves (0 = no aging)
    aging_step: int = 1                  # Priority: how much the priority number drops each time

    def validate(self) -> None:
        if self.quantum < 1:
            raise ValueError("quantum must be at least 1")
        if self.cs_cost < 0:
            raise ValueError("context-switch cost cannot be negative")
        if not self.mlfq_quanta or any(q < 1 for q in self.mlfq_quanta):
            raise ValueError("every MLFQ quantum must be at least 1")
        if self.mlfq_boost < 0:
            raise ValueError("MLFQ boost period cannot be negative")
        if self.aging_interval < 0:
            raise ValueError("aging interval cannot be negative")
        if self.aging_step < 1:
            raise ValueError("aging step must be at least 1")


def input_order(processes: list[Process]) -> dict[str, int]:
    """Position of each process in the input file, used to break ties."""
    return {p.pid: i for i, p in enumerate(processes)}


@dataclass
class ProcessStats:
    pid: str
    arrival: int
    burst: int
    priority: int
    start: int
    completion: int

    @property
    def turnaround(self) -> int:
        return self.completion - self.arrival

    @property
    def waiting(self) -> int:
        return self.turnaround - self.burst

    @property
    def response(self) -> int:
        return self.start - self.arrival


@dataclass
class Result:
    """The finished schedule of one algorithm and its metrics."""
    algorithm: str
    processes: list[Process]
    segments: list[Segment]
    completion: dict[str, int]
    first_start: dict[str, int]
    switches: int
    cs_cost: int
    log: list[str] = field(default_factory=list)
    label: str = ""

    def __post_init__(self) -> None:
        missing = [p.pid for p in self.processes if p.pid not in self.completion]
        if missing:
            raise RuntimeError(f"{self.algorithm} did not finish: {', '.join(missing)}")

    @property
    def name(self) -> str:
        return f"{self.algorithm} ({self.label})" if self.label else self.algorithm

    @property
    def stats(self) -> list[ProcessStats]:
        return [
            ProcessStats(p.pid, p.arrival, p.burst, p.priority,
                         self.first_start[p.pid], self.completion[p.pid])
            for p in self.processes
        ]

    def _average(self, values: list[int]) -> float:
        return sum(values) / len(values) if values else 0.0

    @property
    def avg_waiting(self) -> float:
        return self._average([s.waiting for s in self.stats])

    @property
    def avg_turnaround(self) -> float:
        return self._average([s.turnaround for s in self.stats])

    @property
    def avg_response(self) -> float:
        return self._average([s.response for s in self.stats])

    @property
    def start_time(self) -> int:
        return min((p.arrival for p in self.processes), default=0)

    @property
    def end_time(self) -> int:
        return max(self.completion.values(), default=0)

    @property
    def makespan(self) -> int:
        return self.end_time - self.start_time

    @property
    def busy_time(self) -> int:
        return sum(p.burst for p in self.processes)

    @property
    def cs_overhead(self) -> int:
        return sum(s.length for s in self.segments if s.pid == CS)

    @property
    def cpu_utilization(self) -> float:
        """Percentage of time (first arrival to last completion) spent on real work."""
        return 100.0 * self.busy_time / self.makespan if self.makespan else 0.0

    @property
    def throughput(self) -> float:
        """Processes completed per time unit."""
        return len(self.processes) / self.makespan if self.makespan else 0.0


class Timeline:
    """Records what the CPU does over time while an algorithm runs."""

    def __init__(self, cs_cost: int = 0):
        if cs_cost < 0:
            raise ValueError("context-switch cost cannot be negative")
        self.cs_cost = cs_cost
        self.time = 0
        self.segments: list[Segment] = []
        self.log: list[str] = []
        self.switches = 0
        self.last_pid: str | None = None
        self.first_start: dict[str, int] = {}
        self.completion: dict[str, int] = {}

    def _add(self, pid: str, duration: int) -> None:
        if duration <= 0:
            return
        last = self.segments[-1] if self.segments else None
        if last and last.pid == pid and last.end == self.time:
            last.end += duration
        else:
            self.segments.append(Segment(pid, self.time, self.time + duration))
        self.time += duration

    def note(self, message: str) -> None:
        """Add a line to the step-by-step log."""
        self.log.append(f"t={self.time:>3}  {message}")

    def idle_until(self, t: int) -> None:
        if t > self.time:
            self.note(f"CPU idle until t={t}")
            self._add(IDLE, t - self.time)

    def dispatch(self, pid: str, detail: str = "") -> None:
        """Load `pid` onto the CPU, charging a context switch if it changes process."""
        if pid == self.last_pid:
            return
        if self.last_pid is not None:
            self.switches += 1
            if self.cs_cost > 0:
                unit = "unit" if self.cs_cost == 1 else "units"
                self.note(f"context switch {self.last_pid} -> {pid} ({self.cs_cost} {unit})")
                self._add(CS, self.cs_cost)
        self.last_pid = pid
        self.note(f"run {pid}" + (f" {detail}" if detail else ""))

    def run(self, pid: str, duration: int) -> None:
        self.first_start.setdefault(pid, self.time)
        self._add(pid, duration)

    def finish(self, pid: str) -> None:
        self.completion[pid] = self.time
        self.note(f"{pid} finished")

    def result(self, algorithm: str, processes: list[Process], label: str = "") -> Result:
        return Result(algorithm, list(processes), self.segments, dict(self.completion),
                      dict(self.first_start), self.switches, self.cs_cost, self.log, label)
