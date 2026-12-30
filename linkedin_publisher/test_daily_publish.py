"""Tests for linkedin_publisher/daily_publish.py's extracted, testable
functions — resolve_daily_brief_path(), build_content_id(),
pick_representative_claim_id(), build_block_record(), build_pass_record(),
classify_gate_block() — and for the run-outcome contract (one Outcome and
one exit code per run, via main()).

main() itself is thin I/O + network wiring (read a file, call already-
tested library functions, write a record) — not exhaustively tested
end-to-end here, matching this project's own established judgment for
driver/orchestration scripts (strategy_layer/run_pilot.py,
evidence_package/driver.py: "no reusable library logic... not TDD'd for
that reason"). What IS reusable, gating logic — the functions below —
is tested.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_publish  # noqa: E402


# --- resolve_daily_brief_path --------------------------------------------


def test_resolve_daily_brief_path_prefers_explicit_path():
    result = daily_publish.resolve_daily_brief_path(explicit_path="/some/explicit/path.json")
    assert result == Path("/some/explicit/path.json")


def test_resolve_daily_brief_path_defaults_to_workspace_root_and_date():
    result = daily_publish.resolve_daily_brief_path(
        workspace_root=Path("/workspace"), date="2026-09-24"
    )
    assert result == Path("/workspace/collector/data/daily_brief_2026-09-24.json")


# --- build_content_id -----------------------------------------------------


def test_build_content_id_is_date_keyed_not_wall_clock():
    assert daily_publish.build_content_id("2026-09-24") == "linkedin-2026-09-24"
    # Same date called twice (a retry) must produce the identical id.
    assert daily_publish.build_content_id("2026-09-24") == daily_publish.build_content_id("2026-09-24")


# --- pick_representative_claim_id -----------------------------------------


def test_pick_representative_claim_id_returns_first():
    assert daily_publish.pick_representative_claim_id(["c1", "c2", "c3"]) == "c1"


def test_pick_representative_claim_id_raises_on_empty_list():
    with pytest.raises(ValueError, match="empty unit list"):
        daily_publish.pick_representative_claim_id([])


# --- build_block_record ----------------------------------------------------


def test_build_block_record_shape():
    now = datetime(2026, 9, 24, 9, 0, 0, tzinfo=timezone.utc)
    pre_filter_results = [
        {"claim_id": "c1", "pre_filter_classification": "exclude", "reason": "No evidence found."},
        {"claim_id": "c2", "pre_filter_classification": "exclude", "reason": "Not yet resolved."},
    ]

    record = daily_publish.build_block_record("linkedin-2026-09-24", pre_filter_results, now)

    assert record.content_id == "linkedin-2026-09-24"
    assert record.platform == "linkedin"
    assert record.claim_id == "c1"
    assert record.gate_policy == "bootstrap"
    assert record.gate_status == "block"
    assert "c1" in record.block_reason
    assert "No evidence found." in record.block_reason
    assert "2/2 excluded" in record.block_reason
    assert record.published_at == now
    assert record.gate_evaluated_at == now


def test_build_block_record_raises_on_empty_results():
    with pytest.raises(ValueError):
        daily_publish.build_block_record("linkedin-2026-09-24", [], datetime.now(timezone.utc))


# --- build_pass_record -----------------------------------------------------


def test_build_pass_record_shape():
    now = datetime(2026, 9, 24, 9, 0, 0, tzinfo=timezone.utc)

    record = daily_publish.build_pass_record(
        "linkedin-2026-09-24", "https://www.linkedin.com/feed/update/123/", "c1", now
    )

    assert record.content_id == "linkedin-2026-09-24"
    assert record.platform == "linkedin"
    assert record.url == "https://www.linkedin.com/feed/update/123/"
    assert record.claim_id == "c1"
    assert record.gate_policy == "bootstrap"
    assert record.gate_status == "pass"
    assert record.block_reason is None


# --- main(): read-before-publish Registry guard ---------------------------
#
# Exercises main() against a real Registry directory (tmp_path) with every
# network/LLM boundary mocked. The regression these cover: two workflow
# runs both published for content_id linkedin-2026-09-24 because nothing
# read the Registry before publish_post() was called.

_CONTENT_ID = "linkedin-2026-09-24"
_POST_URL = "https://www.linkedin.com/feed/update/urn:li:share:1/"

# A complete fact-mode brief and model response, so the M10 package (SPEC.md
# requirements 58-62) can be built from the shared fixture's run.
_FIXTURE_BRIEF = {
    "mode": "fact",
    "date": "2026-09-24",
    "per_repo": [
        {
            "name": "r",
            "commit_count": 1,
            "files_touched": ["a.py"],
            "commit_messages": ["fix a"],
            "commit_evidence": [],
        }
    ],
}
_FIXTURE_RESPONSE = {
    "post": "post text",
    "selected_cluster": "r",
    "supporting_facts": ["r:fact_01"],
    "reasoning": {
        "fact": "f", "tension": "t", "design_insight": "d",
        "personal_position": "p", "relevant_problem": "r",
    },
    "automation_only_day": False,
    "title": "I fixed a",
    "question": "Does the fix hold?",
    "claim": "I fixed a.",
    "claim_status": "observed_fact",
    "limits": "One commit only.",
}


def _pass_record():
    now = datetime(2026, 9, 24, 7, 0, 0, tzinfo=timezone.utc)
    return daily_publish.build_pass_record(_CONTENT_ID, _POST_URL, "u1", now)


def _block_record():
    now = datetime(2026, 9, 24, 7, 0, 0, tzinfo=timezone.utc)
    return daily_publish.build_block_record(
        _CONTENT_ID,
        [{"claim_id": "u1", "pre_filter_classification": "exclude", "reason": "No evidence."}],
        now,
    )


def _setup_main(monkeypatch, tmp_path):
    """Redirects the Registry to tmp_path/registry and mocks everything
    outside it, without running main(). Returns the dict of mocks so
    tests can assert what was and wasn't called."""
    registry_dir = tmp_path / "registry"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(registry_dir))

    # Identity continuity (ADR-0059 Decision point 6): redirect to
    # tmp_path so no test ever reads or writes this repo's own real
    # author/state/ files, matching the Registry's own tmp_path
    # redirection above.
    state_dir = tmp_path / "identity_state_dir"
    monkeypatch.setattr(daily_publish.identity_state, "STATE_DIR", str(state_dir))
    monkeypatch.setattr(daily_publish.identity_state, "IDENTITY_STATE_FILE", str(state_dir / "identity_state.json"))
    monkeypatch.setattr(daily_publish.identity_state, "RECENT_POSTS_FILE", str(state_dir / "recent_posts.json"))

    brief_path = tmp_path / "daily_brief_2026-09-24.json"
    brief_path.write_text(json.dumps({"date": "2026-09-24"}), encoding="utf-8")
    monkeypatch.setattr(
        daily_publish,
        "parse_args",
        lambda: argparse.Namespace(daily_brief_path=str(brief_path)),
    )

    unit = SimpleNamespace(
        unit_id="u1",
        integrity_status="valid",
        corroboration_status="not_applicable",
        metadata={"repo": "r", "commit_count": 1, "diffstat": 10, "branch": "main"},
    )
    mocks = {
        "publish_post": mock.Mock(return_value=_POST_URL),
        "call_model": mock.Mock(return_value=dict(_FIXTURE_RESPONSE)),
        "write_outputs": mock.Mock(return_value="verdict.json"),
    }
    # No test calls `gh`: every repository counts as not public.
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "_check_repo_visibility", lambda name: False)
    monkeypatch.setattr(daily_publish, "check_safety_pause_state", lambda: daily_publish.SafetyPauseState.CLOSED)
    monkeypatch.setattr(daily_publish.linkedin_client, "check_token_preflight", lambda: None)
    monkeypatch.setattr(daily_publish.linkedin_client, "publish_post", mocks["publish_post"])
    monkeypatch.setattr(daily_publish.collector_adapter, "adapt_daily_brief", lambda brief: [unit])
    monkeypatch.setattr(
        daily_publish.pre_filter,
        "run_pre_filter",
        lambda units: [{"claim_id": "u1", "pre_filter_classification": "include", "reason": "ok"}],
    )
    monkeypatch.setattr(
        daily_publish.pre_filter,
        "check_gate_condition",
        lambda results: {"status": "normal", "gates": {"zero_included_units": False}},
    )
    monkeypatch.setattr(daily_publish.framing, "build_claim_treatment", lambda **kwargs: "treatment")
    monkeypatch.setattr(daily_publish.write_verdict, "build_verdict", lambda *a, **k: "verdict")
    monkeypatch.setattr(daily_publish.write_verdict, "write_outputs", mocks["write_outputs"])
    monkeypatch.setattr(
        daily_publish, "build_authoring_contexts", lambda units, treatments: [SimpleNamespace(claim_id="u1", commit_evidence=[])]
    )
    monkeypatch.setattr(
        daily_publish,
        "build_daily_brief_from_authoring_contexts",
        lambda contexts, date: dict(_FIXTURE_BRIEF),
    )
    monkeypatch.setattr(
        daily_publish.daily_linkedin_author,
        "build_prompt",
        lambda brief, identity_state=None, recent_posts=None: "prompt",
    )
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "call_model", mocks["call_model"])
    monkeypatch.setattr(
        daily_publish.daily_linkedin_author,
        "validate_structured_response",
        lambda response, mode, daily_brief=None: None,
    )

    return mocks


