"""Tests of the quiet-day post (ADR-0083)."""
import json

import pytest

import quiet_day_post
from daily_linkedin_author import AuthorLLMError


def _commit(sha, why="because it failed", repo="radar", subject="stop the re-check"):
    return {"repo": repo, "sha": sha, "subject": subject, "why": why, "effect": None}


def _write_brief(tmp_path, date, commits):
    (tmp_path / f"daily_brief_{date}.json").write_text(
        json.dumps({"date": date, "commit_messages": commits}), encoding="utf-8"
    )


_DECISIONS = [{"id": "decision_01", "sha": "s1", "change": "c", "why": "w", "effect": None}]
_NAMES = {"radar", "brain", "article-pipeline"}


def _response(post="Something runs every day and nobody reads it.", **over):
    return {"no_new_thought": False, "source_decision": "decision_01", "post": post, **over}


def _all(brief):
    """A gate that passes every repository of the brief."""
    return {entry["repo"] for entry in brief.get("commit_messages", [])}


def test_load_decisions_reads_the_day_and_the_four_days_before(tmp_path):
    for day, sha in ((29, "a"), (25, "b"), (24, "c")):
        _write_brief(tmp_path, f"2026-12-{day}", [_commit(sha, why=f"reason {day}")])

    decisions, _, _ = quiet_day_post.load_decisions(tmp_path, "2026-12-29", _all)

    assert [d["why"] for d in decisions] == ["reason 29", "reason 25"]


def test_load_decisions_leaves_out_commits_without_a_reason_and_repeats(tmp_path):
    _write_brief(tmp_path, "2026-12-29", [_commit("auto", why=None, repo="radar-vault"), _commit("a")])
    _write_brief(tmp_path, "2026-12-28", [_commit("a")])

    decisions, names, _ = quiet_day_post.load_decisions(tmp_path, "2026-12-29", _all)

    assert [d["id"] for d in decisions] == ["decision_01"]
    assert names == {"radar", "radar-vault"}


def test_load_decisions_skips_a_brief_it_cannot_read(tmp_path):
    (tmp_path / "daily_brief_2026-12-29.json").write_text("{", encoding="utf-8")
    _write_brief(tmp_path, "2026-12-28", [_commit("a")])

    decisions, _, _ = quiet_day_post.load_decisions(tmp_path, "2026-12-29", _all)

    assert len(decisions) == 1


def test_generate_makes_no_model_call_without_a_decision():
    def call_model(prompt):
        raise AssertionError("no model call without a decision")

    assert quiet_day_post.generate([], _NAMES, set(), [], call_model) == (None, "no_decisions_in_window", None)


def test_generate_gives_the_model_the_decisions_and_the_recent_posts():
    prompts = []

    def call_model(prompt):
        prompts.append(prompt)
        return _response()

    result = quiet_day_post.generate(_DECISIONS, _NAMES, set(), ["an earlier post"], call_model)

    assert result == ("Something runs every day and nobody reads it.", None, "s1")
    assert '"decision_01"' in prompts[0] and "an earlier post" in prompts[0]


def test_no_new_thought_gives_no_post():
    assert quiet_day_post.check_response(
        {"no_new_thought": True, "source_decision": "", "post": ""}, _DECISIONS, _NAMES, set()
    ) == (None, "no_new_thought")


@pytest.mark.parametrize(
    "response, reason",
    [
        (_response("Read https://example.invalid today."), "post_holds_a_link"),
        (_response("See www.example.invalid for more."), "post_holds_a_link"),
        (_response("My Radar kept running for no reason."), "post_names_a_repository"),
        (_response("article-pipeline kept running."), "post_names_a_repository"),
        (_response("Hello. Something ran for no reason."), "post_breaks_a_voice_rule"),
        (_response("The author kept it running."), "post_breaks_a_voice_rule"),
        (_response(source_decision="decision_09"), "unknown_source_decision"),
    ],
)
def test_a_post_that_breaks_a_rule_is_not_published(response, reason):
    assert quiet_day_post.check_response(response, _DECISIONS, _NAMES, set()) == (None, reason)


def test_a_word_that_only_contains_a_repository_name_is_allowed():
    post = "A brainstorm can end with the switch you never flip."
    assert quiet_day_post.check_response(_response(post), _DECISIONS, _NAMES, set()) == (post, None)


@pytest.mark.parametrize("response", [{}, {"no_new_thought": "false"}, _response(post="  ")])
def test_a_broken_response_fails_the_run(response):
    with pytest.raises(AuthorLLMError):
        quiet_day_post.check_response(response, _DECISIONS, _NAMES, set())


