# Article Pipeline — Backlog

Two kinds of entries, kept separate: **Tasks** (a session can execute
these directly) and **Owner decisions needed** (only the project owner
can resolve these — a session should not guess a value or proceed past
one without an answer). Not a history log — see `docs/adr/` for
decided things. A task moves here from `docs/ROADMAP.md` when it's
concrete enough to execute; it leaves here when it's done or becomes
an ADR. An owner decision leaves here when the owner answers it — the
answer becomes an ADR if it's architectural, or gets applied directly
if it's a simple parameter.

P0 = blocks other work. P1 = should do soon. P2 = someday, not urgent.
Priority applies within each section separately — a P0 task and a P0
owner-decision block different things and don't compete with each
other for "which to do first."

Every entry carries a stable `[B-NNN]` ID, assigned once in file order
(top to bottom) and never reused or renumbered — it survives the
entry's heading/text being reworded, not a reorder, split, or merge
(those are treated as closing the old ID and opening new one(s)). One
flat sequence covers both **Tasks** and **Owner decisions needed** —
not two separate counters — since both live in this one file and a
single namespace keeps `Closes: B-NNN` references unambiguous. IDs are
inline: on the bullet itself for a plain task/decision line, on the
`###` heading line for a titled entry. This scheme is exempt from the
no-ADR-citation rule described in `docs/CONSTITUTION.md`'s "ADR
discipline" section — see that section for why.

Closed, not previously written here: the gitleaks false-negative on
Anthropic-key-shaped secrets, found during pre-push hook mutation
testing, tracked only verbally as a P1. Fixed in `cd796db`, confirmed
end-to-end (commit → hook → gitleaks → blocked push) via an isolated
mutation test on 2026-08-15 (temporary clone, not part of this repo's
history). No open item existed in this file to remove.

Also closed, not previously written here: the two remaining gaps from
a "Phase 14" methodology metacheck that a prior session started but
never finished or recorded anywhere (confirmed absent from all
commits, files, and ADRs by a dedicated audit on 2026-08-15). (1) The
pre-push hook's ADR-citation gate had never been mutation-tested —
only ever observed reporting "clean" on real, non-adversarial pushes.
Tested on 2026-08-15 using the same method as the gitleaks test above
(isolated clone, fake local bare remote, never touching real
`origin`): a deliberately introduced ADR-number citation, in the exact
backtick-wrapped four-digit format the hook's grep matches, appended
to a copy of `docs/ARCHITECTURE.md`, was confirmed to block the push
(non-zero exit, "failed to push some refs"), and a clean commit
afterward was confirmed to still push successfully. This closes the
gap — the gate is now demonstrated to actually catch a real violation,
not just report clean by default. (This paragraph itself avoids
writing that literal pattern, for the same reason.) (2) Whether the component-directory
/ ARCHITECTURE.md pairing check's warning-only design (it can never
block a push, by construction — see `.git/hooks/pre-push`) is
deliberate was investigated and found undocumented: no ADR, BACKLOG
entry, or commit message anywhere states a rationale for it. The
hook's own inline comment ("If nothing status-relevant changed... this
warning is safe to ignore") is the only related text on record, and it
does not establish whether the soft-only design is intentional or an
unaddressed gap. Not resolved — see "Owner decisions needed" below.

## Tasks

### P0

No open items remain — the isolated D-025 causal-question experiment
(the only P0 item) is done; see ADR-0031.

### P1

- [ ] [B-001] Implement the English-first cascading search decided in
      ADR-0030: add a translation step to evidence_package/driver.py
      that covers treatment and control queries for all future Claims,
      and wire the score-based cascade (English first, Russian fallback
      if score < 2) into build_search_query()/run_searches(). Not
      started. The pilot's hand-written translation table (commit
      672a8d4) was emptied on 2026-12-09 and removed on 2026-12-27
      together with `translate_query()` and the `use_translation`
      parameter.
- [ ] [B-002] Migrate Atom Selector and `graph_reader.py` from vendored copies
      into this repo as the single source of truth (currently
      duplicated with `brain.git`). Confirm after migration that
      exactly one of the two repos owns each file — not just that a
      duplicate was deleted.
- [ ] [B-003] Rewrite `README.md` — it still describes an empty-scaffold state
      that hasn't been true since the first real component landed.
      This is the one-time catch-up fix for staleness that already
      exists; going forward, per `docs/CONSTITUTION.md`'s "Keeping
      documents current" rule, `README.md` updates directly as part of
      whatever task next makes its content stale — no separate
      BACKLOG item needed for that kind of drift after this one is
      done.
- [ ] [B-004] Make the pre-push hook repo-tracked, not local-only. The hook
      just installed at `.git/hooks/pre-push` works, but `.git/hooks/`
      isn't tracked by git — it only exists on this machine. Tracking
      hooks via a committed `.githooks/` directory plus `git config
      core.hooksPath .githooks` (same pattern already proven in the
      Drift/`brain.git` project for a filename-length guard) would
      make the hook travel with the repo instead of disappearing on a
      fresh clone.
- [ ] [B-005] Investigate atom tag quality / disambiguation: the D-025 paired
      experiment (context_layer/experiment_20260816_D025_paired.json,
      removed from the tree on 2026-12-09, kept in Git history;
      Claim `20260811T165911_03`) found a concrete failure mechanism —
      a tag ("доверие") that means interpersonal/epistemic trust in
      the atom's own sense got matched by search-query enrichment into
      an unrelated IT-security sense (trust certification standards,
      GOST/ISO 15408), causing a topic-drift regression (Δ = -1) in an
      otherwise-positive-leaning experiment. This suggests atom tag
      quality — specifically disambiguating polysemous tags — may be
      a contributing factor upstream of Claim Extraction and
      context_layer, not something either of those components can fix
      on their own. Not started; explicitly deferred until the D-025
      paired experiment (both language runs) is fully synthesized and
      closed as an ADR — not to be worked in parallel with it.
      **Update, 2026-08-29** (Strategy Layer M5 real-data run, commit
      `df3fd91`, prompted a scoping investigation into this item; see
      also `docs/ARCHITECTURE.md`'s Evidence Package row and
      `[B-054]`): the tag's effect turns out not to be uniformly
      harmful. The D-025 paired experiment's English run showed
      "trust" drift the query away from a correct source for Claim
      `_04` (Δ = -2, losing a CHI 2024 paper), but the real production
      Russian rerun that produced M5's actual verified result for the
      same Claim (`evidence_run_20260815T150904.json`, removed from the tree) used the same
      tag ("доверие") and its own log note states the context terms
      "reinforced the correct thematic direction" rather than causing
      drift — the effect is language/context-dependent, not a fixed
      harm. **Stoplist rejected:** filtering "доверие"/"trust" out of
      the query downstream, in `context_layer` or `evidence_package`,
      was considered and rejected — it would trade the demonstrated
      English-run harm for removing the demonstrated Russian
      production benefit, and can't distinguish the two cases without
      the same disambiguation problem it's meant to solve. **Resolved
      fix direction:** the tag is ambiguous at the point it's assigned
      in Brain itself — a bare "доверие" collapses interpersonal/
      epistemic trust and IT-security/certification trust into one
      string — so the fix belongs in Brain's own tagging convention
      (rename to explicit, domain-qualified forms, e.g.
      "доверие-социальное" instead of a bare "доверие"), not as a
      filter downstream in this project's code. **BLOCKED on Brain
      repo migration** (GitLab -> GitHub), per this project's existing
      pause on cross-repo investigation — the actual tag-renaming work
      happens in Brain's own vault, a separate repository this project
      cannot write to today; cannot start until that migration is
      confirmed complete.
- [ ] [B-006] Harness result classification currently conflates "verification
      failed" with "verification's prerequisite/environment was
      unavailable". Found in Step 4 of the automation track
      (scripts/harness.py, commit bd676b4): evidence_package-VC-001's
      verify_command chains `pip show linkup-sdk && bw get password
      ...` — when `pip` itself isn't on PATH, the command fails at
      exit 127 before `bw`/`BW_SESSION` is ever reached, and this gets
      recorded as plain FAIL, identical to how a real invariant
      violation would be recorded. A harness meant for unattended use
      needs to distinguish "the thing being checked is actually
      broken" from "a tool/session this check depends on isn't present
      in this environment" — otherwise a missing local dependency
      looks exactly like a real regression in any report or gate built
      on top of harness results. Not started; deliberately deferred
      out of Step 4 to avoid changing the harness result-class contract
      (currently PASS/FAIL/MANUAL/SKIPPED/UNKNOWN) mid-step. When
      picked up: grep every place `result`, `FAIL`, `SKIPPED`, and
      `UNKNOWN` are assigned or read across scripts/harness.py (and
      anything Step 6+ builds on top of it) before deciding whether a
      new PREREQ_MISSING class is warranted or whether an existing
      class can be repurposed with clearer semantics.
- [ ] [B-007] `resolve_component_name()` (scripts/verify.py, Step 1 of the
      automation track) has a checkout-name dependency that silently
      degrades to a coin-flip on any clone not literally named
      `article-pipeline`. Found via a Step 7 mutation test
      (scripts/doc_impact.py, commit 2e3f982): the function's strong-
      signal match requires the literal string
      `f"{repo_root.name}/{component}/"` in a root-level SPEC.md's
      text — under a differently-named checkout this signal never
      fires, and the function falls back to a bare `"{component}/"`
      occurrence count, which produced a tied 4-4 count between
      `evidence_package` and `claim_extraction` and silently picked
      the wrong one. `ambiguous=True` IS set correctly in this case
      (verify.py already warns), but the wrong component name still
      propagates forward into everything built on top of it (Steps
      3-7's checklist/harness/drift/doc-impact outputs), where the
      warning is easy to miss in a large stdout stream. This would
      affect CI or any second clone/worktree today, not just a
      hypothetical. Not started. When picked up: either make the
      strong-signal match independent of the actual checkout directory
      name (e.g. match any `<dir>/<component>/` pattern rather than
      requiring the real root dir's literal name), or have downstream
      consumers (checklist.py, doc_impact.py, etc.) treat
      ambiguous=True as a hard stop rather than a warning to carry
      forward silently — needs a decision, not just a patch, since
      changing ambiguous-handling downstream affects multiple already-
      committed scripts.

### P2

- [ ] [B-008] Design a support-type classification for Evidence's `verified`
      status (mechanism-supported / outcome-supported /
      semantic-supported / unsupported) instead of the current binary
      criterion. Don't start until the P0 context-layer task above is
      done — changing both at once makes it impossible to tell which
      fix caused which effect.
- [ ] [B-009] Implement an Article Pipeline-side adapter against ToolTempest's
      existing CLI/discovery contract (see `docs/adr/`) — this project
      consumes that contract, it doesn't own or extend ToolTempest
      itself. Manual sync works today; this replaces it with
      automatic-detection + explicit-install.
- [ ] [B-010] Translate the three remaining Russian-language files in
      `claim_extraction/` to English.
- [ ] [B-011] Add a second search API backend (Exa) as an alternative to
      Linkup — interface already supports swapping backends, nothing
      built. Value depends on how stable Evidence Package's interface
      is after the P0 context-layer fix — low priority until then.
- [x] [B-012] Fix one immutable pilot log line that contains a personal
      filesystem path — closed 2026-08-21, ahead of the repo going
      public. File:
      `claim_extraction/output/pilot_log_20260811T115831.json`,
      `skip_events[0].detail`. Not a same-artifact edit (would break
      Immutable Lineage, ADR-0011): the original was `git rm`'d from
      the tree — recoverable via `git log --follow -- claim_extraction/
      output/pilot_log_20260811T115831.json`, same precedent as this
      session's `CHECKPOINT.md`/`context_layer/SPEC.md` deletions, not
      an in-place content edit. A superseding record,
      `pilot_log_20260811T115831_redacted.json`, kept at closing the
      diagnostic content (which vault file was skipped) and stripped
      only the personal machine-specific path prefix, with an explicit
      `redacted_from`/`redaction_note` pointer back to the original
      filename.

      Fact update, 2026-12-09 (the 2026-08-21 closing is unchanged):
      the record was later edited in place, not replaced by a further
      superseding file. The vault atom names in `skip_events[0].detail`
      and `context_insufficiency_atoms[0]` were replaced with the
      placeholder `<atom name removed>`, so the record no longer shows
      which vault file was skipped; counts and structure are
      unchanged. `grep -c 'atom name removed'
      claim_extraction/output/pilot_log_20260811T115831_redacted.json`
      prints `2`, and the file's own `redaction_note` records the
      second redaction.

      Owner decision (2026-08-21): tree-level fix only, no git-history
      rewrite. Investigated first: commit `46d1a41` (which introduced
      the file) is the repo's second commit, ~110 of 111 total commits
      sit on top of it, already pushed to `origin/main` — rewriting
      history to purge the string would mean rewriting nearly the
      entire repo and force-pushing. Weighed against that: the same
      username (`lyolich777ka`) is already, deliberately, permanently
      public via `docs/ARCHITECTURE.md` line 29
      (`lyolich777ka/brain.git`), so the marginal privacy gain from a
      history rewrite is small relative to its cost. The raw path
      remains recoverable via git history by anyone who digs; it is no
      longer visible in the live tree.
- [ ] [B-013] Add an explicit schema check (or a test) confirming Evidence
      records always carry `source_url` and `license`, even when
      null — the invariant `docs/adr/0023` states. A mutation test
      (2026-08-14) found no independent check: the invariant currently
      holds only because `build_evidence_run`
      (`evidence_package/write_evidence.py`) accesses these fields via
      dict subscript (`item["source_url"]`), which happens to raise
      `KeyError` on a missing input field rather than silently
      omitting it from the output record. A future refactor to
      `.get()`, or any code path that writes an Evidence record
      without going through this function, would silently break the
      invariant with nothing in the codebase to catch it — no test
      suite exists anywhere in this repo.

      **Note, 2026-09-14** (this entry's underlying concern — whether
      an explicit schema check/test is needed — is still open and
      remains the owner's call; not resolved or closed by this note).
      The incidental enforcement mechanism described above,
      `write_evidence.py`'s dict-subscript access, no longer exists:
      the file was deleted this session as confirmed dead/unused code
      (commit `97407c3`). Checked directly whether anything else in
      the codebase reads or writes `source_url`/`license` in a way
      that has the same incidental effect — nothing does:
      `evidence_package/driver.py`'s `run_searches()` never
      constructs a `source_url` or `license` key at all (its own
      docstring, line 8, states assigning them is explicitly out of
      scope, left to the interactive M4 step); `strategy_layer/
      pre_filter.py` and `run_pilot.py` only ever subscript
      `evidence["status"]`, never `source_url`/`license`. The
      invariant is now enforced nowhere in the codebase — not even
      incidentally, as it was before.
- [ ] [B-014] Add mechanical detection/prevention of modifications to accepted
      ADR files in docs/adr/ — the rule "an accepted ADR is never
      edited after acceptance" exists in docs/CONSTITUTION.md, but
      nothing currently checks for a violation of it. No design
      proposed yet — this item is registration of the gap, not a
      solution.
- [ ] [B-015] Evidence Package re-run comparisons (old run vs. new run) have
      never isolated assessment-pass quality as a variable. A second
      interactive assessment pass can independently change a Claim's
      status regardless of whether the search query changed at all —
      surfaced by a direct audit of the context-layer re-run experiment
      above, where the one observed status change was traced to a
      reassessment effect, not the query change under test. No
      experiment run in this project so far has controlled for this.
      No design proposed yet — this item is registration of the gap,
      not a solution.

## Owner decisions needed

These are not tasks — no session should invent a value for these or
proceed past one silently. Each becomes an ADR once answered, if the
answer has architectural consequences.

- [B-016] Numeric red-flag thresholds for Phase 1 (minimum % of atoms with a
  usable Claim, etc.) — not yet set.
- [B-017] Minimum number of stable days on Habr+LinkedIn before adding a third
  platform — not yet set.
- [B-018] Confidence-threshold mechanism (configurable numeric threshold) vs.
  the interactive assessment actually used in the Claim Extraction
  pilot — possibly the same mechanism described twice, or two
  separate layers. Not technically verified either way; needs a
  decision on whether this is worth resolving now or deferring.

### [B-019] Resolved — pre-push component/doc pairing check stays warning-only permanently (closed)

Was an open "Owner decisions needed" item: is the pre-push hook's
component-directory/doc pairing check (`scripts/check-doc-pairing.sh`
as of DocOps SPEC.md M2, 2026-08-21 — originally ARCHITECTURE.md-only,
now covers all four Tier 2 docs) meant to stay warning-only
permanently, or was that a gap left from initial implementation that
should eventually become a hard fail? No rationale for the original
design was on record anywhere.

Owner decision (2026-08-21): warning-only, permanently — a soft nudge
is the right long-term design for this check, not an interim state
waiting for a future hard-fail upgrade. Reasoning: the check has no way
to distinguish a status-relevant component change (one that genuinely
needs a doc update) from a non-architectural one (e.g. a bugfix) — its
own message already acknowledges this ("If nothing status-relevant
changed... this warning is safe to ignore"). A hard fail on a signal
this coarse would block legitimate pushes on false positives, not
just catch real omissions; a human noticing and judging the warning is
the correct mechanism for a check this imprecise, not a defect to
eventually correct.

No code change — this formalizes the existing, unchanged behavior.

**Source.** Architect-delegated task, 2026-08-21, following DocOps
SPEC.md M2's extension of the check to all four Tier 2 docs.

### [B-020] P1 — Audit implicit text-based contracts in the DocOps protocol (closed)

Pattern, not a one-off finding. Twice in the DocOps Protocol, one
component has inferred another component's state from an unstructured
text signal instead of an explicit code or field:

1. Staged-conflict bug (ToolTempest, commit c25dd72). RECONCILE
   inferred git-flow intent from the fact that a file was staged,
   without checking for a staged/unstaged divergence. Found only
   through a live test, not a code review.
2. verify.py substring match (found 2026-08-19, DocOps V2.0 hardening
   session). doc_sync.py determined "nothing to check" by testing
   `"no SPEC.md files found" in verify_stderr`. Fixed by introducing
   exit codes 0/1/2: article-pipeline commit `c8641cd7e84624a3ca03d7927d7872ab654a3cd1`
   (scripts/verify.py:276, `return 1` → `return 2`) and tooltempest
   commit `b66de81f9011ccd5e957a93ece15a77edc872881`
   (scripts/doc_sync.py:304, substring match → `exit_code == 2`). Both
   commit messages name the accepted risk explicitly: external callers
   of verify.py outside this repository, invisible to a grep search,
   that currently treat exit 1 as "nothing to check" will break
   silently. Regression-tested: HARD BLOCK on a MALFORMED file still
   returns exit 1; the no-SPEC.md case now cleanly returns exit 0.

Root cause, not coincidence. Any point in the protocol where component
A infers component B's state from text (stderr content, git diff
heuristics, string comparison) rather than a structured signal (exit
code, JSON field, explicit API) is a candidate for a future silent
failure. Both findings above belong to this same class.

- [x] Action item: audit run 2026-08-20 (DocOps SPEC.md M4). Read
      directly: `scripts/doc_sync.py`, `scripts/doc_sync_tier2.py`,
      `.git/hooks/pre-commit`, `.git/hooks/pre-push`. Findings, each
      classified with a stated reason (none required a fix):
      - `pre-push`'s ADR-citation `grep` validates a doc's own textual
        content directly, not another component's state inferred from
        incidental text — not this failure class.
      - `pre-push`'s gitleaks and `doc_sync.py pre-push` calls, and its
        ToolTempest-drift SHA comparison, are all exit-code/structured-
        value based — not this failure class.
      - `pre-push`'s component-directory/ARCHITECTURE.md pairing check
        uses `git diff --name-only`'s stable, documented one-path-per-
        line plumbing output — a sanctioned scripting interface, not
        inference from incidental prose. Same pattern doc_sync.py's own
        `staged_files()`/`unstaged_modified_files()` use correctly.
      - `doc_sync.py`'s `verify_stderr`/`validate_stderr`/`stderr_text`
        are used only for truthiness (`if verify_stderr:`) and human
        display; the real branching signal throughout is `exit_code`/
        `proc.returncode` — confirms finding #2's fix (exit codes
        0/1/2) is solid, no lingering substring-match instance found
        anywhere else in the file.
      - `doc_sync.py`'s `staged_files()`/`unstaged_modified_files()`/
        `staged_blob_text()` all use git's structured plumbing output
        or `returncode`; `unstaged_modified_files()`'s own docstring
        confirms it's finding #1's fix (comparing staged vs. unstaged
        sets for actual divergence) — confirmed solid on direct read.
      - `doc_sync_tier2.py` contains zero git subprocess calls — its
        snapshot/diff/apply/CLI flow operates on file content directly.
        Clean by construction; no text-based-contract surface exists.
      - Cross-reference, not a new finding, not resolved here:
        `scripts/verify.py`'s `resolve_component_name()` (a different
        script, not `doc_sync.py`) infers a root SPEC.md's component
        from prose-text pattern counts — same root-cause class, but
        already independently tracked as its own P1 item above
        ("`resolve_component_name()` has a checkout-name dependency...").
      Conclusion: no new unfixed instance found in the audited scope;
      both previously-known instances remain fixed on direct read.
      Nothing required "fix selectively" action this pass.

Out of scope for this item: re-testing the already-fixed staged-
conflict and substring-match cases — both are closed separately.

### [B-021] Resolved — .tooltempest.lock resync (closed)

article-pipeline/.tooltempest.lock was pinned at c25dd72 (pre-fix) when
the substring-match fix above landed in ToolTempest. Resynced via
scripts/sync-tooling.sh, then the pin itself committed: article-pipeline
commit `f681e59774471f5a2291478217f1fe1d815aaac1` ("fix(docops): repin
.tooltempest.lock to tooltempest@b66de81").

Verified independently, not just by trusting script output: hash and
byte-diff of the vendored scripts/doc_sync.py and
schemas/execution-record.schema.json (both gitignored — vendoring
split by design, not a diff-scope gap) confirmed the on-disk content
matches ToolTempest b66de81 exactly. The no-op and HARD BLOCK checks
were re-run against the synced article-pipeline copy specifically —
both matched the results already confirmed directly against
ToolTempest, no divergence.

ToolTempest's `main` also needed a push (b66de81 existed only in the
local checkout; origin/main was still at 31f48b7) — confirmed and
approved before pushing, since publishing to a shared remote is a
visible action, not push straight from a routine sync.

Source. DocOps Protocol V2.0 hardening session, 2026-08-19. Finding #2
from Claude Code's read-only comparison of ADR-0001 against
scripts/doc_sync.py, plus systems-loop analysis (O'Connor lens) in the
architect chat.

### [B-022] P2 — doc_sync.py STAGE step can raise an unhandled exception on index.lock contention — RESOLVED

Found during the 2026-08-19 edge-case audit (Scenario 4b, ToolTempest
scripts/doc_sync.py). The STAGE step's `git add` call
(`subprocess.run(["git", "add", *git_add_paths], cwd=root, check=True)`)
has no try/except, unlike every other failure path in the file, which
prints a `[doc_sync pre-commit] FAIL: ...` message and does a clean
`return 1`. If it collides with another process holding
`.git/index.lock`, `check=True` raises `subprocess.CalledProcessError`
unhandled — a raw Python traceback surfaces to the user instead of the
file's otherwise-consistent clean-FAIL pattern.

Reproduction note, important for triage: this was only reproduced by
bypassing git's own commit-time serialization — two `doc_sync.py
pre-commit` processes launched directly and concurrently against the
same staged state, not two real sequential `git commit`s. Two real,
back-to-back commits were also tested in the same session and did not
race (git's own `.git/index.lock` serializes them, so the hook never
actually runs twice at once under normal usage — one `doc_sync.py`
invocation per real `git commit`).

- [ ] Harden the STAGE step's `git add` call against `index.lock`
      contention (or otherwise decide it's out of scope, since normal
      hook usage doesn't trigger it) — not started. Classified P2, not
      P1: narrow, requires an abnormal invocation pattern to surface,
      not something normal single-commit-at-a-time hook usage hits.
      Filing only; no fix implemented as part of this entry.

Source. DocOps Protocol V2.0 hardening session, 2026-08-19 edge-case
audit (Scenario 4b) in the architect chat.

Resolution, 2026-11-12 (closed as obsolete on the Owner's confirmation,
`Closes: B-022` in the closing commit): the target module no longer exists.
[ADR-0075](adr/0075-retire-the-tier-2-doc-sync-and-the-legacy-doc-sync-modules.md)
retired `scripts/doc_sync.py` and `scripts/doc_sync_tier2.py`; the lock
declares only `scripts/docops.py`, so neither module is installed here and
nothing tracked here calls them. The defect was not fixed; there is nothing
left to fix.

### [B-023] P1 — [TOOLTEMPEST] CI for ToolTempest, before the second consumer connects (closed)

<!--
  FILED HERE, NOT IN TOOLTEMPEST: this task is about ToolTempest's own
  infrastructure (CI for the shared tool), not about article-pipeline.
  It's filed in article-pipeline's docs/BACKLOG.md anyway, as a
  deliberate exception, not an architectural default — ToolTempest
  doesn't have an established backlog/issue-tracking convention of its
  own yet, and the owner explicitly chose "filed somewhere I'll
  actually see it again" over "filed in the technically correct repo
  but likely to be forgotten." The [TOOLTEMPEST] tag exists so this
  entry is never mistaken for an article-pipeline task — when picked
  up, the actual work (CI config, pipeline) happens in the tooltempest
  repository, this entry is a pointer, not the task's home.
-->

**Why now, not "someday."** ToolTempest currently has one consumer
(article-pipeline). A second and third consumer are realistically
expected within the next few months (per the owner's own roadmap
timeline, 2026-08-19 session), with up to eight eventually. Every fix
landed in ToolTempest today only reaches consumers via a manual,
easy-to-forget resync step — this session alone hit that exact gap
three separate times (the verify.py exit-code fix, ADR-0002's push,
and the UNKNOWN-pattern fix), each caught only because the architect
or Claude Code happened to notice, not because anything enforced it.
With one consumer, a missed resync or a bad fix is inconvenient. With
several, the same gap becomes silent divergence across projects — some
running a fixed version, some not, with no visibility into which is
which.

**What's needed, concretely.** A CI pipeline in ToolTempest itself
(most likely GitHub Actions, given the repo already lives on GitHub)
that automatically runs the pre-commit/pre-push scenario suite already
exercised manually in this session — no-op, ordinary RECONCILE,
genuine staged/unstaged conflict HARD BLOCK, detached HEAD, no
upstream, UNKNOWN-pattern touched/untouched, verify.py missing/broken
— on every commit to main, before it's mergeable. This catches a bad
fix at the source, before any consumer can pull it, rather than
relying on manual scratch-repo testing being repeated correctly every
single time a change lands.

**Not required alongside CI, but worth deciding together when this is
scoped:** whether resync should also become semi-automatic (e.g., a
bot that opens a PR in each consumer repo when origin/main advances,
requiring one approval click rather than a fully manual
scripts/sync-tooling.sh invocation each time) — this closes the "we
forgot" gap without removing the human review step, unlike full
auto-resync, which would propagate a bad fix instantly to every
consumer with no pause. Worth a real decision when this is picked up,
not assumed either way here.

**Drift Warning mechanism — decided (2026-08-19).** The check runs at
pre-push, not pre-commit. Rationale: pre-commit fires often and must
stay instant and offline-safe (no network call should be added to the
most frequent, most latency-sensitive git operation). pre-push is the
point where network access is already guaranteed -- the author is
about to send data to GitHub regardless, so checking whether
origin/main in tooltempest has advanced past the local
.tooltempest.lock pin adds no new network dependency, only reuses the
connection the push itself requires. The warning surfaces slightly
later than a commit-time check would (at push, not at the moment of
the local commit), which is an accepted, deliberate trade-off, not a
gap -- push is also the natural moment to notice drift, since it's
when the author is about to share this state externally anyway. Not
yet implemented; scoping happens alongside CI.

**Not this session's scope.** Sizing, choosing the CI platform, and
writing the actual pipeline config are a dedicated task, not something
to bundle into DocOps V2.0 hardening. Flagging with a concrete timing
rationale so it isn't lost as abstract "someday" backlog noise.

**Source.** DocOps Protocol V2.0 hardening session, 2026-08-19 —
raised after the third resync-gap instance in one session, discussed
in the architect chat regarding solo-developer risk tolerance for
propagating a shared-tooling fix (e.g., a Python version bump breaking
the recipe for every connected project).

**Closed (2026-08-21).** Implemented as ADR-0005
(`docs/adr/0005-ci-pipeline.md`, tooltempest repo) — tooltempest
commits `e9d700d` (ADR text, landed together with ADR-0006) and
`71f53d8` (the actual CI workflow, test harness, and fixtures).
Delivers exactly the "What's needed, concretely" scenario suite above
(no-op, ordinary RECONCILE, genuine staged/unstaged conflict HARD
BLOCK, detached HEAD, no upstream, UNKNOWN-pattern touched/untouched,
verify.py missing/broken) as a GitHub Actions workflow triggered on
`pull_request` targeting `main`.

One deliberate divergence from a literal reading of "before it's
mergeable," stated plainly rather than closed over silently: ADR-0005
chose **informational-only** enforcement, not a required/blocking
status check — reasoned explicitly in the ADR's own Why section
("informational-first is the lower-risk sequencing" for a suite that
hasn't yet run for real or proven it doesn't false-positive).
Promoting it to a required check is named in the ADR as a distinct,
later decision, not bundled into this closure.

Not addressed by ADR-0005, and not part of this closure: the "Drift
Warning... scoping happens alongside CI" note above (ADR-0005's own
Scope/Invariants section explicitly excludes Drift Warning as a prior,
fixed decision, out of scope for it) and the optional
semi-automatic-resync-bot idea (still undecided — this entry itself
already flagged it as optional, "not assumed either way here"). Note:
Drift Warning itself already runs today, in this repo's own pre-push
hook — via a separate, prior mechanism, `docs/adr/0032-drift-warning.md`
(observed directly in this session's own pushes: "[pre-push] Checking
ToolTempest drift (.tooltempest.lock vs origin/main)..."). It predates
this entry and was never something ADR-0005 needed to newly deliver.

### [B-024] P2 — doc_sync_tier2.py CLI exit-code semantics for no-op runs — RESOLVED

Found during Tier 2 Stage 4 (CLI entry point) implementation,
2026-08-19. `apply_tier2_sync()`'s CLI wrapper exits 0 only when
`result["status"] == "applied"`; a fully valid invocation where the
proposed content matches what's already on disk (`status ==
"no_changes"`) exits non-zero, per the literal Stage 4 task wording
("0 if applied, non-zero otherwise"). A future scripted/CI caller
treating any non-zero exit as a hard failure would conflate "nothing
needed to change" with a real error (bad JSON, a gated-document
rejection, etc.).

- [ ] Not fixed now: no automated caller exists yet to be affected by
      it. Revisit when Phase 5 (sync-tooling completeness, below) or
      ADR-0033's GitHub Actions implementation gives this a real
      caller.

**Source.** Tier 2 /doc-sync implementation session, 2026-08-19,
Stage 4.

Resolution, 2026-11-12 (closed as obsolete on the Owner's confirmation,
`Closes: B-024` in the closing commit): the target module no longer exists.
[ADR-0075](adr/0075-retire-the-tier-2-doc-sync-and-the-legacy-doc-sync-modules.md)
retired `scripts/doc_sync.py` and `scripts/doc_sync_tier2.py`, including
`apply_tier2_sync()` and its CLI wrapper; neither module is installed here and
nothing tracked here calls them. The exit-code semantics were not changed;
there is no caller or code left to apply them to.

### [B-025] P2 — ADR lifecycle state machine + structural validation + generated index

Found during the ADR-0033 discussion (contributor governance),
2026-08-19. Currently ADR status is free-text and unenforced: there is
no automated check that a new ADR's number is unique, that a
"Supersedes" relationship is followed through (the old ADR actually
marked Superseded), or that status transitions are valid. Not urgent
while the project has one contributor, but becomes relevant once
ADR-0033's contributor flow is live and external PRs can introduce
ADRs.

Two separable pieces, do not conflate:

- [x] Lightweight: a CI check that a new ADR's number doesn't collide
      with an existing one and that the file's header number matches
      its filename. Done, 2026-08-20 (DocOps SPEC.md M5):
      `scripts/check_adr_numbering.py` +
      `.github/workflows/adr-numbering-check.yml`. TDD-verified against
      a synthetic collision and a synthetic filename/header mismatch
      (RED before implementation, GREEN after). Along the way, found
      that ADRs 0001–0031 use a `# NNNN — Title` header format (no
      "ADR-" prefix) distinct from 0032+'s `# ADR-NNNN: Title` — a real,
      previously-undocumented format difference, not a numbering bug;
      the check accepts both, since `docs/CONSTITUTION.md` mandates the
      field set, not one exact header string.
- [x] Full design's blocking gate resolved, 2026-08-20: ADR-0036
      (`docs/adr/0036-adr-lifecycle-state-machine-contract.md`) is the
      preceding ADR this piece required — Accepted, describing the
      Proposed → Accepted → Deprecated/Superseded state machine, the
      Supersedes/Superseded-by field pair, and the generated
      `ADR-INDEX.md` contract. Implementation of that contract (CI
      enforcement, index generator) is still separate, later work — not
      done by ADR-0036 or this checkbox, per the entry's own sequencing
      rule.

**Source.** Tier 2 /doc-sync implementation session, 2026-08-19,
ADR-0033 discussion. Both pieces closed/unblocked 2026-08-20, DocOps
SPEC.md M5.

### [B-026] P1 — sync-tooling.sh completeness testing (Phase 5) (closed)

Found during the Tier 2 implementation session, 2026-08-19.
`.tooltempest.lock` was repinned to a new ToolTempest commit that
included a new file (`scripts/doc_sync_tier2.py`), but
`sync-tooling.sh`'s vendored-file list is a static, hand-maintained
list written before Tier 2 existed. The repin succeeded (correct SHA
pinned, Drift Warning silenced) while the new file silently failed to
reach article-pipeline — caught only because Claude Code manually
diffed the two ToolTempest commits during an unrelated task, not by
any automated check. Fixed for this specific case (see commit
`f51c528`), but the underlying gap — no test catches a new ToolTempest
file that should be vendored but isn't — remains.

Two separable pieces, do not conflate:

- [x] Regression test (cheap): verify every file currently listed in
      `sync-tooling.sh`'s copy commands actually exists in ToolTempest
      at the pinned commit. Catches typos/renames/deletions in the
      existing list, not missing new entries. Implemented as
      `scripts/test-sync-tooling-manifest.sh`, 2026-08-19: parses the
      `cp` lines out of `sync-tooling.sh`, resolves the pinned commit
      from `.tooltempest.lock`, and checks each vendored path's
      existence in the ToolTempest repo at that commit via `git
      cat-file -e`. Passes against current state (7/7 files found);
      failure path confirmed with a synthetic missing-file case
      (non-zero exit, names the missing file).
- [x] Completeness design (architectural, needs its own decision —
      likely its own ADR, ToolTempest-side, since it changes what
      ToolTempest commits to exposing to consumers): how a consumer
      discovers that a new ToolTempest file should be vendored,
      without hand-maintaining a list. Candidate direction discussed: a
      manifest file living in ToolTempest itself, with
      `sync-tooling.sh` reading from it instead of hardcoding paths.
      Decided — see below. Implemented 2026-08-21 — see the closing
      note below.

**Decision (owner, 2026-08-19).** Option A — a manifest file living in
ToolTempest, which `sync-tooling.sh` reads instead of hardcoding
paths. Chosen over a ToolTempest-side CI check (Option B) because B
has a hard dependency on CI infrastructure that doesn't exist yet (see
the separate "[TOOLTEMPEST] CI... before the second consumer connects"
item) — A has no such dependency and can proceed now. B remains a
valid future addition on top of A once CI exists (see the new
"Email notification on vendoring drift" item below), not a competing
alternative.

