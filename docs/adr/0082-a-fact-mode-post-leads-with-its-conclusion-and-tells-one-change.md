---
id: ADR-0082
status: Accepted
supersedes: ADR-0081
superseded_by: null
source_type: inferred
---

# ADR-0082: A fact-mode post leads with its conclusion and tells one change

## Status

Accepted.

## Context & Constraints

- The posts in packages `linkedin-2026-12-25` to `linkedin-2026-12-28` share one
  shape: each retells a reason stated by a commit and each ends on "My untested
  hypothesis". None carries a repository link.
- A critique that the Owner passed on found that the reader has to dig the point
  out of a technical report.
- ADR-0081 opened the post with a question. The question in the post of
  2026-12-28 carried the point less directly than a statement would.
- Requirement R-03 of the goal file keeps the five reasoning steps, the first
  person, the evidence checks and the caveats.

## Decision

A fact-mode post:

- opens with the conclusion, as one statement of the design insight;
- tells one change and leaves the other facts of the cluster out;
- tells that change in the first person, without attributing a reason to a
  commit;
- states the problem as a guess in ordinary words, without a fixed formula;
- ends with the public repository link when the L2 block lists one.

The five reasoning fields keep their order. Only the published text changes.

## Alternatives & Rationale

- Keep the question opening. Rejected by the Owner.
- Add an offer or a call to buy. Rejected: the voice rules ask for no direct
  pitch, and milestone M10 leaves monetization out.

## Consequences

- The prompt states the rules. No check rejects a post that ignores them.
- The post carries fewer facts. The reasoning fields still hold them.
- The `idea_fallback` mode stays under ADR-0044.

## Confirmation & Revisit

- `python3 -m pytest author -q -k fact_prompt` shows the rules in the prompt.
- Not verified: that the model follows them. The posts of scheduled runs show it.
- Revisit if a post that follows the rules reads worse than the earlier ones.

## Source

Project thread of 2026-12-29: the Owner approved the change ("вносим конечно и
давай"). No external AI cross-check yet.
