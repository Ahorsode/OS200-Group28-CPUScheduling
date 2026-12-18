"""Unit tests for the context-switch cost analysis.

Owner: Benjamin Delali Ahorsode (Module 3)
"""
import unittest

from scheduler.context_switch import cost_sweep, overhead_of, sweep_table
from scheduler.core import Params, Process
from scheduler.mlfq import mlfq

# P1 runs 0-5, P2 preempts it at 5, P1 resumes: 2 switches (see test_mlfq).
PROCESSES = [Process("P1", 0, 10), Process("P2", 5, 1)]


class ContextSwitchTest(unittest.TestCase):
    def test_overhead_hand_worked(self):
        row = overhead_of(mlfq(PROCESSES, Params(mlfq_quanta=(2, 4), cs_cost=1)))
        self.assertEqual(row.switches, 2)
        self.assertEqual(row.overhead, 2)
        # 11 units of real work out of 13 busy units.
        self.assertAlmostEqual(row.efficiency, 100 * 11 / 13)
        # P1: 13 - 0 = 13, P2: 7 - 5 = 2.
        self.assertAlmostEqual(row.avg_turnaround, 7.5)

    def test_zero_cost_is_fully_efficient(self):
        row = overhead_of(mlfq(PROCESSES, Params(mlfq_quanta=(2, 4))))
        self.assertEqual(row.overhead, 0)
        self.assertEqual(row.efficiency, 100.0)
        self.assertAlmostEqual(row.avg_turnaround, 6.0)

    def test_sweep_turnaround_grows_with_cost(self):
        rows = cost_sweep(PROCESSES, Params(mlfq_quanta=(2, 4)), [0, 1, 2, 3], names=["MLFQ"])
        self.assertEqual([r.cs_cost for r in rows], [0, 1, 2, 3])
        turnarounds = [r.avg_turnaround for r in rows]
        self.assertEqual(turnarounds, sorted(turnarounds))
        self.assertIn("MLFQ", sweep_table(rows))


if __name__ == "__main__":
    unittest.main()
