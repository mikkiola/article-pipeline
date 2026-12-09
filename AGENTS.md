# AGENTS.md

Instructions for coding agents working in this repository. Humans: read [README.md](README.md). Claude Code also reads [CLAUDE.md](CLAUDE.md), which holds the binding project rules.

## What this repository is

Python components of an evidence-grounded publishing pipeline (claim extraction, evidence, strategy layer, author, LinkedIn publisher, registry). It is product code only. Credentials, scheduled runs and live registry data belong to a private runtime repository and must never be added here.

## Find your way

| Need | Read |
|---|---|
| Component status | `docs/ARCHITECTURE.md` (table; check its date) |
| Why a design is the way it is | `docs/adr/` |
| Project rules | `docs/CONSTITUTION.md`, `CLAUDE.md` |
| Current work | `CURRENT_MISSION.md`, `SPEC.md` |

## Set up

```bash
./bootstrap.sh   # installs the pinned ToolTempest files and the git hooks; needs network and access to the repository named in .tooltempest.lock
```

Without it the git hooks block commits and pushes. If the command fails, report the error and stop; do not edit `.tooltempest.lock`.

## Check your change

```bash
python3 -m pytest strategy_layer -q
python3 -m pytest author -q
python3 -m pytest linkedin_publisher publication_registry -q
```

Requires Python 3.14 (`pyproject.toml`). All external API calls in these tests are mocked.

## Rules for changes

- Do not push. Do not call LinkedIn, Anthropic, Linkup or Google APIs: those calls cost money or publish under a real account.
- Do not add secrets, personal data, absolute home paths or e-mail addresses; the pre-push hook scans for secrets and local paths.
- Do not import across the strategy-layer boundary in `pyproject.toml` (import-linter contract).
- Do not describe `quality_gate/`, `platform_adapter/` or `experiment_log/` as working: they are empty placeholders.
- Do not edit installed ToolTempest files (`scripts/tooling.py`, `scripts/docops.py`, `docs/tooltempest/`); they are gitignored and come from the pinned commit.
- A decision change needs an ADR; one decision per ADR, one to two pages.

## Known gaps

- `docs/ARCHITECTURE.md` lags the code (for example `habr_draft/` is not listed). Verify against the code before quoting it.
- Tests were not run in the session that wrote this file; treat counts as unverified until you run them.
- No license file yet.
