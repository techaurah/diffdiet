#!/usr/bin/env python3
"""DiffDiet: a small receipt for AI-written diffs.

Ponytail-style skills prompt an agent to write less code. DiffDiet checks the
result afterwards: it reads a unified diff and reports bloat signals a
reviewer can verify in seconds. Standard library only, no network, and
secret-like lines are counted, never printed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field

MANIFESTS = {
    "package.json", "pyproject.toml", "requirements.txt", "Cargo.toml",
    "go.mod", "Gemfile", "composer.json", "pom.xml", "build.gradle",
}
SECRET_RE = re.compile(
    r"(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\bAKIA[0-9A-Z]{16}\b",
    re.IGNORECASE,
)
ABSTRACTION_RE = re.compile(
    r"^\s*(class|interface|abstract\s+class|trait|protocol)\s+\w+"
    r"|\b(Factory|Manager|Handler|Provider|Registry|Adapter)\b\s*[(=:]"
)
TODO_RE = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")


@dataclass
class Report:
    files: int = 0
    new_files: int = 0
    binary_files: int = 0
    added: int = 0
    removed: int = 0
    test_added: int = 0
    manifests_touched: list = field(default_factory=list)
    todos_added: int = 0
    secret_like: int = 0
    abstractions: int = 0
    long_lines: int = 0
    duplicated_added: int = 0

    @property
    def score(self) -> int:
        """0 is lean, 100 is bloated. Deterministic and explainable."""
        points = 0
        points += min(30, self.added // 20)
        points += min(15, self.new_files * 5)
        points += min(15, len(self.manifests_touched) * 8)
        points += min(10, self.abstractions * 3)
        points += min(10, self.todos_added * 2)
        points += min(10, self.duplicated_added)
        points += min(5, self.long_lines)
        if self.added >= 50 and self.test_added == 0:
            points += 15
        if self.secret_like:
            points += 25
        return min(100, points)

    @property
    def grade(self) -> str:
        s = self.score
        return "A" if s < 15 else "B" if s < 30 else "C" if s < 50 else "D" if s < 70 else "F"

    def findings(self) -> list:
        out = []
        if self.secret_like:
            out.append(f"{self.secret_like} secret-like line(s) added. Rotate and remove before merge.")
        if self.added >= 50 and self.test_added == 0:
            out.append(f"{self.added} lines added with no test lines. Risky logic needs one small test.")
        if self.manifests_touched:
            out.append("Dependency manifest touched: " + ", ".join(self.manifests_touched)
                       + ". Check the standard library or an installed package first.")
        if self.new_files >= 3:
            out.append(f"{self.new_files} new files. Check whether an existing file was the right home.")
        if self.abstractions >= 3:
            out.append(f"{self.abstractions} new abstraction(s). One caller does not need a framework.")
        if self.todos_added:
            out.append(f"{self.todos_added} TODO/FIXME marker(s) added. Date them or do them now.")
        if self.duplicated_added >= 5:
            out.append(f"{self.duplicated_added} duplicated added line(s). Extract or reuse instead.")
        if not out:
            out.append("Lean diff. Nothing here needs a second look.")
        return out

    def as_dict(self) -> dict:
        data = {k: getattr(self, k) for k in (
            "files", "new_files", "binary_files", "added", "removed",
            "test_added", "manifests_touched", "todos_added", "secret_like",
            "abstractions", "long_lines", "duplicated_added")}
        data.update(score=self.score, grade=self.grade, findings=self.findings())
        return data


def is_test_path(path: str) -> bool:
    parts = path.replace("\\", "/").lower().split("/")
    name = parts[-1]
    return ("tests" in parts or "test" in parts or name.startswith("test_")
            or name.endswith(("_test.py", ".test.ts", ".test.js", "_spec.rb")))


def analyze(diff: str) -> Report:
    report = Report()
    current = ""
    added_lines = []
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            report.files += 1
            match = re.search(r" b/(.+)$", line)
            current = match.group(1) if match else ""
            base = current.rsplit("/", 1)[-1]
            if base in MANIFESTS and current not in report.manifests_touched:
                report.manifests_touched.append(current)
        elif line.startswith("new file mode"):
            report.new_files += 1
        elif line.startswith("Binary files"):
            report.binary_files += 1
        elif line.startswith("+") and not line.startswith("+++"):
            content = line[1:]
            report.added += 1
            added_lines.append(content.strip())
            if is_test_path(current):
                report.test_added += 1
            if TODO_RE.search(content):
                report.todos_added += 1
            if SECRET_RE.search(content):
                report.secret_like += 1
            if ABSTRACTION_RE.search(content):
                report.abstractions += 1
            if len(content) > 120:
                report.long_lines += 1
        elif line.startswith("-") and not line.startswith("---"):
            report.removed += 1
    counts = Counter(line for line in added_lines if len(line) >= 20)
    report.duplicated_added = sum(n - 1 for n in counts.values() if n > 1)
    return report


def render(report: Report, lang: str = "en") -> str:
    if lang == "ur-roman":
        head = (f"DiffDiet grade {report.grade} (score {report.score}/100): "
                f"{report.files} file(s), +{report.added}/-{report.removed} lines, "
                f"test lines +{report.test_added}.")
        tail = "Pehle chhota aur mehfooz change, phir bara dawa."
    else:
        head = (f"DiffDiet grade {report.grade} (score {report.score}/100): "
                f"{report.files} file(s), +{report.added}/-{report.removed} lines, "
                f"test lines +{report.test_added}.")
        tail = "Small safe change first, big claim second."
    lines = [head] + [f"- {item}" for item in report.findings()] + [tail]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Score a unified diff for bloat.")
    parser.add_argument("path", nargs="?", help="Diff file, or omit to read stdin.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text.")
    parser.add_argument("--lang", choices=["en", "ur-roman"], default="en")
    parser.add_argument("--fail-over", type=int, default=None,
                        help="Exit 1 when the score is above this value.")
    args = parser.parse_args(argv)
    text = open(args.path, encoding="utf-8", errors="replace").read() if args.path else sys.stdin.read()
    report = analyze(text)
    print(json.dumps(report.as_dict(), indent=2) if args.json else render(report, args.lang))
    if args.fail_over is not None and report.score > args.fail_over:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
