# DiffDiet

A small receipt for AI-written diffs, by TechAura.

Skills like Ponytail prompt a coding agent to write less code. DiffDiet checks
the result afterwards. It reads a unified diff and reports the bloat signals a
reviewer can verify in seconds: lines added with no tests, new dependency
manifests, new files, fresh abstractions, TODO markers, duplicated lines, and
secret-like lines. Secret values are counted, never printed.

Standard library only. No network. Works on Windows, Linux and macOS with
Python 3.10 or newer.

## Use

```bash
git diff | python diffdiet.py
git diff main...HEAD | python diffdiet.py --json
git diff | python diffdiet.py --lang ur-roman
git diff | python diffdiet.py --fail-over 50
```

Example output:

```text
DiffDiet grade C (score 41/100): 3 file(s), +180/-12 lines, test lines +0.
- 180 lines added with no test lines. Risky logic needs one small test.
- Dependency manifest touched: package.json. Check the standard library or an installed package first.
Small safe change first, big claim second.
```

## Score

0 is lean, 100 is bloated. The score is deterministic and explainable, not a
model judgement. Every point comes from a counted signal in the diff, and the
findings list names the signal so a human can disagree with evidence.

## Why

Small teams merge agent-written code fast. A prompt can ask for less code, but
only a receipt proves the diff stayed small, tested and free of secrets.
DiffDiet is that receipt, small enough to run in CI on every pull request.

Roman Urdu summary is built in, because plenty of good developers review code
in Roman Urdu every day and tooling rarely meets them there.

## Tests

```bash
python -m unittest -v
```

## Licence

MIT. See LICENSE.

Inspired by the minimal-code direction of DietrichGebert/ponytail (MIT).
DiffDiet is original TechAura code and is not affiliated with that project.
