"""Internal package of one daily material (SPEC.md requirements 58 and 59, R-01/R-02).

The package is the full private data set of a material. It is written to the
Registry store before `publish_post` runs, so it exists even when the
LinkedIn publication fails. Public representations derive from it through
`cross_post/projection.py`; nothing here is public.

Layout: `<registry store>/packages/<content_id>.json`, where the registry
store is the parent of the Registry record directory (`REGISTRY_OUTPUT_DIR`,
or `publication_registry/output`).
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

PACKAGE_DIR_NAME = "packages"
SCHEMA_VERSION = 1
GITHUB_OWNER = "mikkiola"
# A number as written, sign and leading dot kept. The same pattern as the agent
# field check of the Author (a test compares the two).
NUMBER_RE = re.compile(r"(?<![\w.,])[-+]?(?:\d+(?:[.,]\d+)*|\.\d+)")

# Compared with the Registry writer's rule: a retry regenerates these two
# timestamps for the same event, so they do not count as different content.
_COMPARISON_EXCLUDED_FIELDS = ("date_published", "gate_evaluated_at")

_PLACEHOLDERS = {"", "tbd", "todo", "n/a", "na", "none", "null", "unknown", "placeholder"}

_OPTIONAL_FIELDS = ("agent_summary", "agent_failure_reason")
_FACT_FIELDS = ("selected_cluster", "supporting_facts", "reasoning")
_IDEA_FALLBACK_FIELDS = ("fact_or_product", "emergent_property", "evidence_to_collect")


class PackageError(RuntimeError):
    """The package cannot be built from the inputs (a missing or placeholder field)."""


class PackageConflictError(RuntimeError):
    """A package for this content_id exists with different content. Never overwritten."""


def package_dir(output_dir: str | None = None) -> Path:
    """`packages/` beside the Registry record directory: the runtime workflow
    sets REGISTRY_OUTPUT_DIR to `<store>/output` and commits
    `<store>/packages/`."""
    base = output_dir or os.environ.get("REGISTRY_OUTPUT_DIR") or str(
        Path(__file__).resolve().parent.parent / "publication_registry" / "output"
    )
    return Path(base).parent / PACKAGE_DIR_NAME


def package_path(content_id: str, directory: Path | None = None) -> Path:
    return (directory or package_dir()) / f"{content_id}.json"


def is_placeholder(value) -> bool:
    """A missing value, an empty string or a stand-in word such as "TBD"."""
    return value is None or (isinstance(value, str) and value.strip().lower() in _PLACEHOLDERS)


def _has_placeholder(value) -> bool:
    """is_placeholder, applied to every string and list item inside a value."""
    if isinstance(value, dict):
        return not value or any(_has_placeholder(v) for v in value.values())
    if isinstance(value, list):
        return not value or any(_has_placeholder(v) for v in value)
    return is_placeholder(value)


def collect_internal_terms(brief: dict, is_public) -> dict:
    """The internal data of the source material that no public text may
    contain (SPEC.md requirement 69): names of repositories that the live
    visibility check does not confirm as public (a failed check counts as
    not public), every commit text, and every file name. The package keeps
    it so that the projection can check the public values."""
    private_repos: list[str] = []
    commit_texts: list[str] = []
    file_names: list[str] = []
    for entry in brief.get("per_repo", []):
        name = entry.get("name")
        if name and not is_public(name):
            private_repos.append(name)
        commit_texts.extend(entry.get("commit_messages", []))
        for evidence in entry.get("commit_evidence", []):
            commit_texts.extend(t for t in (evidence.get("why"), evidence.get("effect")) if t)
        for path in entry.get("files_touched", []):
            file_names.extend({path, path.rsplit("/", 1)[-1]})
    return {
        "private_repos": sorted(set(private_repos)),
        "commit_texts": sorted(set(commit_texts)),
        "file_names": sorted(set(file_names)),
    }


def build_evidence(
    *,
    post: str,
    mode: str,
    repo: str | None,
    commit_shas: list[str],
    allowed_numbers: set[str],
    is_public,
) -> dict:
    """`evidence` of the package: links to commits of a public repository and
    numbers that are both in the post and in the selected cluster's facts.
    idea_fallback has no facts to cite, so its evidence is empty (C-06).
    `is_public(repo) -> bool` is the live repository-visibility check."""
    if mode != "fact" or not repo or not commit_shas or not is_public(repo):
        links: list[str] = []
    else:
        links = [f"https://github.com/{GITHUB_OWNER}/{repo}/commit/{sha}" for sha in commit_shas]
    numbers = (
        sorted(set(NUMBER_RE.findall(post)) & allowed_numbers)
        if mode == "fact"
        else []
    )
    return {"commits": links, "numbers": numbers}


def build_package(
    *,
    content_id: str,
    mode: str,
    response: dict,
    date_event: str,
    date_published: str,
    claim_id: str,
    gate_policy: str,
    gate_version: str,
    gate_evaluated_at: datetime,
    evidence: dict,
    internal_terms: dict,
    agent_summary: dict | None,
    agent_failure_reason: str | None,
) -> dict:
    """Builds the package or raises PackageError. No field holds a placeholder,
    nested values included."""
    if mode not in ("fact", "idea_fallback"):
        raise PackageError(f"unknown mode {mode!r}")
    if (agent_summary is None) == (agent_failure_reason is None):
        raise PackageError("exactly one of agent_summary and agent_failure_reason is set")
    package = {
        "schema_version": SCHEMA_VERSION,
        "content_id": content_id,
        "mode": mode,
        "date_event": date_event,
        "date_published": date_published,
        "origin": "known",
        "agent_ready": agent_summary is not None,
        "agent_summary": agent_summary,
        "agent_failure_reason": agent_failure_reason,
        "post": response.get("post"),
        "evidence": evidence,
        "internal_terms": internal_terms,
        "claim_id": claim_id,
        "gate_policy": gate_policy,
        "gate_version": gate_version,
        "gate_evaluated_at": gate_evaluated_at.isoformat(),
    }
    mode_fields = _FACT_FIELDS if mode == "fact" else _IDEA_FALLBACK_FIELDS
    for field in mode_fields:
        package[field] = response.get(field)

    for field, value in package.items():
        if field in _OPTIONAL_FIELDS or field in ("evidence", "internal_terms"):
            continue
        if _has_placeholder(value):
            raise PackageError(f"package field {field!r} is missing or a placeholder")
    for field in (*mode_fields, "evidence", "internal_terms"):
        if field not in package:
            raise PackageError(f"package field {field!r} is missing")
    if package["agent_ready"]:
        for key, value in package["agent_summary"].items():
            if is_placeholder(value):
                raise PackageError(f"agent_summary field {key!r} is a placeholder")
    elif is_placeholder(package["agent_failure_reason"]):
        raise PackageError("agent_failure_reason is a placeholder")
    return package


def response_from_package(package: dict) -> dict:
    """Rebuilds the Author response of a stored package, so a retry after a
    failed LinkedIn publication reuses the stored text and makes no model
    call (SPEC.md requirement 70: the channels carry one text). Raises
    PackageError when the package lacks what the response or the Registry
    record of the retry needs."""
    mode = package.get("mode")
    if mode not in ("fact", "idea_fallback"):
        raise PackageError(f"stored package has unknown mode {mode!r}")
    summary = package.get("agent_summary")
    if summary is not None and not isinstance(summary, dict):
        raise PackageError("stored package holds an agent_summary that is not an object")
    claim_id = package.get("claim_id")
    if not isinstance(claim_id, str) or is_placeholder(claim_id):
        raise PackageError("stored package holds no claim_id")
    fields = _FACT_FIELDS if mode == "fact" else _IDEA_FALLBACK_FIELDS
    response = {"post": package.get("post")}
    for field in fields:
        response[field] = package.get(field)
    if mode == "fact":
        response["automation_only_day"] = False
    if any(is_placeholder(v) for v in response.values() if not isinstance(v, (bool, list, dict))):
        raise PackageError("stored package holds a missing or placeholder value")
    return response


def _serialize(package: dict) -> str:
    return json.dumps(package, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def _comparable(package: dict) -> dict:
    return {k: v for k, v in package.items() if k not in _COMPARISON_EXCLUDED_FIELDS}


def read_package(content_id: str, directory: Path | None = None) -> dict | None:
    """The stored package, or None only when there is no such file. A file
    that cannot be read or is not a JSON object raises: an existing package
    is never taken for an absent one."""
    path = package_path(content_id, directory)
    try:
        package = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise PackageConflictError(f"{path} exists but is not valid JSON; not overwritten") from error
    if not isinstance(package, dict):
        raise PackageConflictError(f"{path} exists but is not a JSON object; not overwritten")
    return package


def write_package(package: dict, directory: Path | None = None) -> Path:
    """Atomic, never-overwriting write. A temporary file in the same
    directory is hard-linked to the target name, so a concurrent writer
    cannot be overwritten. An existing package with the same content (apart
    from the two retry timestamps) is a success; different content raises
    PackageConflictError."""
    target = package_path(package["content_id"], directory)
    target.parent.mkdir(parents=True, exist_ok=True)

    def _reconcile() -> Path:
        try:
            existing = read_package(package["content_id"], directory)
        except OSError as error:
            raise PackageConflictError(f"{target} exists and cannot be read; not overwritten") from error
        if existing is not None and _comparable(existing) == _comparable(package):
            return target
        raise PackageConflictError(
            f"{target} already exists with different content; not overwritten"
        )

    if target.exists():
        return _reconcile()
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".package-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(_serialize(package))
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(tmp_name, target)
        except FileExistsError:
            return _reconcile()
    finally:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
    return target
