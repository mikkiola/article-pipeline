import json
from pathlib import Path

import pytest

from cross_post import projection as proj
from cross_post import render
from cross_post.testsupport import FACT_RESPONSE, make_config, make_package


def _rendered():
    projection = proj.build_projection(make_package(), make_config())
    return projection, render.render_material(projection)


def test_R_13_markdown_and_devto_body_carry_the_post_text_unchanged():
    projection, rendered = _rendered()
    assert render.extract_post_text(rendered.markdown) == FACT_RESPONSE["post"]
    assert render.extract_post_text(rendered.body_markdown) == FACT_RESPONSE["post"]
    assert projection["canonical_url"].endswith(f"materials/{projection['content_id']}.html")


def test_R_13_only_the_allowed_blocks_surround_the_post():
    _, rendered = _rendered()
    body = rendered.body_markdown
    outside = body.replace(FACT_RESPONSE["post"], "<POST>")
    headings = [line for line in outside.splitlines() if line.startswith("## ")]
    assert headings == ["## Claim", "## Limits", "## Evidence", "## Cite as"]
    assert outside.startswith("Date: 2026-12-18\n\n<POST>\n")
    assert "AI assistance" in outside and "License: CC BY 4.0." in outside


def test_R_13_a_post_that_collides_with_the_structure_is_refused():
    projection, _ = _rendered()
    for bad in ("one\n## Claim\ntwo", "---\nfront matter lookalike"):
        with pytest.raises(render.RenderError):
            render.render_material(dict(projection, post=bad))


def test_R_21_front_matter_holds_the_required_keys():
    projection, rendered = _rendered()
    front = rendered.markdown.split("---\n")[1]
    keys = [line.split(":", 1)[0] for line in front.splitlines()]
    assert keys == ["author", "date", "title", "content_id", "license", "canonical_url"]
    assert json.dumps(projection["canonical_url"]) in front
    assert rendered.markdown.endswith(rendered.body_markdown)


def test_R_21_json_is_the_serialization_of_the_projection():
    projection, rendered = _rendered()
    assert json.loads(rendered.json_text) == projection


def test_R_21_evidence_and_cite_as_are_blocks_inside_the_markdown():
    projection, rendered = _rendered()
    assert projection["evidence"]["commits"][0] in rendered.markdown
    assert projection["cite_as"] in rendered.markdown


def test_R_21_the_package_has_one_renderer_and_no_html_generator():
    source = {p.name: p.read_text(encoding="utf-8")
              for p in Path(render.__file__).parent.glob("*.py") if not p.name.startswith("test")}
    assert [n for n, text in source.items() if "def render_material" in text] == ["render.py"]
    for name, text in source.items():
        assert "<html" not in text.lower() and "<!doctype" not in text.lower(), name
