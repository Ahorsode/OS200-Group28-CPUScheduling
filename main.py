"""
CPU scheduling simulator: entry point.

Module owner: Benjamin Delali Ahorsode (shared code)

    python main.py                         open the graphical simulator
    python main.py data/basic.csv          print the full report in the terminal
    python main.py data/basic.csv -i       ...then change parameters and rerun
    python main.py --help                  all options
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from scheduler.compare import best_summary, comparison_table, report
from scheduler.context_switch import cost_sweep, sweep_summary, sweep_table
from scheduler.core import Params, Process
from scheduler.loader import load_processes
from scheduler.registry import load_algorithms, run_algorithms


def int_list(text: str) -> list[int]:
    try:
        return [int(x) for x in text.replace(" ", "").split(",") if x]
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected numbers separated by commas, got {text!r}") from None


def name_list(text: str) -> list[str]:
    return [x.strip() for x in text.split(",") if x.strip()]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CPU scheduling simulator (OS200 Group 28)")
    p.add_argument("input", nargs="?", help="CSV or JSON process file (leave out to open the GUI)")
    p.add_argument("-q", "--quantum", type=int, default=4, help="Round Robin time quantum (default 4)")
    p.add_argument("-c", "--cs", type=int, default=0, help="context-switch cost in time units (default 0)")
    p.add_argument("--mlfq", type=int_list, default=[4, 8],
                   help="MLFQ quanta of the upper levels, e.g. 4,8 (the last level is FCFS)")
    p.add_argument("--boost", type=int, default=0, help="MLFQ priority boost period (0 = off)")
    p.add_argument("--aging", type=int, default=5, help="Priority aging interval (0 = no aging)")
    p.add_argument("--aging-step", type=int, default=1, help="Priority improvement per aging interval")
    p.add_argument("-a", "--algos", type=name_list, help="only these algorithms, e.g. FCFS,RR,MLFQ")
    p.add_argument("--no-steps", action="store_true", help="hide the step-by-step logs")
    p.add_argument("--sweep", type=int_list, help="context-switch costs to compare, e.g. 0,1,2,4")
    p.add_argument("--charts", metavar="DIR", help="save the charts as PNG files in this folder")
    p.add_argument("-i", "--interactive", action="store_true",
                   help="after the report, change parameters and rerun")
    return p


def params_from(args) -> Params:
    return Params(quantum=args.quantum, cs_cost=args.cs, mlfq_quanta=tuple(args.mlfq),
                  mlfq_boost=args.boost, aging_interval=args.aging, aging_step=args.aging_step)


def print_report(processes: list[Process], params: Params, names, steps: bool, sweep) -> list:
    results = run_algorithms(processes, params, names)
    if steps:
        for result in results:
            print(report(result), end="\n\n")
    print("=== Comparison ===")
    print(comparison_table(results))
    print()
    print(best_summary(results))
    if sweep:
        rows = cost_sweep(processes, params, sweep, names)
        print("\n=== Context-switch cost sweep ===")
        print(sweep_table(rows))
        print()
        print(sweep_summary(rows))
    return results


def save_charts(results, processes, params, names, sweep, folder: str) -> None:
    from scheduler import charts
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    charts.gantt_figure(results).savefig(out / "gantt.png", dpi=120, bbox_inches="tight")
    charts.comparison_figure(results).savefig(out / "comparison.png", dpi=120, bbox_inches="tight")
    rows = cost_sweep(processes, params, sweep or [0, 1, 2, 3, 4, 5], names)
    charts.sweep_figure(rows).savefig(out / "context_switch.png", dpi=120, bbox_inches="tight")
    print(f"\nCharts saved in {out.resolve()}")


INTERACTIVE_HELP = """Change a setting and the simulator reruns:
  quantum=3   cs=1   mlfq=2,4   boost=20   aging=3   step=2
  algos=FCFS,RR    algos=all    file=data/mixed.json    steps=on|off
  show (rerun)     help         quit"""

SUMMARY_METRICS = (("avg WT", "avg_waiting"), ("avg TAT", "avg_turnaround"), ("switches", "switches"))


def describe_changes(before: list, after: list) -> None:
    """Show how each algorithm's numbers moved after a parameter change."""
    old = {r.algorithm: r for r in before}
    for new in after:
        prev = old.get(new.algorithm)
        if prev is None:
            continue
        changes = []
        for label, attr in SUMMARY_METRICS:
            a, b = getattr(prev, attr), getattr(new, attr)
            if a != b:
                changes.append(f"{label} {a:g} -> {b:g}" if isinstance(a, int) else f"{label} {a:.2f} -> {b:.2f}")
        print(f"  {new.algorithm}: " + (", ".join(changes) if changes else "no change"))


def interactive(path: str, params: Params, names, steps: bool, sweep) -> None:
    processes = load_processes(path)
    results = print_report(processes, params, names, steps, sweep)
    print("\n" + INTERACTIVE_HELP)
    keys = {"quantum": "quantum", "cs": "cs_cost", "boost": "mlfq_boost",
            "aging": "aging_interval", "step": "aging_step"}
    while True:
        try:
            line = input("\nsimulator> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not line:
            continue
        if line in ("quit", "exit", "q"):
            return
        if line == "help":
            print(INTERACTIVE_HELP)
            continue
        try:
            if line != "show":
                key, _, value = (part.strip() for part in line.partition("="))
                if key in keys:
                    params = replace(params, **{keys[key]: int(value)})
                elif key == "mlfq":
                    params = replace(params, mlfq_quanta=tuple(int_list(value)))
                elif key == "algos":
                    names = None if value.lower() == "all" else name_list(value)
                elif key == "file":
                    path, processes = value, load_processes(value)
                elif key == "steps":
                    steps = value.lower() in ("on", "yes", "1", "true")
                else:
                    print(f"Unknown setting {key!r}. Type help.")
                    continue
            params.validate()
            print()
            new_results = print_report(processes, params, names, steps, sweep)
            print("\nWhat changed:")
            describe_changes(results, new_results)
            results = new_results
        except (ValueError, OSError, argparse.ArgumentTypeError) as error:
            print(f"Error: {error}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _, missing = load_algorithms()
    if missing:
        print("Note: modules not added yet: " + ", ".join(missing), file=sys.stderr)

    if args.input is None:
        from gui import run_gui
        run_gui()
        return 0

    params = params_from(args)
    try:
        params.validate()
        processes = load_processes(args.input)
        if args.interactive:
            interactive(args.input, params, args.algos, not args.no_steps, args.sweep)
            return 0
        results = print_report(processes, params, args.algos, not args.no_steps, args.sweep)
        if args.charts:
            save_charts(results, processes, params, args.algos, args.sweep, args.charts)
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
