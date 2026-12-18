"""
Charts drawn with matplotlib: Gantt chart, metric comparison and the
context-switch cost sweep. Each function returns a Figure, which the GUI
embeds and the CLI saves as PNG.

Module owner: Benjamin Delali Ahorsode (shared code)
"""
from __future__ import annotations

from matplotlib.figure import Figure
from matplotlib.patches import Patch

from .context_switch import OverheadRow
from .core import CS, IDLE, Result

IDLE_COLOR = "#e5e5e5"
CS_COLOR = "#444444"


def pid_colors(results: list[Result]) -> dict[str, str]:
    """The same process gets the same colour in every chart."""
    from matplotlib import colormaps
    palette = colormaps["tab20"].colors
    pids = [p.pid for p in results[0].processes] if results else []
    return {pid: palette[(i * 2) % 20 if i < 10 else (i * 2 + 1) % 20] for i, pid in enumerate(pids)}


def _figure(fig: Figure | None, width: float, height: float) -> Figure:
    if fig is None:
        return Figure(figsize=(width, height), layout="constrained")
    fig.clear()
    return fig


def gantt_figure(results: list[Result], fig: Figure | None = None) -> Figure:
    fig = _figure(fig, 11, 1.2 + 0.9 * max(len(results), 1))
    ax = fig.add_subplot()
    if not results:
        ax.set_axis_off()
        return fig
    colors = pid_colors(results)
    for row, result in enumerate(reversed(results)):
        for seg in result.segments:
            if seg.pid == IDLE:
                style = dict(facecolor=IDLE_COLOR, edgecolor="#bbbbbb", hatch="//")
            elif seg.pid == CS:
                style = dict(facecolor=CS_COLOR, edgecolor="white")
            else:
                style = dict(facecolor=colors.get(seg.pid, "#888888"), edgecolor="white")
            ax.broken_barh([(seg.start, seg.length)], (row - 0.35, 0.7), linewidth=1, **style)
            if seg.pid not in (IDLE, CS) and seg.length >= 1:
                ax.text(seg.start + seg.length / 2, row, seg.pid, ha="center", va="center",
                        fontsize=8 if seg.length >= 2 else 6, color="black")
    ax.set_yticks(range(len(results)), [r.name for r in reversed(results)])
    end = max(r.end_time for r in results)
    ax.set_xlim(0, end)
    ax.set_xlabel("time")
    step = max(1, round(end / 25))
    ax.set_xticks(range(0, end + 1, step))
    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)
    ax.set_title("Gantt chart (same input, every algorithm)")
    handles = [Patch(facecolor=c, label=pid) for pid, c in colors.items()]
    handles += [Patch(facecolor=CS_COLOR, label="context switch"),
                Patch(facecolor=IDLE_COLOR, hatch="//", edgecolor="#bbbbbb", label="idle")]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=8, frameon=False)
    return fig


def comparison_figure(results: list[Result], fig: Figure | None = None) -> Figure:
    fig = _figure(fig, 10, 4.2)
    ax = fig.add_subplot()
    if not results:
        ax.set_axis_off()
        return fig
    metrics = [("Avg waiting", "avg_waiting"), ("Avg turnaround", "avg_turnaround"),
               ("Avg response", "avg_response")]
    width = 0.8 / len(metrics)
    for i, (label, attr) in enumerate(metrics):
        xs = [j + (i - (len(metrics) - 1) / 2) * width for j in range(len(results))]
        values = [getattr(r, attr) for r in results]
        bars = ax.bar(xs, values, width, label=label)
        ax.bar_label(bars, fmt="%.1f", fontsize=7, padding=2)
    ax.set_xticks(range(len(results)), [r.algorithm for r in results])
    ax.set_ylabel("time units (lower is better)")
    ax.set_title("Average times by algorithm")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(axis="y", alpha=0.3)
    return fig


def sweep_figure(rows: list[OverheadRow], fig: Figure | None = None) -> Figure:
    fig = _figure(fig, 10, 4.2)
    left, right = fig.subplots(1, 2)
    for name in dict.fromkeys(r.algorithm for r in rows):
        mine = sorted((r for r in rows if r.algorithm == name), key=lambda r: r.cs_cost)
        costs = [r.cs_cost for r in mine]
        left.plot(costs, [r.avg_turnaround for r in mine], marker="o", label=name)
        right.plot(costs, [r.efficiency for r in mine], marker="o", label=name)
    left.set_title("Average turnaround vs switch cost")
    left.set_xlabel("context-switch cost (time units)")
    left.set_ylabel("avg turnaround")
    right.set_title("CPU efficiency vs switch cost")
    right.set_xlabel("context-switch cost (time units)")
    right.set_ylabel("% of busy time doing real work")
    for ax in (left, right):
        ax.grid(alpha=0.3)
        if rows:
            ax.legend(fontsize=8, frameon=False)
    return fig
