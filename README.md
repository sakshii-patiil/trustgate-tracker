# Tracker

Tracker is our own issue and test-management tracker, Jira-style but more advanced: AI triage, duplicate detection, and test case linking. Team 1 will later log TrustGate bugs here, so we use our own product.

**Status:** spec approved by the CTO (see [REQUIREMENTS.md](REQUIREMENTS.md)). TR-1 (project skeleton, CLI, configuration and CI) is in place; later stories build on it.

**Stack:** Python 3.11+, FastAPI, SQLAlchemy 2 + Alembic, SQLite by default (PostgreSQL via `TRACKER_DATABASE_URL`), Typer CLI, pytest, ruff.

## Quickstart

```bash
git clone <this repo> && cd trustgate-tracker
python -m venv .venv
# Linux/macOS: source .venv/bin/activate    Windows: .venv\Scripts\activate
pip install -e ".[dev]"

tracker --help        # list commands
tracker init          # create ./tracker.db and apply migrations (safe to rerun)
tracker serve         # http://127.0.0.1:8000
curl http://127.0.0.1:8000/healthz
# {"status":"ok","version":"0.1.0","ai_provider":"mock"}
```

## Commands

| Command | What it does |
|---|---|
| `tracker init` | Creates the database at `TRACKER_DATABASE_URL` and applies all Alembic migrations. Idempotent: rerunning keeps existing data. |
| `tracker serve [--host 127.0.0.1] [--port 8000]` | Runs the web app and API. Refuses to start in production without a proper `TRACKER_SECRET_KEY`. |
| `tracker demo` | Not implemented yet (TR-21). Exits with code 2. |
| `tracker user ...` | Not implemented yet (TR-2). Exits with code 2. |
| `tracker token ...` | Not implemented yet (TR-2). Exits with code 2. |
| `tracker --version` | Prints the version. |

Every command has `--help`.

### Endpoints

| Method and path | Response |
|---|---|
| `GET /healthz` | `200 {"status": "ok", "version": "<semver>", "ai_provider": "mock" or "claude"}` |
| `GET /docs`, `GET /openapi.json` | Interactive API docs and OpenAPI document (FastAPI defaults; fully specified in TR-3). |

## Configuration

All configuration comes from environment variables. [`.env.example`](.env.example) documents every variable; copy it to `.env` (gitignored) or export the variables in your shell. Tracker does not load `.env` itself; use your shell or a tool such as `direnv`.

| Variable | Default | Purpose |
|---|---|---|
| `TRACKER_ENV` | `development` | `production` turns on the startup safety checks. |
| `TRACKER_DATABASE_URL` | `sqlite:///./tracker.db` | SQLAlchemy database URL. |
| `TRACKER_SECRET_KEY` | dev default `dev-insecure-secret-key-change-me` | Session signing secret. Must be set to a unique value when `TRACKER_ENV=production`, or `tracker serve` exits with code 1 and names the variable. |
| `ANTHROPIC_API_KEY` | unset | When set, the AI provider is `claude`; otherwise the offline, deterministic `mock` provider is used. Tests and CI never need it. |

## Development

```bash
ruff check .
ruff format --check .
pytest                                      # includes coverage, fails under 85%
python scripts/secret_scan.py               # scan tracked files for key-shaped strings
python scripts/check_ac_coverage.py TR-1    # every AC ID of the story has a test
pip-audit --skip-editable                   # dependency audit
```

Tests are named and marked with the acceptance criterion they cover, for example `test_tr1_ac2_init_idempotent_without_data_loss` with `@pytest.mark.ac("TR-1.AC2")`. Run one AC's tests with `pytest -k tr1_ac2`.

### Database migrations

The migrations ship inside the package at `src/tracker/migrations`, and `tracker init` applies them. To create a new migration, edit `src/tracker/models.py` and then run:

```bash
TRACKER_DATABASE_URL=sqlite:///./tracker.db alembic revision --autogenerate -m "describe change"
```

Schema changes go only through migrations.

### Project layout

```
src/tracker/
  cli.py           Typer CLI (entry point `tracker`)
  app.py           FastAPI app factory (/healthz)
  config.py        settings from environment variables and the production guard
  db.py            engine and migration runner
  models.py        SQLAlchemy models
  migrations/      Alembic environment and versions
scripts/           secret scan and AC coverage check used by CI
tests/             pytest suite, one file per area, named by AC ID
```

### CI

`.github/workflows/ci.yml` runs on every push to `main` and every pull request. It checks the team scaffold, installs `.[dev]` on Python 3.11, then runs the secret scans (the script plus gitleaks over full history), `ruff check`, `ruff format --check`, `pytest` with coverage (at least 85%), the AC coverage check, a CLI smoke test and `pip-audit`. Any failing step fails the build. No repository secrets are needed.

## How this repo is built

This repo is built by a small team of Claude Code agents (see [CLAUDE.md](CLAUDE.md)):

- `.claude/agents/pm.md` writes the spec.
- `.claude/agents/developer.md` builds one story per PR.
- `.claude/agents/tester.md` verifies each acceptance criterion with evidence.

The CTO approves the spec and merges every PR.

## License

[MIT](LICENSE)
