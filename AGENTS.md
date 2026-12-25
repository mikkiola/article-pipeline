# AGENTS.md

Instructions for coding agents working in this repository. Humans: read [README.md](README.md). Claude Code also reads [CLAUDE.md](CLAUDE.md), which routes to the binding project rules (`docs/CONSTITUTION.md`, `docs/tooltempest/universal-rules.md`).

## What this repository is

Python components of an evidence-grounded publishing pipeline (claim extraction, evidence, strategy layer, author, LinkedIn publisher, registry, delivery to other channels). It is product code only. Credentials, scheduled runs and live registry data belong to a private runtime repository and must never be added here.

## Find your way

| Need | Read |
|---|---|
| Component status | `docs/ARCHITECTURE.md` (table; check its date) |
| Why a design is the way it is | `docs/adr/` |
| Project rules | `docs/CONSTITUTION.md`, `CLAUDE.md` |
| Current work | `CURRENT_MISSION.md`, `SPEC.md` |

## Set up

```bash
./bootstrap.sh   # installs the pinned ToolTempest files and the git hooks; needs network; the repository named in .tooltempest.lock (ToolTempest) was publicly readable without sign-in on 2026-12-09
```

Hooks are installed only when you run the setup. Once installed, they block commits and pushes while the ToolTempest files are missing. If the command fails, report the error and stop; do not edit `.tooltempest.lock`.

## Check your change

```bash
python3 -m pytest strategy_layer -q
python3 -m pytest author -q
python3 -m pytest linkedin_publisher publication_registry -q
python3 -m pytest cross_post -q
```

Requires Python 3.14 (`pyproject.toml`). All external API calls in these tests are mocked.

## Rules for changes

- Do not push without the Owner's permission. Ask the Owner before any operation that can bill money or publish under a real account, such as a live call to the LinkedIn, Anthropic, Linkup or Google APIs (WR-20 in [universal rules](docs/tooltempest/universal-rules.md)). Do not run a production entry point or call a live service to verify an instruction-only change (WR-16 in the same file). The tests mock these calls.
- Do not add secrets, personal data, absolute home paths or e-mail addresses; the pre-push hook scans the pushed commits for secrets, and `docs/adr/0038-local-fs-path-detection-gate.md` defines a local-path gate.
- Do not import across the strategy-layer boundary in `pyproject.toml` (import-linter contract).
- Do not describe `quality_gate/`, `platform_adapter/` or `experiment_log/` as working: they are empty placeholders.
- Do not edit installed ToolTempest files (`scripts/tooling.py`, `scripts/docops.py`, `docs/tooltempest/`); they are gitignored and come from the pinned commit.
- A decision change needs an ADR; one decision per ADR; keep it short (the rule says one to two pages as a guideline).

## Known gaps

- `docs/ARCHITECTURE.md` lags the code (for example `habr_draft/` is not listed). Verify against the code before quoting it.
- Tests were not run in the session that wrote this file; treat counts as unverified until you run them.
- Strategy layer has only a Collector adapter; Brain notes enter through `claim_extraction/`. Do not describe other input sources as working.
- Scheduled runs happen through GitHub Actions in the private runtime repository. CLI entry points also exist (`linkedin_publisher/daily_publish.py`, `author/daily_linkedin_author.py`); a local end-to-end run was not verified.
