---
id: ADR-0083
status: Accepted
supersedes: null
superseded_by: null
source_type: inferred
---

# ADR-0083: A day with only automated commits gets a quiet-day post on LinkedIn only

## Status

Accepted.

## Context & Constraints

- ADR-0059 point 7 publishes nothing on a day whose commits are automated.
- The Owner asked for a post on such days, about the decisions of the last five
  days, in general words that a developer or architect recognises
  (`docs/goals/article-pipeline-goal-quiet-day-post-v0.1.0.md`).
- Requirement R-01 of the M10 goal file delivers each daily material to the agent
  channels. Such a post has nothing to verify.

## Decision

A quiet day uses the pipeline of a normal day. When the fact-mode response
reports an automation-only day, `linkedin_publisher/daily_publish.py` changes two
things and nothing else:

- **Material:** the commits with a stated reason in the briefs of the last five
  days, passed through the same adapter, gate and authoring contexts as today's
  brief.
- **Instruction:** the same fact prompt with a "nothing new to tell" guard and
  quiet-day post rules in place of the day's, and no repository link.

The response then goes through the same validation, secret scan, package,
publication, recent-posts state, Registry record and retry. Three differences
follow from the Owner's requirements:

- the post is not published when it holds a link, or when the public-value check
  of the agent channels refuses it with every repository counted as private
  (no names, no verbatim commit text, no file name);
- the package holds no agent fields (`linkedin_only_format`), so no agent channel
  receives it (the exception to R-01);
- a retry publishes the stored text without checking it against today's brief,
  which does not hold its material.

Without material, a new thought or a usable post, the outcome stays
`SKIPPED_AUTOMATION_ONLY` and the diagnostics name the reason.

## Alternatives & Rationale

- A separate quiet-day generator with its own prompt, checks and state. Built
  first and removed: it went around the integrity gate and the stored package,
  and every serious review finding was in it.
- Detect the quiet day without a model call. Rejected: commits without trailers
  are often manual work.

## Consequences

- A quiet day costs a second model call of the same model, with about twice the
  input of the first.
- Decisions of private repositories are part of the prompt.
- As in the ordinary format, rules about meaning are held by the prompt only:
  repeating a thought or a decision, project detail told in plain words,
  platitudes. The recent posts in the prompt cover the whole five-day window.
- The public-value check does not catch a partial copy of a commit text, a
  technical identifier that is no file name, or a name inside a hyphenated word.
- A quiet-day post may be refused for an ordinary word that is also a repository
  name (for example "brain" or "collector"). A refused post is a skipped day.

## Confirmation & Revisit

- `python3 -m pytest linkedin_publisher -q -k quiet` shows the path with a stubbed
  model and stubbed GitHub.
- A local run on stored briefs with the real model produced a post that passed
  the checks (2026-12-30). No quiet-day post has been published.
- Revisit after the first published quiet-day posts.

## Source

Project thread of 2026-12-29 and 2026-12-30 (the Owner accepted the format and an
example, then asked for one shared mechanism).
