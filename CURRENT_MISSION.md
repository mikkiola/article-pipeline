# Current Mission

## GOAL
ID: G057
Title: see SYSTEM_GOALS.md, G057
Source: ../SYSTEM_GOALS.md
Goals commit: 344625d415d1a086d8a30341957fff7c10118a53
Reference: docs/PROJECT.md

## NOW
Deliver the daily material to DEV.to, GitHub Markdown and GitHub Pages from one
stored package with no extra LLM call, and run the discoverability experiment.
Specification: [docs/goals/article-pipeline-goal-agent-discoverability-v0.1.1.md](docs/goals/article-pipeline-goal-agent-discoverability-v0.1.1.md).

## CURRENT STEP
Mission switched by the Owner on 2026-12-18. The Owner approved the plan on the
same day (the plan file is outside the repository). The link to G057 follows her
conditional instruction of the same message ("if it fits, use the existing ID");
the fit is an interpretation, and section 2 of the goal file, which says that no
goal is assigned, predates it. Implementation has not started (`git ls-files
cross_post` prints nothing). SP-7 requires an active SPEC for this work (it
publishes externally, touches secrets and access, and adds a contract); the
session MUST NOT start `/spec` and waits for the Owner's command (SP-2). First
change after the SPEC: the runtime workflow steps, channels off.

## DONE WHEN
- The technical result of section 9 of the goal file is PASS, with all of its
  conditions: requirements R-01 to R-21 are each MET, the independent review has
  no blocking finding, one `agent_ready` material is delivered to the four
  channels, a rerun creates no duplicate, and the Owner accepted the schema
  change under C-11.
- The experiment R-20 ran on days 1, 3 and 7 after the first delivered
  material, and its results are recorded.

## IN SCOPE
- the `cross_post` package
- the agent fields of the Author, and the package write in
  `linkedin_publisher/daily_publish.py`
- the new `platform` values of `PublicationRecord` and the ADR for them. The
  names `devto`, `github_md` and `github_pages` are the proposal in point 5 of
  the approved plan; the Owner accepts the exact change under C-11
- the new steps of the runtime workflow (separate repository, separate change,
  before the code)
- the public repository `engineering-knowledge`, after the Owner's permission
- SPEC entries, ADRs and the runbook for this work

## OUT OF SCOPE
- the order of the LinkedIn token check, the schedule, writer semantics,
  `pre_filter`, the Collector adapter
- [B-069], [B-073], [B-076] and any new `gate_status` value
- bulk delivery of the archive
- analytics, GitHub traffic, monetization, new models, new services
- the Habr track
- any push other than one the Owner approves explicitly

## BLOCKERS
- A SPEC for this work does not exist; the Owner starts `/spec` (SP-2, SP-7).
- The Owner decides: creation of `engineering-knowledge` and its deploy key; the
  first real run (the model, the credential source and the cost are named
  first); enabling each channel.
- Open facts U-01 to U-07 of section 8 of the goal file, including the Author
  model and budget (U-01) and the third-party license check (U-07), are not yet
  established.

## PREVIOUS MISSION (G057, run outcomes and workflow persistence): superseded, not DONE
The Owner switched the active task on 2026-12-18 (MC-5). `STATUS` was not set
to `DONE`: two items of its `DONE WHEN` have no observation. They are tracked
in [B-090]. The full text is shown by `git show 7ce7f0b:CURRENT_MISSION.md`.

## PREVIOUS MISSION COMPLETION (G057 restore of the daily LinkedIn auto-publish, historical — superseded by this mission)
DONE WHEN was satisfied by the first scheduled run after the fixes:
- Workflow run `37088686351` (`linkedin-daily-publish.yml`, event `schedule`,
  `headSha` `1d51f76`, created 2026-10-03T02:07:30Z) concluded `success`. Its
  publish-step log contains
  `Published: https://www.linkedin.com/feed/update/urn:li:share:7511970282216210432/`.
- Registry record `linkedin-2026-10-03` on `registry-data` has
  `gate_status: pass` and `block_reason: null`.
- Post visibility on LinkedIn: confirmed visible by the Owner on 2026-10-06; not independently checked by Claude. The
  closure rests on the run log and the Registry record above, which already
  satisfy DONE WHEN.

The next three scheduled runs (`37172049384` for 2026-10-04, `37254188010` for
2026-10-05, `37407583220` for 2026-10-06; all on `1d51f76`) each logged
`Automation-only day detected (selected_cluster='radar-vault')` and published
nothing. Checked against commit authorship, those skips were correct: the only
commits in those windows were `github-actions[bot]` Collector data commits,
`Radar Bot` commits, and one `vault backup:` commit that touched only
`.obsidian/graph.json`; no manual engineering commit existed in any tracked
repository. Caveat for 2026-10-06: the only non-bot commit in the window was an
automatic vault-backup commit under the Owner's name, touching only
`.obsidian/graph.json`. The model classified the day correctly but could not see
authors or file names, only commit subjects, stated Why/Effect lines and counts.
The model's own stated
reasoning for those days was not persisted and was not reviewed.

Residual risks found while closing, recorded as `[B-072]` and `[B-073]` in
`docs/BACKLOG.md` with per-claim evidence status, not fixed there.
Status as of 2026-10-20: `[B-072]` is closed (owner-accepted code, test and
workflow-YAML evidence; the optional pre-publish early detection was declined),
`[B-073]` stays open and untouched, and `[B-079]` (P3, informational: the Habr
path's handling of a schema mismatch, revisit when the Habr runtime workflow is
deployed) was opened from the `[B-072]` investigation. Live status is kept in
`docs/BACKLOG.md`.

This says nothing about whether the referenced goal (G057) is itself achieved
— that remains an owner decision, not implied by this mission's completion,
per the Mission Harness section's own Mission-Done-≠-Goal-Achieved rule.
`SYSTEM_GOALS.md` is not modified.

## PREVIOUS MISSION COMPLETION (B-058, historical — superseded by this mission)
DONE WHEN is satisfied: all four of [B-058]'s checkboxes are checked and the
entry is closed in `docs/BACKLOG.md` (commit `5ab85f9`, `Closes: B-058`).
This says nothing about whether the referenced goals (G052/G055) are
themselves achieved — that remains an owner decision, not implied by this
mission's completion, per the Mission Harness section's own
Mission-Done-≠-Goal-Achieved rule.

## PREVIOUS MISSION COMPLETION (M3, historical — superseded by this mission)
DONE WHEN is satisfied: SPEC.md's M3 checkbox is checked (`[x]`) and its
`status:` line reads `done`, per commits `07aec0e` (verdict/ package,
15/15 tests, real demonstration against real M2-published `content_id`s
`linkedin-2026-09-29`/`linkedin-2026-09-28`) and `23c216b`
(docs/ARCHITECTURE.md's Owner Verdict Capture row). This says nothing
about whether the referenced goals (G061/G064) are themselves achieved
— that remains an owner decision, not implied by this mission's
completion, per the Mission Harness section's own
Mission-Done-≠-Goal-Achieved rule.

## STATUS
ACTIVE

## SCOPE RULE
Discovered issues, ideas, opportunities, cleanup, refactors, and future work do not
become part of the current mission unless they are required by DONE WHEN or
explicitly added to IN SCOPE. Otherwise record them in the appropriate
backlog/state mechanism and continue the current mission.
