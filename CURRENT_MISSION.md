# Current Mission

## GOAL
ID: G106
Title: see SYSTEM_GOALS.md, G106
Source: ../SYSTEM_GOALS.md
Goals commit: 9fc8917797e73e4e96307371affb238e9265d8ec
Reference: docs/PROJECT.md

## NOW
Implement the whole root `SPEC.md` in one pipeline, sprint by sprint. The
Owner defined the active task as the whole SPEC on 2026-12-18, so `SPEC.md`
holds one task. Milestone M10 is new: it delivers each daily material to
DEV.to, GitHub Markdown, and GitHub Pages, and runs the discoverability
experiment. Its requirements are in
[docs/goals/article-pipeline-goal-agent-discoverability-v0.1.2.md](docs/goals/article-pipeline-goal-agent-discoverability-v0.1.2.md).

## CURRENT STEP
The Owner reviews the M10 addition to `SPEC.md`. You MUST NOT write code
before that review. `git ls-files cross_post` prints nothing. Sprints for
milestones M1 to M9 are not defined: `grep -n "^### Sprint" SPEC.md` lists
the M10 sprints only. After the review, plan those sprints, then start with
the runtime workflow change of M10, every channel off.

## DONE WHEN
- Every milestone item of `SPEC.md` that no BLOCKERS entry holds back is MET
  in its Acceptance row (SP-16). The counter line of SP-16 shows no
  unblocked requirement without a row.
- M10 meets section 9 of the goal file: technical result PASS, and the
  experiment R-20 ran on days 1, 3, and 7 after the first delivered material.
- Each BLOCKERS entry that holds a milestone back names its reason and its
  tracking place.

## IN SCOPE
- The milestone items of `SPEC.md` that no BLOCKERS entry holds back, with
  the code, ADRs, tests, and runbook they need.
- For M10: the new `platform` values of `PublicationRecord` (the Owner
  accepts the exact change under C-11 of the goal file), the new steps of the
  runtime workflow as a separate change before the code, and the public
  repository `engineering-knowledge` after the Owner's permission.

## OUT OF SCOPE
- Habr work (M4 and M9): the Owner closes it in a separate thread.
- For M10: the constraints C-02 and C-07 of the goal file (the LinkedIn
  token check order, the schedule, the writer semantics, new models, new
  services, analytics, monetization).
- Any push that the Owner has not approved.

## BLOCKERS
- M5 waits on [B-065] (status line of M5 in `SPEC.md`).
- M8 waits on Claim Extraction Path B, which has no SPEC yet (status line of
  M8 in `SPEC.md`).
- M4 and M9 are paused with Habr (Owner, project thread, 2026-12-18; not
  recorded in the repository; a separate Habr task will hold it).
- Parts of M2 that need M5, such as proactive alerts, follow M5
  (`docs/ARCHITECTURE.md`, Publication Registry and LinkedIn Auto-Publish
  rows).
- The Owner decides each of these: create `engineering-knowledge` and its
  deploy key; run the first real run (name the model, the credential
  source, and the cost first); enable each channel.
- Facts U-01 to U-07 (goal file, section 8) are not verified. They include
  the Author model and budget (U-01) and the third-party license check
  (U-07).
- The Owner decides whether `GOAL` stays G106 for the whole SPEC (MC-2,
  MC-3).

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
