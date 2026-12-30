#!/usr/bin/env python3
"""Daily LinkedIn Auto-Publish — the scheduled entrypoint for SPEC.md
Milestone M2 (bootstrap-gated).

Full pipeline, real wiring, matching the already-proven shape of
strategy_layer/run_linkedin_pilot.py (which stops at prompt
construction) extended past it into a real model call, a real
LinkedIn publish, and a real Publication Registry write:

Collector daily_brief.json -> collector adapter -> CanonicalUnit list
-> pre_filter (bootstrap gate) -> [gate blocks: write a block Registry
record, stop] / [gate passes: framing -> Strategy Layer verdict ->
AuthoringContext -> daily_brief-shaped dict -> identity_state +
recent-posts load (ADR-0059 Decision point 6) -> LLM prompt -> LLM call
-> LinkedIn publish -> recent-posts append -> write a pass Registry
record].

Known data-model limitation, stated plainly, not silently resolved:
publication_registry.contract.PublicationRecord.claim_id is a single
string (SPEC.md Functional Requirement #4), but a real LinkedIn post
built from a daily_brief can legitimately aggregate multiple included
claims (one per included repo) into one post, and a bootstrap-gate
block is a run-level outcome with no single claim to name at all. This
module uses the first unit in the run's own order as a representative
claim_id in both cases — an honest, documented simplification, not an
invented multi-ID format smuggled into a field the schema calls
singular. Revisiting PublicationRecord to support multiple claims per
publication is out of this task's scope (see
docs/adr/0054-m2-ships-core-linkedin-publishing-without-safety-pause-
trigger-or-proactive-credential-alerting.md).

Before the publish call the run stores the material package (M10). On a day
with only automated commits it takes its material from the briefs of the last
five days and calls the model a second time for a quiet-day post (ADR-0083).

SAFETY_PAUSE and the token preflight are both checked before any
network call is attempted (docs/adr/0054's Decision section covers
why this task builds the check but not SAFETY_PAUSE's trigger, and why
the preflight, not a proactive alert, is M2's complete answer to token
expiry).

Every run resolves to exactly one `Outcome` (SPEC.md's run-outcome
requirement): PUBLISHED and the four SKIPPED_* outcomes exit 0,
FAILED_INTEGRITY and FAILED exit 1. The outcome is additional signal,
not a new `PublicationRecord.gate_status` value. Publication and
Registry persistence are separate events: a persistence failure after
a confirmed publish is reported as FAILED with the post URL preserved,
and nothing in this module retries or publishes a second time.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT / "strategy_layer"))
sys.path.insert(0, str(_REPO_ROOT / "strategy_layer" / "adapters"))
sys.path.insert(0, str(_REPO_ROOT / "author"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import framing  # noqa: E402
import pre_filter  # noqa: E402
import write_verdict  # noqa: E402
import collector as collector_adapter  # noqa: E402
from authoring_context import build_authoring_contexts  # noqa: E402
from linkedin_verdict_reader import build_daily_brief_from_authoring_contexts  # noqa: E402
import daily_linkedin_author  # noqa: E402
import identity_state  # noqa: E402

sys.path.insert(0, str(_REPO_ROOT))
from cross_post import package as cross_post_package  # noqa: E402
from cross_post import projection as cross_post_projection  # noqa: E402


def _load_isolated(module_name: str, file_path: Path):
    """Loads `file_path` as `module_name`, replacing (not merging with)
    whatever module is currently cached under that name in sys.modules.

    Needed specifically because strategy_layer/contract.py (CanonicalUnit,
    already imported above via pre_filter/authoring_context/etc.'s own
    bare `from contract import ...`) and publication_registry/contract.py
    (PublicationRecord) share the literal filename "contract" — a
    collision this project's existing bare-import + sys.path convention
    doesn't handle when both are needed in the same process. Every
    module already imported above bound its own CanonicalUnit reference
    at its own import time, so overwriting sys.modules["contract"] here
    doesn't retroactively affect them — this is safe precisely because
    nothing below this point needs strategy_layer's contract.py again.
    """
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


_registry_dir = _REPO_ROOT / "publication_registry"
sys.modules["contract"] = _load_isolated("contract", _registry_dir / "contract.py")
PublicationRecord = sys.modules["contract"].PublicationRecord
registry_writer = _load_isolated("publication_registry_writer", _registry_dir / "writer.py")

import linkedin_client  # noqa: E402
from safety_pause import SafetyPauseState, check_safety_pause_state  # noqa: E402

GATE_VERSION = "v1"
# The quiet-day post (ADR-0083): "the last 5 days", and the reason a package of
# that format gives for having no agent fields.
QUIET_WINDOW_DAYS = 5
LINKEDIN_ONLY = "linkedin_only_format"

# Where a caller (the scheduled workflow) wants the machine-readable
# outcome. Deliberately NOT inside the Registry output directory: an
# outcome file there would be a second source of truth beside
# PublicationRecord for every Registry consumer (see [B-076]).
OUTCOME_PATH_ENV = "RUN_OUTCOME_PATH"

# A failed run's diagnostic is not archived anywhere durable. Said plainly
# in every place the outcome is reported. The job summary and the outcome
# file exist only where the calling workflow exposes them; the run log
# always carries it.
RETENTION_NOTE = (
    "This diagnostic is retained only in this run's log and, where the "
    "calling workflow exposes them, in its job summary and outcome file, "
    "within the repository's GitHub Actions retention. It is not a durable "
    "archive."
)


class Outcome(str, Enum):
    PUBLISHED = "PUBLISHED"
    SKIPPED_NO_ELIGIBLE_CONTENT = "SKIPPED_NO_ELIGIBLE_CONTENT"
    SKIPPED_SAFETY_PAUSE = "SKIPPED_SAFETY_PAUSE"
    SKIPPED_ALREADY_PUBLISHED = "SKIPPED_ALREADY_PUBLISHED"
    SKIPPED_AUTOMATION_ONLY = "SKIPPED_AUTOMATION_ONLY"
    FAILED_INTEGRITY = "FAILED_INTEGRITY"
    FAILED = "FAILED"


EXIT_CODES = {
    Outcome.PUBLISHED: 0,
    Outcome.SKIPPED_NO_ELIGIBLE_CONTENT: 0,
    Outcome.SKIPPED_SAFETY_PAUSE: 0,
    Outcome.SKIPPED_ALREADY_PUBLISHED: 0,
    Outcome.SKIPPED_AUTOMATION_ONLY: 0,
    Outcome.FAILED_INTEGRITY: 1,
    Outcome.FAILED: 1,
}


@dataclass(frozen=True)
class RunResult:
    outcome: Outcome
    diagnostics: dict = field(default_factory=dict)


def resolve_daily_brief_path(
    explicit_path: str | None = None,
    workspace_root: Path | None = None,
    date: str | None = None,
) -> Path:
    """Resolves the daily_brief_<date>.json to read.

    An explicit path always wins (manual/test invocation). Otherwise,
    matching strategy_layer/adapters/collector.py's WORKSPACE_ROOT
    convention (env var, falling back to the local-dev sibling-checkout
    layout) and today's UTC date, matching
    author/daily_linkedin_author.py's own `date_token` convention.
    """
    if explicit_path:
        return Path(explicit_path)

    root = workspace_root or Path(
        os.environ.get("WORKSPACE_ROOT", str(Path.home() / "Dev" / "github.com" / "mikkiola"))
    )
    date_token = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return root / "collector" / "data" / f"daily_brief_{date_token}.json"


def build_content_id(date: str) -> str:
    """content_id = linkedin-{date} — caller-supplied, per
    docs/adr/0053-content-id-ownership-moves-to-caller.md, and stable
    across a retry of the same day's publication attempt because it's
    keyed to the daily_brief's own `date` field, not wall-clock run
    time."""
    return f"linkedin-{date}"


def pick_representative_claim_id(unit_ids: list[str]) -> str:
    """See module docstring's "Known data-model limitation" note."""
    if not unit_ids:
        raise ValueError("cannot pick a representative claim_id from an empty unit list")
    return unit_ids[0]


