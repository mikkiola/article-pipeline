# Contributing

## Documentation updates

If your pull request changes something that affects one of this
project's four tracked documents, include that document update in
the same PR:

- **`docs/ARCHITECTURE.md`** — if your change affects a component's
  status, validation, or commit reference in the component table.
- **`docs/BACKLOG.md`** — if your change closes a tracked item, or
  should add a new one.
- **`docs/ROADMAP.md`** — if your change affects sequencing or the
  current phase plan.
- **`README.md`** — if your change affects what the project does or
  how to use it.

Write the update in the format the project's existing entries already
use in each file — match the surrounding style rather than inventing
a new one.

### Why this matters

Your PR supplies the document updates directly (ADR-0034). Include
them before review and merge: no post-merge workflow generates,
applies, or proposes them. The obsolete reconciliation workflow was
retired by [ADR-0073](docs/adr/0073-retire-post-merge-reconciliation.md).
The existing CODEOWNERS and `main` branch protection remain the
pre-merge review gate for `docs/BACKLOG.md` and `docs/ROADMAP.md`.

### Current status: process expectation, not yet enforced

The pre-push check only warns when a component changes without a document
update (`scripts/check-doc-pairing.sh`). For a change of code files, the DocOps
check also requires an impact report (`docs/tooltempest/universal-rules.md`,
RV-2). Neither check shows that the right documents are updated. Check that
yourself before you open a PR.