def _run_main(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    daily_publish.main()
    return mocks, tmp_path / "registry"


def test_main_skips_when_pass_record_exists(monkeypatch, tmp_path, capsys):
    registry_dir = tmp_path / "registry"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(registry_dir))
    daily_publish.registry_writer.write_record(_pass_record())
    record_file = registry_dir / f"{_CONTENT_ID}.json"
    original_bytes = record_file.read_bytes()

    mocks, _ = _run_main(monkeypatch, tmp_path)

    mocks["publish_post"].assert_not_called()
    mocks["call_model"].assert_not_called()
    mocks["write_outputs"].assert_not_called()
    assert (
        f"Registry already has a published record for {_CONTENT_ID} — skipping, "
        f"no publish attempted."
    ) in capsys.readouterr().out
    assert record_file.read_bytes() == original_bytes


def _unit(unit_id, integrity_status, metadata):
    return SimpleNamespace(
        unit_id=unit_id,
        integrity_status=integrity_status,
        corroboration_status="not_applicable",
        metadata=metadata,
    )


def _gated_run(monkeypatch, tmp_path, units):
    mocks = _setup_main(monkeypatch, tmp_path)
    monkeypatch.setattr(daily_publish.collector_adapter, "adapt_daily_brief", lambda brief: units)
    monkeypatch.setattr(
        daily_publish.pre_filter,
        "run_pre_filter",
        lambda us: [
            {"claim_id": u.unit_id, "pre_filter_classification": "exclude", "reason": "excluded"}
            for u in us
        ],
    )
    monkeypatch.setattr(
        daily_publish.pre_filter,
        "check_gate_condition",
        lambda results: {"status": "gated", "gates": {"zero_included_units": True}},
    )
    daily_publish.main()
    return mocks


def test_main_prints_per_unit_integrity_detail_after_the_gate_result(monkeypatch, tmp_path, capsys):
    units = [
        _unit("u1", "invalid", {"repo": "archi-kg", "integrity_check_detail": "compare 404: sha not found"}),
        _unit("u2", "valid", {"repo": "collector", "integrity_check_detail": "identical"}),
    ]

    mocks = _gated_run(monkeypatch, tmp_path, units)

    out = capsys.readouterr().out
    assert "units built: 2" in out
    assert "gate_result: {'status': 'gated', 'gates': {'zero_included_units': True}}" in out
    assert "  archi-kg: integrity_status=invalid detail=compare 404: sha not found" in out
    assert "  collector: integrity_status=valid detail=identical" in out
    assert out.index("gate_result:") < out.index("  archi-kg:") < out.index("  collector:")
    mocks["publish_post"].assert_not_called()


def test_main_marks_a_missing_integrity_detail_instead_of_crashing(monkeypatch, tmp_path, capsys):
    units = [_unit("u1", "invalid", {"repo": "brain"})]

    _gated_run(monkeypatch, tmp_path, units)

    assert "  brain: integrity_status=invalid detail=<missing>" in capsys.readouterr().out


def test_main_proceeds_when_only_a_block_record_exists(monkeypatch, tmp_path):
    registry_dir = tmp_path / "registry"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(registry_dir))
    daily_publish.registry_writer.write_record(_block_record())

    # write_record is mocked for the final pass-record write only: a real
    # write would hit a gate_status disagreement against the existing
    # block record (writer.py outcome 4). That later-stage behavior is not
    # what this test covers — only that a block record doesn't stop the
    # publish path from being reached.
    write_record = mock.Mock(return_value="path")
    monkeypatch.setattr(daily_publish.registry_writer, "write_record", write_record)

    mocks, _ = _run_main(monkeypatch, tmp_path)

    mocks["call_model"].assert_called_once()
    mocks["publish_post"].assert_called_once_with("post text")
    written = write_record.call_args.args[0]
    assert written.gate_status == "pass"
    assert written.content_id == _CONTENT_ID


def test_main_raises_and_does_not_publish_when_record_is_unparseable(monkeypatch, tmp_path):
    registry_dir = tmp_path / "registry"
    registry_dir.mkdir()
    record_file = registry_dir / f"{_CONTENT_ID}.json"
    record_file.write_text("{not valid json", encoding="utf-8")
    original_bytes = record_file.read_bytes()
    mocks = _setup_main(monkeypatch, tmp_path)

    with pytest.raises(daily_publish.registry_writer.PublicationRegistryConflictError):
        daily_publish.run()

    mocks["publish_post"].assert_not_called()
    mocks["call_model"].assert_not_called()
    assert record_file.read_bytes() == original_bytes


def test_main_publishes_and_writes_pass_record_when_no_record_exists(monkeypatch, tmp_path):
    mocks, registry_dir = _run_main(monkeypatch, tmp_path)

    mocks["call_model"].assert_called_once()
    mocks["publish_post"].assert_called_once_with("post text")
    written = json.loads((registry_dir / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert written["gate_status"] == "pass"
    assert written["url"] == _POST_URL
    assert written["content_id"] == _CONTENT_ID


# --- main(): identity continuity (ADR-0059 Decision point 6) ---------------


def test_main_passes_loaded_identity_state_and_recent_posts_into_build_prompt(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    seeded_state = {**daily_publish.identity_state.DEFAULT_IDENTITY_STATE, "trajectory": "seeded state"}
    daily_publish.identity_state.write_identity_state(seeded_state)
    daily_publish.identity_state.append_recent_post("an earlier real post")

    build_prompt_spy = mock.Mock(return_value="prompt")
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "build_prompt", build_prompt_spy)

    daily_publish.main()

    build_prompt_spy.assert_called_once()
    call_kwargs = build_prompt_spy.call_args.kwargs
    assert call_kwargs["identity_state"] == seeded_state
    assert call_kwargs["recent_posts"] == ["an earlier real post"]


def test_main_appends_published_post_text_to_recent_posts_after_publish(monkeypatch, tmp_path):
    _run_main(monkeypatch, tmp_path)

    assert daily_publish.identity_state.load_recent_posts() == ["post text"]


def test_main_does_not_append_recent_post_when_gate_blocks(monkeypatch, tmp_path):
    units = [_unit("u1", "invalid", {"repo": "r", "integrity_check_detail": "d"})]

    _gated_run(monkeypatch, tmp_path, units)

    assert daily_publish.identity_state.load_recent_posts() == []


# --- main(): real call order around the model-response verification ---------
#
# validate_structured_response() is NOT mocked here (unlike _setup_main's
# default). These tests pin the actual sequence in main(): the model is
# called, its response is verified against the clusters offered this run,
# and only then may publish_post() and registry_writer.write_record() run.

_SHAPED_BRIEF = {
    "mode": "fact",
    "date": "2026-09-24",
    "total_diffstat": 10,
    "files_touched": ["a.py"],
    "commit_messages": ["fix: alpha"],
    "per_repo": [
        {"name": "r", "commit_count": 1, "diffstat": 10, "files_touched": ["a.py"],
         "commit_messages": ["fix: alpha"]},
    ],
}

_GOOD_CITATION = {
    "automation_only_day": False,
    "post": "I pushed a commit to r.",
    "selected_cluster": "r",
    "supporting_facts": ["r:fact_01"],
    "reasoning": {
        "fact": "One commit landed in r.",
        "tension": "A fix landed with no accompanying test change.",
        "design_insight": "The author treats a narrow fix as complete on its own.",
        "personal_position": "I want fixes to stay small enough to land alone.",
        "relevant_problem": "Small fixes can hide in larger, harder-to-review batches.",
    },
}


def _setup_real_validation(monkeypatch, tmp_path, model_response):
    real_validate = daily_publish.daily_linkedin_author.validate_structured_response
    mocks = _setup_main(monkeypatch, tmp_path)
    calls = []

    def spy_validate(response, mode, daily_brief=None):
        calls.append("validate")
        return real_validate(response, mode, daily_brief)

    def spy_publish(text):
        calls.append("publish_post")
        return _POST_URL

    def spy_write(record):
        calls.append("write_record")
        return "path"

    monkeypatch.setattr(
        daily_publish, "build_daily_brief_from_authoring_contexts", lambda contexts, date: _SHAPED_BRIEF
    )
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "call_model", mock.Mock(return_value=model_response))
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "validate_structured_response", spy_validate)
    monkeypatch.setattr(daily_publish.linkedin_client, "publish_post", spy_publish)
    monkeypatch.setattr(daily_publish.registry_writer, "write_record", spy_write)
    return mocks, calls


