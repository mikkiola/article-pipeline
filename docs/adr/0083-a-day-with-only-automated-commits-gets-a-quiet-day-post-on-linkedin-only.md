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

When the fact-mode response reports an automation-only day, the run makes one
more model call with its own prompt (`author/quiet_day_post.py`):

- the facts are the commits with a stated reason in the briefs of the last five
  days, of repositories whose records pass the same integrity gate as today's
  brief;
- the model tells one of them in general words, or says that there is no new
  thought;
- a decision that already gave a post is not offered again
  (`quiet_decisions.json` in the Author state), and a copy of a recent post is
  rejected;
- the post is plain prose: the run rejects a link, a repository name, a file
  name, a technical name, six words in a row from a commit text, or a broken
  voice rule;
- the post goes to LinkedIn, with a pass record and the recent-posts state, and
  has no package, so no agent channel receives it (the Owner's exception to
  R-01).

Without a decision, a new thought or a usable post, the outcome stays
`SKIPPED_AUTOMATION_ONLY` and the diagnostics name the reason.

## Alternatives & Rationale

- One prompt for both formats. Rejected: the Owner asked for two separate
  formats, and the fact response would need a second shape.
- Detect the quiet day without a model call. Rejected: commits without trailers
  are often manual work.

## Consequences

- A quiet day costs one more model call of the same model.
- A quiet day also reads GitHub to check the records of the older briefs.
- The plain-prose check reads shapes, so it can refuse harmless text such as
  "and/or". A refused post is a skipped day.
- Decisions of private repositories are part of the prompt.
- The code checks names, links, copied text and a reused decision. It cannot
  check meaning: a project detail told in plain words, the same thought told in
  other words and a platitude pass the checks; only the prompt keeps them out.
  A second model call as a judge is not built: the experiment earns no money,
  and the judge would be one more model opinion.
- Known limit: when the Registry write fails after a publish, a rerun of the
  same day can publish a second, different post, because no package pins the
  text.

## Confirmation & Revisit

- `python3 -m pytest author linkedin_publisher -q -k quiet` shows the path with a
  stubbed model.
- Not verified: a real model call, and that its posts are general and not banal.
- Revisit after the first published quiet-day posts.

## Source

Project thread of 2026-12-29 (the Owner accepted the format and an example).
