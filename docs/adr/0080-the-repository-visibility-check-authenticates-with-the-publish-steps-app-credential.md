---
id: ADR-0080
status: Accepted
supersedes: null
superseded_by: null
source_type: inferred
---

# ADR-0080: The repository visibility check authenticates with the publish step's App token

## Status

Accepted. It supersedes one point of ADR-0056, Decision point 6: the choice to keep
`gh` without the App token so that the public-repository link lookup stays off.

## Context & Constraints

- The scheduled publish step passes its GitHub App token as `GITHUB_APP_TOKEN`
  (ADR-0056, point 6). `gh` does not read that variable.
- In the run of 2026-12-27 every visibility check failed (`gh run view 52046107343
  -R mikkiola/article-pipeline-runtime --log`: `WARNING: gh repo view exited 4`).
- A failed check counts as "not public". The stored packages therefore list every
  repository as private and hold no commit link, and `check_public_values`
  refuses them (run on the packages of 2026-12-25, 2026-12-26 and 2026-12-27).
- SPEC.md requirement 69 and the goal file require verifiable evidence and keep
  private repository names out of public files.

## Decision

The visibility check passes `GITHUB_APP_TOKEN` to `gh` as `GH_TOKEN`, only for that
call, when `gh` has no token of its own. A failed check still counts as not public.

## Alternatives & Rationale

- Set `GH_TOKEN` in the runtime workflow. Rejected: it changes an existing step that
  SPEC.md requirement 64 keeps unchanged, it gives the token to every `gh` call of
  the step, and no offline test covers it.
- Keep the lookup off. Rejected: no material that names a repository can be
  delivered.
- A list of public repositories in the code. Rejected: it goes stale without a signal.

## Consequences

- The public-link evidence tier of ADR-0044 (L2) is active in scheduled runs: the
  model receives links to public repositories, so a LinkedIn post can hold one.
- New packages can hold commit links of public repositories.
- Packages written before this change keep their lists (BACKLOG B-095).

## Confirmation & Revisit

- `python3 -m pytest author -q -k check_repo_visibility` shows which token `gh` gets.
- Not verified: the answer of `gh` to the App token in a scheduled run. The first
  run after publication shows it: no `gh repo view` warning in its log.
- Revisit if the publish step stops holding an App token.

## Source

Project thread of 2026-12-27. The Owner approved the fix after the finding
("чини конечно!"). No external AI cross-check yet.