def _restatement_framing(unit_metadata: dict) -> str:
    # Same template as strategy_layer/run_linkedin_pilot.py's own
    # helper — reused, not reinvented: every Collector-sourced unit's
    # derivation_kind is "restatement" (bare commit/diffstat counts,
    # no evaluation or causal claim), which a template can honestly
    # represent without the interactive judgment an "evaluation" or
    # "causal_claim" framing would need.
    return (
        f"{unit_metadata['repo']}: {unit_metadata['commit_count']} commit(s), "
        f"{unit_metadata['diffstat']} lines changed today (branch: {unit_metadata['branch']})."
    )


def build_block_record(
    content_id: str,
    pre_filter_results: list[dict],
    now: datetime,
) -> PublicationRecord:
    """Bootstrap-gate block (SPEC.md Functional Requirement #9): zero
    units survived pre_filter. block_reason cites the first excluded
    unit's own pre_filter reason as a representative sample, plus the
    aggregate exclusion count, rather than fabricating one gate-level
    reason string pre_filter itself never produces."""
    representative_claim_id = pick_representative_claim_id(
        [r["claim_id"] for r in pre_filter_results]
    )
    first_reason = pre_filter_results[0]["reason"]
    block_reason = (
        f"Bootstrap gate: zero included units "
        f"({len(pre_filter_results)}/{len(pre_filter_results)} excluded). "
        f"First excluded reason ({representative_claim_id}): {first_reason}"
    )
    return PublicationRecord(
        content_id=content_id,
        platform="linkedin",
        url="",
        published_at=now,
        claim_id=representative_claim_id,
        gate_policy="bootstrap",
        gate_version=GATE_VERSION,
        gate_status="block",
        block_reason=block_reason,
        gate_evaluated_at=now,
    )


