# lie-detector

> A green check is guilty until it proves itself innocent.

You feed it a green check and it plays prosecutor. It replays the run
from the receipt — what command ran, what inputs were hashed, what
config was in force — and instead of confirming the pass, it publishes
a **lie report**: the files the verdict never touched, the config that
silently changed since the receipt was issued, the tests that passed
because they never ran.

The one decision: **a verdict you can't re-derive is a rumor.** Every
green check is guilty until it proves itself innocent — in public,
with the evidence attached.

No server. No account. A CLI, a receipt, and a report. Python standard
library only — no dependencies to install.

## Install

```bash
git clone https://github.com/Cchubro/lie-detector
cd lie-detector
pip install -e .
```

Or run it without installing, from the repo root:

```bash
python3 -m lie_detector --help
```

## Use

**1. Wrap one command.** `run` executes it, then writes one receipt:
what ran, what inputs were hashed, what config was in force. It exits
with the wrapped command's exit code, so CI semantics do not change —
green stays green, red stays red; the receipt is the evidence either
way.

```bash
lie-detector run --receipt receipt.json -- python3 -m unittest discover -v
```

**2. Verify the receipt.** `verify` replays the run from the receipt
and prints one lie report. Exit 0 means the green check holds; 1
means lies were found; 2 means the receipt is unreadable.

```bash
lie-detector verify --receipt receipt.json
```

Useful flags: `--root` to hash a different directory than the current
one, `--env NAME` to record an environment variable in the receipt,
`--no-replay` to check inputs and config without re-running the
command, `--json` for a machine-readable report.

## Worked example — a real lie report

The repo ships a small project whose suite is green and lying:
`examples/green-but-lying/`. Its `test_calc.py` has two real tests.
They run, they pass. Its `test_never_collected.py` looks like a test
file, sits in the same directory, and contributes zero tests — its
methods are named `check_*`, not `test_*`, so unittest discovery never
collects them. One of them asserts something false, and the suite stays
green anyway.

```bash
python3 -m lie_detector run --receipt examples/green-but-lying/receipt.json \
  --root examples/green-but-lying -- \
  python3 -m unittest discover -v -s examples/green-but-lying -t examples/green-but-lying
python3 -m lie_detector verify --receipt examples/green-but-lying/receipt.json
```

The run above is real: the suite exits 0 with 2 tests. The report:

```
LIE REPORT
receipt: examples/green-but-lying/receipt.json
command: python3 -m unittest discover -v -s examples/green-but-lying -t examples/green-but-lying
recorded: exit 0, unittest ran 2 tests
replayed: exit 0, ran 2 tests

verdict: LIES FOUND -- 1 lie(s)

  [NEVER-RAN] test file test_never_collected.py contributed no test to the run -- it was collected by nothing and its tests passed by never running.
```

And when a green check is honest, the report says so — this tool's own
test suite, 38 tests, verified right after it ran:

```
LIE REPORT
receipt: own-suite.receipt.json
command: python3 -m unittest discover -v -s tests -t tests
recorded: exit 0, unittest ran 38 tests
replayed: exit 0, ran 38 tests

nothing differs -- the green check holds, this time.
```

## What v0.1 catches

| Lie | What it means |
| --- | --- |
| `never-ran` | Exit 0, but zero tests ran — or a test file inside the command's scope contributed no test to the run. |
| `stale-input` | An input file's hash differs from the receipt, or an input vanished. The verdict no longer refers to the code it ran on. |
| `changed-config` | A config file (`pyproject.toml`, `pytest.ini`, `setup.cfg`, `tox.ini`, `.coveragerc`, `setup.py`, `conftest.py`), the Python version, or a recorded environment variable changed since the receipt. |
| `uncovered-file` | A file exists that the receipt never hashed, or a coverage report shows a file at 0%. The verdict never touched it. |
| `not-reproducible` | Replaying the recorded command gives a different exit code, a different test count, or different output. |

Anything the report cannot check is listed as **could not check**,
with the reason — never silently passed, never silently failed. Two
things to know:

- **Per-file never-ran needs `-v`.** If the output names no
  individual tests, the tool cannot tell which files ran, and says so.
  Re-run the command with `-v` to make it checkable.
- **Scope comes from the command.** A test file is a never-ran lie
  only when it sat inside the command's scope (`unittest -s`,
  pytest path args) and still contributed nothing. Files outside the
  scope were never the verdict's business.
- **Replay ignores timing lines** (`Ran N tests in 0.012s`), so a
  verdict is not condemned for taking 12ms one time and 15ms the next.

## What v0.1 does not do (yet)

- **v0.2 — the lie taxonomy.** The named ways a green check can lie,
  each with its own detector and its own worked example.
- **v0.3 — the famous-repo runs.** One repo a week, lie report
  published. The project feeds its own successor list: running the
  detector against famous repos is itself a candidate generator.

## The receipt

A receipt is one JSON file: the command, the working directory, start
and end times, exit code, stdout/stderr (with hashes), the Python
version and platform, a SHA-256 hash of every input file, the config
hashes, the recorded environment variables, the parsed test counts,
and the coverage report when one exists. If the receipt cannot
re-derive the verdict, the verdict is a rumor.

## License

MIT. See [LICENSE](LICENSE).
