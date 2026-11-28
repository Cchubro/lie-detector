# changed-config

A small project whose green check runs under different config the
moment an environment variable moves.

`calc.py` and `test_calc.py` are ordinary and honest: two real tests,
they run, they pass. No file changes at all in this example -- the lie
is a single environment variable, `LIE_EXAMPLE_MODE`, recorded in the
receipt as `loose` and flipped to `strict` before verification. The
code is untouched and the verdict still means something else, because
config changes what the verdict means.

Reproduce it (from the repo root):

```bash
LIE_EXAMPLE_MODE=loose python3 -m lie_detector run \
  --receipt examples/changed-config/receipt.json \
  --root examples/changed-config --env LIE_EXAMPLE_MODE -- \
  python3 -m unittest discover -v -s examples/changed-config -t examples/changed-config
LIE_EXAMPLE_MODE=strict python3 -m lie_detector verify \
  --receipt examples/changed-config/receipt.json --no-replay
```

`--no-replay` matters here: the point is the recorded config, not
what a replay would do. The report names the variable that changed.
The receipt is not pushed with the repo -- it carries absolute local
paths -- so issue your own and flip the variable.