Implementation of Option A itself is NOT scoped by this decision —
this entry's own text already notes it "changes what ToolTempest
commits to exposing to consumers," likely needs its own ADR,
ToolTempest-side. This records the decision; a future task scopes and
implements it.

Sequencing: after current Tier 2 work closes (Tier 1 regression check
+ final doc-sync marking Tier 2 as implemented).

**Source.** Tier 2 /doc-sync implementation session, 2026-08-19.

**Closed (2026-08-21).** Option A implemented in full. ToolTempest
gained `MANIFEST.txt` at its repo root (ADR-0006,
`docs/adr/0006-vendor-manifest.md` — tooltempest commit `e9d700d`)
plus its own completeness-check script (`scripts/check_manifest.py`,
same commit) verifying `MANIFEST.txt` against `git ls-files` on
ToolTempest's own side. In this repo: `sync-tooling.sh` now reads the
vendored-file list from `MANIFEST.txt` at the pinned commit instead of
a hardcoded list (commit `6c90436`); `.tooltempest.lock` repinned to
`71f53d88a316370f164a0b1ea728f012f28c2b99` to pick up both ADR-0005
and ADR-0006 (commit `7556b56`); the regression test above
(`scripts/test-sync-tooling-manifest.sh`) rewritten to check
`MANIFEST.txt` entries against ToolTempest at the pinned commit
instead of parsing `sync-tooling.sh`'s old `cp` lines — superseding
bullet 1's original description above, which described the
now-replaced mechanism (commit `f8d65c6`); and `docs/CONSTITUTION.md`
gained a "ToolTempest consumer obligation" section requiring any
session that changes ToolTempest's vendored directories to run
`scripts/check_manifest.py` and update `MANIFEST.txt` in the same
commit (commit `6d3b9e5`). Verified end-to-end: `sync-tooling.sh` run
against the new pin picked up `scripts/doc_sync_tier2.py` and the new
`scripts/check_manifest.py` automatically, with neither file named
anywhere in this repo's own scripts.

### [B-027] P1 — Implement ADR-0033's GitHub Actions workflow — RESOLVED

Found: 2026-08-19. ADR-0033
(docs/adr/0033-contributor-governance-post-merge-reconciliation.md) is
Accepted — the design for a contributor-facing GitHub Actions workflow
is fully specified, including token scoping, the
reconciliation-PR-as-confirmation mechanism, and the close-and-reopen
resolution for concurrent `docs/` changes. The workflow itself has not
been built. Acceptance of the ADR was mistakenly treated as equivalent
to this being scheduled work in an earlier draft of a session handoff
document — it wasn't; this entry corrects that gap.

Scope of the implementation task (per ADR-0033's own Decision and
Validation sections, do not re-derive):

- [x] GitHub Actions workflow calling `apply_tier2_sync()` for
      `ARCHITECTURE.md` (ADR-0033 point 1, narrowed — see ADR-0035
      below: no gated-doc diff-capture half of this step remains,
      since there is no longer a reconciliation PR to feed it). Done:
      `.github/workflows/adr-0033-reconciliation.yml` +
      `.github/scripts/reconcile.py`, 2026-08-20. Verified by dry-run
      against an isolated scratch repo (fake local origin, no real
      GitHub/network side effects) — `no_changes` path (content
      already matches, the common case), the file-absent edge case,
      and a real `git commit`+push-to-fake-origin all confirmed
      working end-to-end. NOT tested against a real GitHub
      `pull_request: closed` event — that's the separate testing
      checkbox below. One finding from the dry-run: `status: "applied"`
      is structurally unreachable in this design, not just untested —
      `proposed` is always read from the same on-disk content
      `apply_tier2_sync()`'s own internal snapshot also reads, so the
      diff is always empty by construction. Only `no_changes`/`error`
      are reachable outcomes; noted, not fixed here (would require
      diffing against pre-merge git history, deliberately kept out of
      this narrowed slice's scope).
- ~~Reconciliation PR opened for `BACKLOG.md`/`ROADMAP.md` changes;
      merge = accept, close-without-merge = reject (point 2).~~
      **Superseded by ADR-0035** — see decision note below. Not
      implemented; will not be, under the current design.
- ~~Rollback on PR close triggers `restore_snapshots()` via a
      GitHub event handler (point 3).~~ **Superseded by ADR-0035** —
      no post-merge gated-doc mutation exists to roll back. Not
      implemented; will not be, under the current design.
- [x] Scope-zeroed, least-privilege token permissions per job — no job
      scoped to merge authority (point 4, simplified per ADR-0035's
      Consequences: no reconciliation-PR-opening job, no PR-close
      rollback job — only the point-1 `ARCHITECTURE.md`-write job
      needs a permissions block now). Done: top-level `permissions: {}`
      plus `permissions: {contents: write}` on the single `reconcile`
      job only — no `pull-requests` scope anywhere in the workflow.
- [x] Close-and-reopen handling for concurrent `docs/`-touching merges
      (point 5) — assessed and closed, 2026-08-20 (DocOps SPEC.md M3).
      Point 5 as originally written is moot: it existed to handle a
      reconciliation PR going stale while open, and no reconciliation PR
      exists anywhere in the ADR-0035-narrowed design (removed for
      BACKLOG.md/ROADMAP.md by the pre-merge gate; never existed for
      ARCHITECTURE.md's direct-write). This is an assessment closing, not
      a changed decision — nothing here contradicts or supersedes
      ADR-0035 — so no new ADR was written for it. A related but
      different gap was found and fixed in the same pass:
      `.github/scripts/reconcile.py`'s `git push` had no retry/rejection
      handling, so two contributor PRs merging close together could
      crash one reconciliation run uncaught on a non-fast-forward
      rejection, silently losing that run's evidence record. Fixed via
      `push_with_retry()` (fetch+rebase retry, max 3 attempts, clean
      controlled failure if still rejected) — TDD per
      `docs/CONSTITUTION.md`'s TDD rule (a confirmation/retry mechanism
      whose entire job is triggering correctly under a race condition):
      a scratch-repo race test written and confirmed RED (uncaught
      `CalledProcessError`, raw traceback) against the pre-fix script,
      then GREEN after the fix (retry succeeds, both runs' evidence
      records land on `origin`), plus a separate permanent-failure
      scratch test confirming a still-broken remote fails cleanly
      (`[reconcile] FAIL: ...`, exit 1, no traceback) rather than merely
      succeeding once.
- [x] Evidence logging matching Tier 1's existing record format
      (point 6). Done, adapted: `reconcile.py` writes one JSON record
      per run to `.tempest/runs/`, reusing Tier 1's naming
      (`make_run_id()`) and retention (`prune_run_records()`)
      convention — but NOT `schemas/execution-record.schema.json`
      itself, which was found (by reading it) to be pre-commit-only
      (`hook` enum literally `["pre-commit"]`, `additionalProperties:
      false`, fields specific to CHECKPOINT.md/SPEC.md structural
      counters). Reusing that schema verbatim for a reconciliation run
      isn't possible without violating its own constraints. The
      record instead carries `pr_number`, `merged_commit_sha`,
      `written`, `status` (`applied`/`no_changes`/`error` — narrowed
      from ADR-0033 point 6's original `applied`/
      `rejected-and-rolled-back`/`superseded-by-reopen`, since the
      latter two belonged to the now-superseded reconciliation-PR
      flow), and `error`. Verified by dry-run (see point 1's note
      above) that the record is written, correctly shaped, and
      committed alongside (or in place of) the `ARCHITECTURE.md`
      write.
- [x] Testing per ADR-0033's Validation section — GitHub-event-adapted
      equivalents of Tier 2 Stage 3's scenarios, plus the
      close-and-reopen path under a simulated concurrent merge. Scope
      narrows with points 2/3's removal; not re-derived here. Done,
      2026-08-21: `.github/scripts/test-reconcile.sh` +
      `.github/scripts/test_reconcile_error_path.py` (both permanent,
      committed). Same method as the existing `push_with_retry()`
      precedent — isolated scratch repo(s), fake local `origin`, no
      contact with real origin or the GitHub API. Six-scenario source:
      ToolTempest commit `dca412e` ("Verified against six scenarios:
      accept-all, atomic rollback, dirty pre-invocation state,
      constrained non-interactive mode, invalid input as rejection,
      exception mid-flow"), read directly from the ToolTempest checkout
      since Tier 2's own Stage 3 test was never committed to either
      repo. Mapping, adapted to reconcile.py's ADR-0035-narrowed scope
      (ARCHITECTURE.md only, always non-interactive, no reconciliation
      PR, no rollback):
      - accept-all → clean apply via a merge (script Case 1):
        docs/ARCHITECTURE.md present, `status=no_changes` (by
        construction — see docs/BACKLOG.md's existing "`status:
        \"applied\"` is structurally unreachable" finding), evidence
        record committed and pushed.
      - dirty pre-invocation state → docs/ARCHITECTURE.md absent at
        reconciliation time (Case 2): `proposed` stays empty, no crash,
        no file created, still committed and pushed.
      - constrained non-interactive mode → static check (Case 3):
        `proposed[...]` is assigned exactly once in reconcile.py, only
        under `ARCHITECTURE_MD` — no code path exists that could ever
        populate a `GATED_DOCS` key. `doc_sync_tier2.py`'s own runtime
        `RuntimeError` enforcement of this is ToolTempest's, already
        covered by its Stage 3 suite, not re-tested here.
      - atomic rollback → N/A. ADR-0035 removed the only mutation
        (BACKLOG.md/ROADMAP.md) this rolled back; reconcile.py's own
        ARCHITECTURE.md write has no rollback path — a failure just
        logs an "error" evidence record and exits 1 (see exception
        mid-flow below). Nothing exists to roll back.
      - invalid input as rejection → N/A. reconcile.py always calls
        `apply_tier2_sync(interactive=False)`; no `input()` prompt
        exists in this workflow to reject.
      - exception mid-flow → `test_reconcile_error_path.py`, Case 6,
        separate from the shell script. Finding: reconcile.py's own
        `proposed` content is always read back from the exact file
        already on disk (ADR-0034), so `apply_tier2_sync()`'s diff
        against that same content is always empty — its
        `write_text()` call is never actually reached, so no real
        OS-level fault can be injected through content differences. A
        git-scratch scenario cannot exercise reconcile.py's
        try/except around `apply_tier2_sync()` at all for this reason.
        Tested instead via `unittest.mock.patch.object` forcing
        `apply_tier2_sync()` to raise: confirmed a clean "error"
        evidence record (status, error message captured), still
        committed and pushed, exit 1 — not a crash or a silently lost
        record.
      Close-and-reopen path (point 5 / Validation section): confirmed
      moot as originally specified — already recorded in this same
      file's "Implement ADR-0033's GitHub Actions workflow" history (no
      reconciliation PR exists anywhere in the ADR-0035-narrowed
      design). Reformalized as a permanent regression test (Case 4) of
      the concurrency hazard found in its place — a git push race
      between two reconciliation runs — whose fix (`push_with_retry()`)
      was previously verified only by an uncommitted scratch test
      (SPEC.md M3); Case 5 covers the corresponding permanent-failure
      path (origin genuinely unreachable: clean exit 1, no traceback).
      Mutation-tested, same discipline as this repo's other regression
      scripts: Case 4 confirmed RED (exit 1, retry not attempted)
      against a temporarily un-hardened `reconcile.py` (`push_with_retry()`
      swapped for a single non-retrying push), GREEN after reverting;
      Case 6 confirmed RED (uncaught `RuntimeError` traceback) against
      a temporarily unguarded `apply_tier2_sync()` call (try/except
      removed), GREEN after reverting. Both reverts confirmed clean via
      `git status`/`git checkout --`, no commit ever made with the
      mutated code.

      NOT covered: the `pull_request.closed`/`merged != true` guard
      that keeps the `reconcile` job from running at all on a
      closed-without-merge PR. That guard is
      `adr-0033-reconciliation.yml`'s job-level `if:` condition, not
      application logic in reconcile.py — it cannot be exercised by
      invoking the script directly, only by GitHub's own Actions
      runtime. Verified by reading the workflow file instead (the
      condition is present and correctly gated); not independently
      re-executable outside GitHub Actions.
- [x] Manual follow-up, not a code task: configure GitHub branch
      protection on `main` to require code-owner review on
      `docs/BACKLOG.md`/`docs/ROADMAP.md` (the `.github/CODEOWNERS`
      file alone has no enforcement effect until this is turned on —
      per ADR-0035's Validation section). Done — configured in a prior
      session (not logged separately at the time) and independently
      re-verified live, 2026-08-20, via `gh api
      repos/mikkiola/article-pipeline/branches/main/protection`:
      `required_pull_request_reviews.require_code_owner_reviews: true`,
      `required_approving_review_count: 1`. ADR-0035's Validation
      section's open verification step is satisfied.

      Same configuration action also left GitHub's `enforce_admins`
      (admin bypass) toggle disabled — a separate facet of this same
      branch-protection rule, adjacent to but distinct from the
      review-requirement question this checkbox tracked. That was
      likewise decided and applied in a prior session but never
      recorded anywhere; closed now as its own documentation gap, not
      a new decision — see ADR-0039
      (`docs/adr/0039-branch-protection-admin-bypass.md`).

**Status correction (2026-08-19).** No `.github/workflows/` file
exists yet — confirmed via `find .github`, `git log --all -- .github/`,
and `git status`, all empty. A "first slice" implementation of point 1
was attempted this session but stopped at a BLOCKING finding-unknowns
result (the `proposed`-content-source gap, since resolved — see
ADR-0034 and `CONTRIBUTING.md` below) before any file was created.
Resolving that blocker did not retroactively build the skeleton; none
of the checkboxes above should be read as started. A later task
attempting to "extend" or build on an existing workflow file should
first re-confirm this file still doesn't exist, rather than assuming
a prior session completed it.

**Decision (owner, 2026-08-19).** The content passed as `proposed` to
`apply_tier2_sync()` is supplied by the contributor — their own PR
includes the doc updates (`ARCHITECTURE.md`/`BACKLOG.md`/`ROADMAP.md`)
per a documented contribution requirement (see the new
`CONTRIBUTING.md` item below), not generated by the Action or an LLM
call inside it. The Action re-reads the merged PR's tree rather than
generating content. This resolves the BLOCKING gap found this
session: ADR-0033's own text specifies the confirmation/atomicity/
rollback mechanics but never states where `proposed`'s content
originates — this was an unstated assumption in the accepted ADR, not
a decided detail.

This decision changes what ADR-0033 point 1 means in practice: for
`ARCHITECTURE.md`, `apply_tier2_sync()`'s "direct write" becomes an
effective re-write of content the contributor's merge already
committed to the tree, not new content generation. This is a material
enough clarification of an accepted ADR's unstated premise that it
should be recorded as its own ADR (new number, article-pipeline,
references and extends ADR-0033, does not edit it per Immutable
Lineage) before the workflow implementation resumes — filed as the
first checkbox below.

Rejected alternatives (investigated this session, not chosen): an LLM
call inside the Action drafting doc updates from the PR diff (new
dependency, cost, and failure surface on the project's most protected
documents); a revived rule-based diff classifier (`doc_impact.py`-
style — already built and explicitly abandoned in this repo, commit
`a8487c4`, as "too conservative, wrong scope"); the owner manually
supplying `proposed` per PR (adds a manual step this decision avoids).

- [x] Write a new ADR (article-pipeline, next free number per `ls
      docs/adr/`) documenting this decision before resuming Part B's
      GitHub Actions workflow implementation. Done: ADR-0034
      (`docs/adr/0034-contributor-supplied-doc-updates.md`),
      2026-08-19.
- [x] Add a `CONTRIBUTING.md` requirement (new or existing file, check
      first) stating that a PR touching functionality requiring
      `ARCHITECTURE.md`/`BACKLOG.md`/`ROADMAP.md` updates must include
      those doc updates in the same PR, in the format Tier 1/Tier 2
      doc-sync expects. Done: `CONTRIBUTING.md` created (new file),
      2026-08-19.
- [ ] Confirm what Tier 1's existing pre-commit/pre-push doc_sync
      validation actually checks today — whether it already flags a
      PR missing required doc updates, or whether that's a gap this
      decision now depends on closing. Do not assume either way; check
      `scripts/doc_sync.py`'s actual logic.

**Finding (2026-08-19).** Tier 1's `doc_sync.py` does NOT cover this —
confirmed gap, not covered. Read in full: `cmd_pre_commit()` and
`cmd_pre_push()` both operate entirely through `run_verify()`
(`scripts/verify.py`), which discovers and structurally validates only
per-component `SPEC.md`/`CHECKPOINT.md` files (required-field
presence, milestone-checkbox structure) — it contains no logic that
inspects `ARCHITECTURE.md`, `BACKLOG.md`, or `ROADMAP.md` at all, and
no logic that checks whether a commit/PR touching functionality
requiring doc updates actually included them. `pre-commit`'s own
success message ("N doc-owned file(s) scanned, all structurally OK")
is accurate: it is a structural check of files already present, not a
completeness check of whether the right files are present.

The one place `ARCHITECTURE.md` is examined at all is a separate
mechanism, not part of `doc_sync.py`: `scripts/hooks/pre-push`'s own
inline "component-directory changes paired with an ARCHITECTURE.md
update" check. It is warning-only (never sets `fail=1`, never blocks
a push — confirmed by reading the script), checks `ARCHITECTURE.md`
only (never `BACKLOG.md`/`ROADMAP.md`), and only fires for a
hardcoded list of component directories. This check, and whether its
warning-only design is deliberate, is already a separate, open item
in this file's "Owner decisions needed" section — not resolved here.

ADR-0034's Consequences section correctly flagged this as an open,
unverified dependency. This confirms it as a real gap; no fix is
proposed here — a future task scopes one.

**Decision (owner, 2026-08-19).** ADR-0033 points 2 and 3 (the
post-merge reconciliation PR as confirmation gate for
`BACKLOG.md`/`ROADMAP.md`, and rollback on its rejection) are
superseded by ADR-0035
(`docs/adr/0035-pre-merge-gate-for-gated-docs.md`). Found this
session, Part B second slice: building the workflow revealed that
under ADR-0034 (contributor supplies gated-doc content in their own
PR, which merges normally before any post-merge automation runs), a
reconciliation PR computed against current `main` always has an empty
diff — the content it would propose already matches what's on `main`,
since the contributor's ordinary merge already wrote it. This makes
points 2/3 a structural no-op, not a fixable implementation detail —
a finding-unknowns BLOCKING result, reported and stopped on before
any workflow code was written. Three independent external
architectural reviews this session converged on the same diagnosis
(gate-after-mutation / post-hoc gate / TOCTOU-adjacent pipeline
conflict) and the same fix: a pre-merge gate via GitHub CODEOWNERS +
branch protection on the two gated paths, replacing the post-merge
reconciliation-PR mechanism entirely for those files. ADR-0033 itself
is unedited (Immutable Lineage); points 1, 4, 5, 6 remain in effect,
point 4 simplified per ADR-0035's Consequences. `.github/CODEOWNERS`
is added as part of this decision; branch protection configuration
itself is a manual GitHub repo-settings step, not done as part of
this decision — see the checkbox above.

Resolution, 2026-11-12 (closed as obsolete on the Owner's confirmation,
`Closes: B-027` in the closing commit): the work this entry tracked no longer
exists. [ADR-0073](adr/0073-retire-post-merge-reconciliation.md) retired the
post-merge reconciliation workflow and its script.
[ADR-0075](adr/0075-retire-the-tier-2-doc-sync-and-the-legacy-doc-sync-modules.md)
retired `scripts/doc_sync.py` and `scripts/doc_sync_tier2.py`, which are no
longer installed here. The one checkbox left open above asks about
`scripts/doc_sync.py`'s logic, a module that no longer exists; the Finding
above answers it and the box is left as written. The pre-merge gate of
ADR-0035 (CODEOWNERS and branch protection) is not part of this closure.

### [B-028] P2 — Email notification on vendoring drift (depends on [TOOLTEMPEST] CI)

Found: 2026-08-19, during the sync-tooling.sh completeness (Phase 5)
piece-2 decision. The owner wants to be notified by email if a
vendoring drift or CI failure occurs while not actively working the
project (e.g., away on another project) — a silent local script
failure isn't enough. This is not a competing mechanism to the
manifest decision (Option A, above) or a future CI check (Option B)
— it's a notification channel layered on top of whichever detection
mechanism exists.

Hard dependency: cannot be implemented before the "[TOOLTEMPEST] CI,
before the second consumer connects" item exists and runs, since
there is no CI job to attach a failure notification to yet. GitHub
Actions supports failure-triggered email natively via repository
notification settings once a workflow exists — no custom code is
expected to be needed for the basic case, but this hasn't been
verified against this project's specific setup.

- [ ] Not actionable until the [TOOLTEMPEST] CI item is built.
- [ ] When CI exists: confirm whether GitHub's built-in
      failed-workflow email notification is sufficient, or whether a
      custom notification step is needed.

**Source.** Architect chat session, 2026-08-19, sync-tooling.sh
completeness (Phase 5) piece-2 decision discussion.

### [B-029] P3 — Contributor scoring/reputation for doc-compliant PRs

Found: 2026-08-19, during the ADR-0033 workflow implementation
session, alongside the decision that contributors supply their own
doc updates (see the P1 ADR-0033 entry above). The owner wants some
form of positive signal/recognition for contributors who follow the
project's contribution rules correctly (e.g., include correct doc
updates in their PR on the first attempt) — not yet specified as a
concrete mechanism (could be a PR label, a leaderboard, a badge, a
`CONTRIBUTING.md` acknowledgment, or something else).

