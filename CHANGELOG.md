# Changelog

## v0.3.0 — 2026-12-06

- First famous-repo run: ESLint 10.16.0, its own mocha step, 39,496
  passing, 11 pending, 0 failing, exit 0. The lie report is
  `lie-reports/eslint.json`: verdict LIES FOUND, 1 lie — the c8
  coverage summary's Branches line reads `17109/17396` in the receipt
  and `17108/17395` in the replay (same 98.35%). The suite reproduces;
  the check as a whole does not re-derive byte for byte, because c8's
  branch accounting wobbles by one branch run to run.
- Mocha support: `parse_test_output` now reads the progress reporter's
  `N passing / N failing / N pending` summary (`parser: "mocha"`,
  `ran = passing + failing`, `pending` recorded separately), and the
  progress bars and their `(Ts)` durations normalize away — counts
  are compared numerically, so dropping them loses no signal. The
  progress reporter names no individual tests, so per-file never-ran
  is uncheckable for a mocha run and the report says so.
- Node version is config: the receipt records `node --version` and a
  change to it is a changed-config lie, the way the Python version
  already was. `package.json` and `package-lock.json` join the config
  files. Receipts older than v0.3 carry no `node` key; that absence
  is not a change.
- ANSI color is stripped before parsing and normalizing: a mocha run
  wrapped in `c8` arrives colorized, and the first real run's receipt
  parsed as `unknown` until the codes were stripped. The bar volatile
  pattern is now the post-strip bare form.
- Truncated-output comparison uses the full-output SHA-256 hashes the
  receipt already stores when either stored stream was truncated, so
  a long run is not condemned for its own length. A truncated receipt
  with no hashes to compare is uncheckable, never a pass.
- Tests: 83 tests (66 from v0.2, all still green with no changes, +
  17 new: node/config/truncation probes, mocha parse/normalize
  probes, colorized-output probes — each written before its fix and
  run red first). The version-pin test now pins 0.3.0.
- Repeatable run procedure for the next four runs:
  `RUN-PROCEDURE.md` in the build log (not shipped in the repo).

## v0.2.0 — 2026-11-28

- The lie taxonomy: each of the five lie kinds is now its own
  detector in `lie_detector/detectors.py` -- `never-ran`,
  `stale-input`, `changed-config`, `uncovered-file`,
  `not-reproducible` -- with a registry and a taxonomy table the
  README and the CLI both render from, so the docs cannot drift from
  the detectors. `verify.py` is orchestration only: one snapshot,
  one replay, then the detectors in turn.
- `lie-detector taxonomy` subcommand: prints the five kinds, what
  each one is, and how its detector catches it.
- `verify --kind KIND` (repeatable): run only that detector. The
  replay runs only when `not-reproducible` is in scope.
- One worked example per kind, each from a real run, quoted verbatim
  in the README taxonomy section: `examples/green-but-lying/`
  (never-ran), `examples/stale-input/`, `examples/changed-config/`,
  `examples/uncovered-file/`, `examples/not-reproducible/`. Each
  example ships its own README with the exact commands to reproduce
  its report. Receipts are not shipped -- they carry absolute local
  paths.
- Tests: 66 tests (38 from v0.1, all still green with no changes, +
  28 new: direct unit tests per detector plus CLI tests for
  `taxonomy` and `verify --kind`).

## v0.1.0 — 2026-11-28

- First release: `run` wraps one command and writes one receipt
  (command, cwd, exit code, stdout/stderr + hashes, Python
  version/platform, SHA-256 of every input file, config hashes,
  recorded env vars, parsed test counts, coverage.xml when present);
  `verify` replays the run from the receipt and prints one lie
  report. Exit 0 holds, 1 lies found, 2 receipt unreadable.
- Five lie kinds detected: never-ran (zero tests, or a test file
  that contributed nothing), stale-input (hash changed or file
  vanished), changed-config (config file, Python version, or env var
  changed), uncovered-file (file never hashed, or coverage at 0%),
  not-reproducible (replay exit code, test count, or output differs).
- Anything uncheckable is listed as "could not check" with the
  reason -- never silently passed or failed.
- First real lie report: `examples/green-but-lying/` -- a green
  suite (2 tests, exit 0) with a test file that never ran.
- 38 tests, all passing, stdlib unittest only, no dependencies.
