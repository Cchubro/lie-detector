# green-but-lying

A small project whose test suite is green and lying.

`test_calc.py` has two real tests. They run, they pass. `test_never_collected.py`
looks like a test file, sits in the same directory, and contributes zero tests:
its methods are named `check_*`, not `test_*`, so unittest discovery never
collects them. One of them asserts something false, and the suite stays green
anyway.

Run the detector on it:

```bash
python3 -m lie_detector run --receipt receipt.json --root . -- python3 -m unittest discover -v
python3 -m lie_detector verify --receipt receipt.json
```

The lie report names the file that never ran. That is the whole product:
not a receipt format, but the adversarial report.
