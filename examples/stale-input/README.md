# stale-input

A small project whose green check goes stale the moment the code moves.

`calc.py` and `test_calc.py` are ordinary and honest: two real tests,
they run, they pass. The lie is time. Issue the receipt, then change
one line of `calc.py` -- the verdict on the receipt still says green,
but it is green about the code as it was, not the code as it is.

Reproduce it (from the repo root):

```bash
python3 -m lie_detector run --receipt examples/stale-input/receipt.json \
  --root examples/stale-input -- \
  python3 -m unittest discover -v -s examples/stale-input -t examples/stale-input
# Now change calc.py: return a + b + 1 instead of a + b.
python3 -m lie_detector verify --receipt examples/stale-input/receipt.json --no-replay
```

`--no-replay` matters here: the point is the input hash, not what a
replay would do. The report names the file that changed. The receipt
is not pushed with the repo -- it carries absolute local paths -- so
issue your own and watch it go stale.
