"""One renderer for every representation of a material (SPEC.md requirement 78, R-21).

`render_material` is the only function that turns a public projection into
text: the Markdown file (YAML front matter, Claim, Limits, Evidence and Cite
as blocks), the JSON serialization of the projection, and the DEV article
body (the same Markdown without the front matter). GitHub Pages builds its
HTML from the Markdown file; this module has no HTML generator and no store.

Text equality (R-13): between the date line and the `## Claim` block the
Markdown holds the post text unchanged. `extract_post_text` reads it back so
a caller can check the equality before it publishes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

_CLAIM_MARKER = "\n## Claim\n"
_DATE_PREFIX = "Date: "


class RenderError(ValueError):
    """The projection cannot be rendered without breaking the post text."""


@dataclass(frozen=True)
class RenderedMaterial:
    markdown: str
    json_text: str
    body_markdown: str


def _scalar(value: str) -> str:
    # A JSON string is a valid YAML double-quoted scalar.
    return json.dumps(value, ensure_ascii=False)


def _front_matter(projection: dict) -> str:
    return "\n".join([
        "---",
        f"author: {_scalar(projection['author'])}",
        f"date: {_scalar(projection['date_published'])}",
        f"title: {_scalar(projection['title'])}",
        f"content_id: {_scalar(projection['content_id'])}",
        f"license: {_scalar(projection['license'])}",
        f"canonical_url: {_scalar(projection['canonical_url'])}",
        "---",
        "",
    ])


def _evidence_block(evidence: dict) -> str:
    lines = [f"- Commit: {link}" for link in evidence["commits"]]
    if evidence["numbers"]:
        lines.append("- Numbers in the post: " + ", ".join(evidence["numbers"]))
    return "\n".join(lines) if lines else "- No public commit links for this material."


def render_material(projection: dict) -> RenderedMaterial:
    post = projection["post"]
    if _CLAIM_MARKER in "\n" + post + "\n" or post.startswith("---"):
        raise RenderError("post text collides with a structural marker of the rendering")
    body = (
        f"{_DATE_PREFIX}{projection['date_published']}\n\n"
        f"{post}\n"
        f"{_CLAIM_MARKER}"
        f"{projection['claim']} (status: {projection['claim_status']})\n\n"
        f"## Limits\n{projection['limits']}\n\n"
        f"## Evidence\n{_evidence_block(projection['evidence'])}\n\n"
        f"## Cite as\n{projection['cite_as']}\n\n"
        f"---\n{projection['ai_disclosure']}\n\n"
        f"License: {projection['license']}.\n"
    )
    return RenderedMaterial(
        markdown=_front_matter(projection) + "\n" + body,
        json_text=json.dumps(projection, indent=2, ensure_ascii=False) + "\n",
        body_markdown=body,
    )


def extract_post_text(markdown: str) -> str:
    """The post text of a rendered Markdown file or DEV body (R-13 check)."""
    start = markdown.index(_DATE_PREFIX)
    after_date = markdown.index("\n\n", start) + 2
    end = markdown.index(_CLAIM_MARKER, after_date)
    return markdown[after_date:end][:-1]  # drop the newline that ends the post line
