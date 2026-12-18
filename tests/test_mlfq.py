"""Unit tests for MLFQ, checked against schedules worked out by hand.

Owner: Benjamin Delali Ahorsode (Module 3)
"""
import unittest

from scheduler.core import CS, Params, Process
from scheduler.mlfq import mlfq


def blocks(result):
    return [(s.pid, s.start, s.end) for s in result.segments]


class MLFQTest(unittest.TestCase):
    def test_demotion_hand_worked(self):
        # Q0 quantum 2, Q1 quantum 4, Q2 FCFS.
        # t0-2 P1 uses Q0 -> Q1 | t2-4 P2 uses Q0 -> Q1 | t4-5 P3 done
        # t5-8 P1 (Q1) done    | t8-9 P2 (Q1) done
        ps = [Process("P1", 0, 5), Process("P2", 1, 3), Process("P3", 2, 1)]
        r = mlfq(ps, Params(mlfq_quanta=(2, 4)))
        self.assertEqual(blocks(r), [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5),
                                     ("P1", 5, 8), ("P2", 8, 9)])
        self.assertEqual(r.completion, {"P1": 8, "P2": 9, "P3": 5})
        self.assertAlmostEqual(r.avg_waiting, 10 / 3)     # 3 + 5 + 2
        self.assertAlmostEqual(r.avg_turnaround, 19 / 3)  # 8 + 8 + 3
        self.assertAlmostEqual(r.avg_response, 1.0)       # 0 + 1 + 2

    def test_new_arrival_preempts_lower_queue(self):
        # P1 drops to Q1 at t2 and runs 3 of its 4 units there. P2 arrives in Q0
        # at t5 and preempts it. P1 resumes with 1 unit left in Q1, then drops
        # to the FCFS level and finishes.
        ps = [Process("P1", 0, 10), Process("P2", 5, 1)]
        r = mlfq(ps, Params(mlfq_quanta=(2, 4)))
        self.assertEqual(blocks(r), [("P1", 0, 5), ("P2", 5, 6), ("P1", 6, 11)])
        self.assertEqual(r.completion, {"P1": 11, "P2": 6})
        self.assertEqual(r.switches, 2)

    def test_context_switch_cost_is_charged(self):
        ps = [Process("P1", 0, 10), Process("P2", 5, 1)]
        r = mlfq(ps, Params(mlfq_quanta=(2, 4), cs_cost=1))
        self.assertEqual(blocks(r), [("P1", 0, 5), (CS, 5, 6), ("P2", 6, 7),
                                     (CS, 7, 8), ("P1", 8, 13)])
        self.assertEqual(r.cs_overhead, 2)
        self.assertEqual(r.completion, {"P1": 13, "P2": 7})

    def test_priority_boost(self):
        # Without a boost P1 runs FCFS in Q1 from t4 to t8.
        # With boost=5 both processes return to Q0 at t5 and share the CPU again.
        ps = [Process("P1", 0, 6), Process("P2", 0, 6)]
        no_boost = mlfq(ps, Params(mlfq_quanta=(2,)))
        self.assertEqual(no_boost.completion, {"P1": 8, "P2": 12})

        boosted = mlfq(ps, Params(mlfq_quanta=(2,), mlfq_boost=5))
        self.assertEqual(blocks(boosted), [("P1", 0, 2), ("P2", 2, 4), ("P1", 4, 7),
                                           ("P2", 7, 9), ("P1", 9, 10), ("P2", 10, 12)])
        self.assertEqual(boosted.completion, {"P1": 10, "P2": 12})

    def test_single_level_is_fcfs(self):
        # A huge quantum means nothing is ever demoted: plain FCFS order.
        ps = [Process("A", 0, 3), Process("B", 1, 2), Process("C", 2, 1)]
        r = mlfq(ps, Params(mlfq_quanta=(100,)))
        self.assertEqual(blocks(r), [("A", 0, 3), ("B", 3, 5), ("C", 5, 6)])

    def test_idle_gap(self):
        ps = [Process("A", 2, 1), Process("B", 6, 1)]
        r = mlfq(ps, Params())
        self.assertEqual(r.completion, {"A": 3, "B": 7})
        self.assertEqual(r.switches, 1)


if __name__ == "__main__":
    unittest.main()
