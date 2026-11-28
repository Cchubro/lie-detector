# Changelog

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
