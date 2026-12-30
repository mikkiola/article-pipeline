# Article Pipeline — Architecture

State as of 2026-12-30, from the code and offline test runs. Table cells only.
Rationale: `docs/adr/`. Plan: `docs/ROADMAP.md`. Tasks: `docs/BACKLOG.md`.
History: `git log -p -- docs/ARCHITECTURE.md`.

| Component | Status | Depends on | Validation | Commit |
|---|---|---|---|---|
| Atom Selector | Implemented. Vendored copy of Brain code, not one source (`[B-002]`) | Brain (`02_Cards/`) | Tested on real data | `brain.git: bd7b784`, `97b87f7`; vendored in `46d1a41` |
| `graph_reader.py` | Implemented. Vendored copy of Brain code, not one source (`[B-002]`) | Atom Selector | Tested on real data | `brain.git: e7fbc45`; vendored in `46d1a41` |
| Claim Extraction | Implemented as an interactive pilot | Atom Selector, `graph_reader.py` | 4 immutable pilot runs in `claim_extraction/output/`, checked by hand | `46d1a41` |
| Context/causal-structure layer | Implemented (M1 to M5 done). The context-loss hypothesis is not established. The enrichment script was removed as unused; its outputs stay in use | Claim Extraction | Results are recorded in the decision records | `792feb0`..`d2050de` |
| Evidence Package | Implemented, pilot scale: 5 live claims, 4 unverifiable, 1 verified after context enrichment | Claim Extraction output | Records in `evidence_package/output/` | `2b7c8a6` |
| Strategy Layer | Implemented for Collector data. Each repository's unit is checked for integrity: Collector's recorded `head_sha` must be the branch tip or its ancestor (GitHub compare API, fail-closed). Daily briefs of schema version 3 only; commit `why`/`effect` trailers become cited facts. A Brain adapter is not built | Context/causal-structure layer, Collector | `python3 -m pytest strategy_layer -q`; the import boundary check in `.github/workflows/strategy-layer-boundary-ci.yml`; ran on live data in the scheduled run | `ff85657` |
| Author | Implemented. LinkedIn fact mode: five-step evidence-grounded reasoning, one cluster of ID-tagged facts per repository, cited cluster and facts matched exactly before publish. Two post formats: the ordinary post (one change, link when the repository is public) and the quiet-day post (one decision of the last five days in general words, no link, no names; its rules are held by the prompt). Question at the end is optional. The idea fallback has its own prompt. `recent_posts.json` keeps the last five published posts; nothing writes `identity_state.json` content (`[B-070]`). Habr authoring code exists | Strategy Layer | `python3 -m pytest author -q`; `cd author && python3 test_daily_linkedin_author.py`. The current prompts of both formats have published no post yet | `47c5614` |
| Publication Registry | Schema and writer implemented. `content_id` is supplied by the caller. The live registry is the `registry-data` branch of the private runtime repository; registry files are never on `main` | — | `python3 -m pytest publication_registry -q`; records written by scheduled LinkedIn runs | `b273ec8` |
| Agent package, projection and renderer (M10) | Implemented. The publish run stores `packages/linkedin-YYYY-MM-DD.json` before the LinkedIn post, scans the post and agent fields for secrets, and renders Markdown, JSON and the DEV body. A quiet-day package holds no agent fields, so no channel receives it. No real delivery yet | Author, LinkedIn Auto-Publish | `python3 -m pytest cross_post linkedin_publisher -q` (offline, model simulated) | `73b9a79` |
| Agent channel delivery (M10) | Code and offline tests only; no real run. Delivers stored packages to GitHub Markdown, GitHub Pages and DEV, keeps one state file per channel and material, writes one registry record per confirmed channel. Channel switches: `docs/runbook-agent-channels.md` | Agent package, projection and renderer; Publication Registry; `safety_pause` | `python3 -m pytest cross_post/test_deliver.py -q` | `d434000` |
| Agent archive dry run (M10) | Implemented; rebuilds one package of unknown origin from `registry-data` history and writes nothing | Agent channel delivery | `python3 -m pytest cross_post/test_archive.py -q` | `73b9a79` |
| LinkedIn Auto-Publish (M2) | Implemented and runs on a schedule in the private runtime repository `mikkiola/article-pipeline-runtime`. Each run ends in one outcome: `PUBLISHED` or a `SKIPPED_*` outcome (exit 0), `FAILED_INTEGRITY` or `FAILED` (exit 1). A day with only automated commits uses the same gate, Author, package and retry path for a quiet-day post: a second model call when the last five days hold decisions, and no post when there is nothing new or the text fails a check (`[B-097]`). `SAFETY_PAUSE` is checked but nothing sets it, and token-expiry alerting is not built: both need M5 | Strategy Layer, Author, Agent package, Publication Registry, private runtime repository, LinkedIn REST API | `python3 -m pytest linkedin_publisher -q` (API calls mocked); `gh run list --repo mikkiola/article-pipeline-runtime` shows the scheduled runs. No quiet-day post is published | `47c5614` |
| Owner Verdict Capture (M3) | Implemented: append-only verdict events keyed by `content_id`. Nothing turns a verdict into a pause. Output stays in `verdict/output/` on `main` | — | `python3 -m pytest verdict -q`; `verdict/demonstrate_m3.py` recorded one verdict on a real `content_id` | `07aec0e` |
| Habr draft run (M9) | Code and offline tests only; not runnable as shipped: `paid_calls_enabled` is false; `q_threshold`, budget limits and `owner_authorization` are unset (`habr_draft/acceptance_config.json`) | Strategy Layer (Collector adapter), Author | `python3 -m pytest habr_draft -q` | `a9e3083` |
| Habr Edit Capture (M4) | Partial and paused. Draft/final diff capture from Google Drive is built (FR18, FR19, FR21) but has not run on live data. The Telegram hand-off (FR17) is not wired end to end: nothing schedules a Habr draft, no workflow runs this component, and the Drive secrets did not exist when last checked (2026-10-02). `habr_draft/notify.py` calls the send function; it has not run | Google Drive API (read-only) | `python3 -m pytest habr_edit_capture -q` (fake Drive, mocked Telegram) | `57021bb` |
| Quality Gate | Not started | Author | — | — |
| Platform Adapter | Not started | Quality Gate | — | — |
| Experiment Log | Not started | Platform Adapter | — | — |
| ToolTempest DocOps hooks | Implemented. Pre-commit: pin check, DocOps check. Pre-push: pin check, ADR citation check, `gitleaks`, DocOps check, document-pairing warning. The checker files are installed from the pin by `./bootstrap.sh` and are not tracked; without them the hooks block. Network use of `gitleaks` is not verified | The ToolTempest commit in `.tooltempest.lock` | `cmp "$(git rev-parse --git-path hooks)/pre-push" scripts/hooks/pre-push` exits 0 after install; `python3 scripts/tooling.py verify --source <ToolTempest checkout>`; without `--source` it reads the cache, which can miss the pinned commit | `5261c24` |
| ToolTempest CLI adapter and discovery | Not started | ToolTempest DocOps hooks | — | — |

| Repo | Contains |
|---|---|
| `lyolich777ka/brain.git` | Brain (Obsidian graph), Drift/Collision Engine, original Atom Selector |
| `mikkiola/article-pipeline` | This project's code and `docs/adr/` |
| `mikkiola/tooltempest` | Shared tooling and rules |
| `mikkiola/article-pipeline-runtime` (private) | The scheduled LinkedIn workflow, its `registry-data` branch, and its credentials |

| Component | Model or service |
|---|---|
| Claim Extraction | Interactive, Claude Code |
| Evidence Package | Linkup API (search, not a language model) |
| Author (LinkedIn daily post) | `claude-sonnet-5-6` (`MODEL` in `author/daily_linkedin_author.py`) |
| Habr draft run | `claude-sonnet-5-6` (`habr_draft/acceptance_config.json`) |
