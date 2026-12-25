import json

import pytest

from cross_post import projection as proj
from cross_post.testsupport import FACT_RESPONSE, SUMMARY, make_config, make_package


def _projection():
    return proj.build_projection(make_package(), make_config())


def test_R_12_projection_has_exactly_the_whitelisted_fields():
    projection = _projection()
    assert tuple(projection) == proj.WHITELIST
    assert projection["title"] == FACT_RESPONSE["title"]
    assert projection["canonical_url"] == (
        "https://example.github.io/knowledge/materials/linkedin-2026-12-18.html"
    )
    assert projection["canonical_url"] in projection["cite_as"]
    assert projection["license"] == "CC BY 4.0"


def test_R_12_internal_fields_never_enter_the_projection():
    package = make_package()
    package["commit_text"] = "SECRET-COMMIT-TEXT"
    package["file_names"] = ["private-repo/notes.md"]
    text = json.dumps(_projection())
    for internal in ("reasoning", "supporting_facts", "selected_cluster", "SECRET-COMMIT-TEXT",
                     "private-repo", "claim_id", "gate_policy"):
        assert internal not in text
    projection = proj.build_projection(package, make_config())
    assert tuple(projection) == proj.WHITELIST


def test_R_12_a_package_that_is_not_agent_ready_is_not_projected():
    with pytest.raises(proj.ProjectionError):
        proj.build_projection(make_package(summary=None, failure="title_too_long"), make_config())


def test_R_12_evidence_outside_the_rule_is_refused():
    with pytest.raises(proj.ProjectionError):
        proj.build_projection(
            make_package(evidence={"commits": ["https://example.com/x"], "numbers": []}), make_config()
        )
    with pytest.raises(proj.ProjectionError):
        proj.build_projection(make_package(evidence={"commits": [], "numbers": ["77"]}), make_config())


def test_R_12_public_config_has_no_empty_value():
    with pytest.raises(proj.ProjectionError):
        proj.PublicConfig(author=" ", license="CC BY 4.0", license_url="u", pages_base_url="b",
                          ai_disclosure="d")


def test_R_12_secret_scan_stops_on_a_hit_in_any_artifact_and_never_returns_the_secret():
    secret = "gh" + "p_" + "C" * 36
    artifacts = {"markdown": "clean text", "json": f'{{"post": "token {secret}"}}', "devto_body": "clean"}
    with pytest.raises(proj.SecretFoundError) as caught:
        proj.assert_no_secrets(artifacts)
    assert caught.value.findings == [{"artifact": "json", "pattern_id": "github-token", "count": 1}]
    assert secret not in str(caught.value) and secret not in json.dumps(caught.value.findings)


def test_R_12_secret_scan_passes_clean_artifacts():
    proj.assert_no_secrets({"markdown": "ordinary text", "json": "{}", "devto_body": "ok"})


def test_R_12_a_local_filesystem_path_in_the_post_is_a_hit():
    local_path = "/Us" + "ers/someone/Dev/private/notes.md"  # split so the pre-push scan stays clean
    with pytest.raises(proj.SecretFoundError):
        proj.assert_no_secrets({"markdown": f"see {local_path}"})


def test_R_12_a_scan_that_cannot_run_is_an_error_not_a_pass(tmp_path):
    from habr_draft import secret_scan

    with pytest.raises(secret_scan.SecretScanError):
        secret_scan.load_patterns(tmp_path / "missing.toml")


def _projection_error(**overrides):
    response = dict(FACT_RESPONSE, **overrides.pop("response", {}))
    summary = dict(SUMMARY, **overrides.pop("summary", {}))
    package = make_package(response=response, summary=summary, evidence={"commits": [], "numbers": []},
                           **overrides)
    with pytest.raises(proj.ProjectionError) as caught:
        proj.build_projection(package, make_config())
    return str(caught.value)


def test_R_12_a_private_repository_name_in_any_text_field_refuses_the_projection():
    for field, where in (("post", "response"), ("claim", "summary"), ("limits", "summary"),
                         ("title", "summary"), ("question", "summary")):
        message = _projection_error(**{where: {field: "I changed Secret-Private-Repo today."}})
        assert message == f"{field} holds a private repository name"
        assert "Secret-Private" not in message


def test_R_12_a_verbatim_commit_text_refuses_the_projection():
    message = _projection_error(summary={"claim": "I did fix(auth):   rotate PROD token last night."})
    assert message == "claim holds a verbatim commit text"


def test_R_12_a_file_name_of_the_source_refuses_the_projection():
    message = _projection_error(response={"post": "I edited infra/prod.env and then slept."})
    assert message == "post holds a file name of the source material"


def test_R_12_values_that_merely_resemble_internal_terms_pass():
    package = make_package(
        response=dict(FACT_RESPONSE, post="I fixed the retry guard in 3 days. A private repository stays private."),
    )
    assert proj.build_projection(package, make_config())["post"].startswith("I fixed")


def test_R_12_a_package_without_internal_terms_is_not_projected():
    package = make_package()
    del package["internal_terms"]
    with pytest.raises(proj.ProjectionError):
        proj.build_projection(package, make_config())


def test_R_12_every_published_artifact_is_scanned_including_the_devto_body(monkeypatch):
    from cross_post import render

    projection = proj.build_projection(make_package(), make_config())
    rendered = render.render_material(projection)
    scanned = {}
    monkeypatch.setattr(proj, "assert_no_secrets", lambda artifacts, patterns=None: scanned.update(artifacts))
    proj.scan_material(rendered)
    assert scanned == {"markdown": rendered.markdown, "json": rendered.json_text,
                       "devto_body": rendered.body_markdown}
    secret = "gh" + "p_" + "D" * 36
    leaky = render.RenderedMaterial("clean", "clean", f"body {secret}")
    monkeypatch.undo()
    with pytest.raises(proj.SecretFoundError) as caught:
        proj.scan_material(leaky)
    assert caught.value.findings == [{"artifact": "devto_body", "pattern_id": "github-token", "count": 1}]


_SHORT_TERMS = {"private_repos": [], "commit_texts": ["bump deps", "wip", "fix: ci"],
                "file_names": ["a.py", ".env", "src/x.js", "run"]}


@pytest.mark.parametrize("text,kind", [
    ("I edited a.py today.", "a file name of the source material"),
    ("I rotated .env today.", "a file name of the source material"),
    ("I wrote: bump deps.", "a verbatim commit text"),
    ("The subject was fix: ci", "a verbatim commit text"),
    ("I will run it.", "a file name of the source material"),
    ("This is wip.", "a verbatim commit text"),
])
def test_R_12_a_short_file_name_or_commit_text_refuses_the_projection(text, kind):
    message = _projection_error(internal_terms=_SHORT_TERMS, response={"post": text})
    assert message == f"post holds {kind}"


def test_R_12_a_short_term_inside_ordinary_prose_passes():
    text = "I start the data.py job. A wipe of the cache and a bump of dependencies."
    terms = dict(_SHORT_TERMS, file_names=["a.py", ".env", "src/x.js"])
    package = make_package(response=dict(FACT_RESPONSE, post=text), internal_terms=terms,
                           evidence={"commits": [], "numbers": []})
    assert proj.build_projection(package, make_config())["post"] == text


def test_R_12_a_number_with_a_sign_is_not_the_unsigned_number():
    package = make_package(response=dict(FACT_RESPONSE, post="The balance went to -1 today."),
                           evidence={"commits": [], "numbers": ["1"]})
    with pytest.raises(proj.ProjectionError, match="number that is not in the post"):
        proj.build_projection(package, make_config())
