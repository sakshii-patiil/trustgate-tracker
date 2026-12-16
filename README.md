# Tracker

Tracker is our own issue and test-management tracker, Jira-style but more advanced: AI triage, duplicate detection, and test case linking. Team 1 will later log TrustGate bugs here, so we use our own product.

**Status:** spec phase. See [REQUIREMENTS.md](REQUIREMENTS.md). No product code until the CTO approves the spec.

## How this repo is built

This repo is built by a small team of Claude Code agents (see [CLAUDE.md](CLAUDE.md)):

- `.claude/agents/pm.md` writes the spec.
- `.claude/agents/developer.md` builds one story per PR.
- `.claude/agents/tester.md` verifies each acceptance criterion with evidence.

The CTO approves the spec and merges every PR.
