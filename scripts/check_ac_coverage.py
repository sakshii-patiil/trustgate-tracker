"""Report acceptance criteria with no test (NFR-3).

Usage: python scripts/check_ac_coverage.py TR-1 [TR-2 ...]
Reads the AC IDs of the given stories from REQUIREMENTS.md and checks that each ID
(e.g. "TR-1.AC2") or its test-name form (e.g. "tr1_ac2") appears somewhere under tests/.
Exits 1 if any AC ID is missing. Add a story here (in CI) once it is merged.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ac_ids(requirements: str, story: str) -> list[str]:
    pattern = re.compile(rf"^- ({re.escape(story)}\.AC\d+):", re.MULTILINE)
    return pattern.findall(requirements)


def test_name_form(ac_id: str) -> str:
    story, ac = ac_id.split(".")
    return f"{story.replace('-', '').lower()}_{ac.lower()}"


def missing_ids(stories: list[str], requirements: str, tests_text: str) -> list[str]:
    missing: list[str] = []
    for story in stories:
        ids = ac_ids(requirements, story)
        if not ids:
            missing.append(f"{story} (no AC IDs found in REQUIREMENTS.md)")
        for ac_id in ids:
            if ac_id not in tests_text and test_name_form(ac_id) not in tests_text:
                missing.append(ac_id)
    return missing


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: check_ac_coverage.py TR-<n> [TR-<n> ...]")
        return 2
    requirements = (ROOT / "REQUIREMENTS.md").read_text(encoding="utf-8")
    tests_text = "\n".join(
        p.read_text(encoding="utf-8") for p in sorted((ROOT / "tests").rglob("*.py"))
    )
    missing = missing_ids(argv, requirements, tests_text)
    if missing:
        print("AC IDs with no test:")
        for item in missing:
            print(f"  {item}")
        return 1
    print(f"Every AC ID of {', '.join(argv)} is referenced by a test.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