def build_pass_record(
    content_id: str,
    url: str,
    claim_id: str,
    now: datetime,
) -> PublicationRecord:
    return PublicationRecord(
        content_id=content_id,
        platform="linkedin",
        url=url,
        published_at=now,
        claim_id=claim_id,
        gate_policy="bootstrap",
        gate_version=GATE_VERSION,
        gate_status="pass",
        block_reason=None,
        gate_evaluated_at=now,
    )


def classify_gate_block(units: list, pre_filter_results: list[dict]) -> RunResult:
    """Decides what a bootstrap-gate block (zero included units) means.

    Called only when the gate has already blocked, so every unit is
    excluded. If any excluded unit is `integrity_status=invalid`, the
    block is a confirmed integrity-contract violation: FAILED_INTEGRITY,
    carrying each such unit's own `integrity_check_detail` verbatim (for
    example "schema_version=3, expected 2"), not a generic label. If no
    excluded unit is an integrity violation, the day is valid but has
    nothing eligible: SKIPPED_NO_ELIGIBLE_CONTENT.

    This does not change per-unit exclusion: a run that still has at
    least one included unit never reaches this function.
    """
    excluded_ids = {
        r["claim_id"] for r in pre_filter_results if r["pre_filter_classification"] == "exclude"
    }
    violations = [
        {
            "repo": unit.metadata.get("repo", "<missing>"),
            "detail": unit.metadata.get("integrity_check_detail", "<missing>"),
        }
        for unit in units
        if unit.integrity_status == "invalid" and unit.unit_id in excluded_ids
    ]
    if violations:
        return RunResult(
            Outcome.FAILED_INTEGRITY,
            {"integrity_violations": violations, "excluded_units": len(excluded_ids)},
        )
    reasons = sorted({r["reason"] for r in pre_filter_results if r["reason"]})
    return RunResult(
        Outcome.SKIPPED_NO_ELIGIBLE_CONTENT,
        {"excluded_units": len(excluded_ids), "exclusion_reasons": reasons},
    )


def _package_dir() -> Path:
    return cross_post_package.package_dir(registry_writer.OUTPUT_DIR)


def _read_stored_package(content_id: str) -> dict | None:
    """The package an earlier run saved for `content_id`, or None only when
    there is none. A package that exists but cannot be read or used raises:
    generating a new text would give LinkedIn another text than the package
    holds (SPEC.md requirement 70)."""
    stored = cross_post_package.read_package(content_id, _package_dir())
    if stored is not None:
        cross_post_package.response_from_package(stored)
    return stored


def _secret_scan_stop(content_id: str, post_text: str, agent_summary: dict | None) -> RunResult | None:
    """The result that stops the run before any external write, or None when
    the texts of this material pass the secret scanner (SPEC.md requirement
    69). A scan that cannot run stops the run too. The result never holds the
    matched text."""
    texts = {"post": post_text}
    texts.update({key: str(value) for key, value in (agent_summary or {}).items()})
    diagnostics = {"publication": "not attempted", "content_id": content_id}
    try:
        cross_post_projection.assert_no_secrets(texts)
    except cross_post_projection.SecretFoundError as error:
        diagnostics = {"error": "secret_scan_blocked", "findings": error.findings, **diagnostics}
    except Exception as error:  # noqa: BLE001 — no verdict is not a pass
        diagnostics = {"error": "secret_scan_unavailable", "detail": type(error).__name__, **diagnostics}
    else:
        return None
    print(f"{diagnostics['error']} for {content_id} — no publish attempted.")
    return RunResult(Outcome.FAILED, diagnostics)