@pytest.mark.parametrize(
    "bad_response",
    [
        pytest.param({**_GOOD_CITATION, "selected_cluster": "not-offered"}, id="cluster-not-offered"),
        pytest.param({**_GOOD_CITATION, "supporting_facts": ["other:fact_01"]}, id="fact-id-from-unoffered-cluster"),
        pytest.param({**_GOOD_CITATION, "supporting_facts": ["r:fact_99"]}, id="fact-id-not-in-cluster"),
        pytest.param({k: v for k, v in _GOOD_CITATION.items() if k != "supporting_facts"}, id="missing-key"),
    ],
)
def test_failed_fact_verification_raises_before_publish_and_before_any_registry_write(
    monkeypatch, tmp_path, bad_response
):
    mocks, calls = _setup_real_validation(monkeypatch, tmp_path, bad_response)

    with pytest.raises(daily_publish.daily_linkedin_author.AuthorLLMError):
        daily_publish.run()

    assert calls == ["validate"], f"only validation may have run, got {calls}"
    daily_publish.daily_linkedin_author.call_model.assert_called_once()
    registry_dir = tmp_path / "registry"
    assert not registry_dir.exists() or list(registry_dir.iterdir()) == []


def test_write_record_raising_if_called_is_never_reached_on_a_failed_verification(monkeypatch, tmp_path):
    # Same scenario with write_record wired to raise if it is ever invoked:
    # the only exception that may escape is the verification failure.
    mocks, _ = _setup_real_validation(
        monkeypatch, tmp_path, {**_GOOD_CITATION, "supporting_facts": ["other:fact_01"]}
    )
    boom = mock.Mock(side_effect=RuntimeError("write_record must not be called"))
    monkeypatch.setattr(daily_publish.registry_writer, "write_record", boom)

    with pytest.raises(daily_publish.daily_linkedin_author.AuthorLLMError, match="other:fact_01"):
        daily_publish.run()

    boom.assert_not_called()


def test_well_formed_citation_validates_then_publishes_then_writes_in_that_order(monkeypatch, tmp_path):
    _, calls = _setup_real_validation(monkeypatch, tmp_path, dict(_GOOD_CITATION))

    daily_publish.main()

    assert calls == ["validate", "publish_post", "write_record"]


# --- main(): automation-only-day guard (ADR-0059 Decision point 7) --------
# Prompt-level guard: the model was still called and validated, but honestly
# reported nothing to publish today. B-069's separate pre-call skip (never
# calling the model at all) is not exercised here.

_GOOD_AUTOMATION_ONLY_RESPONSE = {
    "automation_only_day": True,
    "post": "",
    "selected_cluster": "r",
    "supporting_facts": [],
    "reasoning": {
        "fact": "The selected cluster's only commit was an automated, scheduled "
                "process's own output, with no manual engineering work alongside it.",
        "tension": "", "design_insight": "", "personal_position": "", "relevant_problem": "",
    },
}


def test_main_skips_publish_and_registry_write_on_automation_only_day_response(monkeypatch, tmp_path, capsys):
    _, calls = _setup_real_validation(monkeypatch, tmp_path, dict(_GOOD_AUTOMATION_ONLY_RESPONSE))

    daily_publish.main()

    assert calls == ["validate"], f"publish_post/write_record must not run, got {calls}"
    assert "Automation-only day detected" in capsys.readouterr().out
    registry_dir = tmp_path / "registry"
    assert not registry_dir.exists() or list(registry_dir.iterdir()) == []


def test_main_does_not_append_recent_post_on_automation_only_day(monkeypatch, tmp_path):
    _setup_real_validation(monkeypatch, tmp_path, dict(_GOOD_AUTOMATION_ONLY_RESPONSE))

    daily_publish.main()

    assert daily_publish.identity_state.load_recent_posts() == []


# --- main(): run-outcome contract (SPEC.md run-outcome requirement) ---------
#
# One Outcome and one exit code per run. gate_status stays pass/block; the
# outcome is additional signal only.
#
# FACT about reachability: through the real Collector adapter + pre_filter, a
# valid unit is always `include` (valid + corroboration_status
# "not_applicable"), so a gate block caused ONLY by non-integrity exclusion of
# valid units cannot be produced from real Collector data today. The
# SKIPPED_NO_ELIGIBLE_CONTENT branch is therefore tested by injecting
# gate_result / pre_filter_results (as _gated_run does), not by fabricating a
# data shape the real pipeline cannot emit.

_REAL_ADAPT = daily_publish.collector_adapter.adapt_daily_brief
_REAL_RUN_PRE_FILTER = daily_publish.pre_filter.run_pre_filter
_REAL_CHECK_GATE = daily_publish.pre_filter.check_gate_condition


def _exclude_all(units, reason="excluded"):
    return [
        {"claim_id": u.unit_id, "pre_filter_classification": "exclude", "reason": reason}
        for u in units
    ]


def _inject_gated(monkeypatch, units, reason="excluded"):
    monkeypatch.setattr(daily_publish.collector_adapter, "adapt_daily_brief", lambda brief: units)
    monkeypatch.setattr(daily_publish.pre_filter, "run_pre_filter", lambda us: _exclude_all(us, reason))
    monkeypatch.setattr(
        daily_publish.pre_filter,
        "check_gate_condition",
        lambda results: {"status": "gated", "gates": {"zero_included_units": True}},
    )


def _valid_unit(unit_id="u1", repo="r"):
    return SimpleNamespace(
        unit_id=unit_id,
        integrity_status="valid",
        integrity_check_method="ancestry_reconciliation",
        corroboration_status="not_applicable",
        metadata={
            "repo": repo, "commit_count": 1, "diffstat": 10, "branch": "main",
            "integrity_check_detail": "identical",
        },
    )


def _invalid_unit(unit_id="u2", repo="archi-kg", detail="daily_brief schema_version=3, expected 2"):
    return SimpleNamespace(
        unit_id=unit_id,
        integrity_status="invalid",
        integrity_check_method="ancestry_reconciliation",
        corroboration_status="not_applicable",
        metadata={
            "repo": repo, "commit_count": 1, "diffstat": 10, "branch": "main",
            "integrity_check_detail": detail,
        },
    )


def _registry_is_empty(tmp_path):
    registry_dir = tmp_path / "registry"
    return not registry_dir.exists() or list(registry_dir.iterdir()) == []


