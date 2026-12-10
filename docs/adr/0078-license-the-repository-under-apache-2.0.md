---
id: ADR-0078
status: Accepted
supersedes: null
superseded_by: null
source_type: inferred
---

# ADR-0078: The repository is licensed under Apache-2.0

## Status

Accepted. The Owner chose the license and the copyright holder name on 2026-12-09.

## Context & Constraints

- The repository is public and had no license file, so reuse was not granted
  (`git ls-tree --name-only 1e0fd38` lists no `LICENSE`).
- The Owner sells the result (articles and the service), not the code. Owner, 2026-12-09:
  "продаем результат" ("we sell the result").
- A license granted on a published version cannot be withdrawn from the copies made under it.
- The declared dependencies carry permissive licenses. This was read from the package index
  for the latest releases on 2026-12-09, not for each pinned version.

## Decision

License the repository under the Apache License, Version 2.0. The copyright holder is
Olga Stroganova.

## Alternatives & Rationale

- PolyForm Noncommercial 1.0.0: rejected. It protects revenue from the code, which is not
  the revenue the Owner pursues, and it is not an open-source license.
- Business Source License 1.1: rejected for the same reason. It also needs three further
  parameters and converts to an open-source license on a chosen date.
- No grant (all rights reserved): rejected. It keeps every later option open, but nobody
  may reuse the code, so the code does not serve as public proof of the result.

## Consequences

- Anyone may use, host, change and sell the code, including a competitor. The license
  includes a patent grant.
- A later version may take another license; versions already published stay Apache-2.0.
- Files that Git history holds but the current tree does not are public until the history is
  handled. Whether to handle it before publication is not decided here.
- The repository has no `NOTICE` file.

## Confirmation & Revisit

- `shasum -a 256 LICENSE` equals the hash of
  `https://www.apache.org/licenses/LICENSE-2.0.txt` (`cfc7749b…bc523d30`, 2026-12-10).
- No lawyer reviewed the choice.
- Revisit if the Owner starts to sell the code or a packaged system.

## Source

Owner decision in the project session of 2026-12-09 on license options, recorded after the
fact on 2026-12-10. An external review (Codex, 2026-12-10) reported the missing record.
