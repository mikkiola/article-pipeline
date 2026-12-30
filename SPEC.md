# Publication Core Loop — Specification

## Overview

Original problem statement (quoted verbatim, Step 3.5 check): "Run `/spec`
for the full Publication Core Loop: LinkedIn auto-publish, Habr manual
outbox, the new Telegram HITL bot, the weekly verdict/report mechanism
(including the four points recorded in the ADR above), and Quality Gate —
as one interview with an internal milestone structure (M1..Mn), not several
fragmented specs."

Builds the first end-to-end, zero-manual-step publication loop
(`docs/PROJECT.md`'s Definition of Done): LinkedIn publishes automatically
first (ADR-0049), Habr stays a manual-outbox hand-off (no confirmed
automatic Habr route exists), a Telegram bot is the owner's only manual
touchpoint (Owner Verdicts, Change Proposal approval, Weekly reports,
alerts — never gating a publish decision), and a weekly job turns
accumulated feedback into monitored, owner-approved Author prompt changes
(ADR-0050, ADR-0052).

M10 (Agent Discoverability, requirements 58 to 78) was added on
2026-12-18. The Owner defined the active task as this whole SPEC,
implemented as one pipeline, so this file still describes one task. M10
delivers each daily material once, from one stored package, to DEV.to,
GitHub Markdown and GitHub Pages for third-party AI agents (registry
goal G106). Its requirement source is
`docs/goals/article-pipeline-goal-agent-discoverability-v0.1.3.md`
(the goal file), which owns every M10 obligation.

**Glossary (resolves a real naming collision found in this repo's `/spec`
pre-spec check):**
- **Owner Verdict** — the owner's post-publication feedback
  (`good`/`trash`/`style-off`), an async event per ADR-0050 point 1. This
  spec always uses this full term, never bare "verdict."
- **Strategy Verdict** — the pre-existing, unrelated concept:
  Strategy Layer's own output artifact (`strategy_layer/output/verdict_*.json`,
  consumed by Author via `AuthoringContext`). Untouched by this spec.

## Goals

- [ ] M1 — Publication Registry exists; every publication event is
  recorded with platform, URL, publication time, and gate metadata.
- [ ] M2 — LinkedIn publishes at least one real post fully automatically
  (no manual step), gated by a named bootstrap gate.
- [ ] M3 — Owner Verdict capture exists for LinkedIn as an async,
  never-expiring event stream.
- [ ] M4 — Habr's draft reaches the owner via Telegram; her final edited
  text is captured as Evidence via her existing per-article Google
  Docs folder convention.
- [ ] M5 — A Telegram HITL bot delivers Owner Verdict prompts, Change
  Proposal approvals, Weekly reports, and alerts, in Russian.
- [ ] M6 — Weekly takes immutable snapshots, tracks `verdict_status`, and
  detects recurring patterns in `OBSERVE_ONLY` mode (ADR-0052).
- [ ] M7 — Change Proposals are version-targeted with optimistic
  concurrency; approved proposals apply, stale ones are discarded.
- [ ] M8 — Quality Gate enforces the full formal R6 rule, replacing M2's
  bootstrap gate for new publications, without retroactively
  reclassifying M2-M7's history.
- [ ] M9 — Habr Draft Automation produces an internal Habr draft from
  real Collector data and fetched code fragments, checks it
  (L1, Habr platform rules, project requirements, Q), revises it
  within a fixed bound, and saves a run report that never claims
  publication approval.
- [ ] M10 — Each daily material is delivered once, from one stored
  package and with no extra model call, to DEV.to, GitHub Markdown and
  GitHub Pages in a form that a third-party AI agent can find, verify
  and use. A small experiment records whether agents did (registry goal
  G106).

## Tech Stack

No new language/runtime: Python, matching every existing component
(`author/`, `strategy_layer/`, `evidence_package/`). New external
integrations, each net-new to this repo's own code (verified by direct
grep — none existed when this SPEC was written):

