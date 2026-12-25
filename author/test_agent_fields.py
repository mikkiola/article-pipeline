"""SPEC.md requirements 60 and 61 (M10, R-03 and R-04): the agent fields in
the one Author call, and their separate check. No model call is made."""

import sys
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import daily_linkedin_author as author_llm
from test_daily_linkedin_author import (
    SAMPLE_FACT_DAILY_BRIEF,
    SAMPLE_IDEA_FALLBACK_DAILY_BRIEF,
)

CONTENT_ID = "linkedin-2026-09-03"
POST = "I moved the pilot to a manifest. It took 2 commits. Then I checked it."


def _fact_response(**overrides):
    response = {
        "post": POST,
        "selected_cluster": "article-pipeline",
        "supporting_facts": ["article-pipeline:fact_01"],
        "title": "I moved the pilot to a manifest",
        "question": "Does the manifest hold for a second repository?",
        "claim": "I moved the pilot to a manifest in 2 commits.",
        "claim_status": "observed_fact",
        "limits": "One repository; no second run observed.",
    }
    response.update(overrides)
    return response


def _validate(response, mode="fact", brief=SAMPLE_FACT_DAILY_BRIEF):
    return author_llm.validate_agent_fields(response, mode, brief, post=POST, content_id=CONTENT_ID)


def _prompt(brief):
    with mock.patch.object(author_llm, "_check_repo_visibility", return_value=False):
        return " ".join(author_llm.build_prompt(brief).split())


def test_R_03_fact_prompt_asks_for_the_five_agent_fields_in_the_same_call():
    prompt = _prompt(SAMPLE_FACT_DAILY_BRIEF)
    for key in author_llm.AGENT_FIELD_KEYS:
        assert f'- "{key}":' in prompt
    assert "at most 90 characters" in prompt
    assert 'exactly one of "observed_fact", "interpretation", "hypothesis"' in prompt
    assert prompt.index("FINAL EVIDENCE CHECK") < prompt.index('- "title":')


def test_R_03_the_evidence_check_covers_the_agent_fields_and_keeps_its_text():
    prompt = _prompt(SAMPLE_FACT_DAILY_BRIEF)
    assert "The same check applies to the agent fields" in prompt
    assert "FINAL VOICE CHECK" in prompt
    assert "Do not state as fact: absence of a capability" in prompt


def test_R_03_idea_fallback_prompt_asks_for_hypothesis_status_and_no_numbers():
    prompt = _prompt(SAMPLE_IDEA_FALLBACK_DAILY_BRIEF)
    for key in author_llm.AGENT_FIELD_KEYS:
        assert f'- "{key}":' in prompt
    assert '"hypothesis" always' in prompt
    assert "No number in any agent field" in prompt


def test_R_03_the_agent_fields_are_not_required_by_validate_structured_response():
    assert not set(author_llm.AGENT_FIELD_KEYS) & author_llm.FACT_REQUIRED_KEYS
    assert not set(author_llm.AGENT_FIELD_KEYS) & author_llm.IDEA_FALLBACK_REQUIRED_KEYS


def test_R_04_a_valid_set_passes_and_returns_the_five_fields():
    summary = _validate(_fact_response())
    assert set(summary) == set(author_llm.AGENT_FIELD_KEYS)
    assert summary["title"] == "I moved the pilot to a manifest"


@pytest.mark.parametrize("key", list(author_llm.AGENT_FIELD_KEYS))
@pytest.mark.parametrize("bad", [None, "", "   ", 5, ["x"]])
def test_R_04_a_missing_empty_or_non_string_field_is_rejected(key, bad):
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(_fact_response(**{key: bad}))
    assert caught.value.reason == f"{key}_missing_or_not_a_string"


def test_R_04_claim_status_must_be_one_of_the_three_values():
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(_fact_response(claim_status="certain"))
    assert caught.value.reason == "claim_status_not_allowed"
    for status in author_llm.CLAIM_STATUSES:
        assert _validate(_fact_response(claim_status=status))["claim_status"] == status


def test_R_04_idea_fallback_claim_status_must_be_hypothesis():
    response = _fact_response(claim_status="observed_fact", title="Collector could feed notes")
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(response, "idea_fallback", SAMPLE_IDEA_FALLBACK_DAILY_BRIEF)
    assert caught.value.reason == "claim_status_must_be_hypothesis_in_idea_fallback"
    ok = _fact_response(claim_status="hypothesis", claim="Collector could feed notes.",
                        title="Collector could feed notes", question="Who needs it?",
                        limits="No user asked.")
    assert _validate(ok, "idea_fallback", SAMPLE_IDEA_FALLBACK_DAILY_BRIEF)["claim_status"] == "hypothesis"


def test_R_04_a_number_must_come_from_the_selected_clusters_facts():
    # The cluster offers: 2 commit subjects, commit count 2, files count 1 (3 + 2 facts = 4 facts).
    assert _validate(_fact_response(claim="I made 2 commits."))
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(_fact_response(claim="I saved 40 minutes."))
    assert caught.value.reason == "claim_number_not_in_facts"
    with pytest.raises(author_llm.AgentFieldError):
        _validate(_fact_response(limits="Measured over 17 days."))