def _check_agent_fields(
    response: dict, brief: dict, post_text: str, content_id: str
) -> tuple[dict | None, str | None]:
    """Returns (agent_summary, None) or (None, reason). Never raises: an
    agent-field failure must not stop the LinkedIn publication."""
    try:
        summary = daily_linkedin_author.validate_agent_fields(
            response, brief.get("mode"), brief, post=post_text, content_id=content_id
        )
        for key, value in summary.items():
            if cross_post_package.is_placeholder(value):
                return None, f"{key}_placeholder"
        return summary, None
    except daily_linkedin_author.AgentFieldError as error:
        return None, error.reason
    except Exception as error:  # noqa: BLE001 — recorded as the reason, by type only
        return None, f"agent_fields_check_error:{type(error).__name__}"


def _delivery_refusal(package: dict | None) -> str | None:
    """Why the public projection would refuse this material (SPEC.md
    requirement 69), or None. Report only: it changes neither the package nor
    the LinkedIn publication. The text names a field and a kind, never the
    matched value."""
    if package is None:
        return "no_package"
    try:
        cross_post_projection.check_public_values(package)
    except cross_post_projection.ProjectionError as error:
        return str(error)
    except Exception as error:  # noqa: BLE001 — reported by type, never stops the run
        return f"check_error:{type(error).__name__}"
    return None


def _build_package(
    content_id: str,
    response: dict,
    brief: dict,
    date_event: str,
    now: datetime,
    claim_id: str,
    agent_summary: dict | None,
    agent_failure_reason: str | None,
    post_text: str,
) -> dict:
    mode = brief.get("mode")
    repo = response.get("selected_cluster") if mode == "fact" else None
    shas: list[str] = []
    allowed: set[str] = set()
    if mode == "fact" and repo:
        for entry in brief.get("per_repo", []):
            if entry.get("name") == repo:
                shas = [e["sha"] for e in entry.get("commit_evidence", []) if e.get("sha")]
        try:
            allowed = daily_linkedin_author.allowed_agent_numbers(response, mode, brief)
        except daily_linkedin_author.AgentFieldError:
            allowed = set()
    evidence = cross_post_package.build_evidence(
        post=post_text,
        mode=mode,
        repo=repo,
        commit_shas=shas,
        allowed_numbers=allowed,
        is_public=daily_linkedin_author._check_repo_visibility,
    )
    return cross_post_package.build_package(
        content_id=content_id,
        mode=mode,
        response=response,
        date_event=date_event,
        date_published=now.strftime("%Y-%m-%d"),
        claim_id=claim_id,
        gate_policy="bootstrap",
        gate_version=GATE_VERSION,
        gate_evaluated_at=now,
        evidence=evidence,
        internal_terms=cross_post_package.collect_internal_terms(
            brief, daily_linkedin_author._check_repo_visibility
        ),
        agent_summary=agent_summary,
        agent_failure_reason=agent_failure_reason,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "SPEC.md Milestone M2 — daily LinkedIn auto-publish, bootstrap-gated. "
            "Reads a Collector daily_brief_<date>.json, runs it through the "
            "bootstrap gate, and on pass generates + publishes one LinkedIn post."
        )
    )
    parser.add_argument(
        "--daily-brief-path",
        default=None,
        help="Explicit path to a daily_brief_<date>.json. Defaults to today's "
        "UTC date under $WORKSPACE_ROOT/collector/data/.",
    )
    return parser.parse_args()


def _claim_treatments(units: list, pre_filter_results: list[dict]) -> list[dict]:
    """One claim treatment per unit, from its pre_filter result."""
    results_by_id = {r["claim_id"]: r for r in pre_filter_results}
    claim_treatments = []
    for unit in units:
        pf = results_by_id[unit.unit_id]
        if pf["pre_filter_classification"] == "include":
            treatment = framing.build_claim_treatment(
                claim_id=unit.unit_id,
                pre_filter_classification=pf["pre_filter_classification"],
                pre_filter_reason=pf["reason"],
                framing=_restatement_framing(unit.metadata),
                derivation_kind="restatement",
                source_status_snapshot={
                    "integrity_status": unit.integrity_status,
                    "corroboration_status": unit.corroboration_status,
                },
            )
        else:
            treatment = framing.build_claim_treatment(
                claim_id=unit.unit_id,
                pre_filter_classification=pf["pre_filter_classification"],
                pre_filter_reason=pf["reason"],
            )
        claim_treatments.append(treatment)
    return claim_treatments


