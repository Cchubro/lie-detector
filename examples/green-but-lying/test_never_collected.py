"""Tests that look like tests and never run.

Every method here is named ``check_*`` instead of ``test_*``, so
unittest discovery imports this file, finds no tests in it, and moves
on -- silently. The suite stays green. The method below even asserts
something false (``add(1, 1) == 3``) and still never fires.

This is the exact shape of lie the detector exists to catch: a green
check whose evidence does not include this file at all.
"""

import unittest

from calc import add


class TestNeverCollected(unittest.TestCase):
    def check_addition_handles_negatives(self):
        self.assertEqual(add(-1, -1), -2)

    def check_addition_is_broken(self):
        # False on purpose. If this ever ran, the suite would go red.
        # It never runs, so the suite stays green.
        self.assertEqual(add(1, 1), 3)


if __name__ == "__main__":
    unittest.main()
