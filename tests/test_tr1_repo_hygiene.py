"""TR-1.AC5 (env docs, .gitignore, secret scan) and TR-1.AC6 (CI workflow)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tracker.config import SUPPORTED_ENV_VARS


def _env_example_keys(repo_root: Path) -> set[str]:
    text = (repo_root / ".env.example").read_text(encoding="utf-8")
    return set(re.findall(r"^([A-Z][A-Z0-9_]*)=", text, re.MULTILINE))


# --- TR-1.AC5 --------------------------------------------------------------


@pytest.mark.ac("TR-1.AC5")
def test_tr1_ac5_env_example_documents_every_supported_var(repo_root: Path) -> None:
    assert _env_example_keys(repo_root) == set(SUPPORTED_ENV_VARS)


@pytest.mark.ac("TR-1.AC5")
def test_tr1_ac5_env_example_has_no_values_for_secrets(repo_root: Path) -> None:
    text = (repo_root / ".env.example").read_text(encoding="utf-8")
    for name in ("TRACKER_SECRET_KEY", "ANTHROPIC_API_KEY"):
        assert re.search(rf"^{name}=\s*$", text, re.MULTILINE), f"{name} must be empty"


@pytest.mark.ac("TR-1.AC5")
def test_tr1_ac5_dotenv_is_gitignored_and_example_is_not(repo_root: Path) -> None:
    lines = (repo_root / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in lines
    assert "!.env.example" in lines


@pytest.mark.ac("TR-1.AC5")
def test_tr1_ac5_secret_scan_passes_on_repo(repo_root: Path, monkeypatch) -> None:
    import secret_scan

    monkeypatch.chdir(repo_root)
    assert secret_scan.main([]) == 0


@pytest.mark.ac("TR-1.AC5")
def test_tr1_ac5_secret_scan_detects_fake_keys(tmp_path: Path) -> None:
    import secret_scan

    # Built at runtime so this test file itself never contains a key-shaped string.
    fake_keys = [
        "sk-ant-" + "api03-" + "x" * 40,
        "AKIA" + "ABCDEFGHIJKLMNOP",
        "ghp_" + "a" * 36,
        "-----BEGIN " + "PRIVATE KEY-----",
        "trk_" + "b" * 43,
    ]
    for i, key in enumerate(fake_keys):
        leaked = tmp_path / f"leak{i}.txt"
        leaked.write_text(f"KEY={key}\n", encoding="utf-8")
        assert secret_scan.main([str(leaked)]) == 1, key

    clean = tmp_path / "clean.txt"
    clean.write_text("ANTHROPIC_API_KEY=\n", encoding="utf-8")
    assert secret_scan.main([str(clean)]) == 0


# --- TR-1.AC6 --------------------------------------------------------------


@pytest.fixture
def ci_workflow(repo_root: Path) -> str:
    return (repo_root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


@pytest.mark.ac("TR-1.AC6")
def test_tr1_ac6_ci_runs_on_push_to_main_and_pull_requests(ci_workflow: str) -> None:
    assert re.search(r"push:\s*\n\s*branches:\s*\[main\]", ci_workflow)
    assert "pull_request:" in ci_workflow


@pytest.mark.ac("TR-1.AC6")
def test_tr1_ac6_ci_runs_lint_format_tests_and_secret_scan(ci_workflow: str) -> None:
    for step in (
        'python-version: "3.11"',
        'pip install -e ".[dev]"',
        "ruff check .",
        "ruff format --check .",
        "pytest",
        "--cov-fail-under=85",
        "secret_scan.py",
        "gitleaks",
        "check_ac_coverage.py TR-1",
    ):
        assert step in ci_workflow, step


@pytest.mark.ac("TR-1.AC6")
def test_tr1_ac6_ci_needs_no_configured_secrets(ci_workflow: str) -> None:
    # Only the automatic GITHUB_TOKEN may be referenced; no repo secrets are required.
    referenced = set(re.findall(r"secrets\.([A-Za-z0-9_]+)", ci_workflow))
    assert referenced <= {"GITHUB_TOKEN"}
    assert "continue-on-error: true" not in ci_workflow


@pytest.mark.ac("TR-1.AC6")
def test_tr1_ac6_ac_coverage_checker(repo_root: Path) -> None:
    import check_ac_coverage

    reqs = "- TR-9.AC1: x\n- TR-9.AC2: y\n"
    assert check_ac_coverage.missing_ids(["TR-9"], reqs, "test_tr9_ac1 TR-9.AC2") == []
    assert check_ac_coverage.missing_ids(["TR-9"], reqs, "test_tr9_ac1") == ["TR-9.AC2"]
    assert check_ac_coverage.main(["TR-1"]) == 0
    assert check_ac_coverage.main([]) == 2