def _quiet_day_brief(brief_dir: Path, date: str) -> tuple[dict | None, list, set[str]]:
    """The material of a quiet-day post (ADR-0083): the commits with a stated
    reason of the last QUIET_WINDOW_DAYS briefs, passed through the adapter,
    gate and authoring contexts of a normal day. Returns (brief in the Author's
    format or None, its authoring contexts, every repository name seen)."""
    day = datetime.strptime(date, "%Y-%m-%d").date()
    commits: dict[str, dict] = {}
    contexts_by_repo: dict[str, object] = {}
    files: dict[str, set] = {}
    names: set[str] = set()
    for back in range(QUIET_WINDOW_DAYS):
        expected = (day - timedelta(days=back)).isoformat()
        try:
            brief = json.loads((brief_dir / f"daily_brief_{expected}.json").read_text(encoding="utf-8"))
            if brief["date"] != expected:
                raise ValueError("the brief holds another date")
            units = collector_adapter.adapt_daily_brief(brief)
            treatments = _claim_treatments(units, pre_filter.run_pre_filter(units))
            contexts = build_authoring_contexts(units, treatments)
        except FileNotFoundError:
            continue
        except Exception as error:  # noqa: BLE001 — an unusable older brief gives no material
            print(f"WARNING: quiet-day post skips the brief of {expected}: {type(error).__name__}")
            continue
        names.update(unit.metadata["repo"] for unit in units)
        if len(contexts) < len(units):
            print(f"quiet-day post: {len(units) - len(contexts)} repository record(s) of {expected} did not pass the gate")
        for context in contexts:
            for entry in context.commit_evidence:
                if entry.get("why") and entry["sha"] not in commits:
                    commits[entry["sha"]] = {**entry, "repo": context.repo}
                    contexts_by_repo.setdefault(context.repo, context)
                    files.setdefault(context.repo, set()).update(context.files_touched)
    merged = []
    for repo, context in contexts_by_repo.items():
        evidence = [{k: v for k, v in c.items() if k != "repo"} for c in commits.values() if c["repo"] == repo]
        merged.append(context.model_copy(update={
            "commit_count": len(evidence),
            "files_touched": sorted(files[repo]),
            "commit_messages": [e["subject"] for e in evidence],
            "commit_evidence": evidence,
        }))
    if not merged:
        return None, [], names
    return build_daily_brief_from_authoring_contexts(merged, date=date), merged, names


def _quiet_refusal(post: str, brief: dict, repo_names: set[str]) -> str | None:
    """Why a quiet-day post must not be published, or None. It holds no link,
    and the public-value check of the agent channels applies with every
    repository counted as private."""
    if re.search(r"https?://|\bwww\.", post, re.IGNORECASE):
        return "post holds a link"
    terms = cross_post_package.collect_internal_terms(brief, lambda name: False)
    directories = collector_adapter.GITHUB_REPO_FOR_DIRECTORY
    terms["private_repos"] = sorted(repo_names | {directories.get(name, name) for name in repo_names})
    try:
        cross_post_projection.check_public_values({"post": post, "internal_terms": terms})
    except cross_post_projection.ProjectionError as error:
        return str(error)
    return None


