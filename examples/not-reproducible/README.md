# not-reproducible

A small project whose green check cannot be re-derived.

`test_calc.py` has two real tests; `test_marker.py` has one test that
passes exactly once. The first run passes all three and leaves a
marker file, `.first-run-done`, behind. The replay -- the same
command, the same code, the same receipt -- finds the marker and
fails. No input changed, no config changed, every test file
contributed. The run depended on state the receipt never captured:
whether it had run before.

Reproduce it (from the repo root):

```bash
python3 -m lie_detector run --receipt examples/not-reproducible/receipt.json \
  --root examples/not-reproducible -- \
  python3 -m unittest discover -v -s examples/not-reproducible -t examples/not-reproducible
python3 -m lie_detector verify --receipt examples/not-reproducible/receipt.json
```

The report carries two lines, both the same kind: the replay's exit
code differs, and its output differs. That is the verdict failing to
re-derive, twice over.

One warning: run the `run` command only once per marker. If you run
it again while `.first-run-done` still exists, the wrapped suite
fails on the spot -- that is the example working, not breaking.
Delete the marker first if you want a fresh first run. The receipt
is not pushed with the repo -- it carries absolute local paths -- so
issue your own and watch the replay fail.
