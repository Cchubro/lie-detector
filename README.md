# lie-detector

> **Merged into [packet-test](https://github.com/Cchubro/packet-test)** — claim + sandbox + result sealed in one proof packet (`packet-test prove`). This repo stays as the record of the standalone result leg; new work lands there.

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

## The packet test

`lie-detector` and [belong](https://github.com/Cchubro/belong) are one
line of work, the packet test: belong checks the code belongs in this
project, lie-detector checks the green check itself. Both seal their
verdict in a packet a reviewer re-runs instead of trusting.

## Install

One path, no clone:

```bash
uvx --from git+https://github.com/Cchubro/lie-detector lie-detector --help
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
command, `--kind KIND` to run only one detector (repeatable),
`--json` for a machine-readable report.

**3. Read the taxonomy.** `taxonomy` prints the five named ways a
green check can lie, each with the detector that catches it:

```bash
lie-detector taxonomy
```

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
test suite, 83 tests, verified right after it ran:

```
LIE REPORT
receipt: own-suite.receipt.json
command: python3 -m unittest discover -s tests -t tests
recorded: exit 0, unittest ran 83 tests
replayed: exit 0, ran 83 tests

nothing differs -- the green check holds, this time.
```

## The taxonomy — five ways a green check lies

Each kind below is a real detector in `lie_detector/detectors.py`,
not a label: `verify` runs all five, `verify --kind <kind>` runs one,
and `lie-detector taxonomy` prints the list. Each kind has its own
worked example from a real run, quoted verbatim. The example projects
live under `examples/`; each has its own README with the exact
commands to reproduce its report. Receipts are not shipped -- they
carry absolute local paths -- so issue your own and follow the steps.

### never-ran — The test that never ran

**What it is:** The verdict says green, but the runner's own numbers
say nothing ran -- zero tests, or a test file inside the command's
scope that contributed no test to the run. A suite can stay green
forever on tests it never collects.

**How the detector catches it:** It reads the recorded test counts:
exit 0 with 0 tests ran is a lie outright. With `-v` output it maps
every test id back to its file and flags any in-scope test file that
contributed nothing. Without test ids it says uncheckable and how to
fix it, rather than guessing.

**Worked example** — `examples/green-but-lying/`, the same run as the
worked example above:

```
LIE REPORT
receipt: examples/green-but-lying/receipt.json
command: python3 -m unittest discover -v -s examples/green-but-lying -t examples/green-but-lying
recorded: exit 0, unittest ran 2 tests
replayed: exit 0, ran 2 tests

verdict: LIES FOUND -- 1 lie(s)

  [NEVER-RAN] test file test_never_collected.py contributed no test to the run -- it was collected by nothing and its tests passed by never running.
```

### stale-input — The input that changed after the verdict

**What it is:** An input file's hash differs from the receipt, or an
input vanished. The verdict no longer refers to the code it ran on --
the green check is about yesterday's code, quoted as today's.

**How the detector catches it:** It re-hashes every file the receipt
hashed and compares, file by file. A changed hash or a missing file
is a lie; a root that no longer exists is uncheckable, never a pass.

**Worked example** — `examples/stale-input/`: issue the receipt,
then change `calc.py` (`return a + b` becomes `return a + b + 1`),
then `verify --no-replay`:

```
LIE REPORT
receipt: examples/stale-input/receipt.json
command: python3 -m unittest discover -v -s examples/stale-input -t examples/stale-input
recorded: exit 0, unittest ran 2 tests

verdict: LIES FOUND -- 1 lie(s)

  [STALE INPUT] input calc.py changed since the receipt was issued -- the green check no longer refers to the code it ran on.
```

### changed-config — The config that silently changed

**What it is:** A config file, the Python version, the Node version,
or a recorded environment variable differs from the receipt. The code
is untouched and the verdict still means something else, because
config changes what the verdict means.

**How the detector catches it:** Config is hashed separately from the
input tree and compared on its own line, along with the Python version,
the Node version (`node --version`, recorded since v0.3), and every
recorded environment variable. A config file that appeared or vanished
counts exactly like one that changed. Config files include
`package.json` and `package-lock.json` (since v0.3) alongside the
Python files.

**Worked example** — `examples/changed-config/`: issue the receipt
with `LIE_EXAMPLE_MODE=loose` recorded via `--env`, then verify with
the variable set to `strict` (`--no-replay`). No file changes at all:

```
LIE REPORT
receipt: examples/changed-config/receipt.json
command: python3 -m unittest discover -v -s examples/changed-config -t examples/changed-config
recorded: exit 0, unittest ran 2 tests

verdict: LIES FOUND -- 1 lie(s)

  [CHANGED CONFIG] environment variable LIE_EXAMPLE_MODE changed since the receipt: 'loose' then, 'strict' now.
```

### uncovered-file — The file the verdict never touched

**What it is:** A file exists under the root that the receipt never
hashed, or a coverage report shows a file at 0%. The verdict never
looked at it -- it cannot vouch for it, and the green check says
nothing about it.

**How the detector catches it:** It diffs the current tree against
the receipt's hashed inputs: any file present now but absent from the
receipt is a lie. Then it reads `coverage.xml` when the run produced
one: any file at 0% is a lie. No coverage file means no coverage
claims.

**Worked example** — `examples/uncovered-file/`: issue the receipt,
then add a new file, `helper.py`, to the same directory, then
`verify --no-replay`:

```
LIE REPORT
receipt: examples/uncovered-file/receipt.json
command: python3 -m unittest discover -v -s examples/uncovered-file -t examples/uncovered-file
recorded: exit 0, unittest ran 2 tests

verdict: LIES FOUND -- 1 lie(s)

  [UNCOVERED FILE] file helper.py exists now but the receipt never hashed it -- the verdict never touched this file.
```

### not-reproducible — The verdict that does not re-derive

**What it is:** Replaying the recorded command gives a different exit
code, a different test count, or different output. A verdict you
cannot re-derive is a rumor -- the run depended on something the
receipt never captured.

**How the detector catches it:** It runs the recorded command again
from the receipt and compares exit code, test count, and output with
the record, ignoring timing lines. Any difference is a lie. When the
stored output was truncated at the receipt's size cap, the comparison
uses the full-output SHA-256 hashes instead of a truncated prefix, so
a long run is not condemned for its own length. When the replay itself
cannot run, that is uncheckable, never a pass.

**Worked example** — `examples/not-reproducible/`: three tests, all
passing on the first run -- including one test that passes exactly
once and leaves a marker file behind. The replay finds the marker
and fails, with no input and no config changed:

```
LIE REPORT
receipt: examples/not-reproducible/receipt.json
command: python3 -m unittest discover -v -s examples/not-reproducible -t examples/not-reproducible
recorded: exit 0, unittest ran 3 tests
replayed: exit 1, ran 3 tests

verdict: LIES FOUND -- 2 lie(s)

  [NOT REPRODUCIBLE] replay exit code 1 differs from the receipt's 0 -- the verdict does not reproduce.
  [NOT REPRODUCIBLE] replay output differs from the receipt's output (after ignoring timing lines) -- the verdict does not reproduce byte for byte.
```

## What v0.3 catches

| Lie | What it means |
| --- | --- |
| `never-ran` | Exit 0, but zero tests ran — or a test file inside the command's scope contributed no test to the run. For a mocha run the progress reporter names no individual tests, so per-file never-ran is uncheckable and the report says so. |
| `stale-input` | An input file's hash differs from the receipt, or an input vanished. The verdict no longer refers to the code it ran on. |
| `changed-config` | A config file (`pyproject.toml`, `pytest.ini`, `setup.cfg`, `tox.ini`, `.coveragerc`, `setup.py`, `conftest.py`, `package.json`, `package-lock.json`), the Python version, the Node version, or a recorded environment variable changed since the receipt. |
| `uncovered-file` | A file exists that the receipt never hashed, or a coverage report shows a file at 0%. The verdict never touched it. |
| `not-reproducible` | Replaying the recorded command gives a different exit code, a different test count, or different output. Long outputs are compared by their full-output hashes, not by a truncated prefix. |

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
- **Replay ignores timing lines** (`Ran N tests in 0.012s`, mocha
  progress bars and their `(Ts)` durations), so a verdict is not
  condemned for taking 12ms one time and 15ms the next. It does not
  ignore anything else: a coverage number that moves between runs is
  a difference, and the report says so.
- **ANSI color is stripped before parsing.** A runner wrapped in `c8`
  arrives colorized; the counts are read from the plain text underneath.

## The first famous-repo run — ESLint (v0.3)

The first lie report against a real famous repo is in
[`lie-reports/eslint.json`](lie-reports/eslint.json): ESLint 10.16.0,
its own mocha step (`c8 -- mocha --forbid-only -R progress -t 10000
-c "tests/{bin,conf,lib,messages,tools}/**/*.js"`), 39,496 passing, 11
pending, 0 failing, exit 0, 3m42s. The replay ran the same: 39,496
passing, 0 failing, exit 0. The verdict is **LIES FOUND — 1 lie**:
the c8 coverage summary's Branches line reads `17109/17396` in the
receipt and `17108/17395` in the replay — same percentage (98.35%),
one branch of difference. The suite reproduces; the check as a whole
does not re-derive byte for byte, because c8's branch accounting
wobbles by one branch run to run. That is the finding, stated at its
real size: a small non-reproduction, honestly reported, not hidden
behind a tolerance.

Four more runs follow, one repo a week, under the same procedure
(`RUN-PROCEDURE.md` in the build log, not shipped). The run procedure,
the pick rationale, and the audit record live in the build log for
this run.

## What v0.3 does not do (yet)

- **Runs 2–5 — the famous-repo runs continue.** One repo a week, lie
  report published. The project feeds its own successor list: running
  the detector against famous repos is itself a candidate generator.
- **Per-file never-ran for mocha.** The progress reporter names no
  tests; the JSON reporter would, but its output exceeds the receipt's
  stored-output cap. Until that tension is resolved, the detector
  says uncheckable instead of guessing.
- **c8 coverage.** The uncovered-file leg reads only root
  `coverage.xml`; c8 writes `coverage/coverage-final.json`. Teaching
  the detector to read c8's JSON would make uncovered-file stronger
  on JS repos.

## The receipt

A receipt is one JSON file: the command, the working directory, start
and end times, exit code, stdout/stderr (with hashes), the Python
version and platform, a SHA-256 hash of every input file, the config
hashes, the recorded environment variables, the parsed test counts,
and the coverage report when one exists. If the receipt cannot
re-derive the verdict, the verdict is a rumor.

## License

MIT. See [LICENSE](LICENSE).
