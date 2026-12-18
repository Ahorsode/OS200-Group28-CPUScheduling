"""
Text output: comparison table, per-process table and a text Gantt chart.

Module owner: Benjamin Delali Ahorsode (shared code)
"""
from __future__ import annotations

from .core import Result


def format_table(headers: list[str], rows: list[list]) -> str:
    cells = [[str(c) for c in row] for row in rows]
    widths = [max(len(x) for x in col) for col in zip(headers, *cells)]
    line = lambda row: "  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in cells])


COMPARISON_HEADERS = ["Algorithm", "Avg WT", "Avg TAT", "Avg RT", "Switches",
                      "CS overhead", "CPU util %", "Throughput"]


def comparison_rows(results: list[Result]) -> list[list[str]]:
    return [[r.name, f"{r.avg_waiting:.2f}", f"{r.avg_turnaround:.2f}", f"{r.avg_response:.2f}",
             str(r.switches), str(r.cs_overhead), f"{r.cpu_utilization:.1f}", f"{r.throughput:.3f}"]
            for r in results]


def comparison_table(results: list[Result]) -> str:
    return format_table(COMPARISON_HEADERS, comparison_rows(results))


def best_summary(results: list[Result]) -> str:
    """Which algorithm won each metric on this input (ties are all listed)."""
    if not results:
        return ""
    checks = [
        ("Lowest average waiting time", lambda r: r.avg_waiting),
        ("Lowest average turnaround time", lambda r: r.avg_turnaround),
        ("Lowest average response time", lambda r: r.avg_response),
        ("Fewest context switches", lambda r: r.switches),
    ]
    lines = []
    for title, metric in checks:
        best = min(metric(r) for r in results)
        winners = [r.algorithm for r in results if abs(metric(r) - best) < 1e-9]
        value = f"{best:.2f}" if isinstance(best, float) else str(best)
        lines.append(f"{title}: {', '.join(winners)} ({value})")
    return "\n".join(lines)


def process_table(result: Result) -> str:
    rows = [[s.pid, s.arrival, s.burst, s.priority, s.start, s.completion,
             s.turnaround, s.waiting, s.response] for s in result.stats]
    return format_table(["PID", "Arrival", "Burst", "Priority", "Start", "Finish",
                         "TAT", "WT", "RT"], rows)


def gantt_text(result: Result) -> str:
    """A text Gantt chart, e.g.

    | P1 | P2 | CS | P1 |
    0    2    5    6    9
    """
    if not result.segments:
        return ""
    bar = "|"
    marks = [(0, result.segments[0].start)]
    for seg in result.segments:
        bar += f" {seg.pid} ".center(max(len(seg.pid) + 2, len(str(seg.end)) + 1)) + "|"
        marks.append((len(bar) - 1, seg.end))
    times = ""
    for pos, t in marks:
        times += " " * max(pos - len(times), 1 if times else 0) + str(t)
    return bar + "\n" + times


def report(result: Result, steps: bool = True) -> str:
    """Everything about one algorithm: step log, Gantt chart and process table."""
    parts = [f"=== {result.name} ==="]
    if steps:
        parts += ["Step by step:", *result.log, ""]
    parts += ["Gantt chart:", gantt_text(result), "", process_table(result)]
    return "\n".join(parts)
