"""Shared builders for the cross_post tests (offline; no model, no network)."""

from datetime import datetime, timezone

from cross_post import package as pkg
from cross_post.projection import PublicConfig

NOW = datetime(2026, 12, 18, 7, 0, 0, tzinfo=timezone.utc)
CONTENT_ID = "linkedin-2026-12-18"
COMMIT_URL = "https://github.com/mikkiola/article-pipeline/commit/" + "a" * 40

FACT_RESPONSE = {
    "post": "I fixed the retry guard today. It saves one failed run in 3 days.",
    "selected_cluster": "article-pipeline",
    "supporting_facts": ["article-pipeline:fact_01"],
    "reasoning": {
        "fact": "f", "tension": "t", "design_insight": "d",
        "personal_position": "p", "relevant_problem": "r",
    },
    "automation_only_day": False,
    "title": "I fixed the retry guard",
    "question": "Does the guard hold for a second day?",
    "claim": "I fixed the retry guard.",
    "claim_status": "observed_fact",
    "limits": "One commit; no run after the fix is observed.",
}

IDEA_RESPONSE = {
    "post": "I could reuse Collector for release notes.",
    "fact_or_product": "Collector",
    "emergent_property": "Release notes from commit telemetry.",
    "evidence_to_collect": "Whether maintainers want it.",
    "title": "Collector could feed release notes",
    "question": "Who would read such release notes?",
    "claim": "Collector data could feed release notes.",
    "claim_status": "hypothesis",
    "limits": "No user has asked for this.",
}

INTERNAL_TERMS = {
    "private_repos": ["secret-private-repo"],
    "commit_texts": ["fix(auth): rotate prod token", "feat(infra): move the vault"],
    "file_names": ["infra/prod.env", "prod.env"],
}

SUMMARY = {k: FACT_RESPONSE[k] for k in ("title", "question", "claim", "claim_status", "limits")}


def make_package(response=None, mode="fact", summary=SUMMARY, failure=None, evidence=None,
                 content_id=CONTENT_ID, internal_terms=None, date_published="2026-12-19"):
    return pkg.build_package(
        content_id=content_id,
        mode=mode,
        response=response or FACT_RESPONSE,
        date_event="2026-12-18",
        date_published=date_published,
        claim_id="u1",
        gate_policy="bootstrap",
        gate_version="v1",
        gate_evaluated_at=NOW,
        evidence=evidence if evidence is not None else {"commits": [COMMIT_URL], "numbers": ["3"]},
        internal_terms=internal_terms if internal_terms is not None else INTERNAL_TERMS,
        agent_summary=None if failure else summary,
        agent_failure_reason=failure,
    )


def make_config():
    return PublicConfig(
        author="Test Author",
        license="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        pages_base_url="https://example.github.io/knowledge",
        ai_disclosure="This text was written with AI assistance and reviewed by its author.",
    )
