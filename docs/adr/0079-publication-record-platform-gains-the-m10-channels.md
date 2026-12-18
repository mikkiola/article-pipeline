---
id: ADR-0079
status: Accepted
supersedes: null
superseded_by: null
source_type: inferred
---

# ADR-0079: PublicationRecord.platform gains the three M10 channels

## Status

Accepted. The Owner accepted the exact change on 2026-12-18: add `devto`, `github_md`
and `github_pages`.

## Context & Constraints

- `PublicationRecord.platform` accepts `linkedin` and `habr`
  (`publication_registry/contract.py`). A record with another value fails validation.
- Milestone M10 (SPEC.md requirement 68) writes one Registry record per confirmed delivery
  channel: DEV.to, GitHub Markdown and GitHub Pages.
- The record schema is a contract under C-11. Other code reads the records.
- The writer and the `linkedin-YYYY-MM-DD` guard stay unchanged (requirement 68).

## Decision

Extend the `platform` literal with exactly `devto`, `github_md` and `github_pages`. Change no
other field and no writer logic.

## Alternatives & Rationale

- Free-text `platform`: rejected. It drops the validation that rejects a mistyped value.
- One generic value with a separate channel field: rejected. It adds a field, which changes
  the schema more than the Owner accepted.

## Consequences

- The change widens an accepted set, so a record with a former value still validates (the existing linkedin and habr construction tests, same command as below).
- A stored record is not re-read by this change: not verified.
- A consumer that switches on `platform` meets three new values once an M10 channel is
  enabled. No consumer was found that branches on the value (`grep -rn platform` over `publication_registry`, `author`, `linkedin_publisher`, 2026-12-18); every channel stays off until the Owner enables it.

## Confirmation & Revisit

- `python3 -m pytest publication_registry -q` at the commit that adds this ADR runs a test that constructs one record per
  new value and a test that rejects an unknown value.
- Revisit if a further channel needs a platform value.

## Source

Owner acceptance in the project thread, 2026-12-18, following SPEC.md requirement 68.