def test_published_outcome_exit_0_and_pass_record(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)

    code = daily_publish.main()

    assert code == 0
    assert "OUTCOME=PUBLISHED exit_code=0" in capsys.readouterr().out
    mocks["publish_post"].assert_called_once_with("post text")
    written = json.loads((tmp_path / "registry" / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert written["gate_status"] == "pass"


def test_exit_code_map_matches_the_accepted_contract():
    zero = {
        "PUBLISHED", "SKIPPED_NO_ELIGIBLE_CONTENT", "SKIPPED_SAFETY_PAUSE",
        "SKIPPED_ALREADY_PUBLISHED", "SKIPPED_AUTOMATION_ONLY",
    }
    one = {"FAILED_INTEGRITY", "FAILED"}
    assert {o.value for o in daily_publish.Outcome} == zero | one
    for outcome, code in daily_publish.EXIT_CODES.items():
        assert code == (0 if outcome.value in zero else 1)


# SKIPPED_NO_ELIGIBLE_CONTENT

def test_gate_block_without_integrity_violation_is_skipped_no_eligible_and_writes_block_record(
    monkeypatch, tmp_path, capsys
):
    mocks = _setup_main(monkeypatch, tmp_path)
    _inject_gated(monkeypatch, [_valid_unit("u1", "r")], reason="Disputed evidence")

    code = daily_publish.main()

    assert code == 0
    assert "OUTCOME=SKIPPED_NO_ELIGIBLE_CONTENT exit_code=0" in capsys.readouterr().out
    written = json.loads((tmp_path / "registry" / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert written["gate_status"] == "block"
    mocks["call_model"].assert_not_called()
    mocks["publish_post"].assert_not_called()


def test_classify_gate_block_valid_units_only_is_skipped_no_eligible():
    units = [_valid_unit("u1"), _valid_unit("u3", "other")]
    results = _exclude_all(units, reason="Pending")

    result = daily_publish.classify_gate_block(units, results)

    assert result.outcome is daily_publish.Outcome.SKIPPED_NO_ELIGIBLE_CONTENT
    assert result.diagnostics["excluded_units"] == 2
    assert result.diagnostics["exclusion_reasons"] == ["Pending"]


# SKIPPED_SAFETY_PAUSE

def test_safety_pause_open_is_skipped_before_any_io(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    monkeypatch.setattr(daily_publish, "check_safety_pause_state", lambda: daily_publish.SafetyPauseState.OPEN)
    preflight = mock.Mock(side_effect=RuntimeError("preflight must not run"))
    adapt = mock.Mock(side_effect=RuntimeError("adapter must not run"))
    monkeypatch.setattr(daily_publish.linkedin_client, "check_token_preflight", preflight)
    monkeypatch.setattr(daily_publish.collector_adapter, "adapt_daily_brief", adapt)

    code = daily_publish.main()

    assert code == 0
    assert "OUTCOME=SKIPPED_SAFETY_PAUSE exit_code=0" in capsys.readouterr().out
    preflight.assert_not_called()
    adapt.assert_not_called()
    mocks["publish_post"].assert_not_called()
    assert _registry_is_empty(tmp_path)


# SKIPPED_ALREADY_PUBLISHED

def test_already_published_outcome_exit_0(monkeypatch, tmp_path, capsys):
    registry_dir = tmp_path / "registry"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(registry_dir))
    daily_publish.registry_writer.write_record(_pass_record())

    mocks, _ = _run_main(monkeypatch, tmp_path)
    out = capsys.readouterr().out

    assert "OUTCOME=SKIPPED_ALREADY_PUBLISHED exit_code=0" in out
    assert _POST_URL in out
    mocks["publish_post"].assert_not_called()


def test_already_published_wins_over_invalid_input(monkeypatch, tmp_path, capsys):
    registry_dir = tmp_path / "registry"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(registry_dir))
    daily_publish.registry_writer.write_record(_pass_record())
    record_file = registry_dir / f"{_CONTENT_ID}.json"
    original_bytes = record_file.read_bytes()
    mocks = _setup_main(monkeypatch, tmp_path)
    _inject_gated(monkeypatch, [_invalid_unit("u1", "r")])

    code = daily_publish.main()

    assert code == 0
    assert "OUTCOME=SKIPPED_ALREADY_PUBLISHED exit_code=0" in capsys.readouterr().out
    mocks["call_model"].assert_not_called()
    mocks["publish_post"].assert_not_called()
    assert record_file.read_bytes() == original_bytes


def test_a_fact_post_of_a_public_repository_ends_with_its_link(monkeypatch, tmp_path):
    mocks, _ = _setup_real_validation(monkeypatch, tmp_path, dict(_GOOD_CITATION))
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "_check_repo_visibility", lambda name: True)
    published = []
    monkeypatch.setattr(
        daily_publish.linkedin_client, "publish_post", lambda text: published.append(text) or _POST_URL
    )

    daily_publish.main()

    assert published[0].endswith("\n\nhttps://github.com/mikkiola/r")


def test_automation_only_day_outcome_exit_0_and_no_registry_record(monkeypatch, tmp_path, capsys):
    _setup_real_validation(monkeypatch, tmp_path, dict(_GOOD_AUTOMATION_ONLY_RESPONSE))

    code = daily_publish.main()
    out = capsys.readouterr().out

    assert code == 0
    assert "OUTCOME=SKIPPED_AUTOMATION_ONLY exit_code=0" in out
    assert "selected_cluster: r" in out
    assert _registry_is_empty(tmp_path)


# FAILED_INTEGRITY

def test_schema_mismatch_is_failed_integrity_with_specific_diagnostic(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    # Real adapter, real pre_filter, real gate: a schema-incompatible brief.
    monkeypatch.setattr(daily_publish.collector_adapter, "adapt_daily_brief", _REAL_ADAPT)
    monkeypatch.setattr(daily_publish.pre_filter, "run_pre_filter", _REAL_RUN_PRE_FILTER)
    monkeypatch.setattr(daily_publish.pre_filter, "check_gate_condition", _REAL_CHECK_GATE)
    expected = daily_publish.collector_adapter.DAILY_BRIEF_SCHEMA_VERSION
    brief = {
        "date": "2026-09-24",
        "schema_version": expected - 1,
        "mode": "fact",
        "commit_messages": [],
        "per_repo": [
            {"name": "archi-kg", "branch": "main", "head_sha": "a" * 40, "commit_count": 1,
             "diffstat": 10, "files_touched": ["a.py"]},
            {"name": "brain", "branch": "main", "head_sha": "b" * 40, "commit_count": 2,
             "diffstat": 20, "files_touched": ["b.py"]},
        ],
    }
    brief_path = tmp_path / "daily_brief_2026-09-24.json"
    brief_path.write_text(json.dumps(brief), encoding="utf-8")
    outcome_file = tmp_path / "outcome.json"
    monkeypatch.setenv(daily_publish.OUTCOME_PATH_ENV, str(outcome_file))

    code = daily_publish.main()
    out = capsys.readouterr().out

    assert code == 1
    assert "gate_result: {'status': 'gated', 'gates': {'zero_included_units': True}}" in out
    assert "OUTCOME=FAILED_INTEGRITY exit_code=1" in out
    specific = f"schema_version={expected - 1}, expected {expected}"
    payload = json.loads(outcome_file.read_text(encoding="utf-8"))
    assert payload["outcome"] == "FAILED_INTEGRITY"
    assert payload["exit_code"] == 1
    violations = payload["diagnostics"]["integrity_violations"]
    assert {v["repo"] for v in violations} == {"archi-kg", "brain"}
    assert all(specific in v["detail"] for v in violations)
    assert specific in out
    mocks["call_model"].assert_not_called()
    mocks["publish_post"].assert_not_called()


def test_mixed_invalid_and_excluded_is_failed_integrity(monkeypatch, tmp_path, capsys):
    # Injected: not producible from real Collector data (see the FACT above).
    mocks = _setup_main(monkeypatch, tmp_path)
    _inject_gated(monkeypatch, [_invalid_unit("u2"), _valid_unit("u1")])

    code = daily_publish.main()

    assert code == 1
    assert "OUTCOME=FAILED_INTEGRITY exit_code=1" in capsys.readouterr().out
    mocks["call_model"].assert_not_called()
    mocks["publish_post"].assert_not_called()


def test_classify_gate_block_any_invalid_excluded_unit_is_failed_integrity():
    units = [_valid_unit("u1"), _invalid_unit("u2", "brain", "no head_sha recorded")]

    result = daily_publish.classify_gate_block(units, _exclude_all(units))

    assert result.outcome is daily_publish.Outcome.FAILED_INTEGRITY
    assert result.diagnostics["integrity_violations"] == [
        {"repo": "brain", "detail": "no head_sha recorded"}
    ]


def test_failed_integrity_does_not_write_block_registry_record(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    _inject_gated(monkeypatch, [_invalid_unit("u1", "r")])

    code = daily_publish.main()

    assert code == 1
    assert _registry_is_empty(tmp_path)
    mocks["call_model"].assert_not_called()
    mocks["publish_post"].assert_not_called()
    assert daily_publish.identity_state.load_recent_posts() == []


def test_failed_integrity_outcome_states_retention_limit(monkeypatch, tmp_path, capsys):
    _setup_main(monkeypatch, tmp_path)
    _inject_gated(monkeypatch, [_invalid_unit("u1", "r")])
    outcome_file = tmp_path / "outcome.json"
    monkeypatch.setenv(daily_publish.OUTCOME_PATH_ENV, str(outcome_file))

    daily_publish.main()

    assert daily_publish.RETENTION_NOTE in capsys.readouterr().out
    payload = json.loads(outcome_file.read_text(encoding="utf-8"))
    assert payload["retention_note"] == daily_publish.RETENTION_NOTE
    assert "not a durable archive" in payload["retention_note"]


def test_partial_invalid_with_one_included_still_publishes(monkeypatch, tmp_path, capsys):
    # Per-unit exclusion policy is unchanged: an invalid unit is excluded and
    # the valid one still goes through. Real pre_filter and real gate.
    mocks = _setup_main(monkeypatch, tmp_path)
    units = [_invalid_unit("u2"), _valid_unit("u1")]
    monkeypatch.setattr(daily_publish.collector_adapter, "adapt_daily_brief", lambda brief: units)
    monkeypatch.setattr(daily_publish.pre_filter, "run_pre_filter", _REAL_RUN_PRE_FILTER)
    monkeypatch.setattr(daily_publish.pre_filter, "check_gate_condition", _REAL_CHECK_GATE)

    code = daily_publish.main()

    assert code == 0
    assert "OUTCOME=PUBLISHED exit_code=0" in capsys.readouterr().out
    mocks["publish_post"].assert_called_once_with("post text")


# FAILED

def _boom_preflight(monkeypatch, mocks):
    monkeypatch.setattr(
        daily_publish.linkedin_client,
        "check_token_preflight",
        mock.Mock(side_effect=daily_publish.linkedin_client.LinkedInPublisherError("token expired")),
    )


def _missing_brief(monkeypatch, mocks):
    monkeypatch.setattr(
        daily_publish,
        "parse_args",
        lambda: argparse.Namespace(daily_brief_path="/nonexistent/daily_brief.json"),
    )


def _unparseable_model_response(monkeypatch, mocks):
    monkeypatch.setattr(
        daily_publish.daily_linkedin_author,
        "call_model",
        mock.Mock(side_effect=daily_publish.daily_linkedin_author.AuthorLLMError("not parseable")),
    )


def _publish_error(monkeypatch, mocks):
    monkeypatch.setattr(
        daily_publish.linkedin_client,
        "publish_post",
        mock.Mock(side_effect=daily_publish.linkedin_client.LinkedInPublisherError("LinkedIn 403")),
    )


@pytest.mark.parametrize(
    "break_it",
    [
        pytest.param(_boom_preflight, id="token-preflight"),
        pytest.param(_missing_brief, id="missing-brief-file"),
        pytest.param(_unparseable_model_response, id="model-response-unparseable"),
        pytest.param(_publish_error, id="publish-call-fails"),
    ],
)
def test_unexpected_error_is_failed_exit_1(monkeypatch, tmp_path, capsys, break_it):
    mocks = _setup_main(monkeypatch, tmp_path)
    break_it(monkeypatch, mocks)

    code = daily_publish.main()

    assert code == 1
    assert "OUTCOME=FAILED exit_code=1" in capsys.readouterr().out
    assert _registry_is_empty(tmp_path)


def test_registry_write_failure_after_confirmed_publish_fails_job_and_keeps_url(
    monkeypatch, tmp_path, capsys
):
    mocks = _setup_main(monkeypatch, tmp_path)
    monkeypatch.setattr(
        daily_publish.registry_writer,
        "write_record",
        mock.Mock(side_effect=daily_publish.registry_writer.PublicationRegistryConflictError("disk")),
    )
    outcome_file = tmp_path / "outcome.json"
    monkeypatch.setenv(daily_publish.OUTCOME_PATH_ENV, str(outcome_file))

    code = daily_publish.main()
    out = capsys.readouterr().out

    assert code == 1
    assert "OUTCOME=FAILED exit_code=1" in out
    assert _POST_URL in out
    mocks["publish_post"].assert_called_once_with("post text")
    payload = json.loads(outcome_file.read_text(encoding="utf-8"))
    diagnostics = payload["diagnostics"]
    assert diagnostics["publication"] == "confirmed"
    assert diagnostics["url"] == _POST_URL
    assert diagnostics["persistence"] == "failed"
    assert [f["stage"] for f in diagnostics["persistence_failures"]] == ["registry_record"]
    # The published text is still remembered: persistence steps are independent.
    assert daily_publish.identity_state.load_recent_posts() == ["post text"]


def test_recent_post_append_failure_after_publish_is_reported_not_swallowed(
    monkeypatch, tmp_path, capsys
):
    mocks = _setup_main(monkeypatch, tmp_path)
    monkeypatch.setattr(
        daily_publish.identity_state, "append_recent_post", mock.Mock(side_effect=OSError("read-only fs"))
    )

    code = daily_publish.main()
    out = capsys.readouterr().out

    assert code == 1
    assert _POST_URL in out
    assert "recent_posts" in out
    mocks["publish_post"].assert_called_once_with("post text")
    # The Registry record (the duplicate-publish guard) was still written.
    written = json.loads((tmp_path / "registry" / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert written["gate_status"] == "pass"


def test_existing_block_record_then_publish_reports_persistence_conflict_with_url(
    monkeypatch, tmp_path, capsys
):
    # Real writer: a block record already at this content_id disagrees with
    # the pass record (writer outcome 4). Documents the persistence conflict;
    # it must fail the job with the URL preserved and publish exactly once.
    registry_dir = tmp_path / "registry"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(registry_dir))
    daily_publish.registry_writer.write_record(_block_record())
    record_file = registry_dir / f"{_CONTENT_ID}.json"
    original_bytes = record_file.read_bytes()

    mocks = _run_main_returning_code(monkeypatch, tmp_path)
    out = capsys.readouterr().out

    assert mocks["code"] == 1
    assert "OUTCOME=FAILED exit_code=1" in out
    assert _POST_URL in out
    mocks["publish_post"].assert_called_once_with("post text")
    assert record_file.read_bytes() == original_bytes


def _run_main_returning_code(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["code"] = daily_publish.main()
    return mocks


# Outcome file

def test_outcome_file_is_written_when_env_set_and_not_in_registry_dir(monkeypatch, tmp_path):
    _setup_main(monkeypatch, tmp_path)
    outcome_file = tmp_path / "out" / "outcome.json"
    outcome_file.parent.mkdir()
    monkeypatch.setenv(daily_publish.OUTCOME_PATH_ENV, str(outcome_file))

    daily_publish.main()

    payload = json.loads(outcome_file.read_text(encoding="utf-8"))
    assert payload["outcome"] == "PUBLISHED"
    assert "retention_note" not in payload
    assert [p.name for p in (tmp_path / "registry").iterdir()] == [f"{_CONTENT_ID}.json"]


def test_no_outcome_file_when_env_unset(monkeypatch, tmp_path):
    _setup_main(monkeypatch, tmp_path)
    monkeypatch.delenv(daily_publish.OUTCOME_PATH_ENV, raising=False)

    daily_publish.main()

    assert not list(tmp_path.glob("**/outcome*.json"))


def test_outcome_file_write_failure_does_not_change_exit_code(monkeypatch, tmp_path, capsys):
    _setup_main(monkeypatch, tmp_path)
    monkeypatch.setenv(daily_publish.OUTCOME_PATH_ENV, str(tmp_path / "no" / "such" / "dir" / "o.json"))

    code = daily_publish.main()

    assert code == 0
    assert "WARNING: could not write outcome file" in capsys.readouterr().out


# main()-level coverage of failures that the run()-level tests only cover
# through the exception.

def test_failed_fact_verification_through_main_is_failed_exit_1_before_publish(
    monkeypatch, tmp_path, capsys
):
    mocks, calls = _setup_real_validation(
        monkeypatch, tmp_path, {**_GOOD_CITATION, "supporting_facts": ["other:fact_01"]}
    )

    code = daily_publish.main()

    assert code == 1
    assert "OUTCOME=FAILED exit_code=1" in capsys.readouterr().out
    assert calls == ["validate"]
    assert _registry_is_empty(tmp_path)


def test_unparseable_registry_record_through_main_is_failed_exit_1_and_does_not_publish(
    monkeypatch, tmp_path, capsys
):
    registry_dir = tmp_path / "registry"
    registry_dir.mkdir()
    (registry_dir / f"{_CONTENT_ID}.json").write_text("{not valid json", encoding="utf-8")
    mocks = _setup_main(monkeypatch, tmp_path)

    code = daily_publish.main()

    assert code == 1
    assert "OUTCOME=FAILED exit_code=1" in capsys.readouterr().out
    mocks["publish_post"].assert_not_called()
    mocks["call_model"].assert_not_called()


# --- M10: package before publish, agent fields (SPEC.md requirements 58-62) --


def _package_file(tmp_path):
    # `packages/` is beside the Registry record directory, not inside it.
    return tmp_path / "packages" / f"{_CONTENT_ID}.json"


def test_R_01_package_is_written_where_the_runtime_workflow_commits_it(monkeypatch, tmp_path):
    # The workflow sets REGISTRY_OUTPUT_DIR to <store>/output and commits
    # <store>/packages/ (SPEC.md requirements 58 and 64).
    _setup_main(monkeypatch, tmp_path)
    store = tmp_path / "store"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(store / "output"))

    assert daily_publish.main() == 0

    assert (store / "packages" / f"{_CONTENT_ID}.json").is_file()
    assert not (store / "output" / "packages").exists()


def test_R_01_package_saved_before_publish(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    seen = {}

    def publish(post_text):
        seen["package_existed_at_publish"] = _package_file(tmp_path).exists()
        seen["registry_record_existed_at_publish"] = (
            tmp_path / "registry" / f"{_CONTENT_ID}.json"
        ).exists()
        return _POST_URL

    mocks["publish_post"].side_effect = publish
    assert daily_publish.main() == 0
    assert seen == {"package_existed_at_publish": True, "registry_record_existed_at_publish": False}


def test_R_01_package_exists_when_publish_post_raises(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["publish_post"].side_effect = RuntimeError("linkedin down")

    assert daily_publish.main() == 1

    package = json.loads(_package_file(tmp_path).read_text(encoding="utf-8"))
    assert package["content_id"] == _CONTENT_ID
    assert package["claim_id"] == "u1"
    assert _registry_is_empty(tmp_path)


def test_R_01_failed_package_write_does_not_stop_the_linkedin_publication(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    monkeypatch.setattr(
        daily_publish.cross_post_package, "write_package", mock.Mock(side_effect=OSError("disk full"))
    )

    code = daily_publish.main()

    mocks["publish_post"].assert_called_once_with("post text")
    out = capsys.readouterr().out
    assert code == 1 and "OUTCOME=FAILED" in out
    assert "'stage': 'package'" in out and _POST_URL in out
    # The Registry record is still written: the failure of one persistence step never skips the other.
    assert (tmp_path / "registry" / f"{_CONTENT_ID}.json").exists()


def test_R_13_a_package_written_by_another_run_stops_before_linkedin(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    path = _package_file(tmp_path)
    other = json.dumps({"content_id": _CONTENT_ID, "post": "older"})

    def _another_run_saves_first(prompt):
        path.parent.mkdir(parents=True)
        path.write_text(other, encoding="utf-8")
        return dict(_FIXTURE_RESPONSE)

    mocks["call_model"].side_effect = _another_run_saves_first

    assert daily_publish.main() == 1

    assert path.read_text(encoding="utf-8") == other
    mocks["publish_post"].assert_not_called()
    assert "stored_package_conflict" in capsys.readouterr().out


def test_R_02_package_of_a_published_material_holds_the_run_values(monkeypatch, tmp_path):
    _setup_main(monkeypatch, tmp_path)
    daily_publish.main()

    package = json.loads(_package_file(tmp_path).read_text(encoding="utf-8"))
    assert package["mode"] == "fact" and package["origin"] == "known"
    assert package["date_event"] == "2026-09-24"
    assert package["selected_cluster"] == "r" and package["supporting_facts"] == ["r:fact_01"]
    assert package["gate_policy"] == "bootstrap" and package["gate_version"] == daily_publish.GATE_VERSION
    record = json.loads((tmp_path / "registry" / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert package["claim_id"] == record["claim_id"]
    assert package["agent_ready"] is True


def test_R_03_call_model_is_called_once_per_new_material(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    daily_publish.main()
    mocks["call_model"].assert_called_once()
    # A rerun on the same day finds the pass record and makes no second call.
    daily_publish.main()
    mocks["call_model"].assert_called_once()


def test_R_05_agent_field_failure_does_not_stop_linkedin_and_is_counted(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    bad = dict(_FIXTURE_RESPONSE, claim_status="certain")
    mocks["call_model"].return_value = bad

    code = daily_publish.main()

    mocks["publish_post"].assert_called_once_with("post text")
    out = capsys.readouterr().out
    assert code == 0 and "OUTCOME=PUBLISHED" in out
    assert "agent_not_ready_materials: 1" in out
    assert "agent_not_ready_reason: claim_status_not_allowed" in out
    package = json.loads(_package_file(tmp_path).read_text(encoding="utf-8"))
    assert package["agent_summary"] is None and package["agent_ready"] is False
    assert package["agent_failure_reason"] == "claim_status_not_allowed"
    assert (tmp_path / "registry" / f"{_CONTENT_ID}.json").exists()


def test_R_05_a_crash_inside_the_agent_check_does_not_stop_linkedin(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    monkeypatch.setattr(
        daily_publish.daily_linkedin_author, "validate_agent_fields", mock.Mock(side_effect=KeyError("x"))
    )

    code = daily_publish.main()

    mocks["publish_post"].assert_called_once_with("post text")
    out = capsys.readouterr().out
    assert code == 0 and "agent_not_ready_reason: agent_fields_check_error:KeyError" in out


def test_R_05_a_ready_material_reports_zero_not_ready(monkeypatch, tmp_path, capsys):
    _setup_main(monkeypatch, tmp_path)
    daily_publish.main()
    out = capsys.readouterr().out
    assert "agent_ready: True" in out and "agent_not_ready_materials: 0" in out


def test_R_13_retry_after_a_linkedin_failure_publishes_the_stored_text_without_a_model_call(
    monkeypatch, tmp_path, capsys
):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["publish_post"].side_effect = [RuntimeError("linkedin down"), _POST_URL]

    assert daily_publish.main() == 1
    stored = json.loads(_package_file(tmp_path).read_text(encoding="utf-8"))
    assert stored["post"] == "post text"

    # The retry would get text B if the model were called again.
    mocks["call_model"].return_value = dict(_FIXTURE_RESPONSE, post="Text B from a second generation.")
    assert daily_publish.main() == 0

    mocks["call_model"].assert_called_once()
    assert [c.args[0] for c in mocks["publish_post"].call_args_list] == ["post text", "post text"]
    assert json.loads(_package_file(tmp_path).read_text(encoding="utf-8")) == stored
    assert "no model call" in capsys.readouterr().out
    record = json.loads((tmp_path / "registry" / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert record["gate_status"] == "pass"


def test_R_05_a_linkedin_failure_keeps_the_agent_and_package_diagnostics(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["call_model"].return_value = dict(_FIXTURE_RESPONSE, claim_status="certain")
    mocks["publish_post"].side_effect = RuntimeError("linkedin down")
    monkeypatch.setattr(
        daily_publish.cross_post_package, "write_package", mock.Mock(side_effect=OSError("disk full"))
    )

    assert daily_publish.main() == 1

    out = capsys.readouterr().out
    assert "RuntimeError: linkedin down" in out
    assert "agent_not_ready_materials: 1" in out
    assert "agent_not_ready_reason: claim_status_not_allowed" in out
    assert "'stage': 'package'" in out and "OSError: disk full" in out


def test_R_05_a_placeholder_agent_field_makes_the_material_not_ready(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["call_model"].return_value = dict(_FIXTURE_RESPONSE, limits="TBD")

    assert daily_publish.main() == 0

    assert "agent_not_ready_reason: limits_placeholder" in capsys.readouterr().out
    package = json.loads(_package_file(tmp_path).read_text(encoding="utf-8"))
    assert package["agent_ready"] is False and package["agent_summary"] is None


def test_R_12_a_post_the_public_projection_refuses_is_reported_and_still_published(monkeypatch, tmp_path, capsys):
    mocks = _setup_main(monkeypatch, tmp_path)
    # "fix a" is the fixture commit subject: the post repeats it verbatim.
    mocks["call_model"].return_value = dict(_FIXTURE_RESPONSE, post="I changed one thing: fix a.")

    assert daily_publish.main() == 0

    mocks["publish_post"].assert_called_once()
    out = capsys.readouterr().out
    assert "delivery_refusal: post holds a verbatim commit text" in out


def test_R_12_a_post_the_public_projection_accepts_reports_no_refusal(monkeypatch, tmp_path, capsys):
    _setup_main(monkeypatch, tmp_path)

    assert daily_publish.main() == 0

    assert "delivery_refusal: None" in capsys.readouterr().out


def test_R_02_package_keeps_the_event_date_apart_from_the_publication_date_and_the_internal_terms(
    monkeypatch, tmp_path
):
    _setup_main(monkeypatch, tmp_path)
    daily_publish.main()
    package = json.loads(_package_file(tmp_path).read_text(encoding="utf-8"))
    assert package["date_event"] == "2026-09-24"
    assert package["date_published"] != package["date_event"]
    assert len(package["date_published"]) == 10
    assert package["internal_terms"]["private_repos"] == ["r"]
    assert package["internal_terms"]["commit_texts"] == ["fix a"]
    assert package["internal_terms"]["file_names"] == ["a.py"]


def test_R_13_a_reused_package_names_its_own_claim_in_the_registry_record(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["publish_post"].side_effect = [RuntimeError("linkedin down"), _POST_URL]
    daily_publish.main()
    path = _package_file(tmp_path)
    stored = json.loads(path.read_text(encoding="utf-8"))
    stored["claim_id"] = "stored-claim"
    path.write_text(json.dumps(stored), encoding="utf-8")

    assert daily_publish.main() == 0

    record = json.loads((tmp_path / "registry" / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert record["claim_id"] == "stored-claim"


@pytest.mark.parametrize("content", ["not json", "[]", '"text"', "0", "null", "{}"])
def test_R_13_an_unusable_stored_package_stops_before_the_model_and_linkedin(
    monkeypatch, tmp_path, capsys, content
):
    mocks = _setup_main(monkeypatch, tmp_path)
    path = _package_file(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(content, encoding="utf-8")

    assert daily_publish.main() == 1

    mocks["call_model"].assert_not_called()
    mocks["publish_post"].assert_not_called()
    assert path.read_text(encoding="utf-8") == content
    assert "stored_package_unusable" in capsys.readouterr().out


def test_R_13_a_read_error_on_a_retry_never_publishes_a_second_text(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["publish_post"].side_effect = [RuntimeError("down"), _POST_URL]
    assert daily_publish.main() == 1
    stored = _package_file(tmp_path).read_bytes()
    mocks["call_model"].return_value = dict(_FIXTURE_RESPONSE, post="another post")
    real_read_text = daily_publish.cross_post_package.Path.read_text

    def _denied(path, *args, **kwargs):
        if path == _package_file(tmp_path):
            raise PermissionError("denied")
        return real_read_text(path, *args, **kwargs)

    monkeypatch.setattr(daily_publish.cross_post_package.Path, "read_text", _denied)

    assert daily_publish.main() == 1

    assert mocks["call_model"].call_count == 1
    assert mocks["publish_post"].call_count == 1
    monkeypatch.undo()
    assert _package_file(tmp_path).read_bytes() == stored


_PLANTED_TOKEN = "gh" + "p_" + "C" * 36


@pytest.mark.parametrize("field", ["post", "claim", "limits", "question", "title"])
def test_R_12_a_secret_stops_before_linkedin_and_is_not_saved(monkeypatch, tmp_path, capsys, field):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["call_model"].return_value = dict(_FIXTURE_RESPONSE, **{field: f"I removed {_PLANTED_TOKEN}"})

    assert daily_publish.main() == 1

    mocks["publish_post"].assert_not_called()
    assert not _package_file(tmp_path).exists()
    output = capsys.readouterr()
    assert "secret_scan_blocked" in output.out
    assert _PLANTED_TOKEN not in output.out + output.err


def test_R_12_a_secret_in_a_stored_package_is_not_published_on_retry(monkeypatch, tmp_path):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["publish_post"].side_effect = [RuntimeError("down"), _POST_URL]
    assert daily_publish.main() == 1
    path = _package_file(tmp_path)
    stored = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(dict(stored, post=_PLANTED_TOKEN)), encoding="utf-8")

    assert daily_publish.main() == 1

    assert mocks["publish_post"].call_count == 1


def test_R_12_a_scan_that_cannot_run_stops_before_linkedin(monkeypatch, tmp_path, capsys):
    from habr_draft import secret_scan

    mocks = _setup_main(monkeypatch, tmp_path)
    monkeypatch.setattr(
        secret_scan, "load_patterns", mock.Mock(side_effect=secret_scan.SecretScanError("no rules"))
    )

    assert daily_publish.main() == 1

    mocks["publish_post"].assert_not_called()
    assert "secret_scan_unavailable" in capsys.readouterr().out


def test_R_13_a_stored_package_of_another_mode_stops_before_linkedin_with_a_diagnostic(
    monkeypatch, tmp_path, capsys
):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["publish_post"].side_effect = [RuntimeError("linkedin down"), _POST_URL]
    daily_publish.main()
    path = _package_file(tmp_path)
    stored = json.loads(path.read_text(encoding="utf-8"))
    stored.update(mode="idea_fallback", fact_or_product="Collector", emergent_property="x idea",
                  evidence_to_collect="demand")
    path.write_text(json.dumps(stored), encoding="utf-8")

    assert daily_publish.main() == 1

    assert mocks["publish_post"].call_count == 1
    assert "stored_package_mode_mismatch" in capsys.readouterr().out


@pytest.mark.parametrize("change", [
    {"agent_summary": "text"}, {"agent_summary": [1]}, {"claim_id": None}, {"claim_id": " "},
    {"claim_id": 7},
])
def test_R_13_a_stored_package_with_a_broken_field_stops_before_linkedin(monkeypatch, tmp_path, capsys, change):
    mocks = _setup_main(monkeypatch, tmp_path)
    mocks["publish_post"].side_effect = [RuntimeError("down"), _POST_URL]
    assert daily_publish.main() == 1
    path = _package_file(tmp_path)
    stored = dict(json.loads(path.read_text(encoding="utf-8")), **change)
    path.write_text(json.dumps(stored), encoding="utf-8")

    assert daily_publish.main() == 1

    assert mocks["publish_post"].call_count == 1
    assert "stored_package_unusable" in capsys.readouterr().out


# --- the quiet-day post (ADR-0083): the normal pipeline, other material ------

_QUIET_POST = "Sometimes a job runs every day and nobody notices that it stopped bringing anything new."
_WHY = "the second check fetched no new data and most of its replies were broken"


def _brief(date, commits):
    """A schema 3 brief as Collector writes it; `commits` is [(repo, sha, subject, why)]."""
    repos = sorted({repo for repo, *_ in commits})
    return {
        "schema_version": daily_publish.collector_adapter.DAILY_BRIEF_SCHEMA_VERSION,
        "mode": "fact",
        "date": date,
        "per_repo": [
            {"name": name, "branch": "main", "head_sha": "a", "diffstat": 1, "files_touched": ["src/check.py"],
             "commit_count": sum(1 for repo, *_ in commits if repo == name)}
            for name in repos
        ],
        "commit_messages": [
            {"repo": repo, "sha": sha, "subject": subject, **({"why": why} if why else {})}
            for repo, sha, subject, why in commits
        ],
    }


_DAY_ANSWER = {
    "automation_only_day": True, "post": "", "selected_cluster": "vault", "supporting_facts": [],
    "reasoning": {"fact": "automated only", "tension": "", "design_insight": "", "personal_position": "",
                  "relevant_problem": ""},
}


def _quiet_answer(post=_QUIET_POST, **over):
    return {**_GOOD_CITATION, "post": post, "selected_cluster": "radar", "supporting_facts": ["radar:fact_01"], **over}


def _quiet_day(monkeypatch, tmp_path, *answers, invalid=(), older=None):
    """An automation-only day with one stated decision in the brief of the day
    before. Everything from the adapter to the Registry is real; the model,
    GitHub and LinkedIn are stubs."""
    briefs = tmp_path / "data"
    briefs.mkdir()
    today = _brief("2026-09-24", [("vault", "v1", "scan", None)])
    (briefs / "daily_brief_2026-09-24.json").write_text(json.dumps(today), encoding="utf-8")
    older = older or _brief("2026-09-23", [("radar", "s1", "stop the second check", _WHY)])
    (briefs / "daily_brief_2026-09-23.json").write_text(json.dumps(older), encoding="utf-8")
    (briefs / "daily_brief_2026-09-22.json").write_text("not json", encoding="utf-8")

    state = tmp_path / "state"
    monkeypatch.setattr(daily_publish.registry_writer, "OUTPUT_DIR", str(tmp_path / "output"))
    monkeypatch.setattr(daily_publish.identity_state, "STATE_DIR", str(state))
    monkeypatch.setattr(daily_publish.identity_state, "IDENTITY_STATE_FILE", str(state / "identity_state.json"))
    monkeypatch.setattr(daily_publish.identity_state, "RECENT_POSTS_FILE", str(state / "recent_posts.json"))
    monkeypatch.setattr(
        daily_publish, "parse_args",
        lambda: argparse.Namespace(daily_brief_path=str(briefs / "daily_brief_2026-09-24.json")),
    )
    monkeypatch.setattr(daily_publish, "check_safety_pause_state", lambda: daily_publish.SafetyPauseState.CLOSED)
    monkeypatch.setattr(daily_publish.linkedin_client, "check_token_preflight", lambda: None)
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "_check_repo_visibility", lambda name: True)
    monkeypatch.setattr(daily_publish.write_verdict, "write_outputs", lambda *a, **k: "verdict")
    monkeypatch.setattr(
        daily_publish.collector_adapter, "check_integrity",
        lambda name, branch, head_sha: ("invalid" if name in invalid else "valid", "stubbed"),
    )
    mocks = {"publish_post": mock.Mock(return_value=_POST_URL), "call_model": mock.Mock(side_effect=list(answers))}
    monkeypatch.setattr(daily_publish.linkedin_client, "publish_post", mocks["publish_post"])
    monkeypatch.setattr(daily_publish.daily_linkedin_author, "call_model", mocks["call_model"])
    return mocks


def test_a_quiet_day_publishes_through_the_normal_pipeline(monkeypatch, tmp_path, capsys):
    mocks = _quiet_day(monkeypatch, tmp_path, _DAY_ANSWER, _quiet_answer())

    assert daily_publish.main() == 0

    assert "OUTCOME=PUBLISHED" in capsys.readouterr().out
    mocks["publish_post"].assert_called_once_with(_QUIET_POST)  # no repository link is appended
    prompt = mocks["call_model"].call_args_list[1].args[0]
    assert _WHY in prompt and "Nothing-new guard" in prompt and "https://github.com/" not in prompt
    package = json.loads((daily_publish._package_dir() / f"{_CONTENT_ID}.json").read_text(encoding="utf-8"))
    assert package["agent_ready"] is False and package["agent_failure_reason"] == "linkedin_only_format"
    assert daily_publish.identity_state.load_recent_posts() == [_QUIET_POST]
    assert daily_publish.registry_writer.read_record(_CONTENT_ID).gate_status == "pass"


def test_a_retry_of_a_quiet_day_publishes_the_stored_text(monkeypatch, tmp_path):
    mocks = _quiet_day(monkeypatch, tmp_path, _DAY_ANSWER, _quiet_answer())
    mocks["publish_post"].side_effect = [RuntimeError("LinkedIn is down"), _POST_URL]

    assert daily_publish.main() == 1
    assert daily_publish.main() == 0

    assert [c.args[0] for c in mocks["publish_post"].call_args_list] == [_QUIET_POST, _QUIET_POST]
    assert mocks["call_model"].call_count == 2, "the retry makes no model call"


@pytest.mark.parametrize(
    "answer, reason",
    [
        (_DAY_ANSWER | {"selected_cluster": "radar"}, "nothing new to tell"),
        (_quiet_answer("I stopped checking Radar when it stopped helping."), "repository name"),
        (_quiet_answer(f"I learned that {_WHY}."), "verbatim commit text"),
        (_quiet_answer("I wrote it up at https://example.com for you."), "holds a link"),
    ],
)
def test_a_quiet_day_without_a_usable_post_publishes_nothing(monkeypatch, tmp_path, capsys, answer, reason):
    mocks = _quiet_day(monkeypatch, tmp_path, _DAY_ANSWER, answer)

    assert daily_publish.main() == 0
    out = capsys.readouterr().out

    assert "OUTCOME=SKIPPED_AUTOMATION_ONLY" in out and reason in out
    mocks["publish_post"].assert_not_called()
    assert not daily_publish._package_dir().exists()


def test_decisions_that_fail_the_gate_or_carry_another_date_are_not_told(monkeypatch, tmp_path, capsys):
    mocks = _quiet_day(monkeypatch, tmp_path, _DAY_ANSWER, invalid=("radar",))

    assert daily_publish.main() == 0
    assert "no decision in the window" in capsys.readouterr().out
    assert mocks["call_model"].call_count == 1

    wrong_date = _brief("2026-09-01", [("radar", "s1", "stop the second check", _WHY)])
    briefs = Path(daily_publish.parse_args().daily_brief_path).parent
    (briefs / "daily_brief_2026-09-23.json").write_text(json.dumps(wrong_date), encoding="utf-8")
    assert daily_publish._quiet_day_brief(briefs, "2026-09-24")[0] is None


def test_the_material_of_a_quiet_day_merges_the_briefs_and_tells_a_commit_once(monkeypatch, tmp_path):
    older = _brief("2026-09-23", [("radar", "s1", "stop the second check", _WHY), ("vault", "v0", "scan", None)])
    _quiet_day(monkeypatch, tmp_path, older=older)
    briefs = tmp_path / "data"
    earliest = _brief("2026-09-20", [
        ("radar", "s1", "stop the second check", _WHY), ("radar", "s2", "drop the cache", "it hid errors"),
    ])
    (briefs / "daily_brief_2026-09-20.json").write_text(json.dumps(earliest), encoding="utf-8")

    brief, contexts, names = daily_publish._quiet_day_brief(briefs, "2026-09-24")

    assert [repo["name"] for repo in brief["per_repo"]] == ["radar"]
    assert brief["per_repo"][0]["commit_messages"] == ["stop the second check", "drop the cache"]
    assert [c.repo for c in contexts] == ["radar"] and names == {"radar", "vault"}


def test_a_string_flag_does_not_turn_a_normal_day_into_a_quiet_day(monkeypatch, tmp_path, capsys):
    response = {**_GOOD_CITATION, "automation_only_day": "false"}
    mocks, _ = _setup_real_validation(monkeypatch, tmp_path, response)

    daily_publish.main()
    out = capsys.readouterr().out

    assert "OUTCOME=PUBLISHED" in out and "quiet_day" not in out
    assert daily_publish.daily_linkedin_author.call_model.call_count == 1


def test_a_broken_quiet_answer_fails_the_run(monkeypatch, tmp_path, capsys):
    mocks = _quiet_day(monkeypatch, tmp_path, _DAY_ANSWER, {"post": "x"})

    assert daily_publish.main() == 1

    assert "AuthorLLMError" in capsys.readouterr().out
    mocks["publish_post"].assert_not_called()


def test_a_quiet_post_with_a_secret_is_not_published(monkeypatch, tmp_path, capsys):
    mocks = _quiet_day(monkeypatch, tmp_path, _DAY_ANSWER, _quiet_answer())

    def found(texts):
        raise daily_publish.cross_post_projection.SecretFoundError(["rule-x"])

    monkeypatch.setattr(daily_publish.cross_post_projection, "assert_no_secrets", found)

    assert daily_publish.main() == 1

    assert "secret_scan_blocked" in capsys.readouterr().out
    mocks["publish_post"].assert_not_called()
    assert not daily_publish._package_dir().exists()
