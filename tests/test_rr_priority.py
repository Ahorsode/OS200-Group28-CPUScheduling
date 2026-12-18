"""Unit tests for Round Robin and Priority with aging, checked against
examples worked by hand in class (Silberschatz, Operating System Concepts, ch. 5).

Owner: Stephen Kwasi Asenso (Module 2)
"""
import unittest

from scheduler.core import CS, Params, Process
from scheduler.rr_priority import priority_aging, round_robin


def blocks(result):
    return [(s.pid, s.start, s.end) for s in result.segments]


class RoundRobinTest(unittest.TestCase):
    def test_textbook_example(self):
        # P1=24, P2=3, P3=3 at t=0, quantum 4:
        # P1 0-4, P2 4-7, P3 7-10, P1 10-30. Waits 6, 4, 7 -> 17/3.
        ps = [Process("P1", 0, 24), Process("P2", 0, 3), Process("P3", 0, 3)]
        r = round_robin(ps, Params(quantum=4))
        self.assertEqual(blocks(r), [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10), ("P1", 10, 30)])
        self.assertAlmostEqual(r.avg_waiting, 17 / 3)
        self.assertEqual(r.switches, 3)

    def test_arrival_during_slice_goes_before_preempted(self):
        # B arrives at t=1 while A runs 0-2; A is preempted at 2 and queues behind B.
        ps = [Process("A", 0, 4), Process("B", 1, 2)]
        r = round_robin(ps, Params(quantum=2))
        self.assertEqual(blocks(r), [("A", 0, 2), ("B", 2, 4), ("A", 4, 6)])

    def test_smaller_quantum_means_more_switches(self):
        ps = [Process("P1", 0, 24), Process("P2", 0, 3), Process("P3", 0, 3)]
        big = round_robin(ps, Params(quantum=4))
        small = round_robin(ps, Params(quantum=1))
        self.assertGreater(small.switches, big.switches)

    def test_switch_cost(self):
        ps = [Process("A", 0, 2), Process("B", 0, 2)]
        r = round_robin(ps, Params(quantum=1, cs_cost=1))
        self.assertEqual(blocks(r), [("A", 0, 1), (CS, 1, 2), ("B", 2, 3), (CS, 3, 4),
                                     ("A", 4, 5), (CS, 5, 6), ("B", 6, 7)])


class PriorityTest(unittest.TestCase):
    def test_textbook_example(self):
        # Bursts 10, 1, 2, 1, 5 and priorities 3, 1, 4, 5, 2, all at t=0:
        # order P2, P5, P1, P3, P4. Waits 6, 0, 16, 18, 1 -> 8.2.
        ps = [Process("P1", 0, 10, 3), Process("P2", 0, 1, 1), Process("P3", 0, 2, 4),
              Process("P4", 0, 1, 5), Process("P5", 0, 5, 2)]
        r = priority_aging(ps, Params(aging_interval=0))
        self.assertEqual([s.pid for s in r.segments], ["P2", "P5", "P1", "P3", "P4"])
        self.assertAlmostEqual(r.avg_waiting, 8.2)

    def test_preemption(self):
        # B (priority 1) arrives at t=2 and preempts A (priority 3).
        ps = [Process("A", 0, 5, 3), Process("B", 2, 2, 1)]
        r = priority_aging(ps, Params(aging_interval=0))
        self.assertEqual(blocks(r), [("A", 0, 2), ("B", 2, 4), ("A", 4, 7)])

    STARVING = [Process("P1", 0, 2, 5), Process("P2", 0, 4, 1),
                Process("P3", 4, 4, 1), Process("P4", 8, 4, 1)]

    def test_without_aging_low_priority_waits_for_everyone(self):
        r = priority_aging(self.STARVING, Params(aging_interval=0))
        self.assertEqual(r.completion["P1"], 14)

    def test_aging_stops_starvation(self):
        # Aging every 2 units: P1's priority goes 5 -> 4 (t2) -> 3 (t4) -> 2 (t6)
        # -> 1 (t8). At t=8 it ties with P4 (priority 1) and wins on arrival time,
        # so it runs 8-10 instead of waiting until 12.
        r = priority_aging(self.STARVING, Params(aging_interval=2, aging_step=1))
        self.assertEqual(blocks(r), [("P2", 0, 4), ("P3", 4, 8), ("P1", 8, 10), ("P4", 10, 14)])
        self.assertEqual(r.completion["P1"], 10)


if __name__ == "__main__":
    unittest.main()
