---
id: ADR-0082
status: Accepted
supersedes: ADR-0081
superseded_by: null
source_type: inferred
---

# ADR-0082: A fact-mode post lets the story decide its composition

## Status

Accepted. An earlier text of this record, which made every post open with its
conclusion, was never published.

## Context & Constraints

- The posts in packages `linkedin-2026-12-25` to `linkedin-2026-12-28` share one
  shape: each retells a reason stated by a commit and each ends on "My untested
  hypothesis". None carries a repository link.
- The Owner accepted two post formats and an example of each on 2026-12-29 and
  asked that posts not share one composition.
- Requirement R-03 of the goal file keeps the five reasoning steps, the first
  person, the evidence checks and the caveats.

## Decision

A fact-mode post:

- opens and is composed as its story asks, in 60 to 200 words;
- is kind and hooking, without hype, blame or lecturing;
- tells one change, in the first person, without attributing a reason to a
  commit;
- states a possible problem only when the story calls for it, as a guess;
- asks the reader a question only when one arises from the story;
- ends with the public repository link when the repository is public; the run
  adds it when the model leaves it out.

The five steps stay as reasoning. They no longer set the order of the post. Each
stated reason in the prompt names the commit subject it belongs to.

## Alternatives & Rationale

- Keep the question opening of ADR-0081, or open with the conclusion. Rejected
  by the Owner: a fixed opening reads as a machine template.
- Add an offer or a call to buy. Rejected: the voice rules ask for no direct
  pitch, and milestone M10 leaves monetization out.

## Consequences

- The prompt states the rules. Apart from the link, no check rejects a post
  that ignores them.
- The post carries fewer facts and no longer shows that a reason comes from a
  commit trailer. The reasoning fields still hold both.
- The `idea_fallback` mode stays under ADR-0044.

## Confirmation & Revisit

- `python3 -m pytest author -q -k "fact_prompt or stated_reason"` shows the
  rules in the prompt.
- Not verified: that the model follows them. The posts of scheduled runs show it.
- Revisit if posts that follow the rules read alike.

## Source

Project thread of 2026-12-29: the Owner accepted both formats and the examples.
Codex reviewed the first version of this change; it found that a stated reason
could not be tied to its commit, which this decision fixes.
