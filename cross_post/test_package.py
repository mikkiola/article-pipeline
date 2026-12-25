import json

import pytest

from cross_post import package as pkg
from cross_post.testsupport import (
    CONTENT_ID, FACT_RESPONSE, IDEA_RESPONSE, NOW, SUMMARY, make_package,
)


def test_R_01_package_is_written_atomically_without_leftover_temp_files(tmp_path):
    path = pkg.write_package(make_package(), tmp_path / "packages")
    assert path.name == f"{CONTENT_ID}.json"
    assert json.loads(path.read_text(encoding="utf-8"))["content_id"] == CONTENT_ID
    assert [p.name for p in path.parent.iterdir()] == [path.name]


def test_R_01_same_content_is_idempotent_and_different_content_is_never_overwritten(tmp_path):
    directory = tmp_path / "packages"
    path = pkg.write_package(make_package(), directory)
    before = path.read_text(encoding="utf-8")
    assert pkg.write_package(make_package(), directory) == path
    changed = dict(FACT_RESPONSE, post="A different post text.")
    with pytest.raises(pkg.PackageConflictError):
        pkg.write_package(make_package(response=changed), directory)
    assert path.read_text(encoding="utf-8") == before
    assert [p.name for p in directory.iterdir()] == [path.name]


def test_R_01_retry_timestamps_do_not_count_as_different_content(tmp_path):
    directory = tmp_path / "packages"
    first = make_package()
    second = dict(first, gate_evaluated_at="2026-12-18T09:00:00+00:00", date_published="2026-12-19")
    path = pkg.write_package(first, directory)
    assert pkg.write_package(second, directory) == path


def test_R_02_fact_package_holds_the_listed_fields_and_no_placeholder():
    package = make_package()
    for field in (
        "mode", "date_event", "date_published", "origin", "agent_ready",
        "selected_cluster", "supporting_facts", "reasoning",
    ):
        assert package[field] not in (None, "", [], {})
    assert package["origin"] == "known"
    assert package["date_event"] == "2026-12-18" and package["date_published"] == "2026-12-19"
    assert package["agent_ready"] is True and package["agent_summary"] == SUMMARY
    for field in ("claim_id", "gate_policy", "gate_version", "gate_evaluated_at"):
        assert package[field]
    assert package["gate_evaluated_at"] == NOW.isoformat()


def test_R_02_idea_fallback_package_holds_its_own_mode_fields():
    package = make_package(response=IDEA_RESPONSE, mode="idea_fallback",
                           summary={k: IDEA_RESPONSE[k] for k in SUMMARY},
                           evidence={"commits": [], "numbers": []})
    for field in ("fact_or_product", "emergent_property", "evidence_to_collect"):
        assert package[field]
    assert "selected_cluster" not in package and "supporting_facts" not in package


@pytest.mark.parametrize("field", ["selected_cluster", "supporting_facts", "post", "reasoning"])
def test_R_02_missing_or_placeholder_field_is_rejected(field):
    for bad in (None, "", "TBD", "N/A"):
        with pytest.raises(pkg.PackageError):
            make_package(response=dict(FACT_RESPONSE, **{field: bad}))


def test_R_02_idea_fallback_missing_field_is_rejected():
    with pytest.raises(pkg.PackageError):
        make_package(response=dict(IDEA_RESPONSE, emergent_property="unknown"), mode="idea_fallback",
                     summary={k: IDEA_RESPONSE[k] for k in SUMMARY})


def test_R_05_failed_agent_fields_give_null_summary_and_not_ready():
    package = make_package(summary=None, failure="title_too_long")
    assert package["agent_summary"] is None
    assert package["agent_ready"] is False
    assert package["agent_failure_reason"] == "title_too_long"


def test_R_02_evidence_has_commit_links_only_for_a_public_repository():
    kwargs = dict(post="I did 3 things.", mode="fact", repo="r", commit_shas=["abc1234"],
                  allowed_numbers={"3", "9"})
    public = pkg.build_evidence(is_public=lambda repo: True, **kwargs)
    private = pkg.build_evidence(is_public=lambda repo: False, **kwargs)
    assert public == {"commits": ["https://github.com/mikkiola/r/commit/abc1234"], "numbers": ["3"]}
    assert private == {"commits": [], "numbers": ["3"]}
    idea = pkg.build_evidence(is_public=lambda repo: True, **dict(kwargs, mode="idea_fallback"))
    assert idea == {"commits": [], "numbers": []}


def test_R_01_a_failure_while_writing_leaves_no_package_and_no_temp_file(tmp_path, monkeypatch):
    directory = tmp_path / "packages"

    def boom(fd):
        raise OSError("disk full")

    monkeypatch.setattr(pkg.os, "fsync", boom)
    with pytest.raises(OSError):
        pkg.write_package(make_package(), directory)
    assert list(directory.iterdir()) == []


def test_R_01_a_concurrent_writer_that_wins_the_name_is_not_overwritten(tmp_path, monkeypatch):
    directory = tmp_path / "packages"
    other = make_package(response=dict(FACT_RESPONSE, post="Other text."))
    real_link = pkg.os.link

    def link_after_other_writer(src, dst):
        monkeypatch.setattr(pkg.os, "link", real_link)
        pkg.write_package(other, directory)  # the other writer takes the name first
        return real_link(src, dst)

    monkeypatch.setattr(pkg.os, "link", link_after_other_writer)
    with pytest.raises(pkg.PackageConflictError):
        pkg.write_package(make_package(), directory)
    assert pkg.read_package(CONTENT_ID, directory)["post"] == "Other text."


def test_R_02_a_nested_placeholder_is_rejected():
    reasoning = dict(FACT_RESPONSE["reasoning"], tension="TBD")
    with pytest.raises(pkg.PackageError):
        make_package(response=dict(FACT_RESPONSE, reasoning=reasoning))


def test_R_02_internal_terms_hold_private_repos_commit_texts_and_file_names():
    brief = {"per_repo": [
        {"name": "pub", "commit_messages": ["feat: public change"], "files_touched": ["docs/a.md"]},
        {"name": "priv", "commit_messages": ["fix: private change"],
         "commit_evidence": [{"sha": "a", "why": "because secret", "effect": None}],
         "files_touched": ["src/x/y.py"]},
    ]}
    terms = pkg.collect_internal_terms(brief, lambda name: name == "pub")
    assert terms["private_repos"] == ["priv"]
    assert "because secret" in terms["commit_texts"] and "feat: public change" in terms["commit_texts"]
    assert {"src/x/y.py", "y.py", "docs/a.md", "a.md"} <= set(terms["file_names"])


def test_R_13_a_stored_package_gives_back_the_response_of_its_run():
    response = pkg.response_from_package(make_package())
    assert response["post"] == FACT_RESPONSE["post"] and response["automation_only_day"] is False
    assert response["selected_cluster"] == "article-pipeline"
    with pytest.raises(pkg.PackageError):
        pkg.response_from_package(dict(make_package(), post=""))


def test_R_02_evidence_keeps_the_sign_of_a_number():
    evidence = pkg.build_evidence(post="The balance went to -1 and .5 today.", mode="fact", repo=None,
                                  commit_shas=[], allowed_numbers={"1", "5"}, is_public=lambda repo: True)
    assert evidence["numbers"] == []
