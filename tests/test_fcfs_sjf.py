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

    def test_convoy_order_matters(self):
        # FCFS follows arrival time, not file order. With the short jobs arriving
        # first, nobody waits behind the long job: waits P1=4, P2=0, P3=2 -> 2.
        ps = [Process("P1", 2, 24), Process("P2", 0, 3), Process("P3", 1, 3)]
        r = fcfs(ps, Params())
        self.assertEqual([s.pid for s in r.segments], ["P2", "P3", "P1"])
        self.assertAlmostEqual(r.avg_waiting, 2.0)

    def test_idle_gap_and_switch_cost(self):
        ps = [Process("A", 2, 2), Process("B", 6, 1)]
        r = fcfs(ps, Params(cs_cost=1))
        self.assertEqual(blocks(r), [("IDLE", 0, 2), ("A", 2, 4), ("IDLE", 4, 6),
                                     (CS, 6, 7), ("B", 7, 8)])


class SJFTest(unittest.TestCase):
    def test_textbook_example(self):
        # P1=6, P2=8, P3=7, P4=3, all at t=0: order P4, P1, P3, P2.
        # Waits: P1=3, P2=16, P3=9, P4=0 -> average 7.
        ps = [Process("P1", 0, 6), Process("P2", 0, 8), Process("P3", 0, 7), Process("P4", 0, 3)]
        r = sjf(ps, Params())
        self.assertEqual([s.pid for s in r.segments], ["P4", "P1", "P3", "P2"])
        self.assertAlmostEqual(r.avg_waiting, 7.0)

    def test_non_preemptive(self):
        # P2 is shorter but arrives after P1 has started, so P1 keeps the CPU.
        ps = [Process("P1", 0, 8), Process("P2", 1, 4), Process("P3", 2, 9), Process("P4", 3, 5)]
        r = sjf(ps, Params())
        self.assertEqual([s.pid for s in r.segments], ["P1", "P2", "P4", "P3"])
        self.assertAlmostEqual(r.avg_waiting, 7.75)   # 0 + 7 + 15 + 9


class SRTFTest(unittest.TestCase):
    def test_textbook_example(self):
        # P1 0/8, P2 1/4, P3 2/9, P4 3/5:
        # P1 0-1, P2 1-5, P4 5-10, P1 10-17, P3 17-26. Waits 9, 0, 15, 2 -> 6.5.
        ps = [Process("P1", 0, 8), Process("P2", 1, 4), Process("P3", 2, 9), Process("P4", 3, 5)]
        r = srtf(ps, Params())
        self.assertEqual(blocks(r), [("P1", 0, 1), ("P2", 1, 5), ("P4", 5, 10),
                                     ("P1", 10, 17), ("P3", 17, 26)])
        self.assertAlmostEqual(r.avg_waiting, 6.5)
        self.assertEqual(r.switches, 4)

    def test_tie_keeps_running_process(self):
        # At t=2, B arrives with 2 units, equal to A's remaining 2: A keeps going.
        ps = [Process("A", 0, 4), Process("B", 2, 2)]
        r = srtf(ps, Params())
        self.assertEqual(blocks(r), [("A", 0, 4), ("B", 4, 6)])
        self.assertEqual(r.switches, 1)


if __name__ == "__main__":
    unittest.main()