This is explicitly unscoped — do not treat any of the above as a
decision. Needs a `/spec` pass to turn into an actionable design once
prioritized; not blocking Part B or ADR-0033's implementation.

- [ ] Needs `/spec` before any implementation.

**Source.** Architect chat session, 2026-08-19, ADR-0033 workflow
implementation session (Part B blocker resolution discussion).

### [B-030] P2 — SPEC.md had no location/lifecycle rule — found two orphaned copies, one deleted

Found: 2026-08-20. `docs/CONSTITUTION.md`'s "SPEC.md's status" section
states SPEC.md "is scoped to one component or task" but never
specifies WHERE it must live, what it must be named, or what happens
to a prior SPEC.md when a new one starts. `~/.claude/skills/spec/
SKILL.md` writes SPEC.md to whatever directory is the invoking
session's cwd at invocation time — no naming/location logic tied to
component name.

Result: two independent, unlinked SPEC.md files existed simultaneously
— root SPEC.md (about Evidence Package, first commit `46d1a41`
2026-08-11, last commit `e98a119` 2026-08-16) and
`context_layer/SPEC.md` (about the Context Layer component, first
commit `c480ab4` 2026-08-15, last commit `109eeb0` 2026-08-16). Both
components are fully implemented and closed (Evidence Package: M1-M5
done, commits `2fe0aac..29f716f`; Context Layer: all 6 milestones
done, ADR-0029). Neither SPEC.md was ever cleaned up, archived, or
consolidated once its component's work finished.

Owner decision (2026-08-20): going forward, SPEC.md has exactly ONE
location — repo root (`./SPEC.md`), for whichever task is currently
active. A new `/spec` session overwrites the existing root SPEC.md
directly rather than creating a new file elsewhere; history of what a
prior SPEC.md said lives in `git log -- SPEC.md`, not in a separate
archived copy or a CHANGELOG.md (this project deliberately does not
maintain one — see this entry's own existence as the precedent for
where such findings go instead: `docs/BACKLOG.md`, `docs/adr/`, and
git commit history).

To find what a since-overwritten SPEC.md said for a past component:
`git log --follow -- SPEC.md` for anything written to the root path,
or, for this specific historical case, `git log --follow --
context_layer/SPEC.md` (file deleted in this session — history still
recoverable via `git log`/`git show` on any commit SHA in that range,
e.g. `git show c480ab4:context_layer/SPEC.md`).

- [ ] `docs/CONSTITUTION.md`'s "SPEC.md's status" section updated to
      state this location/lifecycle rule explicitly. Done as part of
      this same session — see the section itself.
- [ ] Confirm `~/.claude/skills/spec/SKILL.md`'s actual write-location
      behavior matches the new rule (root only, not cwd-dependent) —
      NOT in scope for this task to fix (that skill lives outside
      this repo, in ToolTempest's eventual portable-tool design, still
      being scoped) — flag as a follow-on dependency only.

**Source.** Architect chat session, 2026-08-20, SPEC.md audit.

### [B-031] P2 — CHECKPOINT.md orphaning recurs: same pattern as the SPEC.md finding above, no rule of its own (closed)

Found: 2026-08-20, while writing the DocOps SPEC.md (this session). Root
`CHECKPOINT.md` is entirely about the closed Evidence Package component
("Milestones перенесены из `SPEC.md`" — its own header line — tracking
M1-M6 of the old root SPEC.md this session overwrote with the DocOps
spec). `scripts/verify.py` still discovers and structurally validates it
(6/6 well-formed units, exit 0) as the paired VC-source for whatever
SPEC.md currently lives at root — it has no way to detect that the pairing
is now topically stale, only that it's structurally parseable.

This is the same orphaning pattern as the entry directly above (two
unlinked SPEC.md copies, one deleted) — a derived/paired doc-tracking file
left behind when the document it was paired with moved on, with no
location/lifecycle rule of its own to say what should happen to it. That
entry added a rule for SPEC.md's own lifecycle (`docs/CONSTITUTION.md`,
"SPEC.md's status" section); no equivalent rule exists for CHECKPOINT.md.

Owner decision (2026-08-20, this session): not resolved now — CHECKPOINT.md
is left in place, stale, deliberately. Filing this entry is the entire
scope of the finding; it does not decide whether CHECKPOINT.md should get
its own single-location/overwrite rule (mirroring SPEC.md's), should be
deleted outright now that its paired SPEC.md changed topic, or something
else. A future task or `/spec` pass resolves this, not this entry.

- [x] Decided, 2026-08-20 (DocOps SPEC.md M6): not a lifecycle rule —
      the pattern itself is deprecated. ADR-0037
      (`docs/adr/0037-checkpoint-md-pattern-deprecated.md`) removes
      CHECKPOINT.md as a VC-source pattern entirely rather than giving
      it a parallel single-location/overwrite rule, because a
      lifecycle rule alone wouldn't have fixed the actual defect: a
      correctly-managed CHECKPOINT.md could still silently outrank a
      SPEC.md's own inline content the moment the two drifted briefly
      out of sync. Root `CHECKPOINT.md` deleted; `scripts/verify.py`'s
      `classify()` no longer checks for it.

**Source.** Architect chat session, 2026-08-20, DocOps SPEC.md session.
Closed 2026-08-20, DocOps SPEC.md M6.

### [B-032] Resolved — [TOOLTEMPEST] README.md → TIER2_DOCS (closed)

<!--
  FILED HERE, NOT IN TOOLTEMPEST: same convention as the existing
  "[TOOLTEMPEST] CI for ToolTempest" entry above — this is ToolTempest's
  own infrastructure, filed here anyway because that's where the owner
  will actually see it again. When picked up, the real work happens in
  the mikkiola/tooltempest repository, this entry is a pointer.
-->

Found: 2026-08-20, during SPEC.md M1/M2 implementation (this session).
`SPEC.md`'s M1 milestone was designed assuming `TIER2_DOCS`
(`scripts/doc_sync_tier2.py`) was an article-pipeline-owned file. It is
`.gitignore`'d, vendored from `mikkiola/tooltempest` — a local edit here
wouldn't persist and isn't the right place to make the change regardless.

Design content: add `"README.md"` to `TIER2_DOCS` (not `GATED_DOCS`) —
direct-write, same treatment as `ARCHITECTURE.md`, not CODEOWNERS-gated,
since README.md doesn't encode owner judgment the way
`BACKLOG.md`/`ROADMAP.md` do. Consistent with ADR-0035's
anti-post-hoc-gate precedent.

**M2 correction (2026-08-21): closed here, was never a ToolTempest
item.** This entry originally also carried M2 (Tier 1 content-level
doc-update checking), bundled with M1 under the same cross-repo
re-scope. That was wrong: M2's actual target, the component-directory/
doc pairing check, lives entirely in article-pipeline's own
`scripts/hooks/pre-push` (now `scripts/check-doc-pairing.sh`) — its
`component_dirs` list is article-pipeline-specific project knowledge,
not a generic ToolTempest mechanism. ToolTempest's own README confirms
this boundary explicitly: "each consumer that wants it has to replicate
the pattern into its own pre-push hook independently." M2 is now
implemented directly in article-pipeline (`scripts/check-doc-pairing.sh`
+ `scripts/test-doc-pairing-check.sh`, DocOps SPEC.md M2) — see
`SPEC.md`'s M2 section, not this entry.

- [x] M1 done in ToolTempest: ADR-0004, commit `aaff388` ("feat(docops):
      add ADR-0004, README.md as 4th Tier 2 direct-write doc"). Found
      only reachable from ToolTempest's local `main` at the time (not
      yet on `origin/main`) — pushed as part of this resync (clean
      fast-forward, one commit, verified before pushing to the shared
      remote).
- [x] Resynced into article-pipeline, 2026-08-21: `.tooltempest.lock`
      repinned to `aaff38834ff3936eb3c4cbd2911615cfb9b5b47f`. Verified:
      `TIER2_DOCS` includes `README.md`, `GATED_DOCS` unaffected,
      vendored files byte-identical to ToolTempest at `aaff388`,
      `scripts/test-sync-tooling-manifest.sh` passes, pre-push's drift
      warning gone.
- [x] Follow-up done, 2026-08-21: `CONTRIBUTING.md` updated —
      `README.md` added to the tracked-document list (now four, was
      three), noting it flows through the same contributor-supplied-
      content model as `ARCHITECTURE.md` (ADR-0034).

**Source.** DocOps SPEC.md implementation session, 2026-08-20. M2
correction and resync, 2026-08-21.

### [B-033] P2 — README.md has no automated sync path today (reconcile.py hardcodes ARCHITECTURE.md only) — RESOLVED

Found: 2026-08-21, during this session's P1-P5 DocOps fact-check
(read-only verification of the session-end doc-sync `SPEC.md`, commit
`24c5571`, against real code/config/logs, not against what any prior
session claimed about itself). `docs/README.md` is formally listed in
`TIER2_DOCS` (ADR-0004, same direct-write treatment as
`docs/ARCHITECTURE.md`), and the underlying `apply_tier2_sync()` library
function (`scripts/doc_sync_tier2.py`) correctly supports writing it.
But `.github/scripts/reconcile.py` — the only script that currently
calls `apply_tier2_sync()` automatically — hardcodes its `proposed`
dict to `docs/ARCHITECTURE.md` only (`ARCHITECTURE_MD =
"docs/ARCHITECTURE.md"`; `README.md` is never read into `proposed`).
In practice, `README.md` has no automated sync path anywhere today,
despite ADR-0004's intent and despite the closed "[TOOLTEMPEST]
README.md → TIER2_DOCS" entry above describing it as getting the same
treatment as `ARCHITECTURE.md`.

Owner decision (2026-08-21): explicitly not an immediate fix.
`reconcile.py` only runs at P5 (post-merge PR reconciliation), and this
is a solo-developer repo where PRs are rare — realistically once every
few months, if ever, only if an external contributor appears (confirmed
this session: exactly one merged PR exists in this repo's entire
history, and the reconciliation workflow has zero real runs —
`gh run list --workflow=adr-0033-reconciliation.yml` returns empty).
The owner's actual day-to-day doc-sync path is direct commits to `main`
(ADR-0039 admin bypass), not the PR flow. Fixing `reconcile.py` now
would close a gap in a path that's barely used, while whether an
equivalent gap exists in the actually-used direct-push path remains
separately unexamined — not assumed either way.

- [ ] Not fixed now — see owner decision above.
- [ ] Revisit if/when the PR path becomes more active (a contributor
      joins), or when the session-end doc-sync `SPEC.md` (commit
      `24c5571`) reaches its own implementation phase — that
      implementation may be a more natural place to fix README.md's
      sync path than a standalone patch to `reconcile.py` today.

**Source.** P1-P5 DocOps fact-check, this session, 2026-08-21 (read-only
verification against `scripts/doc_sync_tier2.py`,
`.github/scripts/reconcile.py`, live `gh api`/`gh run list` checks).

Resolution, 2026-11-12 (closed as obsolete on the Owner's confirmation,
`Closes: B-033` in the closing commit): the code this entry tracked no longer
exists. [ADR-0073](adr/0073-retire-post-merge-reconciliation.md) retired the
post-merge reconciliation workflow and `reconcile.py`.
[ADR-0075](adr/0075-retire-the-tier-2-doc-sync-and-the-legacy-doc-sync-modules.md)
retired `scripts/doc_sync_tier2.py`, including `apply_tier2_sync()`, and removed
the `/session-end` structural fact-sync step. Both checkboxes above name those
mechanisms as the thing to fix or to revisit, so neither has a target left.
The gap was not fixed.

### [B-034] P2 — resolve_component_name() has no explicit component-tagging alternative to guessing

Found: 2026-08-21, during this session's P1-P5 DocOps fact-check
follow-up. No explicit component-tagging mechanism (e.g. YAML
frontmatter) exists anywhere in `scripts/verify.py`,
`scripts/doc_sync.py`, or `scripts/doc_sync_tier2.py` as an alternative
to `resolve_component_name()`'s text-heuristic guessing for a
root-level `SPEC.md`. Confirmed by direct read of
`resolve_component_name()` (`verify.py:72-113`) and a repo-wide grep
for frontmatter/YAML/component-tag parsing (zero hits) — the function
counts `<repo-dir-name>/<component>/` and bare `<component>/`
occurrences in the SPEC.md's own prose text; there is no structured
signal (e.g. a `---\ncomponent: <name>\n---` block) it could read
instead.

Additive to, not a duplicate of, the existing tracked item above (lines
123-148, the checkout-name-dependency finding): that entry is about the
guess being wrong under certain conditions (a differently-named clone,
or a tied count); this entry is about there being no non-guessing
alternative available at all, regardless of whether the guess itself is
later hardened.

- [ ] Not fixed now — tracking only, per owner instruction. Implementing
      a frontmatter field (or any other explicit-tagging mechanism) is
      its own scoped design task: field name, mandatory vs. optional,
      and how older SPEC.md revisions in git history are treated are
      all open design questions, not something to decide inside a
      fact-check pass.
- [ ] Revisit alongside the checkout-name-dependency item above (lines
      123-148) if `resolve_component_name()` is ever picked up for
      rework — an explicit-tagging fix would likely obsolete both
      findings at once, so they should be considered together, not
      fixed separately.

**Source.** P1-P5 DocOps fact-check follow-up, this session, 2026-08-21
(read-only verification against `scripts/verify.py`,
`scripts/doc_sync.py`, `scripts/doc_sync_tier2.py`).

### [B-035] P1 — ToolTempest's GATED_DOCS still includes docs/ROADMAP.md, contradicting today's direct-write decision — RESOLVED

Found: 2026-08-22, Metadata/ID Layer `/spec` interview's implementation
session, Step 7 (resuming `SPEC.md`'s M1). `scripts/doc_sync_tier2.py`
(vendored, gitignored) hardcodes `GATED_DOCS = frozenset({"docs/BACKLOG.md",
"docs/ROADMAP.md"})` — a write-infrastructure-level confirmation gate
inside `apply_tier2_sync()` itself. Today's Metadata/ID Layer interview
decided `docs/ROADMAP.md` gets `docs/ARCHITECTURE.md`/`README.md`'s
direct-write, no-gate treatment instead (no `[R-NNN]` ID, no
`Closes:` trailer, no confirmation before writing). `SPEC.md`'s own
prose was corrected to match (Step 7 commit `7789914`), but this
constant was not — it lives in a separate repository
(`mikkiola/tooltempest`), out of scope for an article-pipeline-only
correction pass.

Blocking for `SPEC.md`'s M7 (integration with `apply_tier2_sync()`).

**Confirmed, 2026-08-22 (same session, M7 attempt).** Read
`apply_tier2_sync()`'s actual source
(`scripts/doc_sync_tier2.py:140` onward): it unconditionally raises
`RuntimeError` if `interactive=False` and `proposed` contains a
`GATED_DOCS` member (`docs/ROADMAP.md` still one, as of this session) —
`blocked = [rel for rel in TIER2_DOCS if rel in GATED_DOCS and rel in
proposed]; if blocked and not interactive: raise RuntimeError(...)`.
**No per-call override exists.** `interactive=True` avoids the
exception but reintroduces the confirmation gate today's decision
specifically rejected for `docs/ROADMAP.md`. Neither path works.

Also checked, before concluding an upstream edit is the only fix:
whether `GATED_DOCS`/the gating behavior is externally parameterizable
(env var, config, CLI flag) without touching ToolTempest's source —
`grep`'d the whole file for `os.environ`/`getenv`: zero hits.
`GATED_DOCS` is a plain hardcoded constant. **No such seam exists
today** — whoever picks this up next doesn't need to re-check this.

**The only real fix is a ToolTempest-side edit** to `GATED_DOCS` —
`mikkiola/tooltempest`, a different repository, out of this session's
scope. Deliberately **not** worked around locally: cross-checked
against three independent AI perspectives, all three unanimous that
editing the vendored copy of `scripts/doc_sync_tier2.py` inside
article-pipeline (even temporarily) is wrong regardless of local file
access — it creates silent drift from `.tooltempest.lock`'s pinned
commit and gets overwritten on the next `scripts/sync-tooling.sh`
repin. Physical location in this repo's working tree isn't the same
as governance ownership.

**Resolved, 2026-08-24, in two steps.**

1. **ToolTempest-side fix.** `GATED_DOCS` edited directly in
   `mikkiola/tooltempest` (the repository that actually owns the
   code, not a local workaround here) — commit `622e326`, `ADR-0007:
   ROADMAP.md Reclassified as Direct-Write`. `GATED_DOCS` now reads
   `frozenset({"docs/BACKLOG.md"})` only. ADR-0007 explicitly confirms
   the ADR-0035 CODEOWNERS/branch-protection question flagged below
   was checked and found independent: `TIER2_DOCS` (and CODEOWNERS'
   own separate grouping) is unchanged by this ADR — only the
   write-infrastructure-level confirmation gate moved. Verified
   directly before trusting the claim: `git ls-remote` confirmed
   `622e326` really is ToolTempest's `origin/main` tip; a throwaway
   scratch clone confirmed the commit's actual `GATED_DOCS` content
   and the presence of `docs/adr/0007-roadmap-direct-write.md`.

2. **Repin.** This repo's `.tooltempest.lock` updated from
   `71f53d88a` to `622e326e9`, commit `db42b43`. Note:
   `scripts/sync-tooling.sh` does not itself fetch ToolTempest's
   `origin/main` tip or update the lock file — it only installs files
   matching whatever SHA is *already* in `.tooltempest.lock`. The
   actual repin (editing the pinned SHA) was a separate, manual step,
   consistent with `docs/CONSTITUTION.md`'s own description of
   repinning as "a deliberate, separate action, not automatic."
   Confirmed post-repin: vendored `scripts/doc_sync_tier2.py`'s
   `GATED_DOCS` matches the upstream fix; `scripts/verify.py` still
   reports `SPEC.md` structurally OK (unaffected).

`SPEC.md`'s M7 milestone's `apply_tier2_sync()` integration blocker is
closed as a direct result (see `SPEC.md`'s own M7 section). **Not
resolved by this fix:** the trailer-key-definition half of M7 (a
one-line naming decision, e.g. `Syncs: ARCHITECTURE.md`) — flagged
below when this entry was still open as something that "can close in
the same pass," but deliberately left undecided here; no concrete
trigger requiring the name yet, and inventing one speculatively would
be a design decision with no basis to choose between options, not a
mechanical consequence of this fix.

**Fact-checked against real git history, 2026-08-24** — not left as an
assumed-unknown. Searched `git log --all -- docs/ARCHITECTURE.md`
(8 commits) and `git log --all -- README.md` (1 commit, initial
scaffold) for any commit `apply_tier2_sync()` itself produced with a
distinct trailer/message convention this decision could reuse. Zero
found — every commit touching either file is manually authored,
conventional style, none resembling a `Syncs:`-style trailer.
Confirms (matches this repo's own 2026-08-21 fact-check) that
`apply_tier2_sync()` has never actually run in production for either
file. Confirmed absence of precedent, not an unchecked gap — the
deferral stands, now evidence-based rather than speculative.

- [x] Not fixed now — deliberately deferred to a separate,
      ToolTempest-repo session. Before making the `GATED_DOCS` edit
      there: confirm ADR-0035's CODEOWNERS/branch-protection design
      (a *different*, GitHub-level review gate for external contributor
      PRs, which also groups `docs/BACKLOG.md`/`docs/ROADMAP.md`
      together) still makes sense independently of this
      write-infrastructure-level gate — the two mechanisms currently
      share a docs list but serve different purposes; removing
      `docs/ROADMAP.md` from one doesn't automatically justify removing
      it from the other. Likely needs its own ToolTempest-side ADR per
      this project's established convention, not a bare constant edit.
      **Done — see ADR-0007, which confirms this independence
      explicitly.** Once `GATED_DOCS` is fixed, `SPEC.md`'s M7
      trailer-key definition (the other, trivial half of M7) can close
      in the same pass. **Not done — still genuinely open, see above.**

**Source.** Metadata/ID Layer `/spec` interview, 2026-08-22,
implementation session, Step 7 (`SPEC.md`'s M1 resumption, the
ROADMAP.md mechanism-design correction that surfaced this gap, and the
M7 attempt that confirmed it as a hard blocker rather than an assumed
one). Resolved 2026-08-24, commits `mikkiola/tooltempest@622e326`
(ADR-0007) and this repo's `db42b43` (repin).

### [B-036] P2 — "Machine-Verifiable SPEC Format" needed, verify:/done-when: per-milestone fields missing from inline_spec pattern — RESOLVED

Found: 2026-08-18, still applies to every current `SPEC.md` including
today's session-end doc-sync one. Two SPEC file patterns exist in this
project's history: the old checkpoint pattern (`CHECKPOINT.md`,
deprecated ADR-0037) had explicit per-milestone `verify:`/`done-when:`/
`status:` fields, mechanically extractable into a checklist. The
current `inline_spec` pattern (used by every `SPEC.md` today) has only
`- [ ]` checkboxes with no per-milestone verify/done-when fields —
verification lives in prose in a general Test Plan section, not
attached 1:1 to each milestone. No automated "does the code actually
satisfy what `SPEC.md`'s prose describes" check exists today; only
`scripts/verify.py`'s structural well-formedness check plus the
owner's manual Evidence review.

**Resolved, 2026-08-24, commit `9e87733`.** Chosen format: indented
`verify:`/`done-when:` sub-lines at a fixed 2-space indent directly
under a milestone checkbox line, both optional, single-line values,
no escaping needed for embedded colons/backticks/pipes — decided in
the architect chat, cross-checked against three independent AI
reviews plus a structural/causal analysis (rejected a pipe-delimited
single-line format for the same reason its embedded-pipe test case
exists: verification commands routinely contain `|`; rejected an
HTML-comment-hidden format because it isn't visible in rendered
GitHub view). Implemented as `parse_milestone_fields()` in
`scripts/verify.py`, TDD (`scripts/test_milestone_fields.py`, 8
cases, RED before/GREEN after), additive only — `classify()`/
`validate_inline_spec_structure()` untouched. Retrofitted onto
SPEC.md's own M7 milestone only (M1-M6 are design-decision records,
not mechanically re-verifiable facts — deliberately not touched).

**This is not a revival of ADR-0037's deprecated CHECKPOINT.md
paired-file pattern.** ADR-0037's Confirmation & Revisit clause
reads: "If a future need for CHECKPOINT.md's richer per-block field
format becomes concrete (not hypothetical), revisit this ADR." This
work does not do that — it stays inline, single-file, within
SPEC.md's own `## Milestones` section (no companion file), and
implements only the two fields this entry originally asked for
(`verify:`/`done-when:`), not `status:` (already encoded by
`- [ ]`/`- [x]`) or CHECKPOINT.md's fuller field set. ADR-0037 itself
is unedited, per Immutable Lineage.

**Known gap surfaced, filed separately as [B-039]:** M7's checkbox
(and M6's) sit outside `isolate_milestones_section()`'s own
"## Milestones"-to-next-"##"-heading boundary, so `classify()`/
`validate_inline_spec_structure()` never see them — unrelated to this
entry's scope, not fixed here.

- [x] Needs its own `/spec` interview — **superseded.** Owner
      determined in the architect chat (cross-checked against three
      independent AI reviews plus a structural/causal analysis) that
      the design was already settled and this was a direct TDD
      implementation task, not a design decision requiring interview.
      The related `docs/CONSTITUTION.md` gap (no "mechanically-
      verifiable prose rules must be script-enforced" principle) noted
      below remains open, not resolved by this entry.

**Source.** Architect chat session, 2026-08-18. Cross-referenced with
the `docs/CONSTITUTION.md` gap found 2026-08-22 during the Metadata/ID
Layer `/spec` interview's Topic 2 (no mechanical-verification
principle exists in that file — still open, not resolved by this
entry's implementation). Resolved 2026-08-24, commit `9e87733`.

### [B-037] P3 — Remaining "Neutron Star Protocol" claims not covered by today's Metadata/ID Layer work — RESOLVED (split into [B-040]/[B-041])

Found: 2026-08-22, Metadata/ID Layer `/spec` interview's closing
independence check. Two things the external "Neutron Star Protocol"
proposal raised aren't covered by that interview at all: converting
`docs/ARCHITECTURE.md` and `docs/ROADMAP.md` to table-only format
(removing all prose), plus its other proposed `docs/CONSTITUTION.md`
rules beyond what today's session already resolved (`docs/BACKLOG.md`'s
ADR-citation exemption, the destination-invariant check). Confirmed
independent of today's metadata/ID work (2026-08-22, owner's explicit
closing check) — no dependency either direction.

**Resolved, 2026-08-24.** The original "Neutron Star Protocol" draft
this entry references is not locatable anywhere in this repository or
its git history (confirmed: no file content, no commit message,
`git log --all` has zero matches for "neutron") — it was never
committed here, only referenced secondhand. Rather than keep tracking
an entry framed around a document this repo has no copy of, its two
still-open claims are split into their own entries, sourced to what
this entry's own text actually says, not to the lost original:

- **[B-040]** — `docs/ARCHITECTURE.md`/`docs/ROADMAP.md` table-only
  format (removing all prose).
- **[B-041]** — a "Mechanical Verification Rule" principle for
  `docs/CONSTITUTION.md` (related to, broader than, [B-036]).

Neither is decided or implemented today — both remain open, deferred
to their own future `/spec` interviews. This entry is closed only in
the sense of no longer needing to reference a document that can't be
found; nothing it named was actually resolved by this split.

- [x] Needs its own `/spec` interview if the owner wants to pursue it —
      superseded by the split above; tracked under `[B-040]`/`[B-041]`
      instead of this entry going forward.

**Source.** Metadata/ID Layer `/spec` interview, 2026-08-22, closing
independence check. Split into `[B-040]`/`[B-041]`, 2026-08-24.

### [B-038] P3 — Whether docs/BACKLOG.md's bare [B-NNN] token needs its own structured field for ODS-KG compatibility

Found: 2026-08-22, Metadata/ID Layer `/spec` interview. Whether
`docs/BACKLOG.md`'s bare `[B-NNN]` token needs its own lightweight
structured field (`source_type`/`confidence`) for future compatibility
with ODS-KG's Document Fact schema. Deliberately left open during that
interview — consistent with not over-interrogating ODS-KG alignment
beyond its current draft/hypothesis status (ODS-KG itself is
scaffolding only, no ontology/MCP-server/graph-store built yet as of
2026-07-30). Not actionable until archi-kg's actual Document Fact
schema and ontology mapping rules (C1/C2) are finalized on the ODS
side.

- [ ] Verify-later checkpoint, not a task to schedule now — revisit
      once ODS-KG's C1 (canonical type list) and C2 (mapping rules) are
      actually finalized, not before.

**Source.** Metadata/ID Layer `/spec` interview, 2026-08-22 (deferred
during the interview itself, per the task's own instruction not to ask
for more ODS-KG precision than exists).

### [B-039] P3 — `scripts/verify.py`'s "## Milestones" section boundary silently excludes M6/M7's checkboxes — RESOLVED

Found: 2026-08-24, [B-036] implementation session. `isolate_milestones_section()`
(`scripts/verify.py`) captures only the text between the `## Milestones`
heading and the *next* `##` heading. In this repo's own `SPEC.md`, that
next heading is `## M2/M5 — Plan-completion trigger, operationally
defined` — so the isolated section stops there, well before M6's and
M7's checkbox lines (under "Remaining Milestones checklist", after
several other `##` headings). Confirmed directly: `classify()`/
`validate_inline_spec_structure()` report exactly 5 checkbox units
(M1-M5) for this `SPEC.md`, even though it has 7 checkbox lines total —
M6 and M7 are structurally invisible to both functions.

Found while implementing [B-036]'s `parse_milestone_fields()`, which
deliberately does **not** reuse this boundary (scans the whole document
for checkbox lines instead, per an explicit owner decision — see that
entry) specifically to avoid this gap for the new field-parsing
capability. `classify()`/`validate_inline_spec_structure()` themselves
are untouched and still carry the gap.

**Resolved, 2026-08-24 — document restructuring, not a parser
heuristic.** Cross-checked against 4 independent AI research passes
(CommonMark/mdast/remark semantics, changelog parsers, static site
generators, markdownlint), unanimous: the parser's "stop at next `##`"
rule is *correct* per CommonMark — same-level headings are siblings by
definition. The actual root cause is `SPEC.md` using an identical
heading level (`##`) for two different semantic relationships ("a new,
unrelated top-level section" vs. "this milestone's own supporting
detail"). No standard Markdown tool distinguishes these via
heuristics; heading depth is the only structural signal Markdown
provides for parent/child relationships.

**Fix applied:** `SPEC.md`'s five milestone-detail headings (M2/M5,
M3, M4, M6, M7) demoted from `##` to `###`, correctly nesting them
under `## Milestones`. `isolate_milestones_section()`'s termination
logic needed **zero code changes** — "stop at next `##`" now correctly
runs past the (now `###`) detail sections to the real next top-level
heading. Confirmed directly: `classify()`/`validate_inline_spec_structure()`
now report 7/7 checkbox units, up from 5/5, still `status: "OK"`.

**Lint backstop added:** `check_milestones_boundary_integrity()`
(`scripts/verify.py`), TDD (`scripts/test_milestones_boundary_check.py`,
4 cases, RED before/GREEN after). Deliberately does **not** grep
`isolate_milestones_section()`'s own output for a `##` heading — that
output can never contain one by construction (the function stops
exactly at the first one it finds), so such a check would always pass
regardless of whether the bug is present. Instead cross-checks the
isolated section's checkbox count against a whole-document checkbox
count (reusing the same whole-document scan pattern [B-036]'s
`parse_milestone_fields()` already established) — a mismatch is the
actual, detectable signature of this bug class: checkboxes existing
outside the recognized boundary.

- [x] Not fixed here — component-discovery boundary logic, a different
      concern from [B-036]'s field-parsing addition. Needs its own
      decision: whether `isolate_milestones_section()` should keep
      scanning past interior `##` headings (and if so, where it should
      actually stop — end of file? a different terminating condition?),
      or whether SPEC.md files with per-milestone detail sections
      (like this one's M2/M5/M3/M4/M6/M7 pattern) should structure
      their Milestones list differently instead. **Resolved: the
      latter — heading-depth correction, not a parser change (see
      above).**

**Source.** [B-036] implementation session, 2026-08-24 (owner's explicit
instruction to file this gap separately, after checking for and finding
no existing duplicate entry, rather than fix it as part of that entry).
Resolved 2026-08-24, 4-AI unanimous cross-check on root cause and fix.

### [B-040] P3 — Convert docs/ARCHITECTURE.md/docs/ROADMAP.md to table-only format (remove all prose) — RESOLVED

Found: 2026-08-22, Metadata/ID Layer `/spec` interview's closing
independence check, originally tracked under `[B-037]` (an entry
framed around an external "Neutron Star Protocol" draft not locatable
anywhere in this repo or its git history — see `[B-037]`'s own
resolution note). Split out as its own entry, 2026-08-24, sourced to
`[B-037]`'s text, not to the lost original.

Today's session gave a concrete, live example of exactly the kind of
table/prose split this proposal would remove: `docs/ROADMAP.md`'s
Status table said Phase 3 was "Blocked on 2.5" while its own "Current
pointer" prose paragraph said the opposite ("Phase 3 is no longer
blocked on this question") — a contradiction that persisted across
several commits because the two representations of the same fact
could drift independently. Fixed today as a factual correction (Phase
3's row now reads "Not started — no longer blocked"), not as a
resolution of this entry — the underlying design question (should
`docs/ROADMAP.md` structurally prevent this class of drift by
removing prose entirely, keeping only tables?) is still open.

`docs/ARCHITECTURE.md` already states "every fact is a table cell — no
prose sections" as a design principle (see its own header) but still
contains prose sections (`## Repositories`, `## Models used by this
project` are tables; but validation/rationale text inside table cells
is prose-shaped, per SPEC.md's own M6 analysis distinguishing
mechanically-diffable table-cell facts from narrative judgment inside
a cell). `docs/ROADMAP.md`'s "Current pointer" section and dependency-
chain diagram are prose/ASCII-art, not tables, by design as written
today.

- [x] Needs its own `/spec` interview if the owner wants to pursue it —
      **superseded.** Resolved directly, 2026-08-28, without an
      interview: `mikkiola/tooltempest`'s
      `docs/reference/documentation-rules.md` (added 2026-08-26,
      refined by its own ADR-0009, 2026-08-28) already settled this
      question ecosystem-wide, cross-checked externally (3 independent
      AI research passes plus Google's technical-writing guidance and
      Open Knowledge Format) — "remove ALL prose" is not supported
      practice; the resolved design is table/frontmatter for facts,
      brief prose reserved for advisory/causal content a table can't
      losslessly represent. This project's own `docs/ROADMAP.md` was
      brought into compliance the same session: the "Dependency chain"
      section (already a table as of commit `5969106`, this session,
      per `documentation-rules.md`'s ADR-0009) and the "Current pointer" section
      (restructured into discrete state-fact bullets, with exactly one
      closing advisory sentence kept as prose, per the Documentation Rules doc's explicit
      "do not force an advisory sentence into a table cell" rule).
      `docs/ARCHITECTURE.md` was checked, not edited — already
      compliant with its own "every fact is a table cell" principle (a
      5-line preamble is the Documentation Rules doc's one permitted prose exception,
      already satisfied).

Original framing note: this entry's own title ("remove all prose") was
the pre-research framing carried over from the lost "Neutron Star
Protocol" draft (see `[B-037]`'s resolution note) — not what was
actually implemented. What shipped is the Documentation Rules doc's own, more nuanced
resolution, not a literal all-prose removal.

**Source.** Metadata/ID Layer `/spec` interview, 2026-08-22, closing
independence check (originally `[B-037]`). Split out 2026-08-24,
during the ROADMAP.md Phase 3 contradiction fix that gave this entry
a concrete live example. Resolved 2026-08-28, directly, per
`mikkiola/tooltempest`'s `docs/reference/documentation-rules.md` and
its ADR-0009.

### [B-041] P2 — "Mechanical Verification Rule" principle needed in docs/CONSTITUTION.md — RESOLVED

Found: 2026-08-22, Metadata/ID Layer `/spec` interview's closing
independence check, originally tracked under `[B-037]` (see that
entry's resolution note on why it's split out). Related to, but
broader than, `[B-036]`: `[B-036]` implemented one specific mechanical
check (`verify:`/`done-when:` per-milestone fields in SPEC.md's inline
Milestones pattern). This entry is about the general principle —
`docs/CONSTITUTION.md` currently has no stated rule that a format/
structural requirement must be backed by a script in `scripts/verify.py`
(or equivalent) rather than living purely as prose convention.

**Confirmed still open, 2026-08-24** (re-checked directly, not assumed
from the earlier 2026-08-22 finding): `docs/CONSTITUTION.md` (347
lines, 16 `##` sections) has exactly one "mechanical" hit — line 307,
about the ADR-citation pre-push check, a single already-implemented
mechanism, not a general principle — and zero hits for "prose rule,"
"format rule," or "structural rule." No existing section covers this.

- [x] Needs its own `/spec` interview if the owner wants to pursue it —
      **superseded.** The scope question was already fully resolved
      (owner's narrow-scope decision, 2026-08-25 — see below); with no
      remaining fork to interview for, this closed directly, 2026-08-28,
      without a `/spec` session. `docs/CONSTITUTION.md` gained a new
      "Mechanical verification scope" section stating the narrow
      principle in full, plus `docs/adr/0041-mechanical-verification-
      scope.md` recording it as an architectural decision (this
      project's own ADR sequence, not ToolTempest's) — Claude Code
      judged this met the "sufficient basis to choose one outcome over
      genuine alternatives" bar `docs/CONSTITUTION.md`'s own ADR
      -discipline section sets for autonomous ADR authorship, since the
      narrow-vs-broad alternatives and the owner's rationale were
      already fully articulated and only needed formalizing, not fresh
      elicitation.

**Source.** Metadata/ID Layer `/spec` interview, 2026-08-22, closing
independence check (originally `[B-037]`); cross-referenced with
`[B-036]`'s own note on the same gap. Split out and re-confirmed open,
2026-08-24. `phrase-decomposer`'s 1 BLOCKING finding (whether "format/
structural requirement" means narrowly — document-content conventions
only — or broadly — any prescriptive CONSTITUTION.md statement) was
resolved by the owner, 2026-08-25: **narrow.** Enforcement covers only
what a script can mechanically verify (document format — headings,
IDs, citation patterns, field presence); judgment-based/behavioral
rules are explicitly out of scope for this principle, per the
project's existing token/cost-consciousness principle. Formalized
2026-08-28 into `docs/CONSTITUTION.md`'s new section and
`docs/adr/0041-mechanical-verification-scope.md` — the fact inventory
and owner-quote this decision was based on originally lived in
`docs/spec-prep/B-040-B-041-facts.md` (2026-08-24), now deleted per
this same closing task; its content is fully carried forward into
ADR-0041's Context/Alternatives sections and recoverable via
`git log --follow -- docs/spec-prep/B-040-B-041-facts.md` if ever
needed.

### [B-042] P3 — docs/ARCHITECTURE.md has no row for the session-end `Closes:` closure mechanism

Found: 2026-08-24, fact-check pass before the `[B-037]` split above.
The session-end mechanism that closes `BACKLOG.md` entries through a
`Closes:` commit trailer (the `/session-end` skill) has no
`docs/ARCHITECTURE.md` row of its own.

Informational only, not an action item: **do not add a row now.**
Updated 2026-11-12: the stale references were removed. The "ToolTempest
Tier 2 doc-sync" row and the `apply_tier2_sync()` infrastructure it
described no longer exist ([ADR-0075](adr/0075-retire-the-tier-2-doc-sync-and-the-legacy-doc-sync-modules.md)),
and the structural fact-sync half of the earlier design is retired. The
earlier revisit condition (M7 of the then `SPEC.md`, tracked under
`[B-035]`) referred to a SPEC that is no longer the root `SPEC.md`; no
replacement trigger is defined.

**Source.** Fact-check pass, 2026-08-24, immediately before the
`[B-037]` split.

### [B-043] P2 — SPEC.md's M2/M5 plan-completion trigger can't fire without an "opening stated plan," which a multi-task session never produces

Found: 2026-08-25, a real dry-run test of SPEC.md's M2/M5 trigger
against 2026-08-24's actual session (9 commits, 4 `Closes:` trailers —
`B-035`, `B-036`, `B-037`, `B-039` — all genuinely closed that day).
M2/M5's own text (`SPEC.md`'s "What gets compared" paragraph) defines
the trigger as comparing "Claude Code's own understanding of the
session's opening stated plan (per `docs/CONSTITUTION.md`'s Session
protocol) against the human-readable titles of the `docs/BACKLOG.md`
entries covered by trailers accumulated so far this session." This
requires an actual stated-plan output on one side of the comparison.

`docs/CONSTITUTION.md`'s Session protocol (lines 30–34) requires: read
the four canonical docs, "Then state the session's plan before
starting work." **2026-08-24's actual session never produced that
statement** — every visible message in it was an independently-scoped
"TASK:"/"SCOPE:" instruction from the owner, executed as given, with
no single overarching plan ever stated by Claude Code at any point.
(Caveat, honestly noted: this can't be verified with certainty for
whatever happened before this conversation's earliest visible message,
since long sessions get summarized — but nothing visible shows a
stated-plan moment, and the session's actual shape, many small
separately-scoped tasks touching unrelated `[B-NNN]` items in
sequence, is not the single-continuous-plan shape M2/M5 appears to
assume.)

**Result: the trigger cannot fire as literally defined** — not because
the accumulated trailers or `docs/BACKLOG.md` titles fail to qualify,
but because there is no "opening stated plan" to compare them against
in the first place. The half of the mechanism that *does* have
evidence — trailer accumulation + `docs/BACKLOG.md` title lookup —
works correctly on its own: 2026-08-24's 4 trailers do map exactly
onto the 4 entries a human closed by hand that day. The gap is
specifically in M2/M5's assumption that a "session" is one continuous
unit with one upfront stated plan, which doesn't match this project's
actual observed usage pattern of many independently-scoped tasks per
session.

Not already tracked: checked `SPEC.md`'s "Open questions / residual"
section and searched `docs/BACKLOG.md` for related terms before
filing — no existing entry.

- [ ] Not fixed here — a real gap in M2/M5's own definition, not a
      redesign to attempt inline. Needs its own decision: does the
      mechanism need a fallback trigger condition for sessions with no
      stated plan (e.g., treat trailer accumulation alone, without a
      plan comparison, as sufficient grounds to ask), or does
      `docs/CONSTITUTION.md`'s Session protocol itself need
      strengthening so a stated plan is reliably produced, or is a
      multi-task, no-single-plan session simply out of this
      mechanism's intended scope entirely? Not decided here.

**Source.** Dry-run test of M2/M5's trigger against 2026-08-24's real
session, 2026-08-25, per explicit owner task.

### [B-044] P2 — `/session-end`: explicit owner-triggered doc-sync command, supplementing M2/M5's autonomous trigger — RESOLVED

Added: 2026-08-25, directly motivated by `[B-043]`'s finding: M2/M5's
autonomous-judgment plan-completion trigger cannot fire without a
`docs/CONSTITUTION.md`-required "opening stated plan," which a session
made of many independently-scoped tasks — this project's actual
observed pattern, confirmed against 2026-08-24's real session — never
produces. The owner found the "agent guesses session is over and acts"
model impractical in practice: 2026-08-24's real doc-sync work (closing
`[B-035]`/`[B-036]`/`[B-037]`/`[B-039]`) was driven by explicit
architect-chat prompts throughout, not autonomous agent judgment.

