# Current Mission

## GOAL
ID: G106
Title: see SYSTEM_GOALS.md, G106
Source: ../SYSTEM_GOALS.md
Goals commit: 9fc8917797e73e4e96307371affb238e9265d8ec
Reference: docs/PROJECT.md

## NOW
Deliver the daily material to DEV.to, GitHub Markdown, and GitHub Pages from one
stored package, with no extra LLM call. Run the discoverability experiment. The
requirements are in
[docs/goals/article-pipeline-goal-agent-discoverability-v0.1.2.md](docs/goals/article-pipeline-goal-agent-discoverability-v0.1.2.md).

## CURRENT STEP
Wait for the Owner to start `/spec` (SP-2). This work needs a SPEC (SP-7): it
publishes externally, touches secrets and access, and adds a contract. You MUST NOT
write code before the SPEC exists. `git ls-files cross_post` prints nothing. After
the SPEC, you MUST change the runtime workflow first, with every channel off.

## DONE WHEN
- Section 9 of the goal file gives the technical result PASS. All of these hold:
  requirements R-01 to R-21 are each MET; the independent review returns no
  BLOCKER and no HIGH finding; one `agent_ready` material is delivered to the four
  channels; a rerun creates no duplicate; the Owner accepts the schema change
  under C-11.
- The experiment R-20 runs on days 1, 3, and 7 after the first delivered material,
  and its results are recorded.

## IN SCOPE
- The `cross_post` package.
- The agent fields of the Author, and the package write in
  `linkedin_publisher/daily_publish.py`.
- New `platform` values of `PublicationRecord`, and the ADR for them. The names
  `devto`, `github_md`, and `github_pages` are a proposal (point 5 of the approved
  plan). The Owner accepts the exact change under C-11.
- New steps of the runtime workflow, as a separate change in the runtime
  repository, before the code.
- The public repository `engineering-knowledge`, after the Owner's permission.
- SPEC entries, ADRs, and the runbook for this work.

## OUT OF SCOPE
- The order of the LinkedIn token check, the schedule, the writer semantics,
  `pre_filter`, and the Collector adapter.
- [B-069], [B-073], [B-076], and any new `gate_status` value.
- Bulk delivery of the archive.
- Analytics, GitHub traffic, monetization, new models, and new services.
- The Habr track.
- Any push that the Owner has not approved.

## BLOCKERS
- No SPEC exists. The Owner starts `/spec` (SP-2).
- The Owner decides each of these: create `engineering-knowledge` and its deploy
  key; run the first real run (name the model, the credential source, and the cost
  first); enable each channel.
- Facts U-01 to U-07 (goal file, section 8) are not verified. They include the
  Author model and budget (U-01) and the third-party license check (U-07).

## PREVIOUS MISSIONS: superseded
The previous mission (G057, run outcomes) is not `DONE`. [B-090] tracks its two
open `DONE WHEN` items. Read the previous card with
`git show 7ce7f0b:CURRENT_MISSION.md`.

## STATUS
ACTIVE

## SCOPE RULE
Discovered issues, ideas, opportunities, cleanup, refactors, and future work do not
become part of the current mission unless they are required by DONE WHEN or
explicitly added to IN SCOPE. Otherwise record them in the appropriate
backlog/state mechanism and continue the current mission.