def run() -> RunResult:
    """One scheduled run, resolved to exactly one Outcome. Unexpected
    failures propagate as exceptions; main() turns them into FAILED."""
    args = parse_args()

    state = check_safety_pause_state()
    if state == SafetyPauseState.OPEN:
        print("SAFETY_PAUSE is OPEN — skipping this run, no publish attempted.")
        return RunResult(Outcome.SKIPPED_SAFETY_PAUSE)

    linkedin_client.check_token_preflight()

    daily_brief_path = resolve_daily_brief_path(args.daily_brief_path)
    print(f"daily_brief source: {daily_brief_path}")
    with open(daily_brief_path, "r", encoding="utf-8") as f:
        daily_brief = json.loads(f.read())

    units = collector_adapter.adapt_daily_brief(daily_brief)
    print(f"units built: {len(units)}")

    pre_filter_results = pre_filter.run_pre_filter(units)
    gate_result = pre_filter.check_gate_condition(pre_filter_results)
    print(f"gate_result: {gate_result}")
    for unit in units:
        print(
            f"  {unit.metadata.get('repo', '<missing>')}: "
            f"integrity_status={unit.integrity_status} "
            f"detail={unit.metadata.get('integrity_check_detail', '<missing>')}"
        )

    content_id = build_content_id(daily_brief["date"])

    # Read-before-publish guard: publish_post() has no client-side
    # idempotency key, and write_record()'s own existing-file check only
    # runs after a post is already live. A `pass` record means this
    # content_id already published; a `block` record does not (nothing
    # was posted). An unparseable record raises inside read_record().
    # This check deliberately precedes the gate: an existing successful
    # publication wins over any integrity problem found in today's input.
    existing_record = registry_writer.read_record(content_id)
    if existing_record is not None and existing_record.gate_status == "pass":
        print(
            f"Registry already has a published record for {content_id} — "
            f"skipping, no publish attempted."
        )
        return RunResult(
            Outcome.SKIPPED_ALREADY_PUBLISHED,
            {"content_id": content_id, "url": existing_record.url},
        )

    now = datetime.now(timezone.utc)

    if gate_result["status"] == "gated":
        block = classify_gate_block(units, pre_filter_results)
        if block.outcome is Outcome.FAILED_INTEGRITY:
            # A confirmed integrity violation, not a content judgment: no
            # model call, no publish, and no block PublicationRecord (a
            # block record at this content_id would conflict with a later
            # same-day pass record in write_record()).
            print("Bootstrap gate blocked by an integrity violation — no publish, no Registry record.")
            return block
        record = build_block_record(content_id, pre_filter_results, now)
        path = registry_writer.write_record(record)
        print(f"Bootstrap gate blocked — no publish. Registry record: {path}")
        return RunResult(block.outcome, {**block.diagnostics, "registry_record": path})

    claim_treatments = _claim_treatments(units, pre_filter_results)

    run_id = now.strftime("%Y%m%dT%H%M%S")
    verdict = write_verdict.build_verdict(run_id, gate_result, claim_treatments)
    verdict_path = write_verdict.write_outputs(run_id, verdict)
    print(f"Strategy Layer verdict written: {verdict_path}")

    contexts = build_authoring_contexts(units, claim_treatments)
    daily_brief_shaped = build_daily_brief_from_authoring_contexts(
        contexts, date=daily_brief["date"]
    )
    # A package of this content_id saved by an earlier run whose LinkedIn
    # publication failed holds the text that every channel must carry
    # (SPEC.md requirement 70). A retry reuses that text and makes no model
    # call; a new generation here would give LinkedIn a different text than
    # the stored package.
    try:
        stored_package = _read_stored_package(content_id)
    except Exception as error:  # noqa: BLE001 — any unusable package stops before the model and LinkedIn
        print(f"stored_package_unusable for {content_id} — no model call, no publish attempted.")
        return RunResult(
            Outcome.FAILED,
            {
                "error": "stored_package_unusable",
                "detail": type(error).__name__,
                "publication": "not attempted",
                "content_id": content_id,
            },
        )
    if stored_package is not None and stored_package.get("mode") != daily_brief_shaped["mode"]:
        # The brief of this date changed its mode after the package was saved.
        # Neither text may reach LinkedIn: the channels would carry two texts.
        print(f"Stored package of {content_id} has mode {stored_package.get('mode')!r}, the brief has "
              f"{daily_brief_shaped['mode']!r} — no publish attempted.")
        return RunResult(
            Outcome.FAILED,
            {
                "error": "stored_package_mode_mismatch",
                "publication": "not attempted",
                "content_id": content_id,
                "stored_mode": stored_package.get("mode"),
                "brief_mode": daily_brief_shaped["mode"],
            },
        )
    if stored_package is not None:
        print(f"Stored package found for {content_id} — reusing its text, no model call.")
        response = cross_post_package.response_from_package(stored_package)
    else:
        # ADR-0059 Decision point 6: identity continuity is an input to
        # generation, loaded here (not inside build_prompt/_build_fact_prompt
        # itself) matching this function's own existing convention of
        # assembling every generation input at this one call site before
        # invoking daily_linkedin_author — the same place check_safety_pause_state()
        # and check_token_preflight() are already called explicitly, rather
        # than reached for deeper inside a prompt-building function.
        author_identity_state = identity_state.load_identity_state()
        recent_posts = identity_state.load_recent_posts()
        prompt = daily_linkedin_author.build_prompt(
            daily_brief_shaped, identity_state=author_identity_state, recent_posts=recent_posts
        )
        response = daily_linkedin_author.call_model(prompt)
    # A stored quiet-day package was checked against its own material before it
    # was saved; today's brief does not hold that material.
    quiet = stored_package is not None and stored_package.get("agent_failure_reason") == LINKEDIN_ONLY
    if not quiet:
        daily_linkedin_author.validate_structured_response(
            response, daily_brief_shaped["mode"], daily_brief_shaped
        )

    # Prompt-level automation-only-day guard (ADR-0059 Decision point 7):
    # the model still gets called (unlike [B-069]'s own, still-unbuilt
    # pre-call skip), but honestly reports there is nothing to publish
    # today rather than fabricating a post. No Registry record is written
    # for this outcome — PublicationRecord's gate_status is only
    # `pass`/`block` (a bootstrap/R6 gate outcome), and this is neither;
    # inventing a third value would mean changing that schema. The outcome
    # is reported through the run outcome only; a Registry record type for
    # it is [B-076], not built.
    # The same strict test as validate_structured_response: only a boolean True.
    if response.get("automation_only_day") is True:
        # ADR-0083: the same Author and checks, with the decisions of the last
        # days as material. "Nothing new to tell" is the same answer.
        quiet_brief, quiet_contexts, repo_names = _quiet_day_brief(
            Path(daily_brief_path).parent, daily_brief["date"]
        )
        refusal = "no decision in the window"
        if quiet_brief is not None:
            response = daily_linkedin_author.call_model(daily_linkedin_author.build_prompt(
                quiet_brief, identity_state=author_identity_state, recent_posts=recent_posts, quiet=True
            ))
            daily_linkedin_author.validate_structured_response(response, "fact", quiet_brief)
            if response.get("automation_only_day") is True:
                refusal = "nothing new to tell"
            else:
                refusal = _quiet_refusal(response["post"], quiet_brief, repo_names)
        if refusal is not None:
            print(f"Automation-only day detected (selected_cluster={response.get('selected_cluster')!r}) "
                  f"— no quiet-day post ({refusal}), no publish attempted, no Registry record written.")
            return RunResult(
                Outcome.SKIPPED_AUTOMATION_ONLY,
                {"selected_cluster": response.get("selected_cluster"), "quiet_post": refusal},
            )
        print("Automation-only day — publishing a quiet-day post to LinkedIn only.")
        quiet, daily_brief_shaped, contexts = True, quiet_brief, quiet_contexts

    post_text = response["post"]
    # A stored package holds the text every channel must carry; a fresh fact
    # post gets the public link the model may have left out (ADR-0082).
    if not quiet and stored_package is None and daily_brief_shaped["mode"] == "fact":
        post_text = daily_linkedin_author.with_public_link(post_text, response["selected_cluster"])
        response = {**response, "post": post_text}

    # SPEC.md requirements 58-62 (M10): the internal package is saved before
    # publish_post, so it exists when the LinkedIn publication fails. The
    # agent fields are checked separately from the post (requirement 61);
    # their failure, like a failed package write, never stops the LinkedIn
    # publication (requirements 58 and 62).
    persistence_failures: list[dict] = []
    registry_path = None
    claim_id = None
    claim_id_error: Exception | None = None
    try:
        # A reused package names the claim of the text it holds.
        claim_id = (
            stored_package["claim_id"]
            if stored_package is not None
            else pick_representative_claim_id([ctx.claim_id for ctx in contexts])
        )
    except Exception as error:  # noqa: BLE001 — surfaces below, after publish, as before
        claim_id_error = error

    package_path = None
    package = stored_package
    if stored_package is not None:
        agent_summary = stored_package.get("agent_summary")
        agent_failure_reason = stored_package.get("agent_failure_reason")
        package_path = str(cross_post_package.package_path(content_id, _package_dir()))
    elif quiet:
        # LinkedIn only (ADR-0083): the package stays without agent fields, so
        # the delivery step counts it as not ready and sends nothing.
        agent_summary, agent_failure_reason = None, LINKEDIN_ONLY
    else:
        agent_summary, agent_failure_reason = _check_agent_fields(
            response, daily_brief_shaped, post_text, content_id
        )

    # Before the package is saved, so a found secret is not committed, and
    # before publish_post, the first external write of the material.
    stop = _secret_scan_stop(content_id, post_text, agent_summary)
    if stop is not None:
        return stop

    if stored_package is None:
        try:
            if claim_id_error is not None:
                raise claim_id_error
            package = _build_package(
                content_id, response, daily_brief_shaped, daily_brief["date"], now, claim_id,
                agent_summary, agent_failure_reason, post_text,
            )
            package_path = str(cross_post_package.write_package(package, _package_dir()))
            print(f"Package: {package_path}")
        except cross_post_package.PackageConflictError as error:
            # Another run saved a different text for this material.
            print(f"stored_package_conflict for {content_id} — no publish attempted.")
            return RunResult(
                Outcome.FAILED,
                {
                    "error": "stored_package_conflict",
                    "detail": str(error),
                    "publication": "not attempted",
                    "content_id": content_id,
                },
            )
        except Exception as error:  # noqa: BLE001 — reported, never retried, never stops LinkedIn
            persistence_failures.append(
                {"stage": "package", "error": f"{type(error).__name__}: {error}"}
            )
    agent_report = {
        "agent_ready": agent_summary is not None,
        "agent_not_ready_materials": 0 if agent_summary is not None else 1,
        "agent_not_ready_reason": agent_failure_reason,
        "package": package_path,
        "delivery_refusal": _delivery_refusal(package),
    }
    if quiet:
        agent_report["post_kind"] = "quiet_day"

    try:
        post_url = linkedin_client.publish_post(post_text)
    except Exception as error:  # noqa: BLE001 — the run report keeps what the run already knows
        traceback.print_exc()
        return RunResult(
            Outcome.FAILED,
            {
                "error": f"{type(error).__name__}: {error}",
                "publication": "failed",
                "persistence_failures": persistence_failures,
                "content_id": content_id,
                **agent_report,
            },
        )
    print(f"Published: {post_url}")

    # From here on the post is live. Publication and persistence are
    # separate events: each persistence step is attempted on its own, a
    # failure of one never skips the other, and nothing here retries or
    # publishes again. A failure is reported as FAILED with the URL kept.

    # Persist the real published text so it's available as "the author's
    # real recent published posts" input on a future run (ADR-0059
    # Decision point 6) — identity_state.py's own module docstring
    # explains why this file, not PublicationRecord, is where this
    # lives. Only reached after a real publish succeeded above, so
    # every stored entry is genuinely published, never a draft.
    try:
        identity_state.append_recent_post(post_text)
    except Exception as error:  # noqa: BLE001 — reported, never retried
        persistence_failures.append(
            {"stage": "recent_posts", "error": f"{type(error).__name__}: {error}"}
        )

    try:
        if claim_id_error is not None:
            raise claim_id_error
        record = build_pass_record(content_id, post_url, claim_id, now)
        registry_path = registry_writer.write_record(record)
        print(f"Registry record: {registry_path}")
    except Exception as error:  # noqa: BLE001 — reported, never retried
        persistence_failures.append(
            {"stage": "registry_record", "error": f"{type(error).__name__}: {error}"}
        )

    if persistence_failures:
        return RunResult(
            Outcome.FAILED,
            {
                "publication": "confirmed",
                "url": post_url,
                "persistence": "failed",
                "persistence_failures": persistence_failures,
                "content_id": content_id,
                **agent_report,
            },
        )
    return RunResult(
        Outcome.PUBLISHED,
        {
            "publication": "confirmed",
            "url": post_url,
            "registry_record": registry_path,
            **agent_report,
        },
    )


