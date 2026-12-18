"""Tests for the shared timeline, metrics and input loader.

Owner: Benjamin Delali Ahorsode (shared code)
"""
import json
import tempfile
import unittest
from pathlib import Path

from scheduler.core import CS, IDLE, Process, Timeline
from scheduler.loader import load_processes

DATA = Path(__file__).resolve().parent.parent / "data"


class TimelineTest(unittest.TestCase):
    def test_idle_switch_and_metrics(self):
        tl = Timeline(cs_cost=1)
        tl.idle_until(2)
        tl.dispatch("A")
        tl.run("A", 3)
        tl.finish("A")
        tl.dispatch("B")
        tl.run("B", 2)
        tl.finish("B")
        result = tl.result("test", [Process("A", 2, 3), Process("B", 3, 2)])

        self.assertEqual([(s.pid, s.start, s.end) for s in result.segments],
                         [(IDLE, 0, 2), ("A", 2, 5), (CS, 5, 6), ("B", 6, 8)])
        self.assertEqual(result.switches, 1)
        self.assertEqual(result.cs_overhead, 1)
        # A waits 0; B arrives at 3, finishes at 8 after 2 units of work: waits 3.
        self.assertAlmostEqual(result.avg_waiting, 1.5)
        self.assertAlmostEqual(result.avg_turnaround, 4.0)

    def test_same_process_is_not_a_switch(self):
        tl = Timeline(cs_cost=2)
        tl.dispatch("A")
        tl.run("A", 1)
        tl.dispatch("A")
        tl.run("A", 1)
        tl.finish("A")
        self.assertEqual(tl.switches, 0)
        self.assertEqual(len(tl.segments), 1)


class LoaderTest(unittest.TestCase):
    def write(self, name, text):
        folder = tempfile.mkdtemp()
        path = Path(folder) / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_bundled_files_load(self):
        self.assertEqual(len(load_processes(DATA / "basic.csv")), 5)
        self.assertEqual(len(load_processes(DATA / "mixed.json")), 6)
        self.assertEqual(len(load_processes(DATA / "edge_case.csv")), 6)

    def test_csv_priority_is_optional(self):
        path = self.write("p.csv", "pid,arrival,burst\nX,0,3\n")
        self.assertEqual(load_processes(path), [Process("X", 0, 3, 0)])

    def test_json_list(self):
        path = self.write("p.json", json.dumps([{"pid": "X", "arrival": 1, "burst": 2, "priority": 3}]))
        self.assertEqual(load_processes(path), [Process("X", 1, 2, 3)])

    def test_bad_input_is_rejected(self):
        bad_files = [
            ("zero.csv", "pid,arrival,burst\nX,0,0\n"),
            ("dup.csv", "pid,arrival,burst\nX,0,1\nX,1,1\n"),
            ("neg.csv", "pid,arrival,burst\nX,-1,1\n"),
            ("text.csv", "pid,arrival,burst\nX,a,1\n"),
            ("empty.csv", "pid,arrival,burst\n"),
            ("p.txt", "nothing"),
        ]
        for name, text in bad_files:
            with self.subTest(name), self.assertRaises(ValueError):
                load_processes(self.write(name, text))


if __name__ == "__main__":
    unittest.main()
