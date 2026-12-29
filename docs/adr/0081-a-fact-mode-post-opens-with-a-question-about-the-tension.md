---
id: ADR-0081
status: Superseded
supersedes: null
superseded_by: ADR-0082
source_type: inferred
---

# ADR-0081: A fact-mode post opens with a question about the tension

## Status

Superseded by ADR-0082.

## Context & Constraints

- The fact-mode prompt asks for a post that moves through the five steps of
  ADR-0059, FACT first (`_build_fact_prompt` in `author/daily_linkedin_author.py`).
- The post of 2026-12-27 began with a count of commits and files; its point
  appeared in the fourth paragraph (`post` field of package `linkedin-2026-12-27`).
- Requirement R-03 of the goal file kept the post structure when the agent fields
  were added. This decision changes that structure on the Owner's word.

## Decision

A fact-mode post opens with one question that states the tension in plain words,
before the FACT content. The five steps and their order stay.

## Alternatives & Rationale

- Keep FACT first. Rejected by the Owner: the reader meets counts before the point.
- Move TENSION in front of FACT. Rejected: it changes the order of the five steps,
  which the finding does not require.

## Consequences

- The prompt states the rule. No check rejects a post that ignores it, so a model
  can disobey without stopping the daily post.
- The `idea_fallback` mode stays under ADR-0044.

## Confirmation & Revisit

- `python3 -m pytest author -q -k opens_the_post_with_a_question` shows the rule in
  the prompt.
- Not verified: that the model follows it. The posts of scheduled runs show it.
- Revisit if posts that follow the rule read worse than the earlier ones.

## Source

Project thread of 2026-12-27: analysis of the published post, approved by the
Owner ("чини конечно!"). No external AI cross-check yet.
