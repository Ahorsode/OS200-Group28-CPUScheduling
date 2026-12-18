# OS200-Group28-CPUScheduling

**CPU scheduling simulator**: Operating Systems group semester project, Valley View University, Fall 2026 (Option 1).

The simulator reads a list of processes from a CSV or JSON file and runs every scheduling algorithm
on the same input. It shows each schedule step by step and as a Gantt chart, compares the algorithms
in one table, and lets you change the parameters while it runs.

## Modules and owners

| Module | Algorithms | Owner | Files |
|---|---|---|---|
| 1 | FCFS, SJF, SRTF | `<Member 2 full name>` | `scheduler/fcfs_sjf.py`, `tests/test_fcfs_sjf.py` |
| 2 | Round Robin (set the quantum), Priority with aging | `<Member 3 full name>` | `scheduler/rr_priority.py`, `tests/test_rr_priority.py` |
| 3 | MLFQ and context-switch cost | Benjamin Delali Ahorsode | `scheduler/mlfq.py`, `scheduler/context_switch.py`, `tests/test_mlfq.py`, `tests/test_context_switch.py` |

Shared work: `scheduler/core.py` (process model, timeline, metrics), `scheduler/loader.py` (CSV/JSON input),
`scheduler/registry.py`, `scheduler/compare.py` (comparison table), `scheduler/charts.py`, `main.py`, `gui.py`.
Who wrote what is shown in the commit history.

## Install

Python 3.10 or newer. Tkinter comes with Python on Windows and macOS (on Linux: `sudo apt install python3-tk`).

```
pip install -r requirements.txt
```

## Run

**Graphical simulator** (recommended for the demo):

```
python main.py
```

Choose an input file, then change any parameter on the left (RR quantum, context-switch cost,
MLFQ quanta and boost, aging interval). The simulation reruns straight away. Tabs:

- **Gantt chart**: every algorithm's schedule on the same time axis, with context switches and idle time.
- **Comparison**: average waiting, turnaround and response time, switches, CPU utilisation and
  throughput in one table, with the winner for each metric and a bar chart.
- **Step by step**: the event log, text Gantt chart and per-process table for one algorithm.
- **Context-switch cost**: reruns everything at several switch costs and plots how turnaround
  and CPU efficiency change.
- **Input**: the process list that was loaded.

**Terminal**:

```
python main.py data/basic.csv                    full report: steps, Gantt charts, comparison
python main.py data/basic.csv -q 2 -c 1          RR quantum 2, context-switch cost 1
python main.py data/starvation.csv --aging 0     Priority without aging (starvation)
python main.py data/basic.csv --sweep 0,1,2,4    add the context-switch cost sweep
python main.py data/basic.csv --charts output    also save the charts as PNG files
python main.py data/basic.csv -i                 interactive: type quantum=3, cs=1 ... to rerun
python main.py --help                            every option
```

## Test

```
python -m unittest -v
```

Each module has unit tests that check a schedule worked out by hand in class
(e.g. the Silberschatz FCFS/SJF/SRTF/RR/Priority examples and hand-traced MLFQ schedules).

## Input files

CSV with a header row `pid,arrival,burst,priority` (priority is optional, lines starting with `#` are
comments), or JSON as a list of objects with the same keys (optionally inside `{"processes": [...]}`).

| File | What it tests |
|---|---|
| `data/basic.csv` | Normal workload, five processes with staggered arrivals |
| `data/mixed.json` | Short and long jobs with different priorities (JSON input) |
| `data/edge_case.csv` | **Edge case**: CPU idle at the start and in the middle, identical processes arriving together (tie-breaking), one-unit bursts |
| `data/starvation.csv` | A long low-priority job and a stream of short high-priority jobs: shows starvation, aging and MLFQ boost |

## Rules the simulator follows

- Time is in whole units. A lower priority number means a higher priority.
- **Context switch**: whenever the CPU loads a different process from the one it ran last (the very
  first dispatch is free). Each switch costs `cs_cost` time units in which no process runs.
- **Ties**: earlier arrival first, then the order in the input file. Preemptive algorithms keep the
  running process on a tie.
- **Metrics**: turnaround = completion - arrival; waiting = turnaround - burst;
  response = first run - arrival; CPU utilisation = burst time / (last completion - first arrival).
- **RR**: a process that arrives during a time slice joins the queue before the preempted process.
- **Priority with aging** (preemptive): every `aging interval` units a process waits, its priority
  number drops by `aging step` (not below 0). Interval 0 turns aging off.
- **MLFQ**: new processes enter Q0; each upper level has a time allotment and a process that uses it
  all moves down one level (time counts across preemptions); the last level is FCFS; an arrival in a
  higher queue preempts a lower one; an optional boost moves everything back to Q0 periodically.

## Project structure

```
main.py                 command-line entry point (no file -> opens the GUI)
gui.py                  Tkinter + matplotlib interface
scheduler/
  core.py               Process, Timeline, Result and metrics (shared)
  loader.py             CSV / JSON input (shared)
  registry.py           modules register their algorithms here (shared)
  compare.py            comparison table and text Gantt chart (shared)
  charts.py             matplotlib charts (shared)
  fcfs_sjf.py           Module 1
  rr_priority.py        Module 2
  mlfq.py               Module 3
  context_switch.py     Module 3
tests/                  unit tests, one file per module plus the shared code
data/                   test input files
```

## Use of AI tools

AI tools were used while building this project. How they were used is described in the report.
