# Article Pipeline

**An evidence-grounded content pipeline: it turns recorded engineering activity into LinkedIn post drafts (today: Collector commit data), ties each cited fact to a source record, and records what was published.** Citations are checked against the offered facts; the pipeline does not prove that the prose is semantically supported by them.

Article Pipeline is a set of Python components, not a hosted service. It is built for one author's own publishing, and this repository holds the reusable product code. The author's accounts, credentials and scheduled runs live in a separate private runtime repository.

> **Status: working code, partly automated.** One channel (LinkedIn daily post) has published from real data. Other parts are drafts, pilots or not started. See [What works today](#what-works-today).

## Why it exists

Posts written from memory drift from what was actually done. This pipeline starts from recorded facts (commits, notes), keeps the link from each cited fact back to its source record, and excludes a unit whose source fails the integrity check. Remaining eligible units proceed past the pre-filter; other run guards, such as an already-published post or an automation-only day, can still prevent publication (`strategy_layer/pre_filter.py`, `linkedin_publisher/daily_publish.py`, ADR-0067). The design goal is a regular public record of real work with no manual copy-and-paste step.

## What works today

Status comes from [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (state date 2026-10-09 in that file, later partial updates noted there) and the code layout. A line marked "not re-verified" was not run when this README was written.

| Component | Directory | Status |
|---|---|---|
| Claim extraction from knowledge-graph notes | `claim_extraction/` | Implemented; vendored copies of Atom Selector and `graph_reader.py` from the Brain repository |
| Evidence package (search-backed claim checking) | `evidence_package/` | Implemented; pilot-scale results only |
| Strategy layer (source integrity, verdict) | `strategy_layer/` | Implemented for commit data from Collector. `strategy_layer/adapters/` holds one adapter, for Collector; a Brain adapter is not built (`docs/ARCHITECTURE.md`). Import boundary enforced in CI |
| Author (LinkedIn daily post, Habr draft) | `author/` | LinkedIn daily post: implemented, calls the Anthropic API. Habr: authoring code exists (`author/habr_weekly_author.py`), no Habr run was verified for this README |
| LinkedIn publisher and publication registry | `linkedin_publisher/`, `publication_registry/` | Implemented; real LinkedIn posts were published by manual runs on 2026-09-24 and a scheduled run on 2026-09-26, per `docs/ARCHITECTURE.md`. Later scheduled runs in the private runtime repository concluded `success`, but the posts and registry records there were not checked |
| Delivery to DEV, GitHub Markdown and GitHub Pages | `cross_post/` | Code and offline tests only; a real run of any channel is not verified. The daily publish run stores a package for it before the LinkedIn post; a failed package write is reported and does not stop the post, but a stored package that cannot be used or holds other content stops the run before LinkedIn. Switches: [runbook](docs/runbook-agent-channels.md) |
| Owner verdict capture | `verdict/` | Implemented; append-only verdict events |
| Habr draft run | `habr_draft/` | Code exists; not listed in `docs/ARCHITECTURE.md`. Not runnable as shipped: paid calls are disabled and required configuration is unset (`habr_draft/acceptance_config.json`, `habr_draft/run_habr_draft.py`) |
| Habr edit capture | `habr_edit_capture/` | Partly implemented; not run against live data; its scheduled workflow was disabled in GitHub when `docs/ARCHITECTURE.md` last checked (2026-10-08) |
| Quality gate, platform adapter, experiment log | `quality_gate/`, `platform_adapter/`, `experiment_log/` | **Not started** (placeholder directories only) |

Test counts in `docs/ARCHITECTURE.md` were measured in October 2026 and are not re-verified here.

## Input, command, output

| | LinkedIn daily post |
|---|---|
| Input | A daily brief JSON produced by Collector (a separate telemetry tool, no LLM): commit messages per repository, with the branch-tip SHA of each |
| Command | `python3 linkedin_publisher/daily_publish.py [--daily-brief-path FILE]` reads the Collector brief, runs the integrity gate, generates one post and publishes it. The generator it uses, `python3 author/daily_linkedin_author.py <DailyBrief-shaped JSON>`, takes a prepared file from a Strategy Layer run and does not read Collector's file directly; each script accepts `--help` |
| Output | A post with the source facts it cites; after publishing, a registry record keyed by content ID. The author script alone writes a draft and publishes nothing |
| Needs | Python 3.14, `ANTHROPIC_API_KEY_DAILY_AUTHOR` for drafting, `GITHUB_APP_TOKEN` for the Collector adapter's source-integrity check (it calls the GitHub compare API), LinkedIn credentials for publishing |

Command lines above were read from the code, not run for this README.

### What input the pipeline accepts

The design goal is that the pipeline works from any recorded data, with each source behind its own adapter (`docs/adr/0048-source-independence-acl-architecture.md`). Today the only working paths are:

- Commit data from Collector, through the Collector adapter in `strategy_layer/`.
- Knowledge-graph notes from a Brain vault, through `claim_extraction/`. This is an interactive pilot (`claim_extraction/build_pilot_output.py`); it does not feed draft generation, and the Brain strategy adapter is not built (`docs/adr/0048-source-independence-acl-architecture.md`).

There is no adapter for private repositories read directly, spreadsheets or other data. Adding one means writing a new adapter.

## How it runs today

The scheduled run is a GitHub Actions workflow in the private runtime repository; it is not in this repository. The entry points above are Python scripts with command-line arguments, so a local run is possible in principle. A successful run outside GitHub Actions was not established for this README. There is no installer or interface.

## What is not included

- Collector, Brain and ToolTempest: separate repositories. Collector output is the input of the commit-data path.
- Any hosted service, web interface or installer. There is no client intake path.
- Credentials, the scheduled publishing workflow and live registry data (private runtime repository).
- Publishing to Habr is not automated. LinkedIn publishing is the only automated channel.
- No claim is made about reach, audience or revenue.

## Where to read next

- [AGENTS.md](AGENTS.md): instructions for coding agents.
- [docs/PROJECT.md](docs/PROJECT.md): goal and definition of done.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): component status.
- [docs/adr/](docs/adr/): decision records.

## Verify the offline tests

```bash
python3 -m pytest strategy_layer -q
python3 -m pytest author -q
python3 -m pytest linkedin_publisher publication_registry -q
python3 -m pytest cross_post -q
```

The tests mock all LinkedIn and Anthropic calls. They were not run for this README (the authoring environment had Python 3.10 and could not install 3.14). They need Python 3.14 and the dependencies in `pyproject.toml`, which is incomplete: `anthropic` and `requests` are imported during test collection but not listed, so install them separately. The hooks and some checks also need the ToolTempest files installed by the setup below.

Atom Selector and `graph_reader.py` are vendored copies of `brain.git` code; migrating them to one source is `[B-002]` in `docs/BACKLOG.md`.

## Development setup of a fresh clone

The ToolTempest files this repository uses (`scripts/tooling.py`,
`scripts/docops.py`, the other installed `scripts/` and `schemas/` files, and
`docs/tooltempest/consumer-contract.md` and `docs/tooltempest/universal-rules.md`)
are installed
from the commit pinned in `.tooltempest.lock` and are not tracked. A fresh clone
therefore lacks them, including `scripts/tooling.py`, and its `.git/hooks` holds
no hooks yet; the last step below installs them. Once installed, the hooks block
every commit and every push that carries ref updates for as long as those files
are missing, and the checks that import them fail. `./bootstrap.sh` runs these
steps in one command (see [CLAUDE.md](CLAUDE.md)). By hand, from the repository
root:

```bash
tt="$HOME/src/tooltempest"   # any directory outside this repository
git clone "$(python3 -c "import json; print(json.load(open('.tooltempest.lock'))['repository'])")" "$tt"
git -C "$tt" checkout --detach "$(python3 -c "import json; print(json.load(open('.tooltempest.lock'))['commit'])")"
python3 "$tt/scripts/tooling.py" materialize --source "$tt"          # dry run: lists what it would write
python3 "$tt/scripts/tooling.py" materialize --source "$tt" --apply  # installs, then verifies
python3 scripts/tooling.py verify --source "$tt"                     # must exit 0
bash scripts/install-hooks.sh                                        # activates the git hooks
```

The ToolTempest repository was publicly readable without sign-in when checked on 2026-12-09.

If a ToolTempest clone already exists, set `tt` to it instead of cloning; it
must hold the pinned commit (`git -C "$tt" cat-file -e <commit>`).

### Optional: ToolTempest skills and rules for an AI client

The client target installs ToolTempest's `skills/` and `rules/` into a client
configuration directory, only when asked and only into the root you name; there
is no default root. Neither the git hooks nor CI use it. The root needs its own
`.tooltempest.lock`, and the materializer never creates a lock (it never pins).
Do not copy this repository's lock: it declares `scripts/docops.py`, a path
the client target does not install, so the target rejects it
(`DECLARED_PATH_NOT_INSTALLABLE`). Write a lock with the same `repository` and
`commit` only, then run the target, with `tt` set as above (steps as in the
"Usage today" section of ToolTempest's README). Run it from the repository root:

```bash
client="$HOME/.claude"   # for Claude Code; any directory works
# writes the lock only if nothing exists at that path (a file, a symlink, even a dangling one);
# if the lock cannot be built, nothing is created, so a rerun is safe
python3 - "$client/.tooltempest.lock" <<'PY'
import json, os, sys
d = json.load(open('.tooltempest.lock'))
text = json.dumps({k: d[k] for k in ('repository', 'commit')}, indent=2) + '\n'
try:
    f = open(sys.argv[1], 'x')  # exclusive create: fails on any existing path
except FileExistsError:
    print('kept the existing', sys.argv[1], file=sys.stderr)
else:
    try:
        f.write(text)
        f.close()  # buffered data reaches the disk here, so close is inside the guard
    except BaseException:
        os.unlink(sys.argv[1])
        raise
PY
python3 "$tt/scripts/tooling.py" materialize --target client --root "$client" --source "$tt"          # dry run
python3 "$tt/scripts/tooling.py" materialize --target client --root "$client" --source "$tt" --apply
```

It refuses to overwrite a file in the client root that it does not manage.

## License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).
Copyright 2026 Olga Stroganova.
