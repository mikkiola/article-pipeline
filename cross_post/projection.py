"""Public projection and secret gate (SPEC.md requirements 69 and 70, R-12).

`build_projection` copies the whitelisted fields from the internal package
and nothing else: a package field outside the whitelist (`reasoning`,
`supporting_facts`, `selected_cluster`, commit texts, ...) cannot reach it,
because the projection is built by naming each whitelisted field, never by
copying the package and deleting from it.

`assert_no_secrets` runs the existing secret scanner (U-05:
`habr_draft/secret_scan.py`, used as a library; it activates nothing of the
Habr package) over every artifact of a material. One hit stops all external
writes of the material. The scanner finds credential patterns only; other
private data is excluded by the whitelist construction.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from habr_draft import secret_scan  # noqa: E402

WHITELIST = (
    "content_id", "title", "date_event", "date_published", "mode", "post",
    "question", "claim", "claim_status", "limits", "evidence", "author",
    "license", "cite_as", "canonical_url", "ai_disclosure",
)

_COMMIT_LINK_RE = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/commit/[0-9a-f]{7,40}$")
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")


class ProjectionError(ValueError):
    """The package cannot be projected (not agent-ready, or evidence outside the rule)."""


class SecretFoundError(RuntimeError):
    """The scanner hit an artifact. Carries only artifact names, pattern ids and counts."""

    def __init__(self, findings: list[dict]):
        super().__init__("secret scan hit; all external writes of this material stop")
        self.findings = findings


@dataclass(frozen=True)
class PublicConfig:
    """Public identity and locations. Supplied by the caller (the delivery
    step reads them from the runtime's configuration); none has a default,
    so no placeholder can reach a public file."""

    author: str
    license: str
    license_url: str
    pages_base_url: str
    ai_disclosure: str

    def __post_init__(self):
        for name in ("author", "license", "license_url", "pages_base_url", "ai_disclosure"):
            if not getattr(self, name).strip():
                raise ProjectionError(f"PublicConfig.{name} is empty")


def material_page_path(content_id: str) -> str:
    """Path of the material's page inside the public repository, as served by Pages."""
    return f"materials/{content_id}.html"


def canonical_url(config: PublicConfig, content_id: str) -> str:
    return f"{config.pages_base_url.rstrip('/')}/{material_page_path(content_id)}"


def _checked_evidence(package: dict) -> dict:
    evidence = package["evidence"]
    commits = evidence.get("commits", [])
    numbers = evidence.get("numbers", [])
    if any(not _COMMIT_LINK_RE.match(link) for link in commits):
        raise ProjectionError("evidence holds a link that is not a commit link")
    post_numbers = set(_NUMBER_RE.findall(package["post"]))
    if any(n not in post_numbers for n in numbers):
        raise ProjectionError("evidence holds a number that is not in the post")
    return {"commits": list(commits), "numbers": list(numbers)}


def build_projection(package: dict, config: PublicConfig) -> dict:
    if not package.get("agent_ready"):
        raise ProjectionError("package is not agent_ready; it is not projected")
    summary = package["agent_summary"]
    content_id = package["content_id"]
    url = canonical_url(config, content_id)
    title = summary["title"]
    projection = {
        "content_id": content_id,
        "title": title,
        "date_event": package["date_event"],
        "date_published": package["date_published"],
        "mode": package["mode"],
        "post": package["post"],
        "question": summary["question"],
        "claim": summary["claim"],
        "claim_status": summary["claim_status"],
        "limits": summary["limits"],
        "evidence": _checked_evidence(package),
        "author": config.author,
        "license": config.license,
        "cite_as": (
            f'{config.author}. "{title}" ({content_id}), published '
            f'{package["date_published"]}. {url}. License: {config.license} '
            f"({config.license_url})."
        ),
        "canonical_url": url,
        "ai_disclosure": config.ai_disclosure,
    }
    assert tuple(projection) == WHITELIST, "projection keys must equal the whitelist"
    return projection


def assert_no_secrets(artifacts: dict[str, str], patterns=None) -> None:
    """Scans every artifact; raises SecretFoundError on any hit. A scan that
    cannot run raises secret_scan.SecretScanError, which also stops the writes."""
    patterns = patterns if patterns is not None else secret_scan.load_patterns()
    findings = []
    for name, text in artifacts.items():
        for hit in secret_scan.scan(text, patterns):
            findings.append({"artifact": name, **hit})
    if findings:
        raise SecretFoundError(findings)
