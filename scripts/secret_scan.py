"""Minimal secret scanner for tracked files (complements gitleaks in CI).

Usage: python scripts/secret_scan.py [PATH ...]
With no arguments, scans every file tracked by git. Exits 1 if anything looks like a real key.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PATTERNS: dict[str, re.Pattern[str]] = {
    "Anthropic API key": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "OpenAI-style API key": re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}"),
    "AWS access key id": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b"),
    "GitHub fine-grained token": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    "Private key block": re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    "Tracker API token": re.compile(r"\btrk_[A-Za-z0-9_\-]{40,}\b"),
}

SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".db"}


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True, text=True)
    return [Path(p) for p in out.stdout.split("\0") if p]


def scan_text(text: str) -> list[tuple[int, str]]:
    findings: list[tuple[int, str]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for name, pattern in PATTERNS.items():
            if pattern.search(line):
                findings.append((lineno, name))
    return findings


def scan_paths(paths: list[Path]) -> list[str]:
    problems: list[str] = []
    for path in paths:
        if path.suffix.lower() in SKIP_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for lineno, name in scan_text(text):
            problems.append(f"{path}:{lineno}: possible {name}")
    return problems


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] if argv else tracked_files()
    problems = scan_paths(paths)
    for problem in problems:
        print(problem)
    if problems:
        print(f"Secret scan failed: {len(problems)} finding(s).")
        return 1
    print(f"Secret scan OK: {len(paths)} file(s) checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
