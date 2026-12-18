"""Unit tests for Round Robin and Priority with aging, checked against
examples worked by hand in class (Silberschatz, Operating System Concepts, ch. 5).

Owner: Stephen Kwasi Asenso (Module 2)
"""
import unittest

from scheduler.core import CS, Params, Process
from scheduler.rr_priority import round_robin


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


if __name__ == "__main__":
    unittest.main()