def _emit_outcome(result: RunResult) -> None:
    """Prints the run's single outcome, and writes it as JSON to
    $RUN_OUTCOME_PATH when set. Best-effort: failing to write the file
    never changes the exit code and never masks the outcome itself."""
    exit_code = EXIT_CODES[result.outcome]
    failed = result.outcome in (Outcome.FAILED_INTEGRITY, Outcome.FAILED)
    print(f"OUTCOME={result.outcome.value} exit_code={exit_code}")
    for key, value in result.diagnostics.items():
        print(f"  {key}: {value}")
    if failed:
        print(RETENTION_NOTE)

    path = os.environ.get(OUTCOME_PATH_ENV)
    if not path:
        return
    payload = {
        "outcome": result.outcome.value,
        "exit_code": exit_code,
        "diagnostics": result.diagnostics,
    }
    if failed:
        payload["retention_note"] = RETENTION_NOTE
    try:
        Path(path).write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    except OSError as error:
        print(f"WARNING: could not write outcome file {path}: {error}")


def main() -> int:
    try:
        result = run()
    except Exception as error:  # noqa: BLE001 — every unexpected failure is FAILED
        traceback.print_exc()
        result = RunResult(
            Outcome.FAILED, {"error": f"{type(error).__name__}: {error}"}
        )
    _emit_outcome(result)
    return EXIT_CODES[result.outcome]


if __name__ == "__main__":
    sys.exit(main())