**Added, not a replacement:** `SPEC.md`'s M2/M5 section is unchanged
and not superseded — this is an additional, simpler trigger path. The
owner explicitly signals session-end by typing `/session-end`; the
command then runs the already-designed M1/M3 mechanism
deterministically, on that explicit trigger, not on inferred judgment.

**What's built (`~/.claude/skills/session-end/SKILL.md`):**
- `docs/BACKLOG.md` closure (M1/M3), fully wired: scans this session's
  own commits for `Closes: B-NNN` trailers, looks up each entry's
  title verbatim, and either writes the closure directly (exactly one
  candidate — invoking `/session-end` is itself the "close now"
  signal) or presents M3's exact candidate-list template and waits for
  the owner's pick (multiple candidates). Never touches
  `docs/CONSTITUTION.md`.
- Registered `user-invocable: true`, `disable-model-invocation: true`
  — same pattern as `/spec` — so it can only ever be invoked by the
  owner explicitly typing `/session-end`, never by Claude Code's own
  judgment.

**Structural fact-sync (M6) — resolved 2026-08-25, now fully wired.**
M6's design ties `docs/ARCHITECTURE.md`/`docs/ROADMAP.md`/`README.md`
direct-writes to a distinct commit trailer, which was explicitly left
"exact key TBD" in `SPEC.md`'s own "Mechanism design" section — never
decided, never used in any actual commit in this repo's history, until
`/session-end`'s own build gave it a concrete trigger. **Decided:
`Syncs: <path>`, one line per file** — sourced from git's own
`git-interpret-trailers` documentation on repeated trailers of the
same key, plus this repo's existing `Closes: B-NNN` one-per-line
precedent, not invented from scratch. Full decision and worked example
now in `SPEC.md`'s "Mechanism design —
`docs/ARCHITECTURE.md`/`docs/ROADMAP.md`/`README.md`" section; this
also resolves M7's own still-open "trivial half" (see `SPEC.md`'s M7
section).

`~/.claude/skills/session-end/SKILL.md` extended to scan this
session's commits for `Syncs:` trailers, deduplicate paths, and call
`apply_tier2_sync()` (`scripts/doc_sync_tier2.py`) directly with
`interactive=False` for each — reusing that function unmodified, per
ADR-0034's "content supplied by whoever authored it, not regenerated"
pattern. Zero `Syncs:` trailers this session is handled the same way
as zero `Closes:` trailers (stated plainly, not an error). Never
touches `docs/CONSTITUTION.md`/`docs/BACKLOG.md` in this half — those
stay in the already-wired `Closes:`/M1 half, kept separate.

- [x] Needed the M6 trailer-key decision before `/session-end`'s
      structural-fact-sync half could be built. **Done, 2026-08-25.**

**Proactive-suggestion behavior — separate, smaller addition:**
`docs/CONSTITUTION.md`'s "Session protocol" section now includes a
"Long-session `/session-end` suggestion" paragraph: Claude Code may
mention, once, briefly, that a long session might be worth syncing via
`/session-end` — a qualitative judgment call (many commits, several
closed items, multiple unrelated topics), never a hard threshold
(explicitly not token counting or duration estimation), and never more
than once per session unless raised again. Suggesting is the entire
scope — Claude Code never runs `/session-end` itself without the
owner's explicit go-ahead.

**Source.** Owner task, 2026-08-25, directly citing `[B-043]`'s
dry-run finding as the concrete motivation.

### [B-045] P1 — Monetization MVP: reader-facing CTA + metrics collection

Added: 2026-08-27, owner task.

Platform Adapter must support two independent, optional CTA slots per
published article — "hire me" (links to the owner's professional
profile) and "consult me" (links to a booking/contact page) —
configurable per platform, not merged into one link.

Experiment Log's originally-planned scope (Phase 5+) is reprioritized
earlier: it must record per-article reader metrics (views, engagement,
CTA click-through) keyed by `claim_id`, sourced from each platform's
own analytics. Manual entry is acceptable for MVP; no new platform API
integration is implied.

Both halves are deliberately minimal: no new content type, no new
hosting channel, no payment processing in this item's scope.

**Depends on:** Platform Adapter and Experiment Log both being
designed (currently Not started per `docs/ARCHITECTURE.md`). This item
defines their monetization-related requirements — it does not itself
start their implementation.

**Source.** Owner task, 2026-08-27.

### [B-046] P2 — Monetization hypotheses — deferred (owner decision needed before any implementation)

Added: 2026-08-27, owner task, filed alongside `[B-045]`.

Deferred hypotheses, none to be implemented before `[B-045]` is built
and produces real usage data:

- Paywall on extended article content — requires a third-party hosting
  channel neither Habr nor LinkedIn provide natively.
- Claim-derived downloadable artifact as a paid product — requires a
  new Author output type.
- Topic-matched sponsorship — requires an existing audience and an
  ad-matching mechanism; risks conflicting with the not-yet-designed
  Content Constitution.
- Paid formal/methodological breakdown of a claim — a Toulmin/
  causal-diagram version of an article, sold separately.
- Risk-sharing consulting pricing — pay only if outcome is achieved.
- Early access to unpublished claims for subscribers.
- Automatic notification when a claim's evidence status flips from
  hypothesis to fact — uses the existing tag field in Claim's schema.
- Pipeline-as-a-service API for external users.
- Claim-evidence dataset licensing for ML/research use.
- Affiliate link injection for claims that reference a named
  tool/service.
- Content syndication revenue-share.
- White-label pipeline licensing.

Each requires either an audience, a trust/reputation baseline, or a
new hosting channel that doesn't exist yet as of this entry's creation
date.

**Source.** Owner task, 2026-08-27, filed alongside `[B-045]`.

### [B-047] P2 — Loop Engineering — deferred, own future `/spec`

Added: 2026-08-27, owner task.

Anthropic's loop-engineering pattern (turn-based/goal-based/
time-based/proactive loops) was evaluated for Evidence Package's
search-retry behavior and Quality Gate's repair behavior. **Decision:
not adopted now.**

Reasoning: a retry/reformulation loop on Evidence Package's search
step is premature — ADR-0029/ADR-0031 already show one enrichment
attempt (Context Layer) did not systematically resolve the 5/5-
unverifiable pilot result, suggesting some claims may have no external
evidence equivalent at all rather than needing better search queries.
A retry loop risks repeating a doomed search at extra token cost
rather than fixing the actual gap.

Quality Gate as a repair loop is plausible in principle, but Quality
Gate has zero implementation today — loop/retry design should follow,
not precede, a working linear version.

Radar and Brain loop applications were not evaluated — their code has
not been read by this project as of this entry.

**Revisit only after:** Quality Gate has a working linear version with
real repair-attempt data, and Radar/Brain's actual code has been read
in a dedicated session.

**Source.** Owner task, 2026-08-27.

### [B-048] P3 — docs/ARCHITECTURE.md's `.tooltempest.lock` reference is stale

Found: 2026-08-25, during a routine state check.
`docs/ARCHITECTURE.md` lines 21–22 state the lock is pinned at
`5fb62a9`, but `.tooltempest.lock`'s actual current content pins
`622e326e9d434aba96d95ae36b799bb1928caabb`. Commit `db42b43`
("chore(tooling): repin .tooltempest.lock to 622e326...") already
repinned it before this finding — `docs/ARCHITECTURE.md`'s Commit
column was never updated to match.

Not fixed in this entry. Fixing requires confirming `622e326` is
indeed the intended current pin (not a leftover from an abandoned
repin) before editing `docs/ARCHITECTURE.md`, which is out of this
entry's scope.

**Source.** Routine state check, 2026-08-25.

### [B-049] P3 — article-pipeline is behind ToolTempest's latest commit — RESOLVED

Found: 2026-08-27, during commit `f9d51d0`'s push. The pre-push hook
warned: "article-pipeline is behind ToolTempest. Pinned: 622e326,
latest: a59d9aa."

This is a separate, further-along drift than `[B-048]`'s finding —
`[B-048]` is about `docs/ARCHITECTURE.md`'s stale documentation of the
pin (`5fb62a9` vs. actual `622e326`); this entry is about the actual
pin (`622e326`) itself now being behind ToolTempest's current HEAD
(`a59d9aa`).

Not fixed in this entry. Repinning requires reviewing what changed in
ToolTempest between `622e326` and `a59d9aa` first, per this project's
ToolTempest consumer obligation: check `MANIFEST.txt` completeness,
run `scripts/sync-tooling.sh` deliberately, not as an automatic side
effect. Out of this entry's scope.

**Source.** Pre-push hook warning, commit `f9d51d0`, 2026-08-27.

**Closed (2026-11-05).** Obsolete, superseded by `[B-080]`: the drift warning and `sync-tooling.sh` are gone.

### [B-050] P2 — H11 client-template monetization model, session 2026-08-28 findings (raw, not yet a committed design)

Added: 2026-08-28, owner session.

Full session output lives in a working document
(`monetization_loops_model.md`), held by the owner outside the repo —
not committed here. This entry is the pointer and summary.

Key findings from this session, correcting an earlier session's H11
framing (informal working assumption, never itself committed to this
repo):