- **LinkedIn API** — `w_member_social` scope, Share on LinkedIn product
  (self-serve, no partner review per ADR-0049's research).
- **Telegram Bot API** — `sendMessage` + cron-polling `getUpdates`,
  consumed from ToolTempest's shared transport once ADR-0051/`[B-065]`
  lands (named dependency of M5, not built in this spec).
- **Google Drive/Docs API** — new service-account credential and client,
  scoped to the owner's existing per-Habr-article Drive folders. This is
  new code in this repo; the owner's existing Drive access is a
  Cowork/architect-chat-layer capability today, not article-pipeline code
  (confirmed directly with the owner during this interview).
- **GitHub Actions** — scheduling for LinkedIn's daily run, Habr's
  outbox check, and Weekly's cadence, matching Collector's existing
  `daily.yml`/`weekly.yml` cron pattern.
- **M9 reuses, and adds no new service for:** the existing GitHub REST
  API client path in `strategy_layer/adapters/collector.py`
  (`GITHUB_APP_TOKEN`, ADR-0056 point 6; stage 2 receives a narrower
  token from the same GitHub App, requirement 54), the Anthropic Messages
  API call Author already uses (with a separate key
  `ANTHROPIC_API_KEY_HABR_DRAFT`, model `claude-sonnet-5-6`, owner
  decision 2026-10-15; the model changed from `claude-sonnet-5-5` on the
  Owner's decision of 2026-12-23), the existing one-way Telegram send, and Linkup
  through `evidence_package/` as an optional retrieval mechanism only
  (not performed in the MVP). Whether the GitHub App installation
  reaches the unattended runtime with read access to the three
  allow-listed repositories is a stated precondition (requirement 44).
- **M10 reuses, and adds no new service for:** the existing Author call
  (one call per new material, no second call), the Registry writer,
  `habr_draft/secret_scan.py` as a library (the Habr package stays
  inactive), the repository visibility check, and the runtime workflow
  of `article-pipeline-runtime`. New code lives in a `cross_post/`
  package. DEV.to is reached through its public REST API. GitHub
  Markdown and GitHub Pages share one public repository, written through
  a deploy key that only the private runtime holds.

## Detailed Requirements

### Functional Requirements — M1: Publication Registry

1. One JSON record per publication event, under
   `publication_registry/output/`, git-committed (Immutable Lineage,
   matching every existing component's convention).
2. Parent entity is the published piece itself, **not** the underlying
   Claim — the same Claim could in principle be published more than once.
3. `content_id` is the Registry's own minted primary key — the join key
   Owner Verdict, Weekly, and Change Proposal streams all use, per
   ADR-0050. It is **not** `claim_id`.
4. Each record carries at minimum: `content_id`, `platform`
   (`linkedin`/`habr`), `url`, `published_at`, `claim_id` (link back to
   the source Claim), and the gate metadata below.
5. Gate metadata, persisted per publication so history never loses which
   gate a piece was actually evaluated under:

- `gate_policy`: `bootstrap` (M2-M7) or `R6` (M8+).
- `gate_version`.
- `gate_status`: `pass` / `block`.
- `block_reason` (present only when `gate_status = block`).
- `gate_evaluated_at`.

6. M8's activation of the real R6 gate does **not** retroactively
   reclassify M2-M7 publications — their recorded `gate_policy =
   bootstrap` and its `gate_status` remain valid history for the
   milestone that produced them.

### Functional Requirements — M2: LinkedIn Auto-Publish (bootstrap-gated)

7. A scheduled (daily, matching `daily_linkedin_author.py`'s existing
   cadence) job generates a candidate LinkedIn post, evaluates it through
   the **bootstrap gate**, and — on pass — publishes it via the LinkedIn
   API with no manual step, then writes the Publication Registry record.
8. **Bootstrap gate = the existing, already-implemented Strategy Layer
   mechanism** — `strategy_layer/pre_filter.py`'s `classify_unit()` (the
   two-dimension `integrity_status`/`corroboration_status` matrix,
   ADR-0047) and `check_all_claims_unverifiable_gate()` (run-level
   `status="gated"` when nothing survives). Confirmed by direct read
   during this interview: this mechanism exists today, is already
   139/137-tested, and covers exactly the bootstrap-gate responsibility
   (block on invalid integrity or disputed/unsubstantiated/pending
   corroboration). **This is explicitly weaker than R6** — it has no
   `activity_anchor`, no per-predicate `proves_predicate` verifier, and
   no `scope: external` distinction — and must never be presented to the
   owner or in any report as R6. `gate_policy = bootstrap` on every
   record it produces makes this structurally unambiguous.
9. Bootstrap-gate block → no publish. When the block is not caused by
   an integrity violation, a structured record still writes to the
   Registry (`gate_status = block`, `block_reason` from `pre_filter`'s
   own `_EXCLUDE_REASON`). When the block is caused by an integrity
   violation (`integrity_status = invalid`), the run outcome is
   `FAILED_INTEGRITY` and no Registry record is written (FR41).
10. **Circuit breaker — `SAFETY_PAUSE`.** One explicit `trash` Owner
   Verdict on an already-published LinkedIn post opens the circuit:
   future scheduled auto-publish runs are skipped while `SAFETY_PAUSE`
   is active. This is a deterministic, evidence-based trigger — no
   invented consecutive-failure count. `SAFETY_PAUSE` is a state
   separate from an ordinary bootstrap/R6 `block` — a normal "no
   eligible content today" block must never open the circuit.
11. Recovery from `SAFETY_PAUSE` is manual: the owner explicitly lifts it
   via Telegram once she's addressed the cause. She never generates or
   publishes content herself — lifting the pause is her only action,
   consistent with "no manual step" for the pipeline's own output.
12. Known, accepted limitation (not a new open question): the delay
   between a bad publish and the resulting `SAFETY_PAUSE` depends
   entirely on how quickly the owner responds with a `trash` verdict in
   Telegram, since Owner Verdict has no timeout (ADR-0050 point 1).
13. LinkedIn token renewal: a scheduled check tracks the token's known
   ~60-day expiry (ADR-0049) and sends a Telegram alert before it
   expires; renewal itself is manual re-auth by the owner. No
   refresh-token flow is built (not confirmed to exist for the
   Share-on-LinkedIn product).

41. **Run outcome.** (M2; the next free requirement number, so no existing
   FR number changes.) Every run of the scheduled LinkedIn publish resolves to
   exactly one outcome, with this exit code:

| Outcome | Exit |
|---|---|
| `PUBLISHED` | 0 |
| `SKIPPED_NO_ELIGIBLE_CONTENT` | 0 |
| `SKIPPED_SAFETY_PAUSE` | 0 |
| `SKIPPED_ALREADY_PUBLISHED` | 0 |
| `SKIPPED_AUTOMATION_ONLY` | 0 |
| `FAILED_INTEGRITY` | 1 |
| `FAILED` | 1 |

Decision order: an open `SAFETY_PAUSE` skips the run; an existing
`pass` Registry record for the `content_id` wins over any input
problem found later (`SKIPPED_ALREADY_PUBLISHED`); the bootstrap gate
(FR8) keeps its mechanism unchanged. A gate block caused by an
`integrity_status = invalid` exclusion is `FAILED_INTEGRITY`: no
model call, no publish, no block `PublicationRecord`, and the
specific diagnostic (for example `schema_version=3, expected 2`)
is kept in the run outcome. A gate block with no integrity
violation is `SKIPPED_NO_ELIGIBLE_CONTENT` and writes the block
record (FR9). `FAILED_INTEGRITY` fires only on a gate block caused
by a confirmed integrity violation; existing per-unit exclusion with
valid-unit continuation is unchanged. Any other unexpected failure
is `FAILED`.
The outcome is additional signal: `gate_status` stays
`pass`/`block`. Publication and Registry persistence are separate
events. A persistence failure after a confirmed publish is `FAILED`
with the post URL preserved in the diagnostics; the run neither
retries nor publishes a second time. `SKIPPED_AUTOMATION_ONLY`
writes no Registry record (a record type for it is `[B-076]`, not
built). A day with only automated commits gets a quiet-day post on
LinkedIn only, with a `pass` record (ADR-0083). Its package holds no agent
fields (`linkedin_only_format`), so no agent channel receives it (Owner,
2026-12-29). The run resolves to `SKIPPED_AUTOMATION_ONLY` only when
there is no decision, no new thought or no usable post. Known limit: the `FAILED_INTEGRITY` diagnostic lives only in
the run outcome, the job summary and the run log, within the GitHub
Actions retention configured for the repository; it is not a
durable archive.

### Functional Requirements — M3: Owner Verdict (LinkedIn)

14. Owner Verdict is an append-only event stream (ADR-0050 point 1
   (confirmed current and unchanged by ADR-0052; see ADR-0052's Context
   & Constraints)), stored as JSON records under `verdict/output/`, one
   record per verdict, keyed by `content_id` (never `claim_id`).
15. A verdict record: `content_id`, `verdict_type`
   (`good`/`trash`/`style-off`), `received_at`, optional free-text
   comment (owner may add context in her Telegram reply).
16. No publication's lifecycle state depends on a verdict arriving. A
   publication with no verdict is a complete, valid Registry record —
   `verdict_status` is a Weekly-snapshot concept (M6), not a
   Registry/publication field.

### Functional Requirements — M4: Habr Manual Outbox + Edit Capture

17. Once Author generates a Habr draft, the pipeline sends it to the
   owner via Telegram (draft text or a link to it) — no automatic Habr
   posting exists or is attempted. This clause's own grammar ("once
   Author generates...") treats draft generation as a precondition
   this requirement consumes, not an action it must itself cause or
   schedule — confirmed, 2026-10-01, by direct comparison against
   FR19's self-contained "a scheduled job watches for..." wording,
   which does own its trigger mechanism. Three separate, independently
   confirmed facts stand between this requirement and real use, not
   one:

- No working path (manual or scheduled) anywhere in this repo
  produces a *current* Habr draft today — `strategy_layer/
  run_habr_pilot.py`, the only end-to-end script, hardcodes a stale
  manifest date and is self-described as "Throwaway orchestration...
  not TDD'd for that reason." Filed as `docs/BACKLOG.md`'s
  `[B-071]`, not fixed here.
- Separately, and still true even once a working generator exists:
  nothing anywhere in this repo decides *when* generation should
  run — no cron, workflow, or CLI triggers it on any cadence,
  manual or scheduled. Confirmed directly, 2026-10-01: zero
  `.github/workflows/` entries reference anything Habr-related, and
  no script calls a generation step on any kind of schedule.
- Separately again, and also true even once a working, triggered
  generator exists: `habr_edit_capture/telegram_send.py`'s
  `send_habr_draft()` — this requirement's own `sendMessage` call —
  is built and unit-tested but has zero real call sites anywhere in
  this codebase. Confirmed by direct grep, 2026-10-01: `grep -rn
  "send_habr_draft" --include="*.py" .` outside its own test file
  returns only its own `def` line. Fixing the two points above would
  not, by itself, make this call fire — something would still need
  to invoke it.

None of these three is fixed by this note; building or hardening a
draft-generation entry point, its trigger, or wiring the send call to
it is new scope, out of this requirement's own grammar and out of
this note's investigating task.

18. Edit capture reuses the owner's **existing** per-Habr-article Google
   Docs folder convention (confirmed net-new code for article-pipeline
   itself, not net-new to the owner's workflow): each folder contains
   `YYYY-MM-DD-draft` (Author's generated draft) and `YYYY-MM-DD-final`
   (the owner's own edited, actually-published text). ISO date order,
   not day-first, so filenames sort correctly across month/year
   boundaries.
19. A scheduled job watches for a new `-final` file, diffs it against the
   matching `-draft` file in the same folder, and writes the diff as an
   Evidence record (ADR-0050 point 4) — the same signal kind a `trash`/
   `style-off` verdict produces, feeding the same Weekly aggregation.
   Implemented as its own component, `habr_edit_capture/` (not an
   extension of `verdict/` or `evidence_package/` — see
   `docs/adr/0060-habr-edit-capture-as-its-own-component.md` for the
   reasoning), with a dedup key on the `-final` file's Drive
   `modifiedTime` so a repeated scheduled run against an unchanged file
   is a no-op while a genuine re-edit is correctly captured as a new
   event, and an explicit `has_changes` field so a draft published
   unedited is still recorded, not silently skipped (same ADR).
20. No Telegram round-trip and no Habr page scraping for this step —
   scraping was explicitly rejected (no confirmed ToS permission, adds
   an HTML-parsing dependency this build otherwise has no need for).
21. New Google Drive API credential/client is real, net-new build scope
   for this milestone (not "already there") — verified directly: no
   Drive/Docs integration exists anywhere in this repo's code today.

### Functional Requirements — M5: Telegram HITL Bot

22. Transport (send `sendMessage`, receive cron-polling `getUpdates` with
   persisted offset and chat_id filtering) is consumed from ToolTempest
   once `[B-065]`/ADR-0051 lands — **named dependency, not built here.**
   Business logic (message formatting, reply parsing, approval
   semantics) is article-pipeline's own, per ADR-0051's scope boundary.
23. Bot responsibilities, confirmed exhaustively during this interview —
   it is **never** a pre-publish approval gate:

- Deliver Owner Verdict prompts after a publication and parse the
  owner's reply into a `verdict_type`.
- Deliver Change Proposals (M7) for approve/reject.
- Deliver Weekly reports (M6).
- Deliver `SYSTEM_FAILURE`/`SAFETY_PAUSE` alerts and recovery
  messages (M8, M2).

24. All owner-facing text from this bot is **Russian**
   (`docs/CONSTITUTION.md`'s new named exception, this session),
   matching `analyzer`'s and `radar`'s existing precedent.

### Functional Requirements — M6: Weekly Snapshot & Pattern Detection

25. Each Weekly run writes one immutable, timestamped snapshot record
   under `weekly/output/` — never overwritten. A later verdict is
   visible to the *next* snapshot, never rewrites a past one
   (ADR-0050 point 2).
26. Every eligible publication (published since the prior Weekly run's
   cutoff — this project's usual JSON-file weekly-window convention,
   matching `analyzer`'s own weekly cycle) appears in the snapshot with
   `verdict_status: recorded | missing` — never silently omitted.
27. Pattern detection produces `PatternCandidate` objects (ADR-0052):
   `pattern_signature`, `occurrence_count`, `first_seen_at`,
   `last_seen_at`, `activity_window_ids[]`, `evidence[]`,
   `threshold_status: uncalibrated | calibrated`, `threshold: null | int`, `action_policy: disabled | enabled`.
28. Starting state is `OBSERVE_ONLY` (`action_policy: disabled`,
   `threshold: null`) for every new `pattern_signature` — Weekly
   accumulates and reports candidates but drafts no Change Proposal
   automatically until the owner sets a real threshold from real data.
29. The prompt-fix-confirmation window (originally ADR-0050's `N=7`) gets
   the same treatment (ADR-0052): unset by default, reporting recurrence
   counts per prompt version without asserting a fix is "confirmed"
   until the owner sets a window value.
30. Weekly's report content is specific to that cycle's own data
   (publications, verdict_status, active PatternCandidates, any
   STALE-from-last-week proposals, current `SAFETY_PAUSE` state) — not
   a restatement of the project's general strategic goal.

### Functional Requirements — M7: Change Proposal Mechanism

31. Every Change Proposal carries `target_prompt_version` and a
   **separate `prompt_version` track per channel** (LinkedIn vs. Habr —
   confirmed during this interview: they are already different prompts,
   ADR-0044 vs. ADR-0046, and must not share one version counter or one
   STALE-ness check across channels).
32. Approval: if `target_prompt_version` still equals the channel's
   current live version, the proposal applies and creates a new
   version. If the live version already moved, the proposal becomes
   `STALE` and is never applied automatically.
33. **STALE proposals are terminal** — discarded, no retargeting UI. If
   the same pattern still recurs in a later Weekly run (per its
   `PatternCandidate`, once `action_policy: enabled`), that run drafts a
   fresh proposal targeting the then-current live version.
34. A Change Proposal's content — the actual proposed prompt diff — is
   LLM-drafted from the `PatternCandidate`'s accumulated evidence plus
   the current live prompt text, once `action_policy` is `enabled` for
   that pattern. The owner approves or rejects the drafted diff itself
   via Telegram (M5); the LLM never applies a change unilaterally.
35. Manual Habr edits (M4's Evidence records) feed the same
   `PatternCandidate`/Weekly aggregation LinkedIn's Owner Verdicts feed
   — one shared detection mechanism across both signal kinds, per
   ADR-0050 point 4.

### Functional Requirements — M8: Quality Gate (Real R6)

36. Quality Gate replaces the bootstrap gate for **new** publications
   once activated; M2-M7 history keeps its `gate_policy = bootstrap`
   records unchanged (see M1's requirement 6).
37. **Formal R6 rule** (owner-specified verbatim during this interview —
   a publication passes only if it contains ≥1 Claim meeting all five
   jointly, within a defined Verification Run):

- `evidence.scope = external` — never
  `source_of_record`/`first_party`/`platform`. Internal telemetry
  re-read from the system that produced it never counts, however
  reproducible.
- `evidence.provenance.independent_of_origin = true` — the source
  establishes the fact from its own authoritative record, not by
  repeating/paraphrasing/deriving from the claim's own origin.
- `evidence.proves_predicate = true` — the PASS result of the
  specific verification procedure defined for that predicate type,
  never a free LLM judgment call.
- `Claim.activity_anchor.valid = true` — causally/semantically
  derived from real activity in the DailyBrief's stable
  `activity_window_id`, not merely mentioned in commit text or
  picked later for topical similarity. Reprocessing the same window
  must preserve the same anchor.
- No qualifying contradictory Evidence for the same predicate was
  found within that same Verification Run. `disputed` wins over one
  qualifying supporting match.

38. New data-model fields this rule requires: `evidence.scope`,
   `evidence.proves_predicate`, `evidence.provenance.independent_of_origin`,
   `Claim.activity_anchor` (keyed to `activity_window_id`). Keep
   `retrieval_source` (e.g. Linkup, a retrieval mechanism) distinct from
   `evidence_source` (the actual authority retrieved, e.g. an npm/OSV
   page) — a search API is never itself the evidence or the verifier.
39. **Named external prerequisite, not built in this spec:** "Path B
   Claim Extraction" — deriving atomic Claims from real git/CI activity
   with a genuine external anchor, separate from the existing DailyBrief
   self-report format. Confirmed absent from `docs/ARCHITECTURE.md`
   today via direct read. Owner decision (this interview): this gets
   its own, separate `/spec` interview — M8 in this spec states it as a
   blocking dependency, the same treatment ADR-0051 gives the Telegram
   transport for M5.
40. Quality Gate's three outcomes (owner-specified verbatim):

- **`QUALITY_BLOCK`** — R6 fails because no eligible Claim met all
  five conditions this cycle. Expected and safe; no post, no alert,
  recorded and surfaced in Weekly as `blocked_by_quality_gate`.
- **`SYSTEM_FAILURE`** — Linkup unavailable, a verifier crashed, the
  Claim contract is invalid, Author produced claim IDs absent from
  Evidence Package, or the publisher errored/returned unknown. No
  post; **immediate Telegram alert**, because this is pipeline
  breakage, not "no material today."
- Alerting is **state-transition-based**, not per-event: `HEALTHY →
  DEGRADED/FAILED` fires one alert; repeated failures while still
  degraded are aggregated silently (no daily repeat spam); `→
  RECOVERED` fires one recovery message.
- This distinction matters especially early on, while Path B Claim
  Extraction is new: R6 legitimately failing on "no external claim
  found today" must never be conflated with real system breakage.
- **Scope note (added 2026-10-15, `docs/adr/0071-*`).** Requirements
  36-40 define M8 for the publication path they were written for and
  are unchanged. They are not applied to M9's Habr draft path, which
  has its own acceptance contract (requirements 42-53). In particular,
  M8's `QUALITY_BLOCK` (run-level, R6 failed) and M9's `QUALITY_BLOCK`
  (per-attempt, correctable) are different things that share a name;
  and "Linkup unavailable" is `SYSTEM_FAILURE` in M8 but only a skipped
  optional enrichment in M9. Neither definition changes the other.

### Functional Requirements — M9: Habr Draft Automation

Owner-confirmed decisions, 2026-10-14/15 (recorded with their rationale in
`docs/adr/0071-habr-draft-acceptance-contract-separate-from-r6-and-from-publication-approval.md`).
Habr's own rules were read from `habr.com/docs/help/rules` (last edited
2026-07-08) on 2026-10-15; the text of the rules is not restated here and
must be re-read from the page when the checks are planned.

42. **Purpose and boundary.** M9 produces an *internal* Habr draft from
   real Collector data, checks it, revises it within a bound, and saves
   a run report. It is the generation precondition FR17 consumes — gap
   (1) of FR17's own note, `docs/BACKLOG.md`'s `[B-071]`. It does not
   post to Habr, never approves a draft for publication, and does not
   build FR17's remaining gaps: when generation is triggered (gap 2),
   the real call site of `send_habr_draft()` (gap 3) and the Drive
   credentials (gap 4) stay as FR17's note states them. Writing the
   draft into Google Docs is done by the architect chat's own connected
   tools and is outside this spec.
43. **A separate contract.** M9's acceptance contract is not R6 and does
   not reuse M8's outcomes (see the M8 scope note). The LinkedIn path's
   contract, ADR-0044 (including its L2 public-link tier) and ADR-0047
   are unchanged. Linkup stays a `retrieval_source` (requirement 38),
   never evidence or a verifier.
44. **Code source (owner decision: variant B).** Collector's output
   carries no code or diff content (manifest: counts and file paths;
   `daily_brief` schema 3: commit subjects, `why`/`effect`, file paths
   and diffstat; verified by direct read of Collector's `data/`,
   2026-10-14). Collector's schema is not changed. article-pipeline
   fetches the diffs/fragments it needs through the existing GitHub
   credential path (`GITHUB_APP_TOKEN`). No separate token is created
   unless a concrete need is demonstrated and recorded. Each fetched
   fragment carries its provenance: repository, commit SHA, file path,
   and the fetched content. **Precondition, to be confirmed before
   implementation and not assumed here:** in the unattended production
   runtime, (i) the credential reaches the job that generates the draft,
   (ii) it has read access to every repository from which a fragment is
   fetched (requirement 54 later limited these to the allow-listed
   public repositories), and (iii) the behavior on HTTP
   403/404, rate limit and request failure is defined. Local success
   does not satisfy this. `docs/adr/0056-*` records that the App
   installation's access to the other repositories was evidenced only
   by Collector's own workflow, not by a run of this pipeline.
45. **Four mandatory automated checks, each executed in full every
   round.** All four must pass for success.

- **L1 — fact verification.** Every factual statement in the draft
  traces to evidence from the run's own inputs: a Collector unit with
  `integrity_status = valid`, or a fragment fetched under
  requirement 44. A statement with no such trace is unverified and
  fails L1. L1 does not require an external source, `scope =
  external` or `activity_anchor` (those are R6's conditions) and
  does not use Linkup. The tracing mechanism is a planning decision.
- **(a) Habr platform rules.** Only requirements that can be checked
  objectively from the rules' own text. Identified on 2026-10-15,
  from rule 3: paragraphs of one or two sentences are not used; text
  is split into paragraphs rather than left as a wall of text; long
  code blocks and large images are hidden in a spoiler. Rule 2's
  limit on code listings as the main content and rules 1 and 4 are
  not in (a); they are (c). The rules give no number for "wall of
  text", "long" or "large"; each such value is a required
  configuration with no default (requirement 51).
- **(b) Project acceptance requirements.** Russian-language output;
  at least one evidence-backed code/artifact fragment, meaning a
  verbatim excerpt of content fetched under requirement 44 with its
  provenance recorded. These are this project's own bar and are
  reported as such, never as Habr rules. No other content requirement
  has been confirmed by the owner as of 2026-10-15; "at least one
  externally sourced enrichment" is not one (requirement 47).
- **Q — quality (infostyle).** An LLM-based assessment of the draft
  against the criteria of the owner's `human-text` practice (facts
  instead of evaluations, one thought per sentence, markers of
  AI-generated text, unambiguity). It yields a score and itemized
  findings and is not presented as an objectively proven metric. The
  paid Glavred API is not integrated at this stage. `human-text` is
  a conversational skill prompt, not a callable function, and it
  lives outside this repository; the minimal reuse is to carry its
  criteria as the rubric of the Q check's own prompt, not to build a
  separate scoring engine. Whether materializing the rubric inside
  this repository meets the revisit condition of ADR-0042 is left
  open (ADR-0068); a superseding ADR is needed only if the owner
  judges that it does. Q makes a
  billable model call: the model and authentication method are
  stated and the owner's authorization obtained before any real call.

46. **(c) Human review — not automated.** Compliance with Habr rule 4
   (generated material), rule 1 (self-promotion), rule 2's judgment
   parts, authorship character and suitability for publication are the
   owner's review. Whether a draft is an engineering case study or
   promotional material is an editorial judgment and is not attempted by
   any check. "Differs from the LinkedIn post" is not a rule and not a
   check; it may appear only as an optional editorial note. Owner review
   is not publication approval.
47. **Optional enrichment.** Linkup enrichment, where performed, never
   blocks and never fails a run. Its absence, an unsupportive result, or
   an outage is recorded in the run outcome record as skipped
   enrichment with the reason, and triggers neither `QUALITY_BLOCK`,
   `BLOCKED` nor `SYSTEM_FAILURE`. A `SYSTEM_FAILURE` arises only when
   a mandatory check (L1, (a), (b) or Q) cannot execute.
48. **Outcomes and the bounded loop.**

- A *round* is one draft plus one full execution of L1, (a), (b) and
  Q. A round passes only if all four pass.
- **Iteration limit: at most 2 correction cycles after the initial
  draft** — at most 3 rounds. Each correction is followed by a full
  re-run of all four checks.
- `QUALITY_BLOCK` is a per-attempt verdict from an executed check
  that found a failure. If correction cycles remain, it triggers a
  correction and a new round.
- `BLOCKED` is the terminal outcome when the limit is exhausted
  without a round that passes all four checks.
- `SYSTEM_FAILURE` is the terminal outcome when any mandatory check
  could not be executed (crash, missing input, dependency outage,
  unset required configuration per requirement 51). It takes
  precedence over a content failure seen in the same round, does not
  consume a correction cycle, is never converted to `QUALITY_BLOCK`
  or `BLOCKED`, and "Q did not run" is never reported as "Q failed".
- `INTERNAL_DRAFT_READY_FOR_OWNER_REVIEW` is the terminal outcome of
  a passing round. It means only that L1, (a), (b) and Q passed.

49. **What the saved report must say.** Every run's report states, in
   plain words, that the outcome is not publication approval, and for
   `INTERNAL_DRAFT_READY_FOR_OWNER_REVIEW` also that Habr rule 4 and
   rule 1 are not established by any check and that the draft is not to
   be represented as publication-ready for Habr unless the owner has
   independently created or substantially authored the final technical
   article, with any AI-generated material limited to what the current
   Habr rules permit.
50. **Storage of attempts and the run outcome record (smallest fit).**
   Each attempt's draft is written as its own immutable file and never
   overwritten; a name collision raises, the pattern
   `strategy_layer/write_verdict.py` and `evidence_package/` already
   use. One run outcome record (JSON, one per run, immutable) references
   each attempt file by name and content hash and carries: the topic and
   its selection basis; per attempt, each check's status (executed or
   not, pass or fail), itemized findings and the Q score; the
   enrichment status; the terminal outcome; the report text of
   requirement 49. On `BLOCKED` all attempt files are preserved; the
   "best" attempt is the one with the fewest failed mandatory checks,
   ties going to the latest. Nothing is embedded in an existing
   contract: `PublicationRecord` requires `url` and `published_at`, which
   an unpublished draft does not have, and the Strategy Verdict is
   produced upstream of generation as Author's input, so referencing
   downstream drafts from it would reverse its direction. Neither is
   changed. The directory is set by an environment variable, following
   the pattern of `REGISTRY_OUTPUT_DIR` and `AUTHOR_STATE_DIR`
   (ADR-0066); where it persists between runs is confirmed at plan time.
51. **Open calibration items; unset means not executable.** The numeric
   Q-acceptance threshold is **not set** and is not guessed here. It
   requires owner calibration against real examples, today's manually
   written article included, before it is final. The same holds for each
   value (a) needs that Habr's rules do not give. Each is a required
   configuration with no default. While any is unset, the check that
   needs it cannot reach pass or fail and the run ends `SYSTEM_FAILURE`
   with a reason naming the missing value; the score and findings are
   still recorded so calibration data accrues (same observe-only
   precedent as ADR-0052). Planning and building the mechanisms is not
   blocked by this; declaring production acceptance validated is.
52. **Automatic topic selection.** The run chooses its topic from
   Collector units without a manual step. The selection rule is a
   planning decision; the chosen topic and the basis are recorded
   (requirement 50).
53. **Reuse.** The existing Strategy Layer chain, framing, language check
   and Habr digest rendering, `evidence_package/` and the GitHub client
   path are reused where they fit. No general-purpose quality engine and
   no abstraction beyond this one path is built.
54. **Source boundary and credential separation (owner decisions,
   2026-10-15).** Code fragments come only from an owner-approved
   allow-list of public repositories the owner owns or has a confirmed
   right to use: `article-pipeline@main`, `radar@main`,
   `tooltempest@main`; private repositories and `radar@vault` are
   excluded. Each fragment is taken from one specific commit SHA, never
   the branch tip, and carries that SHA. An allow-list entry is unusable
   until the owner records a content-safety check and an authorship
   check for it. Generated files, secrets and sensitive configuration
   are excluded (path denylist and a secret-pattern scan). Admission
   rule (owner decision 2026-10-16, simplifying the decision of
   2026-10-15; a content-admission rule of this internal pipeline, not a
   sole-authorship claim and not a legal determination): the commit's
   author must be an owner identity, established by a GitHub login or an
   address (a display name never counts); any other author, or none, is
   excluded, and no per-commit permission mechanism exists (an owner
   decision does not override a third party's rights; admitting a third
   party's work would need its own decision). The committer and the
   commit message, including `Co-authored-by` trailers, are not read, and
   no AI-assistant or bot policy exists: this spec does not require
   disclosing AI involvement in a code fragment. Basis: each allow-listed
   repository has one account with write access, the owner's, so a third
   party's commit can reach `main` only when the owner merges it, and a
   merge keeps the original author. The identity with the display name `Radar Bot` and the address
   `radar@gitlab.com` is not an owner identity until the owner confirms it.
   The run is three workflow jobs, each holding one credential set: `prepare`
   (broad GitHub App token, no model call, no fragment fetch) validates
   input and applies the allow-list and passes only the scrubbed
   selection input on as a build artifact; `draft` (a separate
   short-lived read-only token scoped to the three repositories, plus the
   Habr API key; no registry-data checkout, no write permission) fetches
   fragments and calls the model and passes only the attempt files and
   the run record on; `deliver` (registry-data write and the Telegram
   secrets; no model key, no Collector) validates the artifact, commits
   only the run's output directory and notifies after a successful push.
   The broad token is never present in `draft`, and the model key and the
   private Collector are never present in `deliver`. Known residual: the
   GitHub App private key is read by `prepare` and by `draft` (to mint its
   narrow token) as an input of the token action only; closing that needs a
   separate narrow App and is an owner decision (ADR-0070).
55. **Run modes.** `production` refuses to start any paid call while a
   mandatory configuration value is unset (the run ends `SYSTEM_FAILURE`
   with failure kind `missing_configuration`, which reports and counts
   separately from a service outage; no new status). `calibration` is
   one bounded paid round, allowed only with the owner's recorded
   approval of the paid call and its budget; it records check results,
   the Q score and a hash of the owner's reference text, makes no
   correction cycle on an unapproved threshold, never emits
   `INTERNAL_DRAFT_READY_FOR_OWNER_REVIEW`, and writes
   `terminal_outcome: null` with `calibration_result: recorded`. The
   reference text is supplied from a non-public location, is never
   committed or copied to the output directory, and only its hash,
   length and per-criterion scores are recorded.
56. **Input validation and observability.** An expected input failure
   (missing, malformed, wrong-date or unsupported-schema daily brief, or
   an unreadable selection input) does not abort the workflow: it yields
   a structured preflight result, a `SYSTEM_FAILURE` run record with
   failure kind `input_validation` and the specific reason, and the same
   commit and notification as any other outcome. The failure kinds are
   `missing_configuration`, `execution_error`, `budget_limit` and
   `input_validation`, and only a `SYSTEM_FAILURE` carries one.
   Incomplete mandatory configuration is checked before any candidate is
   looked at and always ends `SYSTEM_FAILURE` / `missing_configuration`.
   A run ends `NO_ELIGIBLE_TOPIC` only when the configuration is
   complete, every candidate was checked, no technical error occurred
   (fragment fetch, repository-visibility check, stage 1 integrity
   verification) and no candidate had a usable fragment (not a
   `SYSTEM_FAILURE`; no model call; no Registry record; no draft status).
   Technical errors are recorded distinctly from "no eligible topic": a
   technical error that leaves no candidate with a usable fragment ends
   the run as `SYSTEM_FAILURE` / `execution_error`; a topic found among
   the other candidates is still used, with the errors recorded. The run record also carries the article-pipeline commit, the
   Collector commit, the daily-brief hash and the hashes of the
   acceptance configuration and the rubric.
57. **Output-side safety and spend guard.** Generated text passes the
   same secret-pattern scan as input fragments before it is saved,
   logged or sent to a judge; a hit discards it (only the pattern id and
   count are recorded). The model's raw response text never appears in
   an exception message, log line or record. Commit text and code are
   declared untrusted data in every prompt. Before each paid call a
   conservative worst-case cost is estimated from the UTF-8 byte count
   of all billable input text, the configured maximum output and the
   SDK's retry allowance; a call that does not fit the remaining budget
   is not made. The limit is a best-effort guard, not a guaranteed
   maximum (billing of retried requests is not established). The
   per-run spend limit and the fragment-volume cap are owner
   configuration with no default.

### Functional Requirements — M10: Agent Discoverability

Requirements 58 to 78 are added to the requirements 1 to 57 above. Requirement 57 plus n implements R-n of the goal file. Each entry names
the design decision only. An entry that says "no design decision" adds
nothing to the goal file.

58. **Package before any external write (R-01).** `cross_post/package.py`
   writes `packages/linkedin-YYYY-MM-DD.json` in the Registry store,
   beside the record directory that `REGISTRY_OUTPUT_DIR` names,
   inside `run()` after response validation and the automation-only
   branch and before `publish_post`
   (`linkedin_publisher/daily_publish.py:450`). The call of
   `pick_representative_claim_id` (line 474) moves before `publish_post`,
   so that the package holds `claim_id`. The write is atomic and
   never replaces a file (a temporary file in the same directory, a hard
   link of it to the final name, which fails when the name exists, then
   removal of the temporary file). An existing
   package of the same `content_id` with different content is an error,
   never an overwrite, as `write_record` does for a Registry record, and
   it stops the run before `publish_post`. Any other failed write is
   recorded as a persistence failure and does not stop the LinkedIn
   publication.
59. **Package fields (R-02).** The package also carries `claim_id`,
   `gate_policy`, `gate_version` and `gate_evaluated_at`, captured in
   the run that created the material, because the channel Registry
   records need them (requirement 68). No field holds a placeholder.
60. **One Author call (R-03).** The Author prompt and response gain the
   agent fields `title`, `question`, `claim`, `claim_status` and
   `limits`. `call_model` is called once per new material.
61. **Agent field check (R-04).** `validate_agent_fields()` is a
   separate function. `validate_structured_response`
   (`author/daily_linkedin_author.py:851`) is not changed.
62. **Agent field failure (R-05).** The run report counts the materials
   with `agent_ready: false` and names the reason. The package and the
   delivery rule of R-05 apply in full.
63. **Safety pause (R-06).** The delivery step calls
   `check_safety_pause_state()` (`linkedin_publisher/safety_pause.py:39`)
   before any external write. No second pause mechanism is added.
64. **Runtime workflow (R-07).** A separate change in
   `article-pipeline-runtime`, made before the code, adds three steps
   after the existing commit step and leaves every existing step
   unchanged: commit `packages/`; deliver the channels; commit
   `delivery/` and the channel Registry records. Each new step runs
   under `!cancelled()`, requires the dependency install step to have
   succeeded, and does not depend on the conclusion of the publish
   step. The delivery step also requires a per-channel switch, off by
   default, and a `hashFiles` test on `cross_post/deliver.py`, so the
   step does nothing while the code is absent or every channel is off.
   The existing commit step's condition, read with `gh api` on
   2026-12-17, is `!cancelled() && steps.publish.conclusion != 'skipped'`;
   the executor reads it again. The semantics of `hashFiles` and of step
   conditions, and whether the job has a concurrency group, are not
   verified: the executor checks them in the GitHub Actions
   documentation, and adds a concurrency group in the same change if
   the job has none. One exception to "every existing step unchanged":
   the dependency install step gains `id: install`, so the new steps can
   test its conclusion. The Codex review of `article-pipeline-runtime`
   `1721000..9624684` (2026-12-18) found no change to the existing steps' commands and
   conditions other than this line (YAML comparison; no workflow run was
   observed). The exception was accepted by the architect on
   2026-12-18, by delegation from the Owner.
65. **Delivery states (R-08).** One state file per channel and material
   under `delivery/`. A POST that times out, loses its response, or
   breaks off after sending writes `unknown` and is not repeated in the
   same run. A definite rejection (4xx) is recorded as a failure of the
   channel, not as `unknown`.
66. **DEV duplicate guard (R-09).** No design decision. The adapter lives
   in `cross_post/deliver.py`.
67. **Channel independence (R-10).** Each adapter runs in its own error
   boundary. The run report separates 401 and 403 from 422.
68. **Channel Registry records (R-11).** Each confirmed channel writes a
   record with its own `content_id`: `devto-YYYY-MM-DD`,
   `github-md-YYYY-MM-DD`, `github-pages-YYYY-MM-DD`. The writer and the
   `linkedin-YYYY-MM-DD` guard stay unchanged. `claim_id`, `gate_policy`,
   `gate_version` and `gate_evaluated_at` come from the package,
   `gate_status` is `pass`, and `url` and `published_at` come from the
   channel's confirmed response. `PublicationRecord.platform`
   (`publication_registry/contract.py:37`) gains `devto`, `github_md` and
   `github_pages`. This is a contract change under C-11: an ADR records
   it, and it is not implemented before the Owner accepts it.
69. **Public projection (R-12).** `cross_post/projection.py` copies the
   whitelisted fields and nothing else, and refuses a package whose text
   fields hold a private repository name, a verbatim commit text or a file
   name of the source material. The secret scanner reuses
   `habr_draft/secret_scan.py` as a library (U-05). Before
   `publish_post`, `linkedin_publisher/daily_publish.py` scans the post
   and the agent fields with it. A hit, or a scan that cannot run, stops
   the run: no package is written and nothing is published.
70. **Text equality (R-13).** A stored package that exists and cannot be
   read or used stops the run before the model call and `publish_post`.
71. **DEV disclosure (R-14).** No design decision.
72. **DEV daily limit (R-15).** No design decision.
73. **Switches and removal (R-16).** A runbook documents the removal
   procedure. No removal tool is built.
74. **Archive dry run (R-17).** `cross_post/archive.py --dry-run
   --repo PATH_TO_REGISTRY_DATA_CHECKOUT` rebuilds one package from the `registry-data` history, with no model call and
   no external write.
75. **Public URLs (R-18).** A GitHub Pages record is `confirmed` only when
   a GET of the page returns 200 and the body contains the material's
   `content_id` from the Cite as block. A 200 alone does not confirm.
76. **Not a Collector source (R-19).** No design decision.
77. **Experiment kit (R-20).** Templates and the result record live in
   the private runtime store (U-06). Each session record holds three
   separate fields in addition to the fields of R-20:
   `discovered_unaided` (the task gave no title, author or URL; a
   session that was given the URL counts as delivery or extraction only,
   never as discovery), `claim_understood` (claim, evidence and limits
   match the package, mismatches counted) and `used_with_source` (the
   answer used the knowledge and named the material as its source).
78. **One renderer (R-21).** No design decision.

## UI/UX Specification

No traditional UI. The Telegram bot (M5) is the only owner-facing
surface: Russian text, message-based (no inline buttons assumed —
reply-text parsing, matching `analyzer/scripts/telegram_bot.py`'s
existing pattern), covering Owner Verdict prompts, Change Proposal
approve/reject, Weekly reports, and alerts.

## API Design

- **LinkedIn**: `w_member_social` scope, personal-profile posting via the
  Share on LinkedIn product (ADR-0049). No partner review needed.
- **Telegram Bot API, M4**: a standalone one-way `sendMessage` call (bot
  token + chat ID) delivering the Habr draft hand-off — no dependency on
  `[B-065]` or the shared transport; FR20 explicitly rules out any
  round-trip for this milestone.
- **Telegram Bot API, M5**: `sendMessage` plus cron-polling `getUpdates`
  (no webhook, matching this ecosystem's GitHub-Actions-cron pattern) —
  via the shared ToolTempest transport once `[B-065]` lands.
- **Google Drive/Docs API**: read-only access to the owner's existing
  per-Habr-article folders, via a new service-account credential scoped
  to article-pipeline specifically (net-new, per requirement 21).

## Data Model

New JSON-file-backed stores, one directory per component, matching this
project's existing convention (`evidence_package/output/`,
`strategy_layer/output/`) — no database introduced:

| Directory | Written by | Key fields |
|---|---|---|
| `publication_registry/output/` | M2/M4 | `content_id`, `platform`, `url`, `published_at`, `claim_id`, `gate_policy`, `gate_version`, `gate_status`, `block_reason`, `gate_evaluated_at` |
| `verdict/output/` | M3 | `content_id`, `verdict_type`, `received_at`, comment |
| `weekly/output/` | M6 | immutable per-run snapshot; `verdict_status` per publication; `PatternCandidate[]` |
| `change_proposals/output/` | M7 | `target_prompt_version`, per-channel `prompt_version`, proposed diff, `status` (`pending`/`applied`/`STALE`/`rejected`) |
| Habr draft run output (directory name and component fixed at plan time; location set by an environment variable, requirement 50) | M9 | per attempt: one immutable draft file; per run: one run outcome record — topic and selection basis, per-attempt check results, enrichment status, terminal outcome, report text |
| `packages/` (Registry store, private `registry-data`) | M10 | `content_id`, `claim_id`, `gate_policy`, `gate_version`, `gate_evaluated_at`, `agent_ready`, agent fields, post |
| `delivery/` (private `registry-data`) | M10 | per channel and material: state (`ready`, `unknown`, `confirmed`), external `id`, URL |
| `publication_registry/output/` channel records | M10 | `devto-YYYY-MM-DD`, `github-md-YYYY-MM-DD`, `github-pages-YYYY-MM-DD`; `platform` `devto`, `github_md`, `github_pages` |

## Security Considerations

- LinkedIn token, Telegram bot token, and the new Google Drive
  service-account key are secrets — stored as GitHub Actions secrets,
  matching Collector's existing CI credential pattern. No credential is
  committed to the repo.
- Telegram `getUpdates` must filter to the owner's configured `chat_id`
  only, silently dropping any other sender — the same protection
  `analyzer/scripts/telegram_bot.py` already implements, since a bot
  token alone gives no per-bot allowlist on Telegram's side.
- Google Drive access is read-only and scoped to the owner's existing
  Habr-article folders — no write/delete capability needed by this
  pipeline.
- M9 fetches repository content through the existing read-only GitHub
  credential; it creates no new token without a recorded, demonstrated
  need (requirement 44). The credential is not exposed under
  `GH_TOKEN`/`GITHUB_TOKEN` (ADR-0056 point 6).
- M9's attempt files and run outcome record persist only where the
  runtime repository's own boundary allows (ADR-0062, ADR-0066), never in
  this public repository. Fragments come only from the owner-approved
  allow-list of public repositories (requirement 54), so private
  repository content is not an input; the owner's calibration reference
  text is never persisted (requirement 55).
- The DEV.to API key and the deploy key of the public repository live
  only in the private runtime's secrets. The public repository holds no
  secret, no private repository name and no reasoning text (C-03). The
  deploy key has write access to that one repository and nothing else
  (C-08).
- The secret scanner finds credential patterns only. Other private data
  is excluded by building the projection from a whitelist (R-12).
- A real model call, a real DEV.to post, the creation of the public
  repository and enabling a channel need the Owner's separate word
  (C-04).

## Test Plan

Per universal rule WR-6, the following mechanisms, whose whole job is a
judgment or a trigger under specific conditions, need a test written first,
not after:

- Quality Gate's three-outcome state machine (`QUALITY_BLOCK` vs.
  `SYSTEM_FAILURE`, and the `HEALTHY→DEGRADED→RECOVERED` transition-only
  alerting) — write the transition tests before the implementation.
- `SAFETY_PAUSE`'s trigger (one `trash` verdict) and its independence
  from ordinary `QUALITY_BLOCK`/bootstrap-block events — a test proving a
  normal block never opens the circuit.
- Change Proposal optimistic concurrency: a test proving a proposal whose
  `target_prompt_version` has moved goes `STALE` and is never applied.
- `PatternCandidate`'s `OBSERVE_ONLY` default: a test proving no Change
  Proposal is drafted while `action_policy: disabled`, regardless of how
  high `occurrence_count` climbs.
- M9's outcome state machine (requirements 48 and 51): tests written
  first proving that a failed executed check is `QUALITY_BLOCK` and
  triggers correction; that exhausting 2 correction cycles ends
  `BLOCKED` with all attempt files preserved; that a check that could
  not execute (including an unset threshold) ends `SYSTEM_FAILURE`, is
  never counted as a pass or as a content failure, and does not consume
  a cycle; that a Linkup failure changes none of the above; and that
  `INTERNAL_DRAFT_READY_FOR_OWNER_REVIEW` is reachable only when L1,
  (a), (b) and Q all passed and its report carries the non-approval
  statement of requirement 49.
- Per universal rule WR-6, tests come first for the delivery state machine,
  whose whole job is a judgment under specific conditions (requirements 65,
  66 and 75): a failed POST ends `unknown` and is not repeated; DEV is not
  POSTed when the listing walk is incomplete; a Pages response of 200 with
  another `content_id` is not `confirmed`; the package exists when
  `publish_post` raises; delivery runs after `SKIPPED_ALREADY_PUBLISHED`,
  `FAILED` and a token stop; `call_model` is called once per new material.
  A test carries the requirement id in its name, for example
  `test_R_01_package_saved_before_publish`. Everything else follows this
  project's convention: real-data validation once each part is built.

Everything else follows this project's existing convention: real-data
validation once each milestone's mechanism is implemented (matching
every existing component's own "tested on real data" bar), not mocked
end-to-end.

## Milestones

### M1: Publication Registry
- [ ] Registry schema + writer, gate-metadata fields included from day one
  verify: real Registry write from a real (even bootstrap-gated) M2 run
  done-when: one real publication record exists with all required fields
  status: done-when met: the record `output/linkedin-2026-09-26.json` on the `registry-data` branch of `article-pipeline-runtime` holds all ten fields of `PublicationRecord` (`gh api`, read 2026-12-26)
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M2: LinkedIn Auto-Publish (bootstrap-gated)
- [ ] Bootstrap gate wiring (reuse `pre_filter.py`, `gate_policy=bootstrap`), LinkedIn API publish, token-expiry alert, `SAFETY_PAUSE` circuit breaker
  verify: one real, fully automatic LinkedIn post on real data, no manual step
  done-when: Registry shows one real `gate_policy=bootstrap`/`gate_status=pass` record with a live LinkedIn URL
  status: done-when met by the same record as M1. The `SAFETY_PAUSE` trigger and proactive token-expiry alerting are not built (`docs/ARCHITECTURE.md`)
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M3: Owner Verdict Capture (LinkedIn)
- [x] Verdict event stream, `content_id`-keyed, no lifecycle coupling
  verify: a verdict recorded for a real M2 publication, and a Weekly snapshot with no verdict yet for another
  done-when: both a `recorded` and a `missing` `verdict_status` are demonstrated
  status: done — `verdict/` package (contract.py, writer.py) built and tested (15/15); `verdict/demonstrate_m3.py` recorded a real verdict against real M2-published `content_id` `linkedin-2026-09-29` and confirmed zero verdict records for real `content_id` `linkedin-2026-09-28` (both real registry-data-branch records, not synthetic) — both `recorded` and `missing` `verdict_status` outcomes demonstrated directly via `read_verdicts()`, satisfying done-when exactly as stated. The verify line's "Weekly snapshot" phrasing is illustrative, not literal: M6 (Weekly Snapshot & Pattern Detection) is separate, not-started scope — not required by done-when's own wording, and not built here.
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M4: Habr Manual Outbox + Edit Capture
- [ ] Telegram draft hand-off, Google Drive credential + client (new), draft/final diff → Evidence
  verify: one real Habr draft delivered, one real owner edit captured as a diff-based Evidence record
  done-when: an Evidence record exists linking a real `-draft`/`-final` pair
  status: in progress — FR18/19/21 built: `habr_edit_capture/` component (Drive read via `google-api-python-client`, `difflib.unified_diff`-based diff capture, dedup on the `-final` file's Drive `modifiedTime`, explicit `has_changes` for a zero-diff/unedited-draft capture — `docs/adr/0060-habr-edit-capture-as-its-own-component.md`), branch-separated output (`habr-edit-capture-data`, same reasoning as ADR-0055's `registry-data`), 34/34 unit tests passing against synthetic Drive data. Its scheduled workflow (`habr-edit-capture.yml`) was removed from the tree on 2026-12-09 (`git log --diff-filter=D --oneline -- .github/workflows/habr-edit-capture.yml` shows the removal). A 2026-10-01 Outcome-traceability trace found four separate, independently confirmed gaps on FR17's own path — fixing one does not fix the others: (1) no working Habr draft-generation entry point exists (`strategy_layer/run_habr_pilot.py` is throwaway, hardcoded to a stale manifest date — filed as `docs/BACKLOG.md`'s `[B-071]`); (2) separately, nothing anywhere decides *when* generation should run — zero `.github/workflows/` entries reference anything Habr-related, confirmed directly; (3) separately again, FR17's own `send_habr_draft()` (`habr_edit_capture/telegram_send.py`) is built and unit-tested but has zero real call sites anywhere in this codebase, confirmed by direct grep — fixing (1) and (2) would not by itself make this call fire; (4) no workflow in this repository runs `habr_edit_capture/`, because `habr-edit-capture.yml` was removed from the tree on 2026-12-09 (`git grep -n -i habr_edit_capture -- .github` prints nothing); separately, `gh secret list --repo mikkiola/article-pipeline` confirmed in that trace (not re-checked as of 2026-10-08) that neither `HABR_DRIVE_SERVICE_ACCOUNT_KEY_JSON` nor `HABR_DRIVE_ROOT_FOLDER_ID` exists as a repo secret, and the owner has not shared her real per-Habr-article Drive folder with a service account that doesn't exist yet either. Not yet satisfied: verify's "one real Habr draft delivered" and done-when's "a real `-draft`/`-final` pair" both require all four gaps above to close, not just `[B-071]` (gap 1) alone.
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M5: Telegram HITL Bot
- [ ] Consume ToolTempest shared transport (blocked on `[B-065]`/ADR-0051), Russian message formatting for all four responsibilities
  verify: one real send + one real receive round-trip against the owner's real Telegram chat
  done-when: an Owner Verdict, a Change Proposal approval, and a Weekly report have each been delivered and parsed correctly at least once
  status: blocked on `[B-065]`
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M6: Weekly Snapshot & Pattern Detection
- [ ] Immutable per-run snapshots, `verdict_status`, `PatternCandidate` in `OBSERVE_ONLY`
  verify: two consecutive Weekly runs, confirming the first snapshot is never overwritten by the second
  done-when: a `PatternCandidate` accumulates a real `occurrence_count` with no Change Proposal drafted while `action_policy: disabled`
  status: not started
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M7: Change Proposal Mechanism
- [ ] Per-channel `prompt_version` tracks, optimistic concurrency, LLM-drafted diffs, terminal STALE
  verify: one proposal applies cleanly; one proposal (targeting an already-moved version) goes STALE and is confirmed never applied
  done-when: both outcomes are demonstrated on real (not synthetic) prompt versions
  status: not started
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M8: Quality Gate (Real R6)
- [ ] Full 5-condition R6 rule, three-outcome state machine, transition-based alerting — blocked on Path B Claim Extraction (separate future `/spec`)
  verify: R6 correctly passes a real Claim meeting all five conditions and blocks one missing any single condition
  done-when: `gate_policy=R6` records appear in the Registry for new publications, with M2-M7's `bootstrap` records unchanged
  status: blocked on Path B Claim Extraction (not yet spec'd)
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### M9: Habr Draft Automation
- [ ] Draft generation from Collector data and fetched fragments, L1/(a)/(b)/Q checks, bounded revision (2 correction cycles), immutable attempt files and run outcome record, non-approval report
  verify: one real run end to end on real data, with the run report showing each of L1, (a), (b) and Q executed and the terminal outcome recorded
  done-when: the saved report of a real run carries a terminal outcome from requirement 48; any `BLOCKED` run has all attempt files preserved; the report states it is not publication approval. Production acceptance is not declared validated until the Q threshold (and each unset (a) value) is calibrated by the owner
  status: code and unit tests written 2026-10-15 (`habr_draft/`; model and GitHub calls mocked in tests); no real run, no paid call, workflow not added to the runtime repository. Requirements 42-57. Real run blocked on the preconditions listed in ADR-0069 and the open items below
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### Sprint 1: M10 runtime workflow and schema contract
- [ ] Runtime workflow steps for packages, delivery and delivery state, every channel off (risk: high)
  verify: read the workflow in `article-pipeline-runtime` with `gh api`; the new steps skip while `cross_post/deliver.py` is absent
  done-when: requirement 64 holds on the runtime's default branch and the existing steps are unchanged except the `id: install` exception in 64; the Owner permitted the push of the runtime change
  status: on the runtime default branch since 2026-12-18 (commit 9624684 of `article-pipeline-runtime`); not yet reviewed
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0
- [ ] `PublicationRecord.platform` extension and its ADR (risk: high)
  verify: `python3 -m pytest publication_registry -q`, including a record per new platform value
  done-when: the Owner accepted the exact schema change; the ADR is Accepted; existing records still validate
  status: Owner accepted the exact change on 2026-12-18 (devto, github_md, github_pages); ADR-0079 Accepted; `publication_registry/contract.py` and a test per value written; not yet reviewed
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### Sprint 2: M10 package, Author fields, projection and renderer
- [ ] Package written before `publish_post`, and the Author agent fields (risk: high)
  verify: tests R_01 to R_05, offline, with `call_model` simulated
  done-when: requirements 58 to 62 are MET by the reviewer from tool records
  status: written, not yet MET: `cross_post/package.py`, `author/daily_linkedin_author.py` (`validate_agent_fields`, prompt blocks) and `linkedin_publisher/daily_publish.py` changed, with tests R_01 to R_05. The package path is `packages/linkedin-YYYY-MM-DD.json` in the Registry store; a missing agent field leaves `agent_ready: false` and the run report carries `agent_not_ready_materials` and the reason code. The pinned hash of the idea_fallback prompt in `author/test_daily_linkedin_author.py` changed because that prompt now asks for the five agent fields. A retry after a failed LinkedIn publication reuses the stored package text and makes no model call. Two external review passes ran and each returned two HIGH defects; the four are fixed, and the fixes of the second pass had an internal review only (Owner, 2026-12-24). A stored package that exists and cannot be used, or that another run saved with other content, stops the run before LinkedIn (tests R_13 in `linkedin_publisher/test_daily_publish.py`). Open findings: `docs/BACKLOG.md` [B-091]
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0
- [ ] Public projection, one renderer and the secret scan (risk: high)
  verify: tests R_12, R_13, R_21
  done-when: requirements 69, 70 and 78 are MET by the reviewer from tool records
  status: written, not yet MET: `cross_post/projection.py` (whitelist projection, secret gate over `habr_draft/secret_scan.py`) and `cross_post/render.py` (one renderer: Markdown, JSON, DEV body), with tests R_12, R_13, R_21. `PublicConfig` (author, license, license URL, Pages base URL, AI disclosure) has no default and is supplied by the delivery step (Sprint 3); the Pages path of a material is `materials/linkedin-YYYY-MM-DD.html`. No Owner value for the public author name or the Pages base URL exists yet. The projection refuses a package whose text fields hold a private repository name, a verbatim commit text, or a file name of the source material; a commit text shorter than 12 characters and every file name are matched as whole words, so a common word that is also such a name holds the material (`python3 -m pytest cross_post -q -k R_12`). A post that holds a `## Claim` line or starts with `---` is refused by the renderer, so such a material is not delivered. The only production caller of `build_projection` and `check_public_values` is `cross_post/deliver.py` (`grep -rn build_projection cross_post`), which has not run for real, and the LinkedIn post is not covered by that check. The secret scan does run on the post and the agent fields before LinkedIn (tests R_12 in `linkedin_publisher/test_daily_publish.py`). A repository name of any length refuses a text that holds it as a word. A stored package whose mode differs from the brief of its date stops the run before LinkedIn with the diagnostic `stored_package_mode_mismatch`. The external review passes of this item ran (see the item above)
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### Sprint 3: M10 delivery adapters
- [ ] Adapters for DEV.to, GitHub Markdown and GitHub Pages, with simulated APIs (risk: high)
  verify: tests R_06 to R_11, R_14, R_15, R_18
  done-when: requirements 63, 65 to 68, 71, 72 and 75 are MET by the reviewer from tool records
  status: written, not yet MET: `cross_post/deliver.py` with `cross_post/test_deliver.py` (`python3 -m pytest cross_post -q`: DEV and Pages simulated, a local bare Git repository as the public repository; no real run). DEV gets at most one publication per UTC day, newest material first; the GitHub channels get every pending material. A page is confirmed by the `content_id` in its Cite as block, and a DEV article only when it is not marked unpublished and carries a `published_at` that reads as a date or a time (a date without a time passes, BACKLOG B-093). Two external review passes ran; the Owner accepted the remaining findings as MEDIUM on 2026-12-25 (BACKLOG B-094). Packages with `origin` other than `known` are held. A material whose text holds `{{` or `{%` is held, because DEV and Jekyll run it as template code. The runtime workflow does not yet pass `CROSSPOST_AUTHOR`, `CROSSPOST_LICENSE`, `CROSSPOST_LICENSE_URL`, `CROSSPOST_PAGES_BASE_URL`, `CROSSPOST_AI_DISCLOSURE`, `CROSSPOST_PUBLIC_REPO_DIR`, `CROSSPOST_PUBLIC_REPO_WEB_URL` or `CROSSPOST_DEVTO_API_KEY` (Sprint 5); with a channel on and these absent, the step fails and writes nothing outside
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### Sprint 4: M10 archive dry run, experiment kit and runbook
- [ ] Archive dry run, experiment templates and the runbook (risk: low)
  verify: `python3 cross_post/archive.py --dry-run --repo PATH_TO_REGISTRY_DATA_CHECKOUT`; the Owner reads the templates and the runbook
  done-when: requirements 73, 74, 76 and 77 are MET or PARTIALLY MET with the missing evidence named
  status: written, not yet MET: `cross_post/archive.py --dry-run --repo PATH_TO_REGISTRY_DATA_CHECKOUT` (on 2026-12-25, over a copy of `registry-data`: 36 pairs, one package built, nothing written; the archive package is not checked by the live package builder, which needs fields the history does not hold) and `docs/runbook-agent-channels.md`. Requirement 76: the runtime workflow gives Collector the repositories article-pipeline, collector, tooltempest, radar, archi-kg and brain; `engineering-knowledge` is not among them; the Owner confirms. Requirement 77: the templates are a draft outside the repository, for the private runtime store; no session record exists
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

### Sprint 5: M10 Owner-gated acceptance
- [ ] Public repository and deploy key, first real run, enabling the channels, the experiment (risk: high)
  verify: the Owner sees the public URLs; a rerun creates no duplicate; the experiment ran on days 1, 3 and 7
  done-when: the technical result of section 9 of the goal file is PASS and the experiment results are recorded
  status: not started; every step needs the Owner's separate word
  drift: goal 0.0, constraint 0.0, scope 0.0, combined 0.0

## Acceptance

Rows exist for requirements 58 to 78 (M10). Rows for requirements 1 to 57 are added when those milestones are planned as sprints. Check commands marked "tests" run
`python3 -m pytest author cross_post linkedin_publisher publication_registry -q -k ID`
where `ID` is the requirement id of the goal file with `-` written as
`_`, for example `R_01`. `author` comes first: `python3 -m pytest linkedin_publisher publication_registry author -q` ends with a collection error on b8afb59, because two modules share the bare name `contract`. A requirement that no command checks names its
source.

| Requirement | Check command | Expected result |
|---|---|---|
| 58 (R-01) | tests R_01; read the workflow step order | package file exists when `publish_post` raises; packages commit before delivery |
| 59 (R-02) | tests R_02 | package holds the listed fields, none a placeholder |
| 60 (R-03) | tests R_03 | `call_model` called once per new material; real generation by the Owner's word |
| 61 (R-04) | tests R_04 | each invalid agent field is rejected, a valid set passes |
| 62 (R-05) | tests R_05 | LinkedIn publishes; package has `agent_ready: false`; no new-channel delivery |
| 63 (R-06) | tests R_06 | `SAFETY_PAUSE` open: zero external calls |
| 64 (R-07) | tests R_07; read the runtime workflow with `gh api` | new steps run after a failed or skipped publish step; existing steps unchanged except the `id: install` exception in 64 |
| 65 (R-08) | tests R_08 | `unknown` is not success; no second POST in a run |
| 66 (R-09) | tests R_09 with a simulated API | no POST on an incomplete listing walk; a found article becomes `confirmed` |
| 67 (R-10) | tests R_10 | one adapter failing leaves the others delivered; 401, 403 and 422 counted apart |
| 68 (R-11) | tests R_11; `python3 -m pytest publication_registry -q` | channel records valid; the `linkedin-YYYY-MM-DD` record unchanged; the Owner accepted the schema change |
| 69 (R-12) | tests R_12 | forbidden fields never appear; a planted credential pattern stops all writes of the material |
| 70 (R-13) | tests R_13 | text equals the post outside the differences R-13 lists; the DEV `canonical_url` points to the GitHub Pages page |
| 71 (R-14) | tests R_14; the Owner sees the real article | `ai_disclosure_level` is `fully_autonomous`; disclosure line present |
| 72 (R-15) | tests R_15 | second DEV publication in a day refused; new before archive |
| 73 (R-16) | tests R_16; the Owner reads the runbook | switch off stops a channel; removal procedure documented |
| 74 (R-17) | `python3 cross_post/archive.py --dry-run --repo PATH_TO_REGISTRY_DATA_CHECKOUT` | one package rebuilt; zero model calls; zero external writes |
| 75 (R-18) | tests R_18; the Owner opens the URLs | 200 with the expected `content_id`; URLs open without sign-in |
| 76 (R-19) | read of the Collector source configuration, whose file the executor names in the plan | the repository `engineering-knowledge` is absent; the Owner confirms |
| 77 (R-20) | session records on days 1, 3 and 7; the Owner | three fields recorded per session; control session before the first publication |
| 78 (R-21) | tests R_21 | one function produces every representation; no second renderer |

## Owner Decisions

- Goal G106 applies to milestone M10 only; the rest of this SPEC keeps
  the goal G057 (Owner, 2026-12-18, `CURRENT_MISSION.md`).
- The plan, revision 2 (its header cites goal version 0.1.1; version
  versions 0.1.2 and 0.1.3 change only section 2 and OPEN-01), approved by the Owner in the
  project thread on 2026-12-18; the repository holds no record of the
  approval. It fixes the package before
  `publish_post` (requirement 58), the channel `content_id` names and
  the `platform` proposal (68), the runtime steps and per-channel
  switches (64), Pages confirmation by `content_id` (75), and the three
  experiment fields (77).
- The Owner accepted the exact schema change under C-11 (68) on
  2026-12-18; ADR-0079 records it.
- A push, a real run, a real publication, the creation of the public
  repository and its deploy key, and enabling each channel need the
  Owner's separate word (goal file C-04, C-05).
- Agent proposals not in the approved plan, for the Owner's review:
  moving `pick_representative_claim_id` before `publish_post`, the
  atomic package write and the error on a package with different
  content (58), the package fields `claim_id`, `gate_policy`,
  `gate_version` and `gate_evaluated_at` (59), the safety pause call
  (63), the `id` of the dependency install step in the workflow, and the
  concurrency group check (64).

## Open Questions / Decisions Needed

- Habr-multiple-articles-per-day: the `YYYY-MM-DD-draft`/`-final`
  naming convention assumes at most one Habr article per calendar day.
  If the owner ever publishes more than one on the same date, the
  convention needs a disambiguator (slug or sequence suffix) — flagged
  by the owner herself during this interview, not yet confirmed as a
  real scenario.
- Path B Claim Extraction's own design (M8's blocking dependency) is
  explicitly out of this spec's scope — a separate `/spec` interview,
  per the owner's own decision this session.
- ToolTempest's shared Telegram transport (M5's blocking dependency,
  `[B-065]`/ADR-0051) is implementation work in a different repository,
  tracked but not designed here.
- The exact real threshold values for `PatternCandidate.threshold` and
  the prompt-fix-confirmation window are deliberately not set anywhere
  in this spec (ADR-0052) — they are owner policy, set later from real
  operating data, not a default this spec should guess at.

M9 (Habr Draft Automation) — opened 2026-10-15:

- **Q threshold — open calibration item (owner).** The numeric
  Q-acceptance threshold is not set. It requires owner confirmation
  against real examples, today's manual article included, before it is
  final. Does not block planning or building the check; blocks declaring
  production acceptance validated.
- **(a) values — open calibration item (owner).** Habr's rules give no
  number for "wall of text", a "long" code block or a "large" image; each
  value the machine-checkable parts need is unset (requirement 51).
- **Unset threshold ends the run as `SYSTEM_FAILURE` — owner statement
  2026-10-15.** `q_threshold_unset` is a missing-configuration state,
  distinguished from a service outage in reports and analytics, with no
  new status (requirement 55). Production mode stops before any paid
  call; calibration mode is the separate, owner-approved way to obtain
  scores.
- **GitHub credential in the unattended runtime — precondition.**
  Requirement 44 (i)-(iii). Not confirmed.
- **Which repositories may supply a fragment — decided 2026-10-15.**
  Requirement 54: owner-approved allow-list of public repositories only.
  Open remains the owner's recorded content-safety and authorship checks
  for each entry (a precondition of the first real run).
- **Relation between FR17's Telegram hand-off and the Google Docs
  hand-off — decided 2026-10-15 for M9.** Telegram is a one-way
  notification of a completed result (status and a stable reference to
  the committed artifacts, not the draft text); Google Docs remains the
  destination for review and is written by the architect chat's tools,
  outside this pipeline. The production runtime has no access to that
  connector and no Drive/Docs mechanism is added. FR17 itself is
  unchanged.
- **Alerting for M9's `SYSTEM_FAILURE`.** M8's immediate Telegram alert
  and transition-based alerting (requirement 40) are not extended to M9
  by this spec; M5, the alert transport, is blocked on `[B-065]`.
- **Whether the MVP performs Linkup enrichment at all.**
  `evidence_package/driver.py` runs only the search phase; assigning a
  status and source to a result is an interactive step today, so no
  automated path from a Linkup result to a verified item exists.
  Requirement 47 fixes only what a failure or absence means.
- **Closing `[B-071]` — criteria confirmed 2026-10-15, BACKLOG not
  edited.** (1) The entry point runs on current Collector data without a
  hardcoded manifest date; (2) each run saves a draft and a report with a
  run ID, check results and a final status; (3) in a test end-to-end run
  claims trace back to source data and approved code, and failed checks
  are never disguised as passing; (4) private code never reaches the
  material. Having an entry point does not close the item, publication is
  not approved by it, and it does not replace M9's own completion
  criteria.
- **Documents this spec does not edit and that now lag.**
  `docs/adr/0042-*` states the `human-text` practice has no file under
  `~/.claude/skills/`; a `SKILL.md` for it now exists under
  `~/.claude/skills/synced/`. A separate documentation task reconciles
  them.

M10 (Agent Discoverability) — opened 2026-12-18:

- **Author model and budget (U-01).** Not verified. The Owner's word is
  needed before the first real generation (goal file C-04).
- **Third-party license text (U-07).** Whether verbatim text of sources
  with a third-party license enters a post is not verified; it is
  settled before the first publication.
- **GitHub Pages build trigger (U-04).** Whether a push by deploy key
  triggers a Pages build is an assumption, checked by requirement 75.
- **DEV.to limits.** Rate limits and create idempotency are not in the
  published schema. Requirement 66 does not depend on them.
- **Where the experiment results live (U-06).** The executor chooses a
  place in the existing runtime store.
- **Goal file R-07 wording.** R-07 says that the existing commit step
  does not depend on the publish outcome. Its condition reads
  `steps.publish.conclusion != 'skipped'`, so it does not run when an
  earlier failed step skips the publish step. Requirement 64 adds new
  steps that do not depend on the publish conclusion.
