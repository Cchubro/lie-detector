"""The lie report: what the receipt claims, and what is actually true.

``verify_receipt`` replays the run from the receipt and checks, in order:

1. **never-ran** -- the receipt says green, but zero tests ran, or a test
   file under the root contributed no test to the run.
2. **stale inputs** -- an input file's hash differs from the receipt, or
   an input vanished.
3. **changed config** -- a config file, the Python version, or a
   recorded environment variable differs from the receipt.
4. **uncovered files** -- a file exists under the root that the receipt
   never hashed, or a coverage report shows a file at 0%.
5. **non-reproducible** -- replaying the recorded command gives a
   different exit code, different test counts, or different output.

Anything the report cannot check (no test ids in the output, replay
command missing) is reported as UNCHECKABLE with the reason -- never
silently passed, never silently failed.
"""

from __future__ import annotations

import os
import subprocess
import sys

from .hashing import sha256_text, snapshot_tree
from .parse import normalize_output, parse_test_output, test_file_for_id
from .receipt import load_receipt

LIE_NEVER_RAN = "never-ran"
LIE_STALE_INPUT = "stale-input"
LIE_CHANGED_CONFIG = "changed-config"
LIE_UNCOVERED_FILE = "uncovered-file"
LIE_NOT_REPRODUCIBLE = "not-reproducible"


def _is_test_file(rel_path: str) -> bool:
    name = rel_path.rsplit("/", 1)[-1]
    return (
        (name.startswith("test_") or name.endswith("_test.py"))
        and name.endswith(".py")
    ) or name == "test.py"


def _command_scope(command: list[str], cwd: str) -> str | None:
    """The directory the recorded command was supposed to cover.

    A test file is a never-ran lie only when it sat inside the
    command's scope and still contributed no test. Files outside the
    scope were never the verdict's business -- flagging them would
    condemn a run for not testing files it never claimed to test.

    Scope is read from the command itself: unittest discovery's ``-s``
    start directory, or pytest's positional path arguments. Commands
    whose scope cannot be determined return None.
    """
    if "discover" in command:
        for index, arg in enumerate(command):
            if arg == "-s" and index + 1 < len(command):
                return os.path.abspath(os.path.join(cwd, command[index + 1]))
            if arg.startswith("-s="):
                return os.path.abspath(os.path.join(cwd, arg[3:]))
            if arg in ("--start-directory",) and index + 1 < len(command):
                return os.path.abspath(os.path.join(cwd, command[index + 1]))
        return os.path.abspath(cwd)
    if "pytest" in command:
        paths = [
            arg
            for arg in command
            if not arg.startswith("-")
            and arg not in ("python3", "python", "pytest", "-m")
            and os.path.exists(os.path.join(cwd, arg))
        ]
        if paths:
            return os.path.abspath(os.path.join(cwd, paths[0]))
        return os.path.abspath(cwd)
    return None


