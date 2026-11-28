# uncovered-file

A small project whose green check never looks at a file that ships
right next to it.

`calc.py` and `test_calc.py` are ordinary and honest: two real tests,
they run, they pass. The lie is arrival. Issue the receipt, then add
a new file, `helper.py`, to the same directory -- the verdict never
hashed it, never ran it, never looked at it, but it ships in the same
directory the green check claims to cover.

Reproduce it (from the repo root):

```bash
python3 -m lie_detector run --receipt examples/uncovered-file/receipt.json \
  --root examples/uncovered-file -- \
  python3 -m unittest discover -v -s examples/uncovered-file -t examples/uncovered-file
# Now add helper.py to examples/uncovered-file/:
#     def greet(name):
#         return f"hello, {name}"
python3 -m lie_detector verify --receipt examples/uncovered-file/receipt.json --no-replay
```

`--no-replay` matters here: the point is the file the receipt never
hashed, not what a replay would do. The report names the file that
arrived. The receipt is not pushed with the repo -- it carries
absolute local paths -- so issue your own and add the file.