- Article Pipeline itself (code + owner's Brain/Radar data) is never
  distributed to clients — it stays private on the owner's GitHub.
  What's sold is a template/starter through which the client runs
  their own `/spec` process to build their own distinct automation
  (own data sources, own topics, own prompts, own channel). This
  corrects an earlier assumption that a working copy of the pipeline
  itself would be distributed.
- Two parallel, non-competing monetization loops for this template:
  (a) a one-time guide/template sale (~1000 RUB), sold as a permanent
  license to the method — not consumed per-channel; the client can
  deploy unlimited channels and freely switch monetization loops on
  it; (b) a percentage of the client's own channel revenue, collected
  through a payment mechanism that is part of the template itself
  (owner-controlled, not the client's independent invention) — the
  client picks one monetization loop from a pre-built menu (see
  `[B-051]`), not from arbitrary self-devised monetization.
- Accepted, not-yet-solved risk: a client can technically edit out the
  payment node from their own forked copy. Treated as an accepted
  hypothesis test (honest clients pay, dishonest ones would not have
  paid under any scheme), not a blocking problem.
- Not designed yet: which payment provider, how the node is
  technically embedded, and the line between a "minor fix" (given free
  to existing buyers) and a "major update" (sold again) for the guide.
- New idea, not yet built: an FAQ bot answering simple client
  questions from the guide's own text (v1 scope: FAQ matching only, no
  open-ended LLM answering beyond the guide's text), logging every
  question asked. The logged data — not the bot's answers — is the
  point: accumulated question patterns signal when the guide needs a
  real update, replacing guesswork with a data-driven trigger. This
  reuses the same telemetry pattern as `[B-045]`'s Experiment Log
  (collect events, key them, aggregate, decide from data) — a second,
  parallel implementation of the same pattern for a different domain,
  not a new pattern to invent.

Open question, not resolved this session: how the client-template
code should physically relate to this repository. Three options
surfaced, none chosen yet:
(a) a separate new public repository (e.g.
`mikkiola/article-pipeline-template`), manually synced from this repo
when the owner decides to update it — simplest to keep the owner's
private data (BRAIN_REPO_DIR paths, API keys) from ever touching a
public repo, since the two repos are never technically connected;
(b) a dedicated, isolated directory inside this repo (e.g.
`template/`), exported (via `git subtree` or manual copy) at
publish/update time — single source of truth, but requires discipline
to prevent private data leaking into that directory;
(c) a generator/CLI tool that produces a fresh project from `/spec`
answers rather than storing a static template at all — cleanest
separation, most expensive to build, not a first-step option.
Leaning toward (a) for the first version, mainly for its stronger
isolation from the owner's private data, but this is not a final
decision.

**Source.** Owner session, 2026-08-28.

### [B-051] P3 — Six-module monetization menu for client templates (structurally identical to owner's own H1/H2/H7/affiliate ideas)

Added: 2026-08-28, owner session.

For the client-template product (`[B-050]`), the first version lets
the client choose exactly one monetization loop (decided 2026-08-28 —
not multiple at once, for MVP simplicity) from:

- Affiliate links (auto-inserted, tracked).
- Donations/tips (Boosty/Ko-fi-style).
- Paid subscription for part of the content.
- Selling the client's own separate product/service through the
  channel.
- Sponsorship (requires an existing audience).
- Referral program.

Noted architectural observation: this list structurally overlaps with
the owner's own article-pipeline monetization ideas (`[B-045]`/
`[B-046]`) — suggests a single reusable monetization-module component
should be designed once and used both in the owner's own pipeline and
in the sold client template, rather than building and maintaining two
separate implementations.

**Source.** Owner session, 2026-08-28.

### [B-052] P0 — Session decision: return to Phase 3 implementation, stop further monetization-loop analysis for now

Added: 2026-08-28, owner session.

After two full sessions (2026-08-27, 2026-08-28) generating and
refining monetization hypotheses (H1 through H11b, plus ~30
externally-sourced ideas, plus a client-template model), the owner
made an explicit systems-thinking-based decision to stop further
analysis and return to writing code.

Reasoning recorded: the project has been running an open-loop planning
process with zero real-world feedback — every further hour of analysis
on unbuilt monetization loops has diminishing returns compared to the
first hour of real Phase 3 implementation, which would answer several
open questions at once (real article throughput per week, actual
Experiment Log data volume, whether Loop 2's engineering cost is even
justified at real observed volume).

This entry is a marker, not a technical spec — the actual next-session
work is a fresh `/spec` interview for Strategy Layer (Phase 3), scoped
separately.

**Source.** Owner session, 2026-08-28, explicit systems-thinking
rationale.

### [B-053] P2 — Challenge to ToolTempest ADR-0008's ASCII-diagram exemption: found a live, undetected drift in this project's own diagram

Found: 2026-08-28, pre-`/spec` verification session.

`mikkiola/tooltempest`'s `docs/reference/documentation-rules.md`
(ADR-0008, added 2026-08-26) classifies a fenced ASCII dependency-chain
diagram as an "established, acceptable form" for `docs/ROADMAP.md`'s
"Dependency chain" section — exempt from the table-only/no-prose
principle applied elsewhere. This session tested that classification
against this project's real automation and real data, rather than
taking it on trust, and found two problems:

1. **No automation actually maintains the diagram.** Read in full:
   `.claude/skills/session-end/SKILL.md` (the M6 structural-fact-sync
   mechanism) and `scripts/doc_sync.py`/`scripts/doc_sync_tier2.py`
   (the vendored DocOps/Tier-2 write infrastructure). None of the
   three parses, validates, or regenerates fenced code blocks in
   `docs/ROADMAP.md` — `doc_sync.py`'s reconciliation logic is scoped
   entirely to `CHECKPOINT.md`'s `## <heading>` blocks (confirmed by
   direct read of its own module docstring: "carries no project- or
   domain-specific logic of any kind"); `doc_sync_tier2.py` has zero
   `re.compile`/heading-aware parsing anywhere in it (confirmed by
   grep) and treats the whole file as opaque content supplied by
   whoever authored it that session (ADR-0034's pattern). The diagram
   survives only if a human or Claude Code happens to remember to
   hand-edit it — the same drift risk ADR-0008 itself says prose has,
   which is exactly the property the diagram-exemption was supposed to
   avoid.
2. **The diagram was, in fact, already wrong.** `docs/ROADMAP.md`'s
   diagram (before this session's fix) drew one linear chain: `Claim
   Extraction → Context/causal-structure layer → Evidence Package →
   Strategy Layer / Author / Quality Gate → Platform Adapter →
   Experiment Log`. Cross-checked against `docs/ARCHITECTURE.md`'s own
   "Depends on" column (the acknowledged source of truth for this
   fact) and found two concrete mismatches: Evidence Package's actual
   dependency is "Claim Extraction output" directly, not the Context
   layer; Strategy Layer's actual dependency is "Context/causal-
   structure layer" directly, not Evidence Package. The real
   relationship is two parallel branches off Claim Extraction
   converging on Strategy Layer, not one linear sequence — confirmed
   this was a real, live, previously undetected drift, not a
   hypothetical risk. `git log -p -- docs/ROADMAP.md`'s full history
   for this section shows every prior edit only ever updated the
   phase-status labels inside existing nodes (e.g. "current" →
   "closed"), never the graph's actual shape — the wrong dependency
   data had been sitting there unnoticed since the diagram's original
   commit.

Fixed in this repo, same session: `docs/ROADMAP.md`'s "Dependency
chain" section replaced with a `Component | Depends on` table, sourced
directly from `docs/ARCHITECTURE.md`'s existing column values, plus a
one-line note stating the table must be kept consistent with that
source. Treated as an unambiguous fact update per
`docs/CONSTITUTION.md`'s "Keeping documents current" rule —
direct-write, no confirmation gate.

**Not fixed here, and explicitly out of scope for this entry:**
ToolTempest's own ADR-0008/`documentation-rules.md` — a different
repository. This entry is filed as evidence for a future
ToolTempest-side session to weigh, not an instruction to change
ToolTempest unilaterally from here.

**Recommendation for that future session (not implemented, not decided
here):** revisit the diagram exemption. Anything expressing a
dependency/state fact (which components depend on which — precisely
the class of fact a table row already captures losslessly) should use
a table, per the same reasoning ADR-0008/`documentation-rules.md`
already applies everywhere else in this document set. Reserve diagram
form only for content genuinely without a tabular equivalent (e.g. a
process flow with branching/looping structure a table can't represent
without becoming unreadable) — this project's dependency chain was
never actually that kind of content; it was always a simple
parent-list per component, which a table expresses more accurately and
verifiably than ASCII art does.

**Source.** Pre-`/spec` verification session, 2026-08-28 — direct
reads of `.claude/skills/session-end/SKILL.md`,
`scripts/doc_sync.py`, `scripts/doc_sync_tier2.py`, `git log -p --
follow -- docs/ROADMAP.md`, and a line-by-line comparison against
`docs/ARCHITECTURE.md`'s "Depends on" column.

### [B-054] P3 — Monitoring note: v1 gate's "100% of real runs" justification no longer holds; not yet a trigger for a v2 gate

Found: 2026-08-28, Strategy Layer M5 real-data validation run (commit
`df3fd91`).

`SPEC.md`'s Functional Requirement #3 chose the all-Claims-unverifiable
condition as Strategy Layer's one v1 gate specifically because it was
"the one condition already observed on 100% of real runs to date" —
grounded in Evidence Package's original 5/5 unverifiable pilot result
(`evidence_run_20260813T114717.json`; both evidence_run files named here were
removed from the tree on 2026-12-09 and remain in Git history). M5's real-data run used the
more current `evidence_run_20260815T150904.json` (a context_layer
Milestone 4 rerun, commit `2b7c8a6` — see this entry's update to
`docs/ARCHITECTURE.md`'s Evidence Package row) and produced a verdict
with `status: "normal"`, not `"gated"`: one Claim
(`20260811T165911_04`) is now `verified`, not `unverifiable`.

The "100% of real runs" premise is therefore no longer literally true
— there are now two real Evidence Package data points, and one of them
is not all-unverifiable. This does **not** mean the v1 gate's design
was wrong, and it is **not** a trigger for adding a v2 gate now.
`SPEC.md`'s own Functional Requirement #3 is explicit that a second
gate is justified only by "a concrete future trigger (real Claims
filtered out for reasons other than blanket unverifiable evidence)" —
a single non-unverifiable Claim in one real run is not that trigger;
it is exactly the kind of ordinary, expected variation SPEC.md's own
"not 100% anymore" framing already anticipated as insufficient cause
on its own.

**Filed as a non-blocking monitoring note, not a design decision:**
watch future real Strategy Layer runs (each producing its own
`strategy_layer/output/verdict_*.json`, per M4's Immutable Lineage
writer) for an actual pattern — repeated non-unverifiable Claims
clustering around a specific cause, or the gate firing on 0% of real
runs going forward rather than occasionally not firing. Revisit gate
design only if such a pattern emerges; this entry exists so a future
session doesn't have to rediscover that the "100% of real runs" line
in `SPEC.md` is now stale, without prematurely deciding what (if
anything) should replace it.

**Source.** Strategy Layer M5 real-data validation run, 2026-08-28
(commit `df3fd91`), cross-referenced against `SPEC.md`'s Functional
Requirement #3 and its own stated alternative-gate deferral condition.

### [B-055] P3 — Collector (O1) kickoff: new, separate private-repo initiative, sibling to this repo

Collector (O1) is a new, lightweight, standalone telemetry tool — a
separate private repository from article-pipeline (O2), not a
component of this repo and not a new phase in `docs/ROADMAP.md`'s
phase sequence. It scans git history and doc changes across workspace
repos, classifies each change value vs. service (three-way: `value` /
`explicit_service` / `default_service`), and emits a JSON manifest
plus a Russian-language human-readable Markdown digest, weekly.
Deliberately lightweight by design: no DocOps protocol of its own, no
ToolTempest, no ADR-per-decision — a different governance model from
this repo's on purpose, not an oversight.

The only thing that will eventually cross the O1/O2 boundary is Atom.
O1's own code never lives inside article-pipeline, and no existing
article-pipeline component — Strategy Layer, the Multi-Source Claim
Layer discussion, or any other phase — changes as a result of
Collector's existence.

Brain-phase G1-G6 already done (commit `69452f9`, in `mikkiola/brain`).
Next steps, in order: (1) this entry — article-pipeline doc
acknowledgment that Collector exists as a sibling initiative; (2)
Collector's own repo gets its own `SPEC.md`/`CONSTITUTION.md` as its
first commit; (3) Collector v0 build.

This entry is informational tracking of a sibling project's kickoff,
not a task assigned to article-pipeline — no article-pipeline code,
doc, or phase change follows from it beyond this acknowledgment.

**Source.** Owner decision to kick off Collector (O1) as a new,
separate initiative; Brain-phase G1-G6 completion, commit `69452f9`.

### [B-056] P1 — Priority pivot: validate publication channel via single-source pilot before further claim-source complexity; Phase 3 / Multi-Source Claim Layer explicitly paused

Added: 2026-09-02, owner decision, same session as Author's first
implementation.

**Decision.** Rather than continue building Author against Strategy
Layer's still-unimplemented, thinly-specified verdict schema (see
`docs/adr/0007-strategy-layer-separate-from-platform-adapter.md`:
"None of the three components has been implemented — all exist only
as specification"), or wait for the Multi-Source Claim Layer expansion
to mature, the owner chose to validate Author's actual publication
mechanics first: a single-source pilot consuming Collector (O1)'s own
weekly manifest, producing two real channel-specific drafts (Habr RU,
LinkedIn EN) from one canonical story. See
`docs/adr/0043-author-mvp-single-source-pilot.md` for the architecture
this pilot is built on.

**Reason.** Testing whether the publication channel itself works
end-to-end — can two genuinely different, audience-appropriate drafts
be produced from one shared, evidence-grounded story — is cheaper and
faster to verify against one already-real data source (Collector) than
against a claim pipeline (Strategy Layer, Multi-Source Claim Layer)
that doesn't exist yet. No point investing further in claim-source
sophistication before confirming the thing consuming those claims
actually produces usable output.

**Explicitly paused, not abandoned, by this decision:**
- Multi-Source Claim Layer expansion (Brain + Radar + ODS + repos as
  claim sources) — already paused pending Radar's/Brain's migration
  (see `docs/ROADMAP.md`'s Current pointer); this decision extends
  that pause for an additional, independent reason (publication-channel
  validation takes priority now, not just a migration blocker).
- Radar and Brain as claim sources generally — same pause, same
  reason.
- `[B-005]`'s tag-disambiguation fix — a separate investigation this
  same session confirmed Brain's GitHub migration is complete for the
  vault content `[B-005]` needs to write to, so this item is now
  technically unblocked. Deliberately **not** being started yet: it's
  downstream of the Multi-Source Claim Layer path this decision pauses,
  and starting it now would be exactly the "more claim-source
  complexity before validating publication" pattern this pivot exists
  to avoid.

**Resume condition.** Once the single-source pilot (Author consuming
Collector's manifest) confirms publication mechanics work end-to-end —
owner review of the generated drafts is satisfied that the four-stage
architecture produces usable, channel-appropriate output — Phase 3
planning (Strategy Layer, Multi-Source Claim Layer, and `[B-005]`)
resumes. Not resumed by a timer or a fixed date; resumed by that
review outcome specifically.

**Source.** Owner decision, 2026-09-02, following the Author MVP
pilot's build and review this session; `docs/adr/0007` (Strategy
Layer's unimplemented status) and `docs/adr/0043` (the pilot's
architecture) as the two ADRs this decision sits between.

**Correction/clarification, 2026-09-14** (found during a gap-analysis
session, not a changed decision — this entry's original text above is
left as-is, since it records a real decision made on 2026-09-02).
Strategy Layer's core (M1-M5: deterministic pre-filter, gate-check,
framing/override mechanism, verdict assembly, real-data validation
run) was in fact already built and tested the same week — commits
`948bd13`..`df3fd91`, dated 2026-08-28, four days before this entry's
2026-09-02 pivot. `docs/adr/0007`'s "None of the three components has
been implemented" text is frozen as of when that ADR was accepted (ADR
discipline: never edited after acceptance) and was already stale by
the time this entry cited it. What this entry's pause actually applies
to, and what genuinely remains not-started, is the **Multi-Source
Claim Layer expansion** (Brain + Radar + ODS + repos as additional
claim sources) and making Strategy Layer source-independent enough to
consume it — not Strategy Layer's existence, which predates this
entry. See `docs/ARCHITECTURE.md`'s Strategy Layer row (corrected the
same session as this note) for its current, accurate status.

**Resume condition met, 2026-09-16** (note only — this entry stays
open; closing it is a separate, explicit owner decision, not made
here). Per this entry's own 2026-09-14 correction above, the resume
condition narrows to "making Strategy Layer source-independent enough
to consume [Collector]." That condition is now built and committed to
`main` (locally; not yet pushed): the two-dimension `CanonicalUnit`
contract, a real Collector adapter, both LinkedIn and Habr routed
through Strategy Layer's verdict instead of reading Collector
directly, and CI enforcement of the resulting Anti-Corruption-Layer
boundary — commits `c912c28`..`228d251` (M1-M7), ADR-0045 through
ADR-0048. See `docs/BACKLOG.md`'s `[B-063]` for the sprint's own
record and `docs/ARCHITECTURE.md`'s Strategy Layer/Author rows for
current status.

### [B-057] P1 — Daily LinkedIn pipeline: Collector mode-classifier + Author LLM branch (design complete, implementation starting)

Added: 2026-09-03, owner decision, continuing `[B-056]`'s
single-source-pilot validation — not a reopening of paused Phase 3
work. This entry's own scope is Collector-side only; Author's LLM
branch (the other half of the architecture below) is a separate,
not-yet-filed follow-up task, deliberately deferred until this
Collector-side step is reviewed.

**Architecture decided 2026-09-03.** Collector (no LLM/API access
anywhere in its own code) produces a `DailyBrief`: a heuristic
`mode: "fact" | "idea_fallback"` decision, plus the raw metrics behind
it, written once per day. Author (article-pipeline, a separate repo —
the only component in this architecture that holds an LLM/API call)
reads `mode` from `DailyBrief` and branches its prompt on it — it does
not re-derive `mode` itself:

- **`fact` path:** FACT -> EMERGENT PROPERTY -> INVERSION -> COMMERCIAL
  HYPOTHESIS.
- **`idea_fallback` path:** reimagine an existing product; zero new
  code.

Two modes only, deliberately — no third "silence" mode. A LinkedIn
post is intended to go out every day regardless of which path fires.

**Implemented this session (Collector side only, not yet committed —
owner reviews the diff first, per this project's usual discipline for
architecture-level changes):**
- `collector/scripts/tier0_scan.py` gained a `--since` CLI argument
  (default `7.days`, preserving the existing weekly-scan default
  exactly when omitted) — one scanner, two cadences, not a second
  scanner. `window_days` in its output now reflects the parsed `--since`
  value (e.g. `1`, not `7`) rather than a hardcoded constant.
- New `collector/scripts/daily_brief.py`: the heuristic mode-classifier
  itself, consuming `tier0_scan.py`'s raw (not value/service-classified)
  output directly, writing `daily_brief_<date>.json`. Supports an
  explicit `--force-mode={fact,idea_fallback}` override, recorded via a
  `decision_source` field (`"heuristic"` vs. `"manual_override"`) so a
  forced day is never indistinguishable from a heuristic one after the
  fact. `collector/scripts/test_daily_brief.py` added, 5/5 passing.
- `collector/SPEC.md` gained a "Daily cadence — DailyBrief
  mode-classifier" section documenting the mechanism; `collector/CONSTITUTION.md`'s
  O1/O2 boundary section corrected to name `DailyBrief` (and the
  already-crossing weekly manifest) as additional structured-output
  artifacts crossing into article-pipeline, not just Atom — see that
  file's own 2026-09-03 correction note for detail.

**Found and fixed, same session:** a real run against this workspace's
own commit history found the completion-keyword list
`daily_brief.py`'s heuristic used (`feat:`, `fix:`, `done`, `closed`,
`complete`) did not match this project's actual Conventional-Commits-
with-scope style (`feat(scope): ...` — no bare `feat:` substring ever
appears in a real commit here), so the keyword half of the `fact` gate
failed to fire even on a high-diffstat, clearly-complete day
(`total_diffstat=6364` still produced `idea_fallback`). Fixed same
session: `feat`/`fix` are now matched via a regex anchored at the
start of the subject line with an optional `(scope)` before the colon,
case-insensitive — `done`/`closed`/`complete` unchanged (plain
substring match, not Conventional Commits prefixes). Re-run against
the same real data confirmed `mode` now correctly comes out `"fact"`.
3 new regression tests added
(`test_scoped_conventional_commit_prefix_is_detected`,
`test_scoped_fix_prefix_is_detected`,
`test_substring_inside_unrelated_word_not_falsely_matched`), all 8
`test_daily_brief.py` tests passing (5 original + 3 new).

**Superseded by this entry's design:** the earlier LinkedIn-voice
prompt draft
(`claude-code-prompt-author-linkedin-voice-and-cta.md`, 2026-09-02) was
never sent and is now obsolete.

**Source.** Owner decision, 2026-09-03, continuing `[B-056]`'s
priority pivot.

**Note, 2026-09-29.** This entry's `FACT -> EMERGENT PROPERTY -> INVERSION -> COMMERCIAL
HYPOTHESIS` architecture is the historical basis partially restored by
`docs/adr/0059-fact-mode-post-generation-evidence-grounded-reasoning-with-personal-position.md`
(Accepted, supersedes `docs/adr/0057` in full and `docs/adr/0044` for fact-mode only —
ADR-0044 remains Accepted and normative for `_build_idea_fallback_prompt()`). Its architecture
is restored only partially, not fully: INVERSION is
not restored (found, in the trial process ADR-0059 records, to consume narrative space better
spent elsewhere and to add no identity signal); COMMERCIAL HYPOTHESIS returns as RELEVANT
PROBLEM, not under its original name. ADR-0059, not this entry's own prose above, is now the
current specification for the fact-mode reasoning pipeline — this entry stays as the
historical record of the original 2026-09-03 design, unedited, per this project's Immutable
Lineage convention for `docs/BACKLOG.md` entries.

Also noted, since it bears directly on ADR-0059's scope: this entry's claim above that Author
"reads `mode` from `DailyBrief` and branches its prompt on it — it does not re-derive `mode`
itself" was found inaccurate by a prior read-only session, 2026-09-29.
`author/linkedin_verdict_reader.py`'s `build_daily_brief_from_authoring_contexts()` does
re-derive `mode` locally (`"fact"` iff at least one included unit's commit messages are
non-empty), independent of Collector's own file-level heuristic, and the two can disagree in
practice — observed for real on 2026-09-28, where Collector's own committed file said
`mode: "idea_fallback"` but the pipeline's own re-derivation produced `"fact"` because one
included zero-commit-elsewhere unit (`radar-vault`) had one real commit.

### [B-058] P1 — daily_linkedin_author.py's prompt builders must implement the ADR-0044 content-voice contract — RESOLVED

Found: 2026-09-04, owner decision, following `[B-057]`'s
implementation of the Collector/Author daily LinkedIn branch.

`author/daily_linkedin_author.py`'s `_build_fact_prompt` and
`_build_idea_fallback_prompt` currently specify structure and register
only via the file's own `STYLE_CONSTRAINTS` text, which is narrower
than the accepted content-voice decision now recorded in
`docs/adr/0044-linkedin-daily-post-voice-contract.md`. Neither prompt
builder currently encodes: the Narrative Bridge 30/40/30 + hook + CTA
+ evidence-links structure; the 150-250 word / max-3-sentences-per-
paragraph length constraint; the forbidden-vocabulary list
(metadiscourse openers, empty abstractions, AI clichés,
nominalizations, hedge words); the explicit numbered causal-chain
requirement; the single-open-question CTA rule; or the three-tier
evidence rule (L1 internal always, L2 public link gated on a live `gh
repo view` check with silent omission, L3 market signal never
fabricated).

- [ ] Update `STYLE_CONSTRAINTS`, `_build_fact_prompt`, and
      `_build_idea_fallback_prompt` to encode the full ADR-0044
      specification, not a paraphrase of it.
- [ ] Add the `gh repo view` live-check call needed for the L2
      evidence tier (not present anywhere in `daily_linkedin_author.py`
      today) and its silent-omission-on-failure path.
- [ ] Add/extend `test_daily_linkedin_author.py` coverage for the new
      constraints (length, forbidden vocabulary, causal-chain
      presence, evidence-tier behavior) before treating this entry as
      done, per this project's TDD threshold for a correctness-
      sensitive prompt/gating change.
- [ ] Re-validate `docs/ARCHITECTURE.md`'s Author row Validation
      column once real generated posts have been checked against the
      contract — it currently states this work is not yet done.

**Source.** Owner decision, 2026-09-04, filed alongside
`docs/adr/0044-linkedin-daily-post-voice-contract.md`.

**Note, 2026-09-29 — re-scoped, not closed.** `docs/adr/0044-linkedin-daily-post-voice-contract.md`
is now superseded by ADR-0059 for fact-mode only (`status: Accepted` remains, `superseded_by`
names the fact-mode-only scope) — it stays the active, normative specification for
`_build_idea_fallback_prompt()`, unaffected by this note; this entry's four checkboxes above
describe implementing ADR-0044's Narrative Bridge specification (30/40/30 structure, the
150-250 word/max-3-sentences constraint, the specific forbidden-vocabulary list, the numbered
causal-chain rule, the three-tier evidence rule) for `_build_fact_prompt()` — **do not
implement that structure for fact mode.**
`docs/adr/0059-fact-mode-post-generation-evidence-grounded-reasoning-with-personal-position.md`
is now the specification `_build_fact_prompt()` must be rebuilt against instead: FACT / TENSION
/ DESIGN INSIGHT / PERSONAL POSITION / RELEVANT PROBLEM + a final evidence check on the
synthesized post, plus identity continuity (Decision point 6) and the automation-only-day
guard (Decision point 7, tracked separately as `[B-069]` below for its production form).

Judgment call (doc-organization, not architectural): **re-scoping this entry in place, not
closing it and opening a fresh one.** ADR-0059's own Consequences section already commits to
this — it states the prompt-rebuild work is "tracked by a revision to `[B-058]`," so closing
this entry here would leave that ADR's own cross-reference dangling. The four checkboxes below
are superseded by ADR-0059 and should be read as replaced by, not added to, this note:
- [x] Rebuild `_build_fact_prompt()` against ADR-0059's five-step pipeline (FACT / TENSION /
      DESIGN INSIGHT / PERSONAL POSITION / RELEVANT PROBLEM) plus its final evidence check on
      the synthesized post text, replacing the current facts-only (ADR-0057) structure.
      **Done, commit `e582b8c`.**
- [x] Wire in identity continuity (ADR-0059 Decision point 6): the author's real recent
      published posts and a persisted `identity_state` (`core_positions` /
      `emerging_positions` / `recently_used` / `underdeveloped` / `open_threads` /
      `trajectory`) as new inputs to fact-mode generation — a new data dependency
      `linkedin_publisher/daily_publish.py` does not have today.
      **Done, commit `c8dbc86`** — as generation *input* wiring only, per ADR-0059 Decision
      point 6's own text ("new inputs to fact-mode generation"). No writer populates real
      `identity_state.json` content yet — see `[B-070]` for the deferred, separate
      persistence/promotion question this checkbox does not cover.
- [x] Add/extend `test_daily_linkedin_author.py` coverage for the new structure (each of the
      five steps, the final evidence check, the automation-only-day guard's prompt-level
      form) before treating this entry as done, per this project's TDD threshold for a
      correctness-sensitive prompt/gating change. This replaces, not extends, the old
      removal-assertion list (`EMERGENT PROPERTY`/`INVERSION`/`COMMERCIAL HYPOTHESIS` and
      their JSON-key forms) that enforced ADR-0057's now-superseded requirement — ADR-0059
      Decision point 8 states that test's obsolescence directly.
      **Done, 2026-09-30 (64/64 passing, `author/test_daily_linkedin_author.py`; 25/25 passing,
      `linkedin_publisher/test_daily_publish.py`).** Coverage added for each of the five steps'
      own instructional content (not just header presence/order) and for the FINAL EVIDENCE
      CHECK's substantive content (prior session). The automation-only-day guard's prompt-level
      form was flagged as missing from the implementation in a prior session — corrected here:
      **that "archived and deleted" characterization was itself wrong.** A dedicated read-only
      search found `article-pipeline-trial-archive-20260929.tar.gz` fully intact at
      `~/Dev/article-pipeline-trial-archive-20260929.tar.gz`, plus an already-extracted copy
      in a temporary directory, both containing the trial's real guard wording
      (`trial_identity_post.py`'s v2 `identity_contribution: AUTOMATION_ONLY_DAY` branch). This
      also corrects ADR-0059's own Context paragraph ("a now-deleted, archived sandbox") — not
      itself edited, per Immutable Lineage; the correction lives here instead. The guard's
      condition and "produce no personal position, no full post" behavior were adapted into
      `_build_fact_prompt()`'s own five-step voice (prose only — the trial's own seven-step
      structure, its `identity_contribution`/`position_used`/`evidence_ids` field shape, and its
      `identity_state_update` step were not carried over; the last of those would have required
      touching `identity_state.py`'s promotion/merging logic, out of this task's scope). A new
      `"automation_only_day"` boolean field was added to `FACT_REQUIRED_KEYS` for this signal —
      a dedicated field, matching this project's own precedent (`[B-068]`'s decision) for
      representing an out-of-band signal machine-readably rather than overloading `post`'s
      emptiness, which would also have conflicted with existing validation. `daily_publish.py`
      now skips `publish_post()`/`write_record()` when the model reports
      `automation_only_day: true` — no Registry record is written for this outcome, since
      `gate_status` only has `pass`/`block` values and this is neither; a known, named gap, not
      an oversight. `[B-069]`'s own, separate, still-unbuilt pre-call skip (never making the
      model call at all) remains unimplemented and out of this checkbox's scope.
- [x] Re-validate `docs/ARCHITECTURE.md`'s Author row Validation column once real generated
      posts under ADR-0059's contract have been checked — it currently still describes the
      facts-only (ADR-0057) structure.
      **Done, 2026-09-30** — re-validated against a real post generated under the rebuilt
      five-step prompt and independently checked against real git history (scheduled run
      `36658751291`, Registry record `linkedin-2026-09-30`).

Also corrected, same note: the second original checkbox above ("Add the `gh repo view`
live-check call needed for the L2 evidence tier (not present anywhere in
`daily_linkedin_author.py` today)") is stale — that live check already exists
(`_check_repo_visibility()`/`_build_evidence_links()`, `author/daily_linkedin_author.py`),
confirmed by direct code read in a prior session, 2026-09-29. It was never corrected in the
original checkbox text; noted here rather than silently left to mislead a future reader.

**Noticed 2026-09-29, resolved same day:** ADR-0044 governed both `_build_fact_prompt()` and
`_build_idea_fallback_prompt()` (its own Decision line names both), but ADR-0059's own scope
covers fact-mode only — it originally said nothing about `_build_idea_fallback_prompt()`, and
fully superseding ADR-0044 would have left that builder's Narrative
Bridge/`STYLE_CONSTRAINTS`/`VOICE_CONTRACT` structure referencing a now-Superseded ADR with no
replacement decision naming it. Resolved by narrowing ADR-0059's own Decision point 1 and
ADR-0044's frontmatter to fact-mode-only supersession, same day: ADR-0044 stays `status:
Accepted` and remains the active, normative specification for `_build_idea_fallback_prompt()`
and idea_fallback mode generally, unaffected by ADR-0059.

### [B-059] P2 — Collector CI: WORKSPACE_ROOT hardcoding + actions/checkout@v4 path failure — RESOLVED

Filed and resolved together, 2026-09-07 — no separate open entry existed
for this before now. `collector/scripts/tier0_scan.py` hardcoded
`WORKSPACE_ROOT = Path.home() / "Dev" / "github.com" / "mikkiola"`, a
single-machine path assumption that broke the first real run of
`collector/.github/workflows/daily.yml` on a GitHub-hosted runner
(run `34103315096`): `actions/checkout@v4` refused a `path:` outside
`${{ github.workspace }}`, failing immediately at the first checkout
step, before the daily cadence's freshness gate could even be
exercised.

**Fix (Collector repo, not this one — Collector is a separate,
sibling private repo per `[B-055]`'s O1/O2 boundary, so these commits
don't live in this repo's history):**
- `collector/scripts/tier0_scan.py`'s `WORKSPACE_ROOT` now reads from
  an env var, falling back to the prior hardcoded local-dev path only
  when unset — single source of truth, portable to CI/Docker/other
  users without a competing definition.
- `collector/.github/workflows/daily.yml` and `weekly.yml`: every
  cross-repo checkout now uses a bare `path: <repo>` under
  `actions/checkout@v4`'s own default workspace, with `WORKSPACE_ROOT`
  set to `${{ github.workspace }}` to match.
- Commit: `dd1104f` (collector, pushed to its `origin/main`).

**Validated end-to-end on a real GitHub-hosted runner** (collector run
`34109955086`): all 7 cross-repo checkouts succeeded (collector,
article-pipeline, tooltempest, archi-kg, brain, radar, radar-vault);
the daily cadence's freshness gate (added the same session, compares
the resolved `raw_scan` file's date against real UTC "today") passed
its first real test — the dates matched, so the gate had nothing to
reject; the final `data/` commit+push step ran and pushed a real new
commit (`1a42006`), not the "no new data files" no-op branch.

**Also checked, same session:** Collector's own `SPEC.md`/
`CONSTITUTION.md` were reviewed for accidental DocOps/ADR propagation
from this repo — found none. Both are Collector's own, deliberately
lightweight governance layer (`CONSTITUTION.md`'s own text: "does not
adopt ToolTempest, does not require an ADR per decision, and has no
session-end doc-sync automation" — an explicit owner decision, not a
gap), independent of this repo's `SPEC.md`/`CONSTITUTION.md`/ADRs.
Nothing to change in either repo's docs as a result.

**Source.** Owner-directed fix and validation, 2026-09-07, closing the
gap left open from the 2026-09-05 session's Collector automation work
(freshness gate + `daily.yml`/`weekly.yml`, written then but not yet
committed or run against a real CI runner).

### [B-060] P1 — Local collector clone can silently go stale behind CI-pushed data

Found 2026-09-14, during a session investigating "missing" scheduled
Collector reports for 2026-09-11 (Friday) and 2026-09-12 (Saturday).
Nothing was actually broken: `collector/.github/workflows/daily.yml`
and `weekly.yml` (see `[B-059]` for their WORKSPACE_ROOT/checkout-path
history) both ran on schedule and succeeded, pushing
`data/daily_brief_2026-09-11.json`, `data/daily_brief_2026-09-12.json`,
and `data/manifest_2026-09-12.json` to the Collector repo's
`origin/main` on time. The apparent gap was caused entirely by a stale
local clone: 9 commits (`dd1104f..bd05c17`) sat unfetched on
`origin/main`, so the local `collector/data/` directory only showed
files through `2026-09-03` when it was inspected — indistinguishable,
from the outside, from a genuinely missed run.

There is currently no step, script, or notification that keeps a local
Collector checkout in sync with what CI has already pushed, or that
flags the checkout as stale before it's read from.

- [ ] Add a `git pull --ff-only` (or an equivalent staleness check —
      e.g. comparing local `HEAD` against `origin/main` via `git
      fetch` + `git rev-list --count HEAD..origin/main`) as the first
      step of any local workflow, script, or session that reads from
      the Collector repo's `data/` directory (manifest/daily-brief
      consumers in this repo — e.g. Author — included), so a stale
      local clone can't be mistaken for a missed scheduled run again.
      Not started. No specific implementation site chosen yet — first
      picked up, decide whether this lives as a shared helper (this
      repo, Collector, or a small script) or as a per-caller check.

**Source.** article-pipeline session, 2026-09-14, investigating
apparent missing Collector reports for the 2026-09-11/2026-09-12
scheduled runs.

### [B-061] P0 — `doc_sync_tier2.py` ImportError breaks `.github/scripts/reconcile.py` and `adr-0033-reconciliation.yml` right now — RESOLVED

Found 2026-09-14, during a gap-analysis session, confirmed by literal
execution, not inference:

```
$ cd .github/scripts && python3 test_reconcile_error_path.py
Traceback (most recent call last):
  ...
  File ".../reconcile.py", line 36, in <module>
    from doc_sync_tier2 import apply_tier2_sync  # noqa: E402
  File ".../doc_sync_tier2.py", line 42, in <module>
    from doc_sync import relative_to_root, repo_root, restore_snapshots  # noqa: E402
ImportError: cannot import name 'restore_snapshots' from 'doc_sync'

$ bash test-reconcile.sh
ImportError: cannot import name 'restore_snapshots' from 'doc_sync' (.../doc_sync.py)
FAIL: case 1: exit code was 1, expected 0
```

**Root cause, confirmed by reading both files.** `scripts/doc_sync_tier2.py`
(vendored) imports `restore_snapshots` from `scripts/doc_sync.py`
(vendored) at lines 42, 50, 81, 84, 179, and 241 — it's load-bearing,
not incidental (`restore_snapshots(root, snapshots, written)` is
actually called at line 241). But `doc_sync.py`, at the commit this
repo's `.tooltempest.lock` currently pins
(`d337fadcacdbffb22a034406c8d4f0d434d0e62e`), defines no
`restore_snapshots` function at all — confirmed via
`grep -n "^def " scripts/doc_sync.py`, and its own line 22 comment
states plainly: "there is nothing to snapshot or restore."

**Confirmed this is an upstream bug, not a local vendoring problem —
investigated directly in `mikkiola/tooltempest`, not assumed:**
- `tooltempest`'s own checkout, `git fetch origin` then `git log
  --oneline d337fadcacdbffb22a034406c8d4f0d434d0e62e..origin/main`:
  zero commits — `origin/main` is at the exact same commit this
  repo's lock is already pinned to. The bug is not "we're behind,"
  it's "upstream's current tip is broken."
- `shasum -a 256 scripts/doc_sync.py` in the tooltempest checkout at
  that commit: `b53714c5a896c68ea688ea066be60d0b865185e8fae6903cc06ccd0edcb76320`
  — matches this repo's `.tooltempest.lock` `sha256` field exactly, so
  the vendored copy here is a faithful, current copy of upstream, not
  stale or corrupted.
- Reproduced the identical `ImportError` by importing `doc_sync_tier2`
  directly inside the tooltempest checkout itself (not just here) —
  confirms the break lives in tooltempest's own source, not in how
  this repo vendors it.
- Root cause traced to a specific commit: `d35ff6859fb35bbd0e598b94ec141c0b51412881`
  ("fix(docops): stop RECONCILE auto-filling missing CHECKPOINT.md
  fields with TODO", 2026-09-11 11:40:47) — confirmed directly via
  `git show d35ff68 -- scripts/doc_sync.py` (shows the removal:
  `-def restore_snapshots(...)`) and `git log --oneline -S "def
  restore_snapshots" -- scripts/doc_sync.py`. At that point RECONCILE
  no longer wrote a `TODO` placeholder to auto-fill a missing
  CHECKPOINT.md field, so it had nothing left of its own to roll back,
  and `restore_snapshots()` looked unreachable from inside
  `doc_sync.py`'s own file — without accounting for
  `doc_sync_tier2.py`'s separate, unrelated use of the same function
  name for Tier 2's own gated-doc snapshot/rollback mechanism.
  `d337fadcacdbffb22a034406c8d4f0d434d0e62e` ("retire CHECKPOINT.md
  support from doc_sync.py (ADR-0010)") came 2h24m later the same day
  and removed the rest of the CHECKPOINT/RECONCILE machinery, but by
  then `restore_snapshots()` was already gone — its own diff
  (`git show d337fad -- scripts/doc_sync.py`) never touches it.
- Checked for an already-landed fix on any other branch:
  `git branch -a` shows only `main`/`feat/docops-protocol`;
  `git merge-base --is-ancestor feat/docops-protocol main` confirms
  the latter is already a fully-merged ancestor of `main`, not
  independent unmerged work. No fix exists anywhere in the tooltempest
  repo as of this session.

**Blast radius, right now, not hypothetical:** `.github/scripts/reconcile.py`
imports `doc_sync_tier2` (line 36) and would raise this identical
`ImportError` the moment it runs. `.github/workflows/adr-0033-reconciliation.yml`
(triggered on `pull_request: types: [closed]`, gated on `merged ==
true`) runs `scripts/sync-tooling.sh` — which vendors from this exact
same pinned commit — immediately before calling `reconcile.py`. **The
next PR merged into `main` that triggers this workflow will fail.**

**Treated as P0 despite the fix needing to land upstream first** —
per this item's own header, not a routine P1/P2 fix-when-convenient:
this is live, currently-broken production automation with a known
trigger condition (any merged PR), not a hypothetical or cosmetic gap.

- [x] Fixed upstream in `mikkiola/tooltempest`, commit
      `0df1b05b413ae8caee65cdbb06f39bfc1b7c262e` ("fix(docops): restore
      restore_snapshots() removed as a d35ff68 side effect"; see that
      repo's `docs/adr/0011-restore-restore-snapshots-for-tier2.md`).
      `.tooltempest.lock` bumped to that commit
      (`scripts/doc_sync.py` sha256
      `663f019d987669bd9afb7a66e1fac2c5eb0f647835849faadfd8cd5cc4e25d7a`),
      `scripts/doc_sync.py`/`scripts/doc_sync_tier2.py` re-vendored
      from it. Confirmed resolved by re-running the exact commands that
      originally failed:
      ```
      $ cd .github/scripts && python3 test_reconcile_error_path.py
      [reconcile] status=error written=[] error=RuntimeError: simulated mid-flow failure
      OK: case 6 (exception mid-flow) -- clean 'error' evidence record, committed and pushed, exit 1.

      $ bash test-reconcile.sh
      OK: all reconcile.py scenarios passed (cases 1-5; case 6 in test_reconcile_error_path.py).
      ```
      Both exit 0, no `ImportError`.

**Correction, 2026-09-14 (same session as the resolution above).** This
entry originally attributed `restore_snapshots()`'s removal to
`d337fadcacdbffb22a034406c8d4f0d434d0e62e` in the "Root cause traced to
a specific commit" paragraph above. That was wrong — corrected in place
above (not left standing with only a note pointing at the fix, since it
was a factual/technical error in this entry's own analysis, not a
historical decision worth preserving verbatim): the actual removing
commit is `d35ff6859fb35bbd0e598b94ec141c0b51412881`, confirmed via
`git show d337fad -- scripts/doc_sync.py` (no `restore_snapshots` lines
appear in that commit's diff at all) and `git log --oneline -S "def
restore_snapshots" -- scripts/doc_sync.py`. Noted here per this
project's discipline of not silently rewriting a filed entry without a
trace that a correction happened.

**Source.** article-pipeline gap-analysis session, 2026-09-14. Confirmed
by direct investigation in both this repo and a fresh fetch of
`mikkiola/tooltempest` — not assumed from the error message alone.
Resolved same-day, upstream fix confirmed working via the tests above.

### [B-062] P3 — `docs/CONSTITUTION.md`'s own text hasn't caught up to two of this project's settled conventions

Found: 2026-09-16, Documentation Rules doc audit.

The ecosystem-wide Documentation Rules doc (`tooltempest`'s
`docs/reference/documentation-rules.md`) states a generic reference
template for two of `docs/CONSTITUTION.md`'s required sections.
`docs/CONSTITUTION.md`'s own text, on direct read, doesn't match that
template in either case — not because current practice is wrong, but
because the file's prose was never reconciled against it:

1. **§9 "Write/Delete/Move confirmation."** The Documentation Rules doc's generic
   template requires a specific per-action prompt format —
   `[ЗАПРОС] Действие: X. Путь: Y. Подтвердить? (Y/n)` — on every
   write/delete/move, waiting for an answer each time.
   `docs/CONSTITUTION.md`'s actual section describes a different,
   already-settled mechanism: confirmation is per-*task*, not
   per-action — a task's scope statement (files/paths that may be
   created/modified/deleted) is confirmed once before the task starts,
   with no per-file prompt and no Russian-bracket format anywhere in
   the file. This project's actual practice matches the per-task model
   already documented — the gap is textual/reconciliation, not a
   behavior defect.
2. **§14 "ADR discipline."** `docs/CONSTITUTION.md` still states
   "Every ADR uses the same field set: Status, Decision, Options,
   Chosen, Why, Constraints, Rejected, Consequences, Validation,
   Reversal condition, Source" — the old 11-field format. Actual
   practice, confirmed by direct read of every ADR from `0001` through
   `0048`, uses the 6-block format the Documentation Rules doc itself documents (Status /
   Context & Constraints / Decision / Alternatives & Rationale /
   Consequences / Confirmation & Revisit / Source). This field-set
   description in `docs/CONSTITUTION.md` was never updated when the
   project's real convention settled on the 6-block shape.

Priority basis: compared against `[B-048]` (`docs/ARCHITECTURE.md`'s
stale `.tooltempest.lock` reference) — same class of finding, a
canonical doc's own text describing an earlier state than the
project's actual current practice, with no active trigger or blocking
consequence. Filed at the same P3.

- [ ] Reconcile `docs/CONSTITUTION.md`'s §9 text with the per-task
      confirmation model this project actually uses (drop the Documentation Rules doc's
      generic per-action template, or state explicitly why this
      project's model diverges from the ecosystem default).
- [ ] Update `docs/CONSTITUTION.md`'s §14 field-set description from
      the 11-field list to the settled 6-block format
      (Status/Context & Constraints/Decision/Alternatives & Rationale/
      Consequences/Confirmation & Revisit/Source).

Not fixed in this entry — registration of the gap only, per this
session's explicit read-only-audit-then-file-separately instruction.

**Source.** Documentation Rules doc audit, architect-chat session,
2026-09-16.

### [B-063] P1 — Strategy Layer source-independence sprint (M1-M7): Collector as first real non-Brain source — RESOLVED

Found: 2026-09-16, this session — recording completed work, not a new
task to start.

Strategy Layer extended from single-source (Brain/Claim-Extraction-only)
to source-independent, via an Anti-Corruption-Layer-style Pydantic v2
input contract, with Collector as the first real non-Brain source.
Built and committed across seven milestones:

- **M1** — `strategy_layer/contract.py`: `CanonicalUnit`, the two-
  dimension (`integrity_status`/`corroboration_status`) inbound
  contract every source adapter must produce, replacing the old
  single `verified`/`disputed`/`unverifiable`/`pending` status.
- **M2** — `pre_filter.py` rewritten: `join_claims_and_evidence()`
  removed, classification keyed off both dimensions, gate condition
  redefined (`zero_included_units`).
- **M3** — `strategy_layer/adapters/collector.py`: a real (not static)
  integrity check — repo+branch existence plus commit_count
  reconciliation against Collector's actual on-disk data. Also
  `derivation_kind.py` (declarative rule table guarding framing text
  against overclaiming inferential weight) and `language_check.py`.
- **M4** — `author/authoring_context.py` + `author/linkedin_verdict_
  reader.py`: LinkedIn now consumes Strategy Layer's verdict via
  `AuthoringContext`, built post-classification; the old direct
  `collector/data/daily_brief_*.json` read removed from
  `daily_linkedin_author.py`.
- **M5** — `author/habr_verdict_to_story.py` + `author/habr_weekly_
  author.py`: Habr's new entry point, rebuilt same-day from a
  single-claim design to a multi-claim digest after a real run showed
  5 included claims is the typical case, not an edge case.
- **M6** — CI enforcement: an import-linter forbidden-import contract,
  a grep-based path-hardcoding lint
  (`scripts/check-strategy-layer-boundary.sh`), and a synthetic
  alien-source contract test
  (`strategy_layer/test_alien_source_contract.py`) — all three
  independently mutation-tested — wired into
  `.github/workflows/strategy-layer-boundary-ci.yml`.
- **M7** — ADR-0047 (Two-Dimension Verification Model) and ADR-0048
  (Source-Independence via Anti-Corruption Layer Architecture) filed;
  ADR-0045 (Post-Classification Authoring Context) and ADR-0046 (Habr
  Multi-Claim Digest) landed earlier as side effects of M4/M5.

**Status.** All seven milestones done — see `SPEC.md`'s own Milestones
section for full done-when/verify detail per milestone. Full
`strategy_layer/`+`author/` suite: 137/137. Real end-to-end runs
against live `manifest_*.json`/`daily_brief_*.json` data throughout,
not synthetic fixtures. Committed to `main` across 8 commits,
`c912c28`..`228d251` (plus `35a1d24`/`39fa3c1`/`b45fb6e` for SPEC.md
housekeeping and this session's own doc work) — **local only, not yet
pushed to `origin`**, per this project's unconditional sensitive-ops
rule (`git push` is a deliberate, separate, owner-authorized action).

**Explicitly deferred, not resolved by this sprint:** Brain's own
adapter (the contract is designed with Brain's shape in view — see
ADR-0048 — but only Collector's adapter is built); derived-claim
synthesis from raw telemetry; multi-claim synthesis beyond the
structural digest chosen for Habr; the `story_builder.py`/
`channel_author.py` Collector-vocabulary leak (pre-existing, on the
old `generate_drafts.py` path, untouched by this sprint).

- [x] Push commits `c912c28`..`228d251` to `origin/main` — owner
      action, not automatic.
      Already satisfied: commits c912c28..228d251 were on origin/main when this entry was
      closed (verified 2026-09-19 with a fresh `git fetch origin main` and
      `git merge-base --is-ancestor` for both ends of the range). The push happened in an
      earlier session and was not recorded here.
- [x] Owner reviews and authorizes closing this entry, per
      `docs/CONSTITUTION.md`'s confirmation-gated `docs/BACKLOG.md`
      closure rule — not closed here even though the work itself is
      done.
      Closed by owner authorization, 2026-09-19.

**Source.** Strategy Layer source-independence sprint, architect-chat
session, 2026-09-15/16. `SPEC.md` (root) carries the full `/spec`
interview record and per-milestone verify/done-when detail.

**Closed, 2026-09-19.** Commit range c912c28..228d251 (M1-M7). The push statement in
the Status paragraph above was true on 2026-09-16 and is superseded by the note under
the first checklist item.

### [B-064] P1 — Publication Registry: record where and when each piece is published

Added: 2026-09-19, owner task.

Before the first automatic publication run on any declared platform, Article Pipeline
has a publication registry. The registry links a published piece to its publication on a
specific platform. It records at least the platform, the URL, and the publication time.
The registry can later hold publication-level metrics, so metrics attach to a specific
publication and not only to a piece of content.

This entry states a requirement. It does not choose a storage format, a schema, an
identifier format, or the parent entity of a publication (Claim, article, or publication).
Those are open decisions, listed below.

Verified before filing: no component today records platform, URL, or publication time.
`platform_adapter/`, `experiment_log/`, and `quality_gate/` contain only `.gitkeep`.
`author/generate_drafts.py` writes Markdown files named by channel and date.
`author/daily_linkedin_author.py` writes a JSON file with the generated post fields.
Neither writes a platform, a URL, or a publication time.

Relationship to `[B-045]`: `[B-045]` defines per-article reader metrics, keyed by
`claim_id`, in Experiment Log. It does not define a record of where and when a piece was
published. This entry is compatible with `[B-045]` and does not replace it. Metrics
collection depends on this registry existing.

Open decisions, not resolved by this entry:
- [ ] The parent entity of a publication: Claim, article, or publication.
- [ ] Whether the registry key and `[B-045]`'s `claim_id` are one key or two linked keys.
- [ ] The implementation order of the registry relative to Platform Adapter and
      Experiment Log. `[B-045]` does not set this order.
- [ ] Where the registry is stored and in what format.
- [ ] Which platforms count as declared platforms. Today the declared platforms are
      LinkedIn and Habr.

**Depends on:** Platform Adapter design (currently Not started per
`docs/ARCHITECTURE.md`). Related: `[B-045]`, `[B-056]`.

**Source.** Owner task, 2026-09-19. Checked against `[B-045]`, `[B-046]`, `[B-050]`,
`[B-051]`, `[B-052]`, `[B-056]`, `docs/adr/0003`, `0004`, `0005`, `0028`, `0043`, and the
code under `author/`, `platform_adapter/`, `experiment_log/`. No conflict found. Prior art
for registry design was not searched: this entry records a requirement, not a design.

### [B-065] P1 — [TOOLTEMPEST] Extract shared Telegram send/receive transport

<!--
  FILED HERE, NOT IN TOOLTEMPEST: same exception as [B-023] — ToolTempest has
  no backlog/issue-tracking convention of its own. The [TOOLTEMPEST] tag marks
  this as ToolTempest's own implementation work, not an article-pipeline task;
  the actual extraction happens in the tooltempest repository.
-->

Found during the Publication Core Loop `/spec` pre-spec check (`finding-unknowns`,
2026-09-23): a Telegram HITL bot for article-pipeline's verdict/approval flow would be
the third independent copy of the same send/receive transport pattern already
duplicated once (`mikkiola/radar/src/telegram_post.py` → `mikkiola/analyzer/scripts/
telegram_bot.py`, the latter's own docstring confirming it reused the former's
`TELEGRAM_BOT_TOKEN` convention verbatim).

Owner decision, 2026-09-23 (see `docs/adr/0051-shared-telegram-transport-extracted-to-
tooltempest.md`): extract only the transport primitives actually duplicated today —
send via `sendMessage`, receive via cron-polling `getUpdates` with a persisted offset
and chat_id filtering — into ToolTempest as shared, vendored tooling, the same role
ToolTempest plays for `/spec`/`/verify`. Not a general-purpose Telegram framework;
business logic (message formatting, reply parsing, approval semantics) stays
per-project.

- [ ] Design and implement the shared transport module in `mikkiola/tooltempest`
      (function surface only — `send_message`, `get_updates`/offset handling, chat_id
      filtering — matching what `analyzer/scripts/telegram_bot.py` already implements).
- [ ] Vendor it into article-pipeline via the existing `.tooltempest.lock`/
      `MANIFEST.txt` mechanism, once article-pipeline's Telegram HITL bot milestone
      needs it.
- [ ] Not scoped here: migrating `radar`'s or `analyzer`'s existing code to consume the
      new shared version — a separate, later decision per ADR-0051.

**Depends on:** none to start (ToolTempest-side work). Article-pipeline's Telegram HITL
bot milestone (Publication Core Loop `/spec`) depends on this landing before that
milestone can close.

**Source.** ADR-0051, 2026-09-23.

### [B-066] P2 — Recurring operational maintenance: LinkedIn credential renewal and API version review

Standing operational fact about the LinkedIn Auto-Publish architecture (M2), not a
one-time task — it does not get closed via the usual `[B-NNN]` closure convention
(no `Closes:` trailer applies; this entry stays open indefinitely as long as this
pipeline publishes to LinkedIn).

`LINKEDIN_ACCESS_TOKEN` (GitHub secret on the private `mikkiola/article-pipeline-runtime`
repo only; no longer stored on this repo) has a hard 60-day expiry and no
refresh-token flow on LinkedIn's self-serve tier — renewal is a manual OAuth
authorization-code flow the operator must run periodically.
`linkedin_publisher/linkedin_client.py`'s `check_token_preflight()` fails closed (no
publish attempt) once the token expires, rather than publishing on an invalid
credential — but nothing proactively alerts the operator before that point yet (see
`docs/adr/0054-m2-ships-core-linkedin-publishing-without-safety-pause-trigger-or-
proactive-credential-alerting.md`'s named limitation: proactive alerting depends on
M5's Telegram bot, not built).

`linkedin_publisher/linkedin_client.py`'s `LinkedIn-Version` header constant also
needs periodic manual review — LinkedIn retires API versions roughly 12 months after
release. A real production run already hit this once (see that file's own code
comment for the current pinned value and its stated ~6-month review cadence).

**Source.** Owner task, 2026-09-24, following the real M2 production run that
surfaced both facts directly (the token-expiry limitation already named in
ADR-0054, and a live `426 NONEXISTENT_VERSION` failure fixed in commit `aa98497`).

### [B-067] P1 — Living-Spec overwrite has no check that a section's enforced semantics survive it

Added: 2026-09-25, found while investigating the bootstrap integrity gate (see
`docs/adr/0056-collector-integrity-by-github-ancestry-and-per-repo-commit-messages.md`).

**Problem statement.** `docs/CONSTITUTION.md`'s "SPEC.md's status" section (and `[B-030]`)
make root `SPEC.md` a Living Spec: one location, overwritten wholesale by each new `/spec`
session, history only in `git log -- SPEC.md`. No ADR governs this model; ADR-0053 and
ADR-0054 merely cite it as convention. Nothing in that model checks, before the old text
is replaced, that requirements the code *enforces* were carried into the new `SPEC.md` or
into an ADR.

**How it went wrong.** The source-independence `SPEC.md` (introduced in `35a1d24`,
2026-09-16) specified the Collector integrity check as: `git rev-list --count` for the
reported window "roughly matches the reported `commit_count`", with a test plan line for
a mismatch "beyond tolerance". `fa04b2f` (2026-09-23, Publication Core Loop) overwrote
that file; the "Collector's Integrity Check" section, and the tolerance wording with it,
disappeared. The code had already become an exact-match check with an ad-hoc time anchor,
and the docstrings still cited "SPEC.md's 'Collector's Integrity Check' section" — a
section that no longer existed. No check compared the old text's enforced semantics with
what survived, so the drift between the specified and the implemented behavior was found
only when a production gate's behavior was investigated.

This is a process gap, not a Collector defect; the Collector integrity fix itself is
recorded in the ADR above. Not designed here — a future `/spec` scopes what "carried
forward" should mean and whether it is mechanically checkable at all (see
`docs/CONSTITUTION.md`'s "Mechanical verification scope": judgment-based rules are not
script candidates).

- [ ] Needs `/spec` before any implementation.

**Source.** Owner task, 2026-09-25, from the integrity-gate investigation.

### [B-068] Owner decision needed — how to separate FACT from interpretation in the published post's visible text

Added: 2026-09-29, following
`docs/adr/0059-fact-mode-post-generation-evidence-grounded-reasoning-with-personal-position.md`.

ADR-0059's Decision point 9 states explicitly that the exact machinery for separating FACT
from interpretive content (TENSION / DESIGN INSIGHT / PERSONAL POSITION / RELEVANT PROBLEM)
in the *published post's visible text* is not decided by that ADR. The five-step pipeline and
its final evidence check govern what the model may claim and how; they say nothing about
whether a reader of the finished LinkedIn post can tell which sentence is grounded fact and
which is framed interpretation.

This is a goal choice with no basis in the canonical docs or ADR-0059 to prefer one outcome
over another (`docs/CONSTITUTION.md`'s "the one stop-and-ask rule," case 2) — not an
implementation detail a session should decide and report after the fact. Filed here as an
owner decision, not a directly-implementable checklist.

| Option | Pros | Cons |
|---|---|---|
| **A. Internal-only separation** — the five reasoning fields stay in the model's structured JSON response for the owner's own review (already how `fact_or_product` works today, `daily_linkedin_author.py`); the published post text carries no visible marker at all. | Reads as one natural voice; no risk of a technical/labeled-output look. | A reader has no way to independently judge which claims are grounded vs. interpreted; the final evidence check becomes the only safeguard, with nothing visible to a skeptical reader. |
| **B. In-text marker in the published post** — some visual or textual cue (a line break, an italicized clause, an explicit short label) marks where interpretation begins within the post itself. | Transparent to readers; lets a reader calibrate trust per-claim. | Risks reading as self-consciously technical or AI-labeled — the opposite of the "one voice, not a changelog" goal that motivated ADR-0059 in the first place; LinkedIn's own formatting is limited (no rich markup in the feed). |
| **C. No marking, evidence check as the only safeguard** — same as A in practice, but stated as the deliberate final design rather than a placeholder pending a future marking decision. | Simplest; nothing further to build. | Identical downside to A, but framed as permanent rather than provisional — forecloses ever adding a marker without a new decision. |

**Depends on:** `[B-058]`'s revision (rebuilding `_build_fact_prompt()` against ADR-0059) —
this decision shapes that rebuild's output-field design, so it should be resolved before or
alongside that work, not after a marking-free version already ships.

**Source.** `docs/adr/0059`'s Decision point 9, 2026-09-29.

**Decision (owner, 2026-09-29) — closed, no longer open.** Option A: **dedicated field, not
in-text marking.** The FACT/interpretation distinction is represented in machine-readable
metadata accompanying the post — the existing structured response fields (`fact`, `tension`,
`design_insight`, `personal_position`, `relevant_problem`) — not as visible inline markers in
the published post text itself.

Rationale, stated plainly:
- In-text markers (Option B) would degrade natural reading and visibly expose the generator's
  internal pipeline structure to the reader — contrary to the goal of the reader seeing an
  engineer's voice, not a labeling scheme.
- No marking at all (Option C) is too weak: it would leave the FACT/interpretation distinction
  as an implicit prompt rule with no way to later verify or trace which part of a published
  post came from which source.
- A dedicated field (Option A) preserves both properties: the post reads as natural human
  text, while provenance/evidence stays traceable inside the pipeline's own data.

**Explicitly not decided by this closure:** the detailed schema of that metadata field (exact
structure, storage format, how it relates to `publication_registry`'s existing record shape) —
that is deferred to production implementation, not designed now. This closure fixes only the
choice of representation (dedicated field vs. in-text marker vs. no marking), per this entry's
own stated scope.

### [B-069] P2 — Automation-only-day pre-call guard for fact-mode generation

Added: 2026-09-29, following
`docs/adr/0059-fact-mode-post-generation-evidence-grounded-reasoning-with-personal-position.md`'s
Decision point 7 and Consequences section.

ADR-0059's trial process found that a day whose fact cluster shows only automated, scheduled
output (no accompanying manual engineering work) can cause the model to invent an engineering
"discipline" narrative around the automation's own incidental commit shape. The trial fixed
this with a prompt-level guard — but the trial also confirmed that guard still costs one real
API call to recognize the automation-only day and produce no post, rather than skipping
generation before any call is made.

- [ ] Design and implement a pre-call check in `linkedin_publisher/daily_publish.py` that
      detects, from the day's fact cluster alone (no model call), whether every included
      unit's commits are automation-only/scheduled output with no accompanying manual
      engineering work, and skips generation entirely when so — not just at the prompt level.
- [ ] Define, precisely, what distinguishes "automation-only" from real manual work in a
      commit's own available metadata (subject text, repo, count) — the trial's guard text
      exists only in the archived, now-deleted sandbox, not in this repository; this needs
      re-deriving or re-requesting from the owner, not assumed.
- [ ] Add regression test coverage for both the skip path (automation-only day: no API call
      made, no post, and the pre-call guard, once built, does not invoke the Registry writer.
      For reference, the only automation-only skip that exists today is the model-reported
      one in `linkedin_publisher/daily_publish.py`; it runs after the model call and, on a
      day the gate passes, writes no Registry record. The separate Registry-gap item
      `[B-076]` may later introduce a record for this outcome, so this assertion specifies
      the planned guard's own behavior, not a permanent prohibition on such a record) and the
      non-skip path (any real manual commit present: generation proceeds as normal), per this
      project's TDD threshold for a correctness-sensitive gating change.

Not yet a P1 blocker on shipping the rest of ADR-0059's contract: the prompt-level guard
already covers the correctness concern (no bad post gets published); this item is a cost
optimization (skip the API call) and a defense-in-depth correctness fix (don't rely on the
prompt alone), not something that blocks `[B-058]`'s revision from proceeding without it.

**Depends on:** `[B-058]`'s revision (the rebuilt `_build_fact_prompt()` this pre-call check
sits in front of).

**Source.** `docs/adr/0059`'s Decision point 7 and Consequences section, 2026-09-29.

### [B-070] P3 — Persist and aggregate reasoning as an intellectual-history layer

Found: 2026-09-30, owner decision, following the reasoning-persistence research task that
resolved B-068/B-058's ephemerality question.

Owner's own future-architecture statement, recorded here for later reference — not a current
requirement, and not designed now.

Today, `reasoning` (the five-step object — `fact`/`tension`/`design_insight`/
`personal_position`/`relevant_problem` — generated by `author/daily_linkedin_author.py`) is a
transient structured artifact: generated, validated, and used only to assemble the current
publication. It is not persisted after the run. This is confirmed, intended behavior (see
`[B-068]`'s closure and this entry's own research trace) — not a gap to fix.

In the future, this reasoning could be persisted alongside each publication. It could then be
aggregated across publications and across projects. From that aggregation, recurring insights,
tensions, positions, and open threads could be extracted. This aggregated layer could feed
Brain/Knowledge — forming and updating more durable knowledge. Only downstream of that, a
compact `identity_state` could be formed — representing the author's current intellectual
trajectory, not raw reasoning history.

Two levels, explicitly distinguished, not to be conflated: `reasoning` is the history of
individual intellectual acts, one per publication; `identity_state` is the compressed, durable
state distilled from that history over time. The goal, stated plainly: preserve the evolution
of engineering ideas across publications, not merely the publication texts themselves.

- [ ] Deferred — no storage mechanism, schema, or aggregation algorithm is designed by this
      entry. Those are separate, later decisions, to be made only when this capability is
      actually activated.

This is deferred future work, not a current blocker, and not part of `[B-058]`'s or `[B-068]`'s
scope.

**Source.** Architect chat session, 2026-09-30.

### [B-071] P1 — No working Habr draft-generation entry point exists (one of four separate gaps on FR17's own path)

Found: 2026-10-01, a canon-only investigation into whether M4 (Habr Manual Outbox + Edit
Capture) is blocked without a scheduled Habr-draft-generation trigger. SPEC.md's own FR17
("Once Author generates a Habr draft, the pipeline sends it...") grammatically treats draft
generation as an external precondition M4 consumes, not an in-scope action M4 must cause or
schedule — confirmed by direct comparison against FR19's own self-contained "a scheduled job
watches for..." wording, which does own its trigger mechanism. SPEC.md's "Habr stays a
manual-outbox hand-off (no confirmed automatic Habr route exists)" and ROADMAP.md's "no Habr
publication component exists" both resolve, on direct read, to the Habr-*posting* automation
question (getting the final text onto Habr's own platform — FR20's scraping rejection, ADR-
0050's "no confirmed automatic publication route"), not to draft-generation scheduling. No
existing BACKLOG.md entry or ROADMAP.md open question names this specific gap.

The gap is real regardless of that scoping question, because the precondition itself does not
currently hold: `strategy_layer/run_habr_pilot.py` is the only script that produces an
end-to-end Habr draft today, and it does not work for a *current* draft without a prior code
change. Verified directly, not assumed: its `MANIFEST_PATH` (line 37) is hardcoded to
`collector/data/manifest_2026-09-12.json` — 19 days stale as of this entry's filing date
(2026-10-01); the newest manifest actually present in the sibling `collector/data/` checkout
is `manifest_2026-09-19.json`, 12 days stale and not what the script reads regardless. The
script's own module docstring self-describes it as "Throwaway orchestration, same class as
run_pilot.py/run_collector_pilot.py/run_linkedin_pilot.py — not TDD'd for that reason" — it
was built to validate ADR-0046's multi-claim-digest design against real data once, not as a
durable entry point. No other script, workflow, or CLI anywhere in this repo produces a Habr
draft (confirmed: zero `.github/workflows/` entries reference anything Habr-related).

Blocks, precisely: FR17 (nothing current exists for `habr_edit_capture/telegram_send.py`'s
`send_habr_draft()` — built and unit-tested, `commit 57021bb` — to actually send) and M4's own
`verify` line ("one real Habr draft delivered") and `done-when` line ("an Evidence record
exists linking a real `-draft`/`-final` pair") — both require a real, current draft to exist
first, which nothing in this repo reliably produces today.

**Scope note, added 2026-10-02 (not a changed finding — a narrowing, after this entry's own
title was found to read as covering more than it actually does).** A follow-on
Outcome-traceability trace found this entry's own gap is one of four separate, independently
confirmed facts standing on FR17's own path, not the whole story: (1) this entry's own finding
(no working generator); (2) separately, nothing anywhere decides *when* generation should run
— no cron/workflow/CLI triggers it on any cadence, confirmed by zero Habr-related
`.github/workflows/` entries; (3) separately again, `send_habr_draft()` itself has zero real
call sites anywhere in this codebase, confirmed by direct grep — true independent of whether
(1) or (2) ever get fixed; (4) no workflow in this repository runs `habr_edit_capture/`
(`habr-edit-capture.yml` was removed from the tree on 2026-12-09; `git grep -n -i
habr_edit_capture -- .github` prints nothing; gap (4) updated in place on that date, a fact
change only); separately, no `HABR_DRIVE_SERVICE_ACCOUNT_KEY_JSON`/`HABR_DRIVE_ROOT_FOLDER_ID`
secret existed, confirmed via `gh secret list` when this note was written and not re-checked,
and the owner hasn't shared her Drive folder with a service account that doesn't exist yet.
Gaps (2)/(3)/(4) are **not** filed as their own
`[B-NNN]` entries — each is a narrow, concrete fact about FR17's/M4's own already-written
code and configuration, not a separate body of investigation or an owner decision requiring
its own tracked task; all three are now stated directly, in full, in `SPEC.md`'s own FR17
note and milestone-tracker status line, and in `docs/ARCHITECTURE.md`'s Habr Edit Capture
(M4) row — the living documents a future session would read first regardless. Filing them
separately here too would duplicate the same three facts in a second place with no
independent reason to track them apart from this entry's own gap or from each other.

- [ ] Not fixed here — per this entry's own investigating task's explicit scope, this is a
      filed finding, not a patch. Whoever picks this up decides, as its own scoped task (not
      assumed here): whether `run_habr_pilot.py` itself should be hardened past "throwaway"
      into a real, reusable manual-invocation entry point (updating its hardcoded manifest
      path at minimum), or whether a different, new entry point should be built instead. The
      three separate facts named in the scope note above (no trigger, no wiring, no Drive
      secrets) are not resolved by fixing this entry's own gap alone and need their own
      attention regardless of which generator-entry-point option is chosen.

Updated 2026-12-26: `habr_draft/run_habr_draft.py` is a draft generation entry
point. It does not run as shipped (`paid_calls_enabled` is false in
`habr_draft/acceptance_config.json`).

**Source.** Canon-only investigation (SPEC.md, ROADMAP.md, BACKLOG.md, ADR-0043/0045/0046/
0050), 2026-10-01, following the M4 implementation pass that built `habr_edit_capture/`
(commits `57021bb`, `964c390`, `4bf4b71`, `abe480b`) and found `telegram_send.py` had nothing
real to send.

**Update, 2026-12-30.** `habr_draft/notify.py` now calls `send_habr_draft()`
(`git grep -n send_habr_draft -- '*.py'`); it has not run for real. An
acceptance-gated draft run exists in `habr_draft/`, not runnable as shipped, so
the gap of this entry still holds.

### [B-072] P3 — Schema-version drift between Collector and the pipeline adapter: optional pre-publish early detection (lowered from P2 on 2026-10-20; closed 2026-10-20 on owner-accepted code, test and workflow-YAML evidence, not on an observed failing run) — RESOLVED

Found: 2026-10-06, while closing G057 (LinkedIn auto-publish recovery), from the 2026-10-02
run that produced no post. Filed as a finding only: it needs a more thorough verification
before any fix is designed.

Evidence status, per claim:

- **FACT** (run `36955140664`, event `schedule`, `headSha` `aa14bb9`, 2026-10-02, literal log
  lines; the `detail` line repeats for all seven units, shown here for `archi-kg`):
  ```
  gate_result: {'status': 'gated', 'gates': {'zero_included_units': True}}
    archi-kg: integrity_status=invalid detail=daily_brief schema_version=3, expected 2; record not interpreted
  Bootstrap gate blocked — no publish. Registry record: .../registry/output/linkedin-2026-10-02.json
  ```
- **FACT** (Registry record `linkedin-2026-10-02` on `registry-data`, literal field):
  ```
  "gate_status": "block",
  "block_reason": "Bootstrap gate: zero included units (7/7 excluded). First excluded reason (collector:daily_brief:2026-10-02:archi-kg): integrity_status=invalid (ancestry_reconciliation) — an inauthentic/unprovenanced record can never be included, regardless of corroboration_status"
  ```
  The `block_reason` text does not contain `schema_version`.
- **FACT** (same run): the workflow concluded `success` although the gate blocked and nothing
  was published.
- **FACT** (code read 2026-10-06, `aa14bb9` and current `main`): `block_reason` is assembled
  from the first excluded unit's pre-filter reason. That reason is a fixed template that
  prints the unit's `integrity_check_method`. The adapter assigns the constant
  `INTEGRITY_CHECK_METHOD = "ancestry_reconciliation"` to every unit it builds, including a
  unit it marks invalid for an unsupported schema version. So `(ancestry_reconciliation)` in
  the `block_reason` is that constant label.
- **UNKNOWN**: whether any ancestry check actually ran in the 2026-10-02 run. The log line
  shows only the schema-version text as the unit's `detail`; it does not show whether the
  check was called or skipped.
- **UNKNOWN**: any causal link beyond the lines above. The log shows `integrity_status=invalid`
  together with a schema-version `detail` on each unit, and the record shows `integrity_status=invalid`
  in `block_reason`; this entry does not claim more than that both lines come from the same
  invalid status.
- **FACT** (code read 2026-10-06): two independent constants hold the version —
  `SCHEMA_VERSION = 3` in `collector/scripts/daily_brief.py` and
  `DAILY_BRIEF_SCHEMA_VERSION = 3` in `strategy_layer/adapters/collector.py`. The adapter
  treats any other value as unsupported and marks every unit invalid by design; its own
  comment calls this fail-closed.
- **FACT** (re-verified 2026-10-06 by grep over `*.py`, `*.yml` and `*.md` in the `collector`
  and `article-pipeline` working trees, excluding `docs/adr/`): no test or CI file references
  both constants. Each side's tests assert a literal `3` (`collector/scripts/test_daily_brief.py`;
  `strategy_layer/adapters/test_collector.py`, `test_metadata_whitelist.py`,
  `author/test_no_message_bypass.py`).
- **UNKNOWN**: whether any check outside those two working trees (another repository, a
  workflow in another repository, a manual procedure) compares the two constants.
- **UNKNOWN**: whether a blocked gate is meant to surface as a failed or otherwise flagged
  workflow run, or whether `success` on a block is the intended contract.
- **UNKNOWN**: whether the misleading `block_reason` and the green status on a block are one
  problem or two.
- **ASSUMPTION**: a future change to either constant on its own would repeat the 2026-10-02
  outcome. Not observed beyond the 2026-10-02 run.

- [x] (Closed under the owner's decision of 2026-10-20, not completed in full: the causal-link UNKNOWN, the ASSUMPTION re-check against the constants' history and the Habr-path exit trace were not done and are carried in the Closure block below.) Verify more thoroughly before any fix is designed: resolve each UNKNOWN above against
      the repositories and workflows, and re-check the ASSUMPTION against how the two
      constants have actually changed over their history.
- [x] (Closed under the owner's decision of 2026-10-20: the run-outcome contract of ADR-0067 is the fix made; the optional pre-publish early warning was not implemented.) Only after that, decide whether a fix is warranted at all. No design is proposed here.

Not part of G057's closure: its `OUT OF SCOPE` already excluded the misleading block reason
because restoring publication did not require changing it.

Status update, 2026-10-15, revised 2026-10-16 (run-outcome contract of `docs/adr/0067-daily-linkedin-publish-run-resolves-to-one-outcome-and-only-an-integrity-caused-gate-block-fails.md`, committed as `dbd9027` and
pushed to `main` on 2026-10-16, the runtime workflow change pushed first; not yet confirmed by a
scheduled run). This entry stays open. (Superseded 2026-10-20, see the Closure block below.)
Per UNKNOWN above:

- **Resolved by the implementation:** whether a blocked gate should surface as a failed run.
  A gate block caused by `integrity_status=invalid` is now `FAILED_INTEGRITY`, exit 1, with the
  unit's own `integrity_check_detail` kept in the run outcome and no block Registry record. A
  gate block without an integrity violation stays exit 0 (`SKIPPED_NO_ELIGIBLE_CONTENT`). Not yet
  observed in a scheduled run.
- **Resolved by the implementation:** whether the misleading `block_reason` and the green status
  are one problem or two. They are two coupled problems: on the integrity path no block record is
  written any more, so the generic label no longer reaches the Registry; the exit status is
  handled separately by the outcome.
- **Answered by a code read, not by the implementation:** whether an ancestry check ran in the
  2026-10-02 run. At `aa14bb9` the adapter's unsupported-schema branch did not call
  `check_integrity` (`git show aa14bb9:strategy_layer/adapters/collector.py`, lines 281-285).
  The run log itself was not re-read for this.
- **Still open:** whether any check outside the two working trees compares the two schema
  constants. The implementation adds none and the Collector repository was read-only in that
  task. Read directly on 2026-10-15: `SCHEMA_VERSION = 3` on `mikkiola/collector` `main` equals
  `DAILY_BRIEF_SCHEMA_VERSION = 3` here. A drift now produces a red run, it is not prevented.
- **Still open:** the causal link beyond the logged lines, and the ASSUMPTION that a future
  change to either constant would repeat the 2026-10-02 outcome.
- The diagnostic of `FAILED_INTEGRITY` is kept only in the run log and, once the runtime
  workflow exposes them, the job summary and the outcome file, within the GitHub Actions
  retention of the repository. It is not a durable archive.

Source of this status update: owner-approved plan for the run-outcome contract, 2026-10-15; code,
tests and the Collector's current constant read directly that day. No external AI contributed.

Status update, 2026-10-20 (supersedes the framing of the two "Still open" bullets above and of
the two checklist items under the evidence list; the text above is kept as the record of 2026-10-15/16):

- **Fact** (code read at `af635cd`; `dbd9027` and HEAD do not differ in `linkedin_publisher/` or
  `strategy_layer/`): a `schema_version` mismatch is not a silent success. Path: the adapter's
  unsupported-schema branch marks every unit `integrity_status="invalid"` with the
  `schema_version=<n>, expected <m>; record not interpreted` detail without calling
  `check_integrity` (`strategy_layer/adapters/collector.py:311-315`); the pre-filter excludes every
  invalid unit first (`strategy_layer/pre_filter.py:60`); the gate fires on zero included units
  (`strategy_layer/pre_filter.py:91-108`); `classify_gate_block` returns `FAILED_INTEGRITY` when an
  excluded unit is invalid (`linkedin_publisher/daily_publish.py:259-293`, called at line 366);
  that branch returns before any model call, publish or block record, and `main()` returns exit 1
  (`linkedin_publisher/daily_publish.py:529-542`).
- **Fact** (ran offline, 6 passed): `python3 -m pytest linkedin_publisher -q -k "schema_mismatch or
  failed_integrity or classify_gate_block"`. The named proof is
  `test_schema_mismatch_is_failed_integrity_with_specific_diagnostic`
  (`linkedin_publisher/test_daily_publish.py:707`), which uses the real adapter, pre-filter and gate
  with `schema_version` one below the expected value and asserts exit 1, `OUTCOME=FAILED_INTEGRITY`,
  the specific diagnostic, and no `call_model` or `publish_post` call.
- **Fact** (read-only, `mikkiola/collector` `main`, 2026-10-20): Collector publishes its version only as
  the constant `SCHEMA_VERSION` in `scripts/daily_brief.py`, the `schema_version` field of each
  `data/daily_brief_<date>.json`, and `SPEC.md` prose. It has no tag, version manifest or version file (its `data/manifest_<date>.json` files are scan
  manifests without a version field), and
  its workflows do not reference the schema version. The payload is the only machine-readable signal
  outside the source.
- **Corrected framing:** post-hoc detection is implemented, not an open gap. By the code path above
  a drift in either constant produces a `FAILED_INTEGRITY` run (exit 1) with the specific
  diagnostic and no publication. The unresolved part is only optional pre-publish early warning
  (noticing a changed Collector constant before the next scheduled run instead of at it), at P3:
  the failure mode is loud, not silent, and the owner-reported fix for the 2026-10-02 incident was
  realigning the constant (`5fb70ae`). **Inference:** nothing observed shows the silent outcome can
  recur through the pipeline's own code path, so no cross-repository check is proposed.
- **Scope note:** the original title's "gate-block observability" is not open here. A gate block
  without an integrity violation stays exit 0 by decision (ADR-0067); the integrity-caused block is
  the `FAILED_INTEGRITY` path above.
- **Closure condition** (set earlier on 2026-10-20; the Closure block below records how the owner closed it, and which part was not met): this entry closes only on the owner's explicit go-ahead, after (a) the
  owner decides to implement or decline the optional pre-publish early warning, and (b) a real
  failing scheduled run has shown the red job and the outcome, or the owner accepts the code path,
  tests and workflow YAML as sufficient. The post-hoc `FAILED_INTEGRITY` path alone does not close
  it. The two checklist items under the evidence list are superseded by this condition.
- **Fact** (read-only, `mikkiola/article-pipeline-runtime` `main` at `1721000`, 2026-10-20):
  the workflow `.github/workflows/linkedin-daily-publish.yml` does not swallow the exit code of
  `daily_publish.py`: no `continue-on-error`, `|| true` or `set +e`; the publish step is a single
  command (lines 123-140), and the later persistence and report steps run after a failed publish
  (`if: !cancelled() && steps.publish.conclusion != 'skipped'`, lines 152 and 177) without
  changing the job result.
- **Fact** (literal logs, scheduled runs on `1721000`, 2026-10-17 to 2026-10-20, run ids
  `38990893242`, `39086377548`, `39185785021`, `39356536429`): the log carries
  `OUTCOME=PUBLISHED exit_code=0` (three runs) and `OUTCOME=SKIPPED_AUTOMATION_ONLY exit_code=0`
  (one run); the publish, persistence and report steps concluded `success` in the two runs whose
  steps were inspected (`38990893242`, `39356536429`). So the outcome exposure is observed on
  scheduled runs. The job summary content itself was not read.
- **Not observed (accepted by the owner at closure, see below):** no scheduled run has yet ended in
  `FAILED_INTEGRITY` or `FAILED`; none of the 14 workflow runs on record in the runtime repository (2026-10-07 to 2026-10-20; corrected 2026-10-20, an earlier text said 30) concluded other than
  `success`. The claim "a schema drift turns the job red" therefore rests on the code path, the
  offline tests and the workflow YAML above, not on an observed failing run. It can be confirmed
  only by a real failing run, which this entry does not induce.
- **Unknown:** the Habr draft path (`habr_draft/prepare.py`) returns a `failed` result with reason
  `daily_brief_schema_unsupported` on a mismatch; how that result becomes a job exit code was not
  traced.

Source of this status update: owner-directed correction of 2026-10-20, from a read-only
investigation the same day (code, tests, the Collector repository, the runtime workflow YAML and
the logs of four scheduled runs read directly). No external AI contributed.

Closure, 2026-10-20 (owner decision, `Closes: B-072` in the closing commit):

- **Basis:** the owner accepted the code path, the offline tests (`test_schema_mismatch_is_failed_integrity_with_specific_diagnostic`
  and the other five selected tests) and the runtime workflow YAML (no swallowed exit code) as
  sufficient. This is not closure by observation: no scheduled run has ended in `FAILED_INTEGRITY` or
  `FAILED`, so a red job on a schema drift has never been seen and remains undemonstrated.
- **Observed:** the outcome line is present in the literal logs of the four scheduled runs of
  2026-10-17 to 2026-10-20 (`PUBLISHED` on 10-17, 10-18 and 10-20; `SKIPPED_AUTOMATION_ONLY` on
  10-19; all exit 0).
- **Condition (a) resolved: declined** (owner decision, 2026-10-20, recorded in a follow-up
  commit; the closing commit above recorded no decision on (a)). The optional pre-publish early
  warning and any cross-repository schema-constant check are not built. Owner's basis: the
  2026-10-02 incident class has not recurred since the code fix landed, and building
  early-detection infrastructure for a non-recurring risk is not warranted now. Re-open only if a
  real recurrence is observed. Verified support (read-only, 2026-10-20): the runtime repository
  holds 14 workflow runs of `linkedin-daily-publish.yml` (2026-10-07 to 2026-10-20), all
  concluded `success`, and the logs of all 14 show `gate_result: {'status': 'normal', ...}`, no
  gate block and no `record not interpreted` line. The owner's "30/30" figure was corrected to
  14/14: only 14 runs exist in that repository, and the 2026-10-02 run belongs to the original
  repository. A `success` conclusion alone does not show non-recurrence, since the 2026-10-02 run
  was also `success`; the `gate_result` lines are what support it. Runs of 2026-10-03 to
  2026-10-06 (original repository) were not rechecked.
- **Carried, not resolved:** the causal-link UNKNOWN and the original ASSUMPTION about future
  constant changes (not tracked under an open ID; file a new entry if pursued). The Habr draft
  path's exit-code mapping is tracked in `[B-079]`.

**Source.** G057 closing session, 2026-10-06: run logs, Registry record and code read directly
in that session. No external AI contributed.

### [B-073] P3 — Automation-only-day guard may misclassify on subject text alone — low priority, not reproduced

Found: 2026-10-06, while verifying the 2026-10-04..06 automation-only-day skips for G057's
closure. Filed as a finding only: it needs a more thorough verification before any fix is
designed. Related to `[B-069]`, which covers a pre-call deterministic guard and is not
resolved here.

Evidence status, per claim:

- **FACT**: the 2026-10-04, 2026-10-05 and 2026-10-06 skips (runs `37172049384`,
  `37254188010`, `37407583220`) were correct. The only commits in those windows were
  `github-actions[bot]` Collector data commits, `Radar Bot` commits, and one `vault backup:`
  commit that touched only `.obsidian/graph.json`.
- **FACT** (code read 2026-10-06): the guard is defined in the prompt text of
  `_build_fact_prompt()` in `author/daily_linkedin_author.py`; the decision is the model's
  `automation_only_day` output, and `linkedin_publisher/daily_publish.py` only acts on it.
  `build_clusters()` offers the model, per repository, commit subjects, stated Why/Effect
  facts, a commit count and a files-touched count. It offers no author and no file name.
- **ASSUMPTION**: the model decides from commit subjects and counts only. The prompt also
  carries identity state and recent posts, and nothing verified that those play no part.
  Needs verification before any conclusion.
- **ASSUMPTION**: a manual commit with a templated subject could be skipped as automation.
  Not observed.
- **ASSUMPTION**: a non-standard bot commit, with a subject that does not look automated,
  could produce a post. Not observed.
- **UNKNOWN**: the model's own stated reasoning for the 2026-10-04..06 skips. It is not in
  the run logs or the Registry, and was not reviewed.

- [ ] Verify more thoroughly before any fix is designed: establish what the model's decision
      actually depends on, and whether either ASSUMPTION can be reproduced at all.
- [ ] Deferred otherwise: P3, no reproduction and no observed wrong outcome.

**Source.** G057 closing session, 2026-10-06: run logs, commit authorship from the GitHub API,
and the code above read directly in that session. No external AI contributed.

### [B-074] P3 — L3 Market Evidence layer: learn from real audience reaction — deferred, not scoped, not started

Found: 2026-10-08, owner task.

Idea recorded so it is not lost. A future layer that lets the pipeline learn from real audience
reaction to published posts: reach, saves, comments, and profile-view-to-follow conversion. The
exact metric is undecided. Eventually it would cover all auto-publish channels, and it would feed
from the Brain/Knowledge aggregation layer (`[B-070]`, not yet built).

The term 'L3 Market Evidence' refers to the existing L3 market-signal concept in `ADR-0044`:
evidence that emerges from real audience reaction and is never fabricated. This entry records the
future layer intended to accumulate and act on that kind of evidence — not a new or competing
concept.

Status, stated plainly: deferred, not scoped, not started. No design, schema, metric choice, or
data source is proposed by this entry.

Reason for deferral: there are too few real posts to design against (3 as of 2026-10-08) and
zero engagement data collected so far.

`[B-045]`'s per-article reader metrics are a related, existing source of raw signal and a potential
input once this layer is built — B-074 is broader than B-045's monetization MVP and does not depend
on it.

- [ ] Deferred — revisit only once there is enough signal (a meaningful number of real posts with
      engagement data) and `[B-070]` exists. Until then, no work.

**Depends on:** `[B-070]` (the aggregation layer this would feed from).

**Source.** Owner task, 2026-10-08. No external AI contributed.

### [B-075] P3 — `scripts/check-adr-citation.sh` does not match the `docs/adr/NNNN-slug.md` path form

Found: 2026-10-09, while removing ADR citations from `docs/ARCHITECTURE.md` (Handoff 2).

The script's pattern `ADR-[0-9]\+` matches only the literal `ADR-NNNN` token, not the
`docs/adr/NNNN-slug.md` path form, so `docs/ARCHITECTURE.md` carried 18 such path citations
(15 distinct ADRs) while the script exited 0.

- [ ] Deferred — the script was deliberately not modified in Handoff 2; revisit when the
      checker is next touched (extend the pattern to the path form, then mutation-test it).

Update 2026-12-22: the script is installed from the ToolTempest pin and is no longer tracked in
this repository (`.gitignore` lists it). The pattern of the delivered script is the same, so the
fix belongs in `scripts/check-adr-citation.sh` of ToolTempest, and an edit of the installed copy
here is overwritten by the next materialize.

**Source.** Owner task, 2026-10-09; counts from `grep` on `docs/ARCHITECTURE.md` at `6e33a71`.
No external AI contributed.

### [B-076] P2 — Registry record type for the automation-only-day run outcome (separate from `[B-069]`)

Found: 2026-10-09, owner decision; filed 2026-10-13. The gap itself was first named in
`[B-058]`'s note on the automation-only-day guard ("No Registry record is written for this
outcome ... a known, named gap, not an oversight") and in the matching comment in
`linkedin_publisher/daily_publish.py`.

Today, on a day the bootstrap gate passes and the model reports `automation_only_day: true`,
no Registry record is written. That skip returns before `write_record()`, and
`PublicationRecord.gate_status` is `Literal["pass", "block"]`
(`publication_registry/contract.py`), so the outcome fits neither value. (A day on which the
gate blocks does write a `block` record, before any model call.) Inference from the code, not
checked against workflow logs: on that path the Registry alone cannot distinguish a
deliberate skip from a run that never reached `write_record()`.

Owner decision, 2026-10-09:

- The automation-only-day run outcome gets a separate record type.
- `PublicationRecord.gate_status` remains `pass`/`block`. No third value is introduced.

This item is separate from `[B-069]` and is not part of its implementation scope. `[B-069]`'s
planned pre-call guard is specified not to invoke the Registry writer; the guard and its test
are not built yet. Which skip paths write the new record (the model-reported one,
`[B-069]`'s pre-call one, or both) is part of this item's integration design and is not
decided here.

- [ ] Inventory every Registry consumer before any design. Starting list, from a grep on
      2026-10-13 and not the audit itself: `publication_registry/writer.py` (`read_record()`,
      the field-agreement conflict check in `write_record()`),
      `publication_registry/contract.py` (the schema), `linkedin_publisher/daily_publish.py`
      (the read-before-publish check on `gate_status == "pass"`), and
      `linkedin_publisher/linkedin_client.py` (a documented dependency on `write_record()`'s
      existing-file behavior as its only idempotency protection). Not established by that
      grep and still to be checked: the weekly report, Analyzer, and any other reader,
      including workflows in the private runtime repository.
- [ ] Define the integration design: the record type's shape, where it is stored, how each
      consumer tells it apart from a `PublicationRecord`, and which skip paths write it.
- [ ] Reconcile the outcome representation and every affected consumer, so the new type does
      not create a second source of truth for what a run did on a given day.

Completion criterion: the Registry outcome representation and the affected consumers have
been reconciled so the new record type creates no second source of truth. Implementation
requires its own approved scope; this entry implements nothing.

**Depends on:** the consumer audit and a defined integration design, in that order, before
implementation of the new record type. No code dependency on `[B-069]`.

**Source.** Owner decision of 2026-10-09, relayed in the 2026-10-13 filing task; the
originating discussion is not in this repository. Consumer list and `gate_status` values read
directly from the working tree on 2026-10-13. Priority P2 was assigned at filing; the owner
did not state one.

### [B-077] P3 — `Radar Bot <radar@gitlab.com>`: confirm provenance and decide whether it becomes an owner identity

Found: 2026-10-16, while simplifying the Habr draft fragment-admission rule (Mission B-071);
deferred by the owner in that task.

The Habr draft path admits a code fragment only when its commit's author is an owner identity
(`habr_draft/acceptance_config.json`, `owner_identities`). `Radar Bot <radar@gitlab.com>` is
not one: it has no GitHub login, and its address is not in the list. Its commits on `main`
(13 in `radar`, 18 in `tooltempest`, 2026-07-05 to 2026-08-24) are therefore excluded as
`authorship:author_not_owner`. Two `radar` commits authored by the owner and committed by
`Radar Bot` are admitted, because the committer is not read.

What is known: the identity is a git-config identity (the Actions action in `radar` uses
`radar@github.com` and writes only to the `vault` branch); the first `tooltempest` commit under
it says it migrated files from the article-pipeline development environment; every push to
`main` in the retained event window (from 2026-09-15) came from the `mikkiola` account. Not
established: what created the identity, and who pushed those commits (the GitHub events window
does not reach back to July and August).

Today the exclusion costs nothing observable: none of these commits appears in a Collector
daily brief (2026-09-03 to 2026-10-01), and `radar` is uncleared (`authorship_checked: false`),
so it is excluded at stage 1 anyway.

- [ ] Deferred — revisit when the owner confirms the provenance of the `Radar Bot` commits or
      a daily brief first contains one. If confirmed: add `{"email": "radar@gitlab.com"}` to
      `owner_identities` and update `test_repository_configuration_reflects_the_admission_rule`,
      which pins the address's absence.

**Source.** Flagged in the 2026-10-16 investigation report (Mission B-071); not an owner
decision. Facts read from the GitHub API, the three repositories' local `main` history and the
Collector's `data/daily_brief_*.json` on 2026-10-16. No external AI contributed.

### [B-078] P3 — Possible employer rights in `radar` commits written under the owner's second account

Found: 2026-10-16, while simplifying the Habr draft fragment-admission rule (Mission B-071);
deferred by the owner in that task.

`radar` holds 73 commits authored by the GitHub account `OStroganova`, written under a
work-domain address (2026-06-02 to 2026-06-26). The account is configured as an owner identity,
so the author check admits them; ADR-0070 records that the owner's confirmation of the account
does not cover rights an employer may hold in code written under it. No code check can
establish those rights. This is a legal question about the content of the commits, not a code
question, and it is not decided here.

Effect today: `radar` is uncleared (`authorship_checked: false`), so the whole repository is
excluded at stage 1, and these commits predate every Collector daily brief (the earliest is
2026-09-03).

- [ ] Deferred — the owner decides outside this repository whether she holds the rights in
      those commits, before recording the authorship check for `radar`. If she does not,
      `radar` stays uncleared; no code change is implied either way.

**Source.** Flagged in the 2026-10-16 investigation report (Mission B-071); not an owner
decision. Commit counts and dates from the GitHub API on 2026-10-16. No external AI
contributed.

### [B-079] P3 — Habr draft path: handling of `daily_brief_schema_unsupported` after a deliberate exit 0 is not verified (informational)

Found: 2026-10-20, incidentally during the `[B-072]` investigation; out of that entry's scope.
Informational only: no action is needed until the trigger below occurs.

- **FACT** (code read 2026-10-20): `habr_draft/prepare.py` `validate_brief` returns
  `("daily_brief_schema_unsupported", ...)` for a brief whose `schema_version` is not the expected
  one (line 79); `prepare` returns it through `_failed` (defined at line 37, called at line 126).
- **FACT** (code read 2026-10-20, a correction of the owner's "not traced" premise): by design this
  is not a process failure. The module docstring (lines 10-13) says an expected input-validation
  failure produces a structured preflight result (`status: failed`) and exit code 0, "so the
  workflow goes on to record the SYSTEM_FAILURE, commit it and notify"; `main()` (lines 226-243)
  has no `sys.exit` and does not raise on a failed result. The example workflow
  (`habr_draft/runtime_workflow.example.yml`, lines 138-139 and 234-236) states the same. So a
  schema mismatch on the Habr path is meant to surface as a recorded SYSTEM_FAILURE and a
  notification, not as a red job.
- **UNKNOWN**: whether the downstream record-commit-notify steps actually fire on a schema mismatch
  once the workflow runs. They were not traced end to end, because that workflow is not deployed
  and the track (`[B-071]`, SPEC.md M9) is separate from the LinkedIn run-outcome contract.
- **FACT** (read-only, 2026-10-20): the Habr workflow is not deployed. The runtime repository's only
  workflow is `linkedin-daily-publish.yml`; `habr_draft/runtime_workflow.example.yml` states it is an
  example that would live in the runtime repository, and adding it is a push the owner must approve.

Deferred: P3, no current trigger. **Trigger to revisit:** the Habr runtime workflow is actually
deployed to the runtime repository. At that point trace the path from `prepare` through the
workflow's record, commit and notify steps, and check that a schema mismatch actually produces the
SYSTEM_FAILURE record and notification, not a silent green job.

**Source.** Found during the `[B-072]` investigation of 2026-10-20 (code and runtime workflow list
read directly); filed on the owner's instruction the same day. No external AI contributed.

### [B-080] P2 — ToolTempest distribution model adopted (ADR-0072): revisit triggers and four residual gaps

Found: 2026-11-05, Owner-directed bounded step under mission G057 (`CURRENT_MISSION.md`, IN SCOPE).
This entry records what remains open after the adoption; it is not a work item for the adoption itself.

- **Done in this step:** the pin moved to ToolTempest `84519ca`; `scripts/sync-tooling.sh` and its
  tests were removed; the `git ls-remote` drift warning left the pre-push hook; the Constitution
  links to the managed contract file `docs/tooltempest/consumer-contract.md` instead of a hand copy.
  The decision is `docs/adr/0072-adopt-the-tooltempest-distribution-model-materializer-only-no-network-in-hooks.md`.
- **Revisit triggers**, copied from ToolTempest ADR-0017, "Confirmation & Revisit": revisit this
  decision when a fourth consumer repository appears, counted by origin URL; when a second incident
  of a false version signal, or of a repin for an unchanged payload, occurs within a quarter; when a
  second AI client is added; or at the first removal of a path of an installed root from the
  manifest, expected at legacy retirement.
- **Residual gap 1:** freshness is still commit distance (`tooling.py verify` reports "N commit(s)
  behind") until fingerprint engine code exists in ToolTempest; a repin can still be prompted by a
  commit that changes nothing this repository installs.
- **Residual gap 2:** removed-path handling needs its own accepted ADR (location not specified in
  ToolTempest ADR-0017) before any path of an installed root leaves the manifest; this repository has no rule
  for such a path, and a removed file would stay on disk without a finding.
- **Residual gap 3:** the client-root lock is created by hand (ToolTempest README, "Usage today",
  step 2, read at `84519ca`); no ToolTempest command writes it, and the materializer never pins. The manual
  procedure is documented in this repository's `README.md` ("Optional: ToolTempest skills and rules
  for an AI client") and is accepted by the Owner as the supported way.
- **Residual gap 4:** `docs/tooltempest/consumer-contract.md` is installed payload. It is absent in a
  fresh clone until the bootstrap in `README.md` ("Setup of a fresh clone") runs, and no check
  validates the link to it from `docs/CONSTITUTION.md`.

- [ ] Deferred — P2, no current trigger beyond the list above; revisit when one of them fires.

**Source.** The Owner's instructions of 2026-11-05; trigger text copied from ToolTempest ADR-0017
(read at ToolTempest `84519ca`). No external AI contributed.

### [B-081] P2 — Retire obsolete post-merge reconciliation

Found: 2026-11-05, while analyzing the post-merge workflow for `[B-080]`.
Implementation complete on 2026-11-06 under the Owner's explicit B-081
authorization. The Owner also authorized final review, one local commit and
a normal direct push to `main`; publication is confirmed separately by
post-push remote verification. No Goal ID assigned; the mission and strategic
goal are unchanged.

- **FACT** (initial checkout and GitHub API/log inspection, 2026-11-06): local
  `main` matches live `main` at `7253c25adf7d325dd1758ea2fa0c9273fafddb78`.
  Runs [40633031024](https://github.com/mikkiola/article-pipeline/actions/runs/40633031024),
  [40654307961](https://github.com/mikkiola/article-pipeline/actions/runs/40654307961)
  and [42028280263](https://github.com/mikkiola/article-pipeline/actions/runs/42028280263)
  all logged `(no changes)` and failed after three `git push origin HEAD:main`
  attempts. Checkout uses `GITHUB_TOKEN`; the job has `contents: write` but
  no authorized bypass. Live `main` requires a PR with one code-owner review;
  only the Owner holds the admin role. Git's underlying rejection text is
  absent, so attributing rejection to protection remains an inference.
- **FACT** (code and dependency search): `reconcile.py` imported `doc_sync.py`
  and `doc_sync_tier2.py` and read the current checkout's `ARCHITECTURE.md`
  as the proposal for comparison with that same file. Meaningful document
  changes were unreachable. Local history has no workflow-authored commit
  changing `docs/ARCHITECTURE.md`. No other workflow or script depends on
  reconciliation or its dedicated tests. No repository consumer reads the
  run records; the shared legacy writer/retention helpers remain untouched.
- **DECISION / outcome:** [ADR-0073](adr/0073-retire-post-merge-reconciliation.md),
  Accepted, partially supersedes the remaining ADR-0033 points 1/6 and
  ADR-0035's post-merge automation description. Removed
  `.github/workflows/adr-0033-reconciliation.yml` (including its private
  ToolTempest bootstrap), `.github/scripts/reconcile.py`,
  `.github/scripts/test-reconcile.sh` and
  `.github/scripts/test_reconcile_error_path.py`. Updated `CONTRIBUTING.md`,
  the two affected `docs/ARCHITECTURE.md` rows and the generated ADR index.
  No replacement publisher or persistent store is introduced; protection,
  CODEOWNERS, unrelated workflows, shared components and historical records
  are preserved.
- **Verification:** `python3 scripts/generate_adr_index.py` (73 ADRs),
  `python3 scripts/check_adr_numbering.py`,
  `bash scripts/test-generate-adr-index.sh`,
  `bash scripts/check-adr-citation.sh` and
  `bash scripts/test-adr-citation-check.sh` passed. The targeted command
  `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider -q scripts/test_milestone_fields.py scripts/test_milestones_boundary_check.py`
  passed all 13 tests (exit 0). Eight temporary shared-DocOps checks passed
  (exit 0): same-content/absent-file no-op, direct apply, non-interactive
  gate, rejection rollback, confirmation, write-failure rollback, installed
  manifest-checker consumer and legacy validator. Their first run exited 1
  because the fixture's macOS temporary root was unresolved; resolving that
  fixture path fixed the check without changing shared code.
  The removal/reference, ADR structure/link and index-reproducibility checks
  exited 0; SHA256 comparison preserved all 434 other pre-existing files,
  including ignored artifacts and the historical run JSON. Other backlog
  entries match the original bytes. Before staging and committing, the Git
  staging index and HEAD were unchanged, and
  read-only API reinspection confirmed the observed protection fields,
  applicable rules and admin set still match the pre-implementation state.

Earlier reconciliation implementation commands and test results in this
backlog are historical, not current execution instructions. Other entries
and their statuses, including `[B-082]`, are preserved. General retirement of
legacy DocOps dependencies belongs to a separately authorized Stage 8 task.

- [x] Complete — obsolete reconciliation retired under the Owner-approved
      direction; relevant checks pass. Publication requires remote verification.

**Source.** The Owner's B-081 task supplied in this session; current code,
local Git history and read-only GitHub API/log inspection on 2026-11-06.

### [B-082] P3 — `test-reconcile.sh` and `test_reconcile_error_path.py` run in no CI workflow

Found: 2026-11-05, during `[B-080]` verification. Recorded only; no work is started.

- **FACT** (run 2026-11-05, each in its own throwaway clone of the `[B-080]` branch with a temporary
  `HOME`, after the bootstrap in `README.md`): `bash .github/scripts/test-reconcile.sh` exited 0 and
  printed `OK: all reconcile.py scenarios passed (cases 1-5; case 6 in test_reconcile_error_path.py)`;
  `python3 .github/scripts/test_reconcile_error_path.py` exited 0 and printed `OK: case 6 (exception
  mid-flow) ...`. A search of `.github/` (outside the two test files),
  `scripts/`, and `pyproject.toml` finds no reference to either file, and none of the four
  workflows (`adr-0033-reconciliation.yml`, `adr-numbering-check.yml`, `habr-edit-capture.yml`,
  `strategy-layer-boundary-ci.yml`) runs them.
- **Effect:** a change to `.github/scripts/reconcile.py` is not tested by CI before merge.

- [ ] Deferred — P3, no fix is scoped.

Updated 2026-12-26: both test files are absent from the tree
(`git ls-files '*test*reconcile*'` prints nothing).

**Source.** Found during `[B-080]` verification on 2026-11-05. No external AI contributed.

### [B-083] P3 — `scripts/install-hooks.sh` overwrites an existing `.pre-docops-backup` file

Found: 2026-11-05, during `[B-080]` verification. Recorded only; no work is started.

- **FACT** (`scripts/install-hooks.sh`, lines 27-33): when the installed hook differs from the
  tracked source, the script runs `cp` of the installed hook onto
  `.git/hooks/<name>.pre-docops-backup` with no check for an existing backup, then installs the
  source hook.
- **FACT** (file times, 2026-11-05): `.git/hooks/pre-push.pre-docops-backup` has birth time
  2026-08-18 20:56:15 and modification time 2026-11-05 17:37:46, the time of an `install-hooks.sh`
  run. The previous backup of `pre-push` was therefore overwritten (inferred from these times); no
  other copy of its earlier content was found.
- **Effect:** a second run after a hook changes replaces the first backup, so the original
  pre-DocOps hook can be lost.

- [ ] Deferred — P3, no fix is scoped.

**Source.** Found during `[B-080]` verification on 2026-11-05. No external AI contributed.

### [B-089] P2 — Use Linkup as a real retrieval source

Found: 2026-12-10, owner request after an external review reported that
`evidence_package/search_backend.py` imports `linkup` and `pyproject.toml` does not declare it
(`git grep -n linkup pyproject.toml` prints nothing). IDs `B-084` to `B-088` are used on the
local branch `backup/ap-local-main-20261112` (`git show
backup/ap-local-main-20261112:docs/BACKLOG.md`), so this entry skips them.

The Owner wants to use Linkup fully. Today only `evidence_package/driver.py` calls it, as a
manual pilot (`git grep -n search_backend`). The driver reads
`claim_extraction/output/pilot_run_*.json`, and no such file is tracked (`git ls-files
claim_extraction/output`), so it needs a new input before it can run.

- [ ] Choose the consumer: Habr enrichment or claim verification. Habr enrichment is
      optional and never blocks a run (`SPEC.md` requirements 45(b) and 47).
- [ ] Decide what query text may leave the repository. Linkup's client terms
      (https://www.linkup.so/terms-of-use, article 6.5, read 2026-12-10) allow training on
      client prompts.
- [ ] Decide what part of a result may be published. The same terms (article 4.1) limit open
      web content to text and data mining. Whether search results are open web content is
      an interpretation, not verified by a lawyer.
- [ ] Declare `linkup-sdk` as an optional dependency group `evidence`, pinned with `==`,
      after a smoke test against the live API (a paid call needs the Owner's yes).

**Source.** Owner message of 2026-12-10 and a repository and web investigation in the same
session. Linkup terms were read through a fetch tool, not verified by a lawyer.

### [B-090] P2 — Observe `FAILED_INTEGRITY` and failed-run persistence on scheduled runs

Found: 2026-12-18. The Owner replaced the active mission (run outcomes, G057) with
Agent Discoverability. She instructed that the old mission is not set to `DONE`
without confirmed completion criteria. Two items of its `DONE WHEN` have no
observation:

- No scheduled run ended `FAILED_INTEGRITY`. The read of 2026-12-10 (`gh run list`
  and `gh run view --log` on `mikkiola/article-pipeline-runtime`) showed 18 `FAILED`
  runs between 2026-10-22 and 2026-12-04, `PUBLISHED` on 2026-12-08 and 2026-12-09,
  and no `FAILED_INTEGRITY` outcome (`git show 7ce7f0b:CURRENT_MISSION.md`).
- No failed run is observed to persist changed Registry and state files. In run
  `46642118382` (2026-12-01), the step "Commit and push Registry output" succeeded.
  The run stopped at the token preflight, before any Registry or state write.

[B-072] stays closed (Owner decision, 2026-10-20).

- [ ] When a scheduled run ends `FAILED_INTEGRITY`, or fails after a Registry or state
      write, you MUST read its log and `gh run view --json jobs`, and you MUST record
      the result here.
- Deferred: both cases need a real failing run. A deliberate failure of the
  production workflow is an unplanned external operation. It needs the Owner's word
  (`docs/goals/article-pipeline-goal-agent-discoverability-v0.1.3.md`, C-04).

**Source.** `CURRENT_MISSION.md` at commit `7ce7f0b`, and the Owner's message of
2026-12-18.

### [B-091] P2 — Open MEDIUM findings of the external review of M10 Sprint 2

Found: 2026-12-24. The second external review pass of the range
`a9e3083..458c925` (commits before the fix of its HIGH findings) reported four
MEDIUM defects. The author reproduced them offline with `call_model` and the
LinkedIn client simulated. The Owner decided on 2026-12-24 not to fix them in
Sprint 2. Fixed after Sprint 2, with regression tests
(`python3 -m pytest author cross_post linkedin_publisher -q`): every item marked
done. Open: none.

- [x] `cross_post/projection.py`: a commit text shorter than 12 characters or a
      file name shorter than 6 characters passes into the public projection
      (requirement 69). Every such name is now matched as a whole word.
- [x] `author/daily_linkedin_author.py` (`validate_agent_fields`) accepts
      "zero", "one", and ".5" as numbers that no fact holds, and the Evidence
      numbers lose the sign of "-1" (requirement 61).
- [x] The title check accepts the greeting "Good morning, everyone!"
      (requirement 61).
- [x] `date_published` of a reused package is the date of the failed first
      attempt, and `cite_as` shows it (requirement 59). Fix this with the
      delivery step of Sprint 3, which holds the publication date. Fixed in
      `cross_post/deliver.py` (`publication_date`): the public material carries
      the day of the LinkedIn publication, or the first delivery day.
- [x] A stored package whose `agent_summary` is not an object ends the run with
      an uncaught error instead of a diagnostic. Nothing is published
      (`_secret_scan_stop` in `linkedin_publisher/daily_publish.py`).
- [x] A stored package without `claim_id` is published, and the Registry record
      then fails. The text is the stored text.

**Source.** Report of the external review in the project thread, 2026-12-24.
The last two items come from the internal review of the fix. The reports are
not tracked in the repository.

### [B-092] P1 — Packages are written to `output/packages/`, the workflow expects `packages/` — RESOLVED

Found: 2026-12-24. Read of the runtime workflow while preparing the push of M10
Sprint 2.

The runtime workflow sets `REGISTRY_OUTPUT_DIR` to `registry/output` and uses
`registry/packages/` in the steps "Commit packages" and "Deliver agent
channels". The publisher wrote packages to `registry/output/packages/`.

- [x] The publisher writes to `packages/` beside the record directory. Shown by
      `python3 -m pytest linkedin_publisher -q -k runtime_workflow`. No package
      existed to move: `gh api
      "repos/mikkiola/article-pipeline-runtime/contents?ref=registry-data"`
      listed `output` and `state` only.

**Source.** The workflow file and the publisher code, read on 2026-12-24. No
workflow run with this code was observed.

### [B-093] P2 — Open findings of the review of M10 Sprint 3

Found: 2026-12-25. The internal review of the delivery step (commit 384858a)
reported no BLOCKER or HIGH finding and the MEDIUM findings below. The code
reading is the evidence; none was reproduced against a real service.

- [ ] The run report prints the `agent_failure_reason` text of a package, while
      the `Report` docstring names reason codes only (`cross_post/deliver.py`,
      `load_packages`).
- [x] The DEV listing walk does not check `published` or `url`. Such an article
      is now held without a record and without a second request.
- [ ] After a lost POST response, a later day posts again when the DEV listing
      does not show the article yet. Whether the listing can lag is unknown.
- [ ] A failed push leaves a local commit in the public repository checkout. A
      checkout that is kept between runs then stays behind. Sprint 5 wires the
      checkout.
- [ ] A DEV `published_at` that holds a date and no time passes as a
      publication time and is stored as 00:00 (`cross_post/deliver.py`,
      `_is_publication`; external review of 2026-12-26). Forem's views return
      `published_at` for a created and a listed article; its format in a live
      answer is not verified.
- [x] The procedure that removes a delivered material is not written
      (requirement 73). Written: `docs/runbook-agent-channels.md`.

**Source.** Report of the internal reviewer in the working session,
2026-12-25. The report is not tracked in the repository.

### [B-094] P3 — Findings of the second external review of M10 Sprint 3, accepted as MEDIUM

Found: 2026-12-25, range `bbad44f..5db72ef`. The reviewer graded four findings
HIGH and one MEDIUM. One HIGH (a DEV answer without a publication time counted
as success) is fixed. On 2026-12-25 the Owner accepted the other three HIGH as
MEDIUM and decided not to fix them or the MEDIUM finding: none has a realistic
path that stops the goal.

- [ ] R-15: two DEV articles whose canonical URLs differ only by a trailing
      slash share one key in the listing, so the date of one is lost. The URLs
      this pipeline builds have no trailing slash.
- [ ] R-08: when the Registry record is written and the state file then is not,
      the DEV article `id` is not stored. R-16 of the goal file also allows
      removal in the DEV interface, without the `id`.
- [ ] R-10: a failure to write only the `github_pages` state file also stops
      GitHub Markdown for that run.
- [ ] R-18: the "Cite as" check accepts a block that names the `content_id`
      outside the citation position. Our renderer produces such a block only when
      the Author title itself holds another `content_id` in parentheses.

**Source.** Report of the external review in the project thread, 2026-12-25.
The report is not tracked in the repository.

### [B-095] P1 — Stored packages of 2026-12-25 to 2026-12-27 cannot be delivered

Found: 2026-12-27. Each of these packages in `packages/` on the runtime
`registry-data` branch lists every repository as private, because the visibility
check failed when the package was written (ADR-0080). `check_public_values`
(`cross_post/projection.py`) refuses all three. With the correct list, the
packages of 2026-12-25 and 2026-12-26 pass; the package of 2026-12-27 still
repeats a commit text verbatim.

- [ ] Owner: rewrite `internal_terms.private_repos` of the first two packages on
      `registry-data`, or leave them undelivered. It is a write to the runtime
      repository.

**Source.** Run of `check_public_values` on the stored packages, project thread,
2026-12-27.

### [B-096] P3 — `date_event` of a package is the date of the brief, not of the work

Found: 2026-12-27. Package `linkedin-2026-12-27` holds `date_event` 2026-12-27.
The commits it describes are dated 2026-12-26 (`git log -1 --format=%cI 55ae155`).
The daily brief holds a date and a `1.day` window, no date per commit.

- [ ] Decide whether the public `date_event` needs the commit date. It needs
      Collector to give the date per commit, in the collector repository.

**Source.** Reading of the stored package and of `git log`, project thread,
2026-12-27.

### [B-097] P3 — Open MEDIUM findings of the external review of the two post formats

Found: 2026-12-30. Review of e4ae4c4..4c285fd: PASS, four MEDIUM.

- [ ] A quiet-day post passes with a link that has no scheme
      (`example.com/guide`): `_quiet_refusal` in
      `linkedin_publisher/daily_publish.py`.
- [ ] The nothing-new guard of the quiet prompt does not tell the model to leave
      out an already told decision when a new one is also there.
- [ ] `with_public_link` uses the directory name, so a post about `radar-vault`
      gets no link to `radar` (`GITHUB_REPO_FOR_DIRECTORY` holds the mapping).
- [ ] A quiet day makes a second model call: the first call finds that the day
      is automated. One call needs both materials in the ordinary prompt.

**Source.** Codex review, project thread, 2026-12-30.