def test_R_04_idea_fallback_allows_no_number_in_the_fields():
    response = _fact_response(claim_status="hypothesis", claim="It could save 3 hours.",
                              title="Collector could feed notes")
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(response, "idea_fallback", SAMPLE_IDEA_FALLBACK_DAILY_BRIEF)
    assert caught.value.reason == "claim_number_not_in_facts"


@pytest.mark.parametrize("bad_title", [
    "x" * 91,
    "Hello, this is ADR-0059 in practice",
    "Hello world of manifests",
    "The author moved the pilot",
    "I moved 99 pilots",
])
def test_R_04_a_failing_title_falls_back_to_the_first_sentence_of_the_post(bad_title):
    assert _validate(_fact_response(title=bad_title))["title"] == "I moved the pilot to a manifest."


def test_R_04_when_the_first_sentence_also_fails_the_title_is_the_content_id():
    post = "The author moved the pilot. Then more."
    summary = author_llm.validate_agent_fields(
        _fact_response(title="x" * 91, post=post), "fact", SAMPLE_FACT_DAILY_BRIEF,
        post=post, content_id=CONTENT_ID,
    )
    assert summary["title"] == CONTENT_ID


def test_R_04_a_title_of_exactly_90_characters_passes():
    title = "I" + "a" * 89
    assert _validate(_fact_response(title=title))["title"] == title


def test_R_04_the_reason_never_carries_model_text():
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(_fact_response(claim="SECRET-MODEL-TEXT 4242"))
    assert "SECRET-MODEL-TEXT" not in caught.value.reason


def test_R_04_an_unknown_selected_cluster_is_a_failure_not_a_crash():
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(_fact_response(selected_cluster="nope"))
    assert caught.value.reason == "selected_cluster_unknown"


def test_R_04_a_signed_number_is_not_the_same_number():
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(_fact_response(claim="I touched -1 files."))
    assert caught.value.reason == "claim_number_not_in_facts"


def test_R_04_the_count_of_facts_is_not_an_allowed_number():
    # The cluster holds 4 facts, but 4 stands in none of them.
    with pytest.raises(author_llm.AgentFieldError):
        _validate(_fact_response(claim="I made 4 commits."))


@pytest.mark.parametrize("claim,mode_brief", [
    ("I saved three hours.", SAMPLE_FACT_DAILY_BRIEF),
    ("It could save three hours.", SAMPLE_IDEA_FALLBACK_DAILY_BRIEF),
])
def test_R_04_a_number_written_as_a_word_is_checked_like_a_digit(claim, mode_brief):
    mode = mode_brief["mode"]
    response = _fact_response(claim=claim, claim_status="hypothesis" if mode == "idea_fallback" else "observed_fact")
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(response, mode, mode_brief)
    assert caught.value.reason == "claim_number_not_in_facts"


def test_R_04_a_number_word_that_matches_a_fact_passes():
    assert _validate(_fact_response(claim="I made two commits."))


@pytest.mark.parametrize("bad_title", [
    "hello, I fixed it",
    "The maintainer fixed it",
    "She moved the pilot",
])
def test_R_04_greeting_and_third_person_titles_fall_back(bad_title):
    assert _validate(_fact_response(title=bad_title))["title"] == "I moved the pilot to a manifest."


def test_R_04_a_hyphenated_date_or_range_is_not_a_signed_number():
    found = author_llm._NUMBER_RE.findall("2026-12-18 and 3-5 files, -1 left")
    assert found == ["2026", "12", "18", "3", "5", "-1"]


@pytest.mark.parametrize("claim", ["It has zero users.", "It could save one hour.", "It could save .5 hours."])
def test_R_04_zero_one_and_a_leading_dot_number_are_checked(claim):
    response = _fact_response(claim=claim, claim_status="hypothesis", title="Collector could feed notes",
                              question="Who needs it?", limits="No user asked.")
    with pytest.raises(author_llm.AgentFieldError) as caught:
        _validate(response, "idea_fallback", SAMPLE_IDEA_FALLBACK_DAILY_BRIEF)
    assert caught.value.reason == "claim_number_not_in_facts"


@pytest.mark.parametrize("claim", [
    "No one asked for it.", "It could replace one of the steps.", "The one question is who reads it.",
    "Each one could be checked.", "Someone could read it.", "A one-off idea.",
])
def test_R_04_one_as_a_pronoun_is_not_a_number(claim):
    response = _fact_response(claim=claim, claim_status="hypothesis", title="Collector could feed notes",
                              question="Who needs it?", limits="No user asked.")
    assert _validate(response, "idea_fallback", SAMPLE_IDEA_FALLBACK_DAILY_BRIEF)


@pytest.mark.parametrize("bad_title", ["Good morning, everyone!", "Greetings from the pilot", "good evening"])
def test_R_04_a_greeting_phrase_title_falls_back(bad_title):
    assert _validate(_fact_response(title=bad_title))["title"] == "I moved the pilot to a manifest."


def test_R_04_the_evidence_numbers_are_read_like_the_agent_field_numbers():
    from cross_post import package as pkg

    assert pkg.NUMBER_RE.pattern == author_llm._NUMBER_RE.pattern
