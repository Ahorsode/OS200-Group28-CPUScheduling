"""
Reads process lists from CSV or JSON files.

Module owner: Benjamin Delali Ahorsode (shared code)

CSV: a header row with pid, arrival, burst and (optionally) priority.
JSON: either a list of objects or {"processes": [...]} with the same keys.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .core import Process

REQUIRED = ("pid", "arrival", "burst")


def _to_int(value, field: str, where: str) -> int:
    try:
        number = float(str(value).strip())
    except ValueError:
        raise ValueError(f"{where}: {field} must be a whole number, got {value!r}") from None
    if not number.is_integer():
        raise ValueError(f"{where}: {field} must be a whole number, got {value!r}")
    return int(number)


def _make_process(record: dict, where: str) -> Process:
    record = {str(k).strip().lower(): v for k, v in record.items() if k is not None}
    for key in REQUIRED:
        if record.get(key) in (None, ""):
            raise ValueError(f"{where}: missing '{key}'")
    pid = str(record["pid"]).strip()
    arrival = _to_int(record["arrival"], "arrival", where)
    burst = _to_int(record["burst"], "burst", where)
    priority_value = record.get("priority")
    priority = 0 if priority_value in (None, "") else _to_int(priority_value, "priority", where)
    if arrival < 0:
        raise ValueError(f"{where}: arrival cannot be negative")
    if burst < 1:
        raise ValueError(f"{where}: burst must be at least 1")
    if priority < 0:
        raise ValueError(f"{where}: priority cannot be negative")
    return Process(pid, arrival, burst, priority)


def _check(processes: list[Process], path: Path) -> list[Process]:
    if not processes:
        raise ValueError(f"{path.name}: no processes found")
    seen = set()
    for p in processes:
        if p.pid in seen:
            raise ValueError(f"{path.name}: duplicate pid {p.pid}")
        seen.add(p.pid)
    return processes


def load_processes(path: str | Path) -> list[Process]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(line for line in f if line.strip() and not line.lstrip().startswith("#"))
            processes = [_make_process(row, f"{path.name} row {i}") for i, row in enumerate(reader, start=1)]
    elif suffix == ".json":
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            data = data.get("processes")
        if not isinstance(data, list):
            raise ValueError(f"{path.name}: expected a list of processes")
        processes = [_make_process(item, f"{path.name} item {i}") for i, item in enumerate(data, start=1)]
    else:
        raise ValueError(f"{path.name}: use a .csv or .json file")
    return _check(processes, path)
