"""Unit tests for FCFS, SJF and SRTF, checked against the textbook examples
worked by hand in class (Silberschatz, Operating System Concepts, ch. 5).

Owner: Florence Ankomah (Module 1)
"""
import unittest

from scheduler.core import CS, Params, Process
from scheduler.fcfs_sjf import fcfs, sjf, srtf


def blocks(result):
    return [(s.pid, s.start, s.end) for s in result.segments]


class FCFSTest(unittest.TestCase):
    def test_textbook_example(self):
        # P1=24, P2=3, P3=3, all at t=0: waits 0, 24, 27 -> average 17.
        ps = [Process("P1", 0, 24), Process("P2", 0, 3), Process("P3", 0, 3)]
        r = fcfs(ps, Params())
        self.assertEqual(blocks(r), [("P1", 0, 24), ("P2", 24, 27), ("P3", 27, 30)])
        self.assertAlmostEqual(r.avg_waiting, 17.0)
        self.assertAlmostEqual(r.avg_turnaround, 27.0)
