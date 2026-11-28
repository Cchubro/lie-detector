"""Parse test-runner output into counts the lie report can judge.

Two runners are understood, because those are the two a green check
usually comes from:

* ``unittest`` -- ``Ran N tests`` plus, with ``-v``, one line per test
  like ``test_add (test_calc.TestCalc) ... ok``.
* ``pytest`` -- ``N passed in ...`` / ``collected N items`` plus, with
  ``-v``, one line per test like ``test_calc.py::test_add PASSED``.

If the output matches neither runner, the result is ``parser: unknown``
and ``ran: null`` -- verify reports that as uncheckable, never as a pass.
A verdict whose evidence cannot even be parsed is not a verdict.
"""

from __future__ import annotations

import re

UNITTEST_RAN = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)
UNITTEST_OK = re.compile(r"^OK$", re.MULTILINE)
UNITTEST_FAILED = re.compile(
    r"^FAILED \(failures=(\d+)(?:, errors=(\d+))?(?:, skipped=(\d+))?\)",
    re.MULTILINE,
)
# test_add (test_calc.TestCalc) ... ok
UNITTEST_VERBOSE = re.compile(
    r"^(test\w+) \(([\w\.]+)\) \.\.\. (ok|FAIL|ERROR|skipped)$", re.MULTILINE
)
PYTEST_PASSED = re.compile(r"(\d+) passed")
PYTEST_FAILED = re.compile(r"(\d+) failed")
PYTEST_ERROR = re.compile(r"(\d+) error")
PYTEST_COLLECTED = re.compile(r"collected (\d+) items?", re.MULTILINE)
# test_calc.py::test_add PASSED
PYTEST_VERBOSE = re.compile(
    r"^([\w\-/\.]+\.py)::([\w\[\]\-\.]+) (PASSED|FAILED|ERROR|SKIPPED|XFAIL)$",
    re.MULTILINE,
)


def _unittest_ids(stdout: str) -> list[str]:
    # Python 3.12 -v lines look like:
    #   test_add (test_calc.TestCalc.test_add) ... ok
    # The parenthesised part is already the full test id.
    ids: list[str] = []
    for _name, full_id, _outcome in UNITTEST_VERBOSE.findall(stdout):
        ids.append(full_id)
    return ids


def _pytest_ids(stdout: str) -> list[str]:
    ids: list[str] = []
    for path, name, _outcome in PYTEST_VERBOSE.findall(stdout):
        ids.append(f"{path}::{name}")
    return ids


def parse_test_output(stdout: str) -> dict:
    """Parse runner output. Never raises; unknown output parses to nulls."""
    ran_match = UNITTEST_RAN.search(stdout)
    if ran_match:
        ran = int(ran_match.group(1))
        failed_match = UNITTEST_FAILED.search(stdout)
        if failed_match:
            failed = int(failed_match.group(1) or 0) + int(
                failed_match.group(2) or 0
            )
        else:
            failed = 0 if UNITTEST_OK.search(stdout) else None
        return {
            "parser": "unittest",
            "ran": ran,
            "passed": (ran - failed) if failed is not None else None,
            "failed": failed,
            "test_ids": _unittest_ids(stdout),
        }

    passed_match = PYTEST_PASSED.search(stdout)
    failed_match = PYTEST_FAILED.search(stdout)
    error_match = PYTEST_ERROR.search(stdout)
    collected_match = PYTEST_COLLECTED.search(stdout)
    if passed_match or failed_match or error_match or collected_match:
        passed = int(passed_match.group(1)) if passed_match else 0
        failed = int(failed_match.group(1)) if failed_match else 0
        errors = int(error_match.group(1)) if error_match else 0
        collected = int(collected_match.group(1)) if collected_match else None
        ran = passed + failed + errors
        return {
            "parser": "pytest",
            "ran": ran if ran else collected,
            "passed": passed,
            "failed": failed + errors,
            "collected": collected,
            "test_ids": _pytest_ids(stdout),
        }

    return {
        "parser": "unknown",
        "ran": None,
        "passed": None,
        "failed": None,
        "test_ids": [],
    }


def test_file_for_id(test_id: str) -> str | None:
    """Map a recorded test id back to the test file it came from.

    ``tests.test_foo.TestFoo.test_add`` -> ``tests/test_foo.py``;
    ``test_calc.py::test_add`` -> ``test_calc.py``. Returns None when the
    id carries no file (e.g. a doctest id).
    """
    if "::" in test_id:
        return test_id.split("::", 1)[0]
    parts = test_id.split(".")
    if len(parts) >= 3:
        # module.Class.method -- drop the last two components.
        return "/".join(parts[:-2]) + ".py"
    if len(parts) == 2:
        # module.test -- a module-level test function, no class.
        return parts[0] + ".py"
    return None


# Lines whose content changes on every run even when nothing else does.
# Replay comparison ignores them, so a green check is not condemned
# for taking 0.012s one time and 0.015s the next.
VOLATILE_PATTERNS = (
    re.compile(r"^Ran \d+ tests? in [\d\.]+s$", re.MULTILINE),
    re.compile(r"in [\d\.]+s$", re.MULTILINE),
    re.compile(r"^\d+ passed in [\d\.]+s$", re.MULTILINE),
    re.compile(r"^=+ \d+ (passed|failed)[^\n]* in [\d\.]+s =+$", re.MULTILINE),
)


def normalize_output(text: str) -> str:
    """Strip volatile timing lines so replay comparison is meaningful."""
    lines = []
    for line in text.splitlines():
        if any(pattern.search(line) for pattern in VOLATILE_PATTERNS):
            continue
        lines.append(line)
    return "\n".join(lines).strip() + "\n"