def test_load_decisions_keeps_every_commit_without_a_sha_and_lists_the_files(tmp_path):
    (tmp_path / "daily_brief_2026-12-29.json").write_text(json.dumps({
        "per_repo": [{"name": "radar", "files_touched": ["src/analyze.py"]}],
        "commit_messages": [_commit(None, why="one"), _commit(None, why="two")],
    }), encoding="utf-8")

    decisions, _, files = quiet_day_post.load_decisions(tmp_path, "2026-12-29", _all)

    assert [d["why"] for d in decisions] == ["one", "two"]
    assert files == {"src/analyze.py", "analyze.py"}


_DETAILED = [{
    "id": "decision_01",
    "change": "Stop the re-check",
    "why": "the re-check fetches no fresh project data and almost every reply fails to parse",
    "effect": None,
}]


@pytest.mark.parametrize(
    "post, reason",
    [
        ("I left analyze.py running for weeks.", "post_copies_project_detail"),
        ("Stop the re-check, and the noise goes.", "post_copies_project_detail"),
        ("It ran daily although almost every reply fails to parse there.", "post_copies_project_detail"),
        ("A call to translate_query crashed it.", "post_holds_a_technical_name"),
        ("It raised a KeyError on the first try.", "post_holds_a_technical_name"),
        ("The file settings.toml was never read.", "post_holds_a_technical_name"),
        ("Nobody ever called retry() at all.", "post_holds_a_technical_name"),
    ],
)
def test_project_detail_is_not_published(post, reason):
    assert quiet_day_post.check_response(
        _response(post), _DETAILED, _NAMES, {"src/analyze.py", "analyze.py"}
    ) == (None, reason)


def test_plain_words_about_the_same_decision_are_published():
    post = "Sometimes a job runs every day, e.g. at night, and brings back nothing new. Why keep it?"
    assert quiet_day_post.check_response(
        _response(post), _DETAILED, _NAMES, {"analyze.py"}
    ) == (post, None)


def test_a_decision_that_already_gave_a_post_is_not_offered_again():
    def call_model(prompt):
        raise AssertionError("no model call: every decision was told")

    assert quiet_day_post.generate(_DECISIONS, _NAMES, set(), [], call_model, ["s1"]) == (
        None, "every_decision_already_told", None
    )


def test_a_copy_of_a_recent_post_is_not_published():
    earlier = "Something runs every day and nobody reads it."

    result = quiet_day_post.generate(_DECISIONS, _NAMES, set(), [earlier], lambda prompt: _response(earlier))

    assert result == (None, "post_repeats_a_recent_post", None)


@pytest.mark.parametrize("post", ["See example.technology for more.", "It lives at example.com now."])
def test_a_bare_domain_is_not_published(post):
    assert quiet_day_post.check_response(_response(post), _DECISIONS, _NAMES, set()) == (
        None, "post_holds_a_technical_name"
    )


def test_commits_of_a_repository_that_fails_the_gate_are_not_told(tmp_path, capsys):
    (tmp_path / "daily_brief_2026-12-29.json").write_text(json.dumps({
        "per_repo": [{"name": "radar"}, {"name": "brain"}],
        "commit_messages": [_commit("a", why="kept"), _commit("b", why="refused", repo="brain")],
    }), encoding="utf-8")

    decisions, names, _ = quiet_day_post.load_decisions(tmp_path, "2026-12-29", lambda brief: {"radar"})

    assert [d["why"] for d in decisions] == ["kept"]
    assert names == {"radar", "brain"}, "a refused repository is still a name the post may not hold"
    assert "1 repository record(s)" in capsys.readouterr().out


def test_a_brief_whose_gate_fails_gives_no_decision(tmp_path):
    (tmp_path / "daily_brief_2026-12-29.json").write_text(
        json.dumps({"commit_messages": [_commit("a")]}), encoding="utf-8"
    )

    def broken(brief):
        raise KeyError("per_repo")

    assert quiet_day_post.load_decisions(tmp_path, "2026-12-29", broken)[0] == []


@pytest.mark.parametrize("post", ["I put it on x.com last week.", "It felt radar-like to me.", "Read src/analyze now."])
def test_short_domains_compounds_and_paths_are_not_published(post):
    assert quiet_day_post.check_response(_response(post), _DECISIONS, _NAMES, set())[0] is None


def test_numbers_and_latin_abbreviations_are_plain_prose():
    post = "It took 1.5 days, i.e. far too long, and it ran 24/7."
    assert quiet_day_post.check_response(_response(post), _DECISIONS, _NAMES, set()) == (post, None)
