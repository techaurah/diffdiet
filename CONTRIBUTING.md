# Contributing

Keep changes small and tested. One issue per pull request, with the test
command and its real output in the description.

Run before submitting:

```bash
python -m unittest -v
```

New signals need a fixture in test_diffdiet.py that proves the count, and a
finding line a reviewer can act on. Never print secret values, only counts.
