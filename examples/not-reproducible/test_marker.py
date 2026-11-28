"""A test that passes exactly once.

The first run passes and leaves a marker file behind. The replay --
the same command, the same code, the same receipt -- finds the marker
and fails. Nothing in the receipt changed: the inputs hash the same,
the config is the same, every test file contributed. The run depended
on state the receipt never captured: whether it had run before.
"""

import os
import unittest

# The marker lives next to this file, inside the receipt's root, so
# the receipt hashes it -- the run's own footprint is part of the
# evidence, not something outside it.
_MARKER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), ".first-run-done"
)


class TestFirstRunOnly(unittest.TestCase):
    def test_passes_only_the_first_time(self):
        self.assertFalse(
            os.path.exists(_MARKER),
            "a marker from a previous run is still here",
        )
        with open(_MARKER, "w") as handle:
            handle.write("first run\n")


if __name__ == "__main__":
    unittest.main()