def verify_receipt(receipt_path: str, *, replay: bool = True) -> dict:
    """Verify a receipt. Returns the lie report dict."""
    receipt = load_receipt(receipt_path)
    root = receipt["root"]
    cwd = receipt["cwd"]
    lies: list[dict] = []
    uncheckable: list[dict] = []

    # -- 1. Never-ran: the verdict's own numbers condemn it. ----------
    tests = receipt["tests"]
    exit_code = receipt["exit_code"]
    if exit_code == 0 and tests["parser"] != "unknown" and tests["ran"] == 0:
        lies.append(
            {
                "kind": LIE_NEVER_RAN,
                "detail": (
                    f"exit code 0, but the {tests['parser']} output records "
                    "0 tests ran -- this green check passed because "
                    "nothing ran."
                ),
            }
        )
    if exit_code == 0 and tests["parser"] == "unknown":
        uncheckable.append(
            {
                "kind": LIE_NEVER_RAN,
                "detail": (
                    "exit code 0, but the output matches no known test "
                    "runner, so the number of tests that ran cannot be "
                    "established. Run the command with -v, or wrap a "
                    "test runner, to make this checkable."
                ),
            }
        )

    # Per-file never-ran: a test file inside the command's scope that
    # contributed no test id.
    test_ids = tests.get("test_ids") or []
    scope = _command_scope(receipt["command"], cwd)
    if exit_code == 0 and test_ids:
        if scope is None:
            uncheckable.append(
                {
                    "kind": LIE_NEVER_RAN,
                    "detail": (
                        "the recorded command's test scope cannot be "
                        "determined, so per-file never-ran cannot be "
                        "checked. Wrap a test runner with an explicit "
                        "scope (unittest -s, pytest <path>) to make this "
                        "checkable."
                    ),
                }
            )
        else:
            touched = {
                test_file_for_id(tid)
                for tid in test_ids
                if test_file_for_id(tid)
            }
            for rel_path in sorted(receipt["inputs"]):
                if not _is_test_file(rel_path):
                    continue
                abs_path = os.path.abspath(os.path.join(root, rel_path))
                if os.path.commonpath([abs_path, scope]) != scope:
                    continue
                base = rel_path.rsplit("/", 1)[-1]
                if base not in touched and rel_path not in touched:
                    lies.append(
                        {
                            "kind": LIE_NEVER_RAN,
                            "detail": (
                                f"test file {rel_path} contributed no test to "
                                "the run -- it was collected by nothing and "
                                "its tests passed by never running."
                            ),
                        }
                    )
    elif exit_code == 0 and tests["parser"] != "unknown" and not test_ids:
        uncheckable.append(
            {
                "kind": LIE_NEVER_RAN,
                "detail": (
                    "the output names no individual tests, so per-file "
                    "never-ran cannot be checked. Re-run the command "
                    "with -v to list the tests that ran."
                ),
            }
        )

    # -- 2 + 4. Inputs: stale, vanished, uncovered. -------------------
    current = snapshot_tree(root) if os.path.isdir(root) else None
    if current is None:
        uncheckable.append(
            {
                "kind": LIE_STALE_INPUT,
                "detail": f"receipt root {root} no longer exists -- inputs cannot be re-hashed.",
            }
        )
    else:
        recorded = receipt["inputs"]
        for rel_path in sorted(recorded):
            if rel_path not in current:
                lies.append(
                    {
                        "kind": LIE_STALE_INPUT,
                        "detail": (
                            f"input {rel_path} was hashed in the receipt "
                            "but no longer exists."
                        ),
                    }
                )
            elif current[rel_path] != recorded[rel_path]:
                lies.append(
                    {
                        "kind": LIE_STALE_INPUT,
                        "detail": (
                            f"input {rel_path} changed since the receipt "
                            "was issued -- the green check no longer "
                            "refers to the code it ran on."
                        ),
                    }
                )
        for rel_path in sorted(current):
            if rel_path not in recorded:
                lies.append(
                    {
                        "kind": LIE_UNCOVERED_FILE,
                        "detail": (
                            f"file {rel_path} exists now but the receipt "
                            "never hashed it -- the verdict never touched "
                            "this file."
                        ),
                    }
                )

    # -- 3. Config: silent changes since the receipt. ------------------
    if os.path.isdir(root):
        from .receipt import CONFIG_FILES

        for name in CONFIG_FILES:
            recorded_hash = receipt["config"].get(name)
            path = os.path.join(root, name)
            now = None
            if os.path.isfile(path):
                from .hashing import sha256_file

                now = sha256_file(path)
            if recorded_hash != now:
                if recorded_hash is None:
                    lies.append(
                        {
                            "kind": LIE_CHANGED_CONFIG,
                            "detail": (
                                f"config file {name} did not exist when "
                                "the receipt was issued and exists now -- "
                                "the verdict ran under different config."
                            ),
                        }
                    )
                elif now is None:
                    lies.append(
                        {
                            "kind": LIE_CHANGED_CONFIG,
                            "detail": (
                                f"config file {name} existed when the "
                                "receipt was issued and is gone now."
                            ),
                        }
                    )
                else:
                    lies.append(
                        {
                            "kind": LIE_CHANGED_CONFIG,
                            "detail": (
                                f"config file {name} changed since the "
                                "receipt was issued -- the verdict ran "
                                "under different config."
                            ),
                        }
                    )
    current_python = sys.version.split()[0]
    if receipt.get("python") and receipt["python"] != current_python:
        lies.append(
            {
                "kind": LIE_CHANGED_CONFIG,
                "detail": (
                    f"Python version changed since the receipt: "
                    f"{receipt['python']} then, {current_python} now."
                ),
            }
        )
    for name, recorded_value in (receipt.get("env") or {}).items():
        now_value = os.environ.get(name)
        if recorded_value != now_value:
            lies.append(
                {
                    "kind": LIE_CHANGED_CONFIG,
                    "detail": (
                        f"environment variable {name} changed since the "
                        f"receipt: {recorded_value!r} then, "
                        f"{now_value!r} now."
                    ),
                }
            )

    # Coverage: files at 0% are files the verdict never touched.
    coverage = receipt.get("coverage")
    if coverage and coverage.get("files"):
        for filename, info in sorted(coverage["files"].items()):
            if info.get("percent") == 0:
                lies.append(
                    {
                        "kind": LIE_UNCOVERED_FILE,
                        "detail": (
                            f"coverage shows {filename} at 0% -- "
                            f"{info.get('lines', 0)} lines, none executed "
                            "by the green check."
                        ),
                    }
                )

    # -- 5. Replay: does the verdict re-derive? -----------------------
    replayed = None
    if replay:
        if not os.path.isdir(cwd):
            uncheckable.append(
                {
                    "kind": LIE_NOT_REPRODUCIBLE,
                    "detail": f"receipt cwd {cwd} no longer exists -- cannot replay.",
                }
            )
        else:
            try:
                proc = subprocess.run(
                    receipt["command"],
                    cwd=cwd,
                    capture_output=True,
                    text=True,
                    timeout=600,
                )
                replayed = {
                    "exit_code": proc.returncode,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                    "stdout_sha256": sha256_text(proc.stdout),
                    # Same combined-stream rule as the receipt: unittest
                    # reports on stderr, pytest on stdout.
                    "tests": parse_test_output(
                        (proc.stdout + "\n" + proc.stderr)
                        if proc.stderr
                        else proc.stdout
                    ),
                }
            except (OSError, subprocess.TimeoutExpired) as exc:
                uncheckable.append(
                    {
                        "kind": LIE_NOT_REPRODUCIBLE,
                        "detail": f"replay could not run the recorded command: {exc}",
                    }
                )
        if replayed is not None:
            if replayed["exit_code"] != exit_code:
                lies.append(
                    {
                        "kind": LIE_NOT_REPRODUCIBLE,
                        "detail": (
                            f"replay exit code {replayed['exit_code']} "
                            f"differs from the receipt's {exit_code} -- "
                            "the verdict does not reproduce."
                        ),
                    }
                )
            if replayed["tests"]["ran"] != tests["ran"]:
                lies.append(
                    {
                        "kind": LIE_NOT_REPRODUCIBLE,
                        "detail": (
                            f"replay ran {replayed['tests']['ran']} tests; "
                            f"the receipt records {tests['ran']} -- the "
                            "verdict does not reproduce."
                        ),
                    }
                )
            recorded_stdout = (receipt.get("stdout") or {}).get("text", "")
            recorded_stderr = (receipt.get("stderr") or {}).get("text", "")
            recorded_output = (
                (recorded_stdout + "\n" + recorded_stderr)
                if recorded_stderr
                else recorded_stdout
            )
            replayed_output = (
                (replayed["stdout"] + "\n" + replayed["stderr"])
                if replayed["stderr"]
                else replayed["stdout"]
            )
            if normalize_output(recorded_output) != normalize_output(
                replayed_output
            ):
                lies.append(
                    {
                        "kind": LIE_NOT_REPRODUCIBLE,
                        "detail": (
                            "replay output differs from the receipt's "
                            "output (after ignoring timing lines) -- the "
                            "verdict does not reproduce byte for byte."
                        ),
                    }
                )

    verdict = "LIES FOUND" if lies else "HOLDS"
    return {
        # Echo the receipt path as given, so the report a reader sees is
        # the report they can reproduce.
        "receipt": receipt_path,
        "verdict": verdict,
        "command": receipt["command"],
        "recorded_exit_code": exit_code,
        "recorded_tests": tests,
        "replayed": replayed,
        "lies": lies,
        "uncheckable": uncheckable,
    }
