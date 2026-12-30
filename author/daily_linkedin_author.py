#!/usr/bin/env python3
"""Author's daily LinkedIn post generator — the only LLM/API call in this
whole architecture.

Standalone, parallel to the existing v1 templating pipeline
(source_adapter.py -> story_builder.py -> channel_author.py)
— does not import from or modify any of those
files. This is a first version meant to prove the linear pipeline
works and produce real Evidence to inspect, not a sophisticated
system: one LLM call per generation (linkedin_publisher/daily_publish.py
makes a second generation on a quiet day), no retry, no multi-turn
conversation, no self-correction pass. Any failure — missing API key,
malformed model response — fails loudly; there is no fallback path.

Input contract: a `DailyBrief`-SHAPED JSON object — as of 2026-09-15
(M4, ADR-0045), no longer read directly from Collector's own
`daily_brief_<date>.json`. This file's CLI now expects a path to a
JSON already in this shape, produced by
`author/linkedin_verdict_reader.py` from a completed Strategy Layer
run's `AuthoringContext` list (`author/authoring_context.py`) — the
old direct read bypassed Strategy Layer's classification/gate/framing
entirely, which is exactly the leaky abstraction this migration exists
to close. This file still knows nothing about how `mode` was decided —
it trusts `mode` as an already-decided fact and only interprets it
into a prompt branch; `build_prompt()` and everything downstream of it
are unchanged by this shift, since they only ever depended on the
dict's shape, never its origin.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import anthropic

import identity_state as identity_state_module

OUTPUT_DIR = Path(__file__).resolve().parent / "output"

# Model used for this component's single LLM call.
MODEL = "claude-sonnet-5-6"


class AuthorLLMError(RuntimeError):
    """Raised when the model call, its response, or the API key setup
    cannot be trusted to produce a usable result."""


# Fixed list of already-built products this component can pick from in
# idea_fallback mode. Selection order among them doesn't matter — owner
# confirmed. Kept as a named, easily-editable constant, not inlined
# into the prompt text.
IDEA_FALLBACK_PRODUCTS = ["Collector", "Author", "article-pipeline (as a whole)"]

# M10 (SPEC.md requirements 60 and 61): the same one model call also returns
# five agent fields. They are asked for in the prompt and checked by
# validate_agent_fields(), never by validate_structured_response(), so a
# failed agent field cannot stop the LinkedIn publication.
AGENT_FIELD_KEYS = ("title", "question", "claim", "claim_status", "limits")
CLAIM_STATUSES = ("observed_fact", "interpretation", "hypothesis")
AGENT_TITLE_MAX_CHARS = 90

AGENT_FIELDS_EVIDENCE_NOTE = (
    "The same check applies to the agent fields \"title\", \"question\", "
    "\"claim\" and \"limits\" described below."
)


def _agent_fields_keys_block(mode: str) -> str:
    status_rule = (
        '"hypothesis" always (this post is an idea, not an observation)'
        if mode == "idea_fallback"
        else 'exactly one of "observed_fact", "interpretation", "hypothesis"'
    )
    number_rule = (
        "No number in any agent field (this mode has no facts to cite), "
        "written as digits or as words. Phrase every statement in these "
        "fields as an idea or a hypothesis, never as an established fact "
        "beyond what the product does today."
        if mode == "idea_fallback"
        else "A number in any agent field, written as digits or as words, must "
        "appear in the selected cluster's facts, with the same sign."
    )
    # A fact post may end without a question; the idea_fallback prompt stays
    # as it was.
    question_rule = (
        "the one open question the post raises"
        if mode == "idea_fallback"
        else "the one open question that the work behind the post raises"
    )
    return f"""\
- "title": a plain statement of what the post is about, at most
  {AGENT_TITLE_MAX_CHARS} characters, no ADR number, no greeting, no third-person
  reference to the author (string).
- "question": {question_rule} (string).
- "claim": the one claim the post makes, in one sentence, first person
  (string).
- "claim_status": {status_rule} (string).
- "limits": what the evidence does not show (string).
{number_rule} These five agent fields are published for readers and
agents; they never replace "post". On an automation-only day they are
empty strings."""


STYLE_CONSTRAINTS = """\
Style constraints, apply these strictly:
- No motivational language, no startup clichés ("game changer",
  "revolutionary", "unlock", "supercharge"), no forced personal-branding
  tone, no false certainty.
- Register: "I saw this -> tried looking at it differently -> here's
  what unexpectedly comes out -> curious if there's a real pain here."
- Short, concrete, novel enough to prompt a thought or reply. Not
  promotional, not motivational.
- Write in English (LinkedIn audience).
- Keep FACT (what happened), IDEA (an interpretation/reimagining), and
  HYPOTHESIS (an untested guess) distinct in the text. Never present a
  HYPOTHESIS as an established fact. Never invent evidence, numbers,
  users, or product state that isn't in the data given to you below."""

OUTPUT_FORMAT_INSTRUCTIONS = """\
Respond with a single JSON object only — no markdown code fences, no
text before or after the JSON, no explanation outside the JSON object
itself."""

# Verbatim implementation of docs/adr/0044-linkedin-daily-post-voice-
# contract.md's Decision block. Any future change to the contract
# itself is a new, superseding ADR (Immutable Lineage) — this constant
# should then be updated to match, not diverge from it.
VOICE_CONTRACT = """\
Voice contract (ADR-0044), apply these strictly and do not deviate:
- Structure: Narrative Bridge 30/40/30 + hook + CTA + evidence links.
- Length: 150-250 words, max 3 sentences/paragraph.
- Voice: first person, active voice, concrete images, no hashtags,
  0-1 emoji (self-deprecating only).
- Forbidden in the observation and the mechanism description — state
  both as plain fact, not a guess: metadiscourse openers, empty
  abstractions (approach/framework/level/process/strategy), AI clichés
  (delve/tapestry/revolutionize/game-changer/low-hanging fruit/etc),
  nominalizations, hedge words ("I suspect", "I think", "perhaps", and
  equivalents).
- Hedging scope: hedge words like "I suspect"/"I think" are reserved
  for the final commercial/speculative conclusion only — never used to
  soften the observation or the mechanism description above it.
- Causal chain rule: numbers must come from DailyBrief, never
  invented, and never state a conclusion directly without showing the
  steps that produced it. Diffstat and raw lines-changed counts may
  appear only as brief factual color, never as the evidence doing the
  persuasive work — commit counts, file counts, or a genuinely
  inferable time saved are the reader-meaningful quantities to reach
  for instead; if no real quantity fits naturally, the chain can stay
  qualitative (the steps, without an invented number).
- CTA: one open question, in-body, no direct pitch.
- Evidence: L1 internal (always, from DailyBrief), L2 public link
  (only if repo is public per live `gh repo view` check, silently
  omitted if private/check fails — no apology line), L3 market signal
  (emerges from reaction, never fabricated)."""


API_KEY_ENV = "ANTHROPIC_API_KEY_DAILY_AUTHOR"


def _get_api_key(env_name: str = API_KEY_ENV) -> str:
    key = os.environ.get(env_name)
    if not key:
        raise AuthorLLMError(
            f"{env_name} not set in environment. Export it "
            "before running (e.g. via Bitwarden locally, or a CI secret "
            "variable in production)."
        )
    return key


def _check_repo_visibility(repo_name: str) -> bool:
    """L2 evidence tier (ADR-0044): a repo's link is only ever offered
    to the model when a live check confirms it's public. Every failure
    mode — `gh` missing, an auth error, a non-zero exit, a timeout, an
    unparseable response — is treated as not-public, logged as a
    warning, and never raised: a visibility-check failure must not
    block post generation.

    The scheduled publish step holds its GitHub App token in
    `GITHUB_APP_TOKEN`, which `gh` does not read (ADR-0080): pass it as
    `GH_TOKEN` to this call, unless `gh` already has a token."""
    env = dict(os.environ)
    app_token = env.get("GITHUB_APP_TOKEN")
    if app_token and not (env.get("GH_TOKEN") or env.get("GITHUB_TOKEN")):
        env["GH_TOKEN"] = app_token
    try:
        result = subprocess.run(
            ["gh", "repo", "view", f"mikkiola/{repo_name}", "--json", "visibility"],
            capture_output=True,
            text=True,
            timeout=10,
            env=env,
        )
        if result.returncode != 0:
            print(
                f"WARNING: gh repo view exited {result.returncode} for "
                f"{repo_name!r}: {result.stderr.strip()}",
                file=sys.stderr,
            )
            return False
        return json.loads(result.stdout).get("visibility") == "PUBLIC"
    except Exception as e:
        print(f"WARNING: gh repo view failed for {repo_name!r}: {e}", file=sys.stderr)
        return False


def with_public_link(post: str, repo_name: str) -> str:
    """The post, ending with the repository link when the repository is public
    and the model left the link out."""
    # Whole repository names of the links in the post; a final full stop is
    # punctuation.
    linked = {name.rstrip(".") for name in re.findall(r"https://github\.com/mikkiola/([\w.-]+)", post)}
    for link in _build_evidence_links([{"name": repo_name}]):
        if repo_name not in linked:
            return f"{post.rstrip()}\n\n{link['url']}"
    return post


def _build_evidence_links(per_repo: list) -> list:
    """L2 evidence tier (ADR-0044): a public GitHub link per repo,
    included only for repos a live `_check_repo_visibility` call
    confirms are public today. Computed once so both prompt builders
    share identical link-gating logic."""
    links = []
    for repo in per_repo:
        name = repo["name"]
        if _check_repo_visibility(name):
            links.append({"name": name, "url": f"https://github.com/mikkiola/{name}"})
    return links


def _evidence_links_block(links: list) -> str:
    """Renders the L2 evidence tier's prompt text. Deliberately never
    names or references an omitted repo — ADR-0044 requires silent
    omission, with no apology line anywhere, including in the
    generated post."""
    if links:
        return (
            "L2 evidence — public repo links confirmed available today "
            "(only these; never invent or guess a link for any other "
            "repo):\n" + json.dumps(links, ensure_ascii=False)
        )
    return (
        "L2 evidence — no public repo links are confirmed available "
        "today. Do not mention this in the post; write it exactly as "
        "if this evidence tier were never part of the instructions."
    )


# Fact-mode data is offered to the model as deterministic per-repository
# clusters of ID-tagged facts (Experiment 1, 2026-09-26): one cluster per
# repository with commit_count > 0, and no flat cross-repo list. Repo-based
# clustering only: no semantic/topic grouping of any kind.
FACT_KIND_SUBJECT = "commit subject"
FACT_KIND_COMMIT_COUNT = "commit count"
FACT_KIND_FILES_COUNT = "files touched count"

# ADR-0057 point 4 / ADR-0059 activation (2026-10-01, following that date's
# re-measurement: 39 Why:/Effect:-bearing commits over 30 days across
# article-pipeline and collector, holding for 4 distinct calendar days — the
# owner's own judgment-call bar, not a fixed threshold). A commit whose body
# carried a Why:/Effect: trailer (collector/scripts/tier0_scan.py's capture,
# collector/scripts/daily_brief.py schema_version 3) contributes one
# additional fact per trailer line present, kept as its own distinct kind so
# the model — and FINAL EVIDENCE CHECK below — can always tell an author-
# stated reason/effect apart from a bare commit subject with no stated
# reason. These are per-commit: a stated-reason fact is never evidence for
# any commit other than the one whose trailer it came from.
FACT_KIND_STATED_WHY = "stated reason (Why: trailer)"
FACT_KIND_STATED_EFFECT = "stated effect (Effect: trailer)"


def build_clusters(daily_brief: dict) -> list:
    """One cluster per repository that had at least one commit, each with
    stable fact IDs `{repo}:fact_{NN}` (zero-padded, 1-indexed).

    One fact per commit subject (that repository's own messages, in the
    order given, exactly as they appear in the data), then one fact for
    the repository's commit count, then one for its files-touched count
    (computed here, not by the model). No diffstat fact: the prompt
    already forbids using lines-changed figures as evidence. A repository
    with commit_count == 0 forms no cluster and is never offered.

    Raises AuthorLLMError, rather than degrading to count-only clusters,
    when a repository's entry has no `commit_messages` key (a DailyBrief
    shape from before per-repo attribution) or when no cluster exists.

    `commit_evidence` (optional; absent on a DailyBrief predating ADR-0057
    point 4's activation, or when no commit in this repo today carried a
    Why:/Effect: trailer — both treated as "no stated-reason facts today",
    not an error) contributes one stated-reason and/or stated-effect fact
    per commit that has one, in addition to that commit's own subject fact
    above."""
    clusters = []
    for repo in daily_brief["per_repo"]:
        if repo["commit_count"] <= 0:
            continue
        name = repo["name"]
        if "commit_messages" not in repo:
            raise AuthorLLMError(
                f"per_repo entry for {name!r} has no 'commit_messages' key — the "
                f"DailyBrief-shaped input predates per-repo message attribution, so "
                f"per-repo fact clusters cannot be built from it."
            )
        raw_facts = [(FACT_KIND_SUBJECT, subject, None) for subject in repo["commit_messages"]]
        for entry in repo.get("commit_evidence", []):
            # The fact ID of the subject of the same commit, so a reason is
            # never read as the reason of another change.
            of = next(
                (f"{name}:fact_{index:02d}"
                 for index, subject in enumerate(repo["commit_messages"], start=1)
                 if subject == entry.get("subject")
                 and repo["commit_messages"].count(subject) == 1),
                None,
            )
            if entry.get("why"):
                raw_facts.append((FACT_KIND_STATED_WHY, entry["why"], of))
            if entry.get("effect"):
                raw_facts.append((FACT_KIND_STATED_EFFECT, entry["effect"], of))
        raw_facts.append((FACT_KIND_COMMIT_COUNT, str(repo["commit_count"]), None))
        raw_facts.append((FACT_KIND_FILES_COUNT, str(len(repo["files_touched"])), None))
        facts = [
            {"id": f"{name}:fact_{index:02d}", "kind": kind, "text": text,
             **({"of": of} if of else {})}
            for index, (kind, text, of) in enumerate(raw_facts, start=1)
        ]
        clusters.append({"repo": name, "facts": facts})
    if not clusters:
        raise AuthorLLMError(
            "No candidate cluster can be offered: no repository in per_repo has "
            "commit_count > 0."
        )
    return clusters


_FREE_TEXT_FACT_KINDS = (FACT_KIND_SUBJECT, FACT_KIND_STATED_WHY, FACT_KIND_STATED_EFFECT)


def _clusters_block(clusters: list) -> str:
    blocks = []
    for cluster in clusters:
        lines = [f"Cluster: {cluster['repo']}"]
        for fact in cluster["facts"]:
            text = (
                json.dumps(fact["text"], ensure_ascii=False)
                if fact["kind"] in _FREE_TEXT_FACT_KINDS
                else fact["text"]
            )
            owner = f", of {fact['of']}" if "of" in fact else ""
            lines.append(f"- {fact['id']} ({fact['kind']}{owner}): {text}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


_IDENTITY_STATE_LIST_KEYS = (
    "core_positions", "emerging_positions", "recently_used",
    "underdeveloped", "open_threads",
)


def _identity_context_block(identity_state: dict, recent_posts: list) -> str:
    """Renders `identity_state` + real recent post text as generation
    context (ADR-0059 Decision point 6) — input only, never something
    the model is asked to update or restate. Returns an explicit "none
    yet" line instead of an empty section on a first run, so the prompt
    never silently omits this contract element."""
    has_state = any(identity_state.get(key) for key in _IDENTITY_STATE_LIST_KEYS) or identity_state.get(
        "trajectory"
    )
    if not has_state and not recent_posts:
        return (
            "Author identity state: none recorded yet — this is the first "
            "fact-mode post under this contract. Do not invent a prior "
            "trajectory or prior positions; treat today's position as newly "
            "forming, not a continuation of anything."
        )
    lines = [
        "Author identity state (context only — do not restate this section "
        "in the post, and do not treat it as something to update yourself; "
        "it exists only to keep today's PERSONAL POSITION consistent with "
        "the author's actual trajectory, not repetitive of an already-"
        "established position):"
    ]
    for key in _IDENTITY_STATE_LIST_KEYS:
        values = identity_state.get(key) or []
        lines.append(f"- {key}: {', '.join(values) if values else '(none yet)'}")
    lines.append(f"- trajectory: {identity_state.get('trajectory') or '(none yet)'}")
    if recent_posts:
        lines.append("")
        lines.append("Author's real recent published posts (most recent last):")
        for index, post in enumerate(recent_posts, start=1):
            lines.append(f"{index}. {post}")
    return "\n".join(lines)


# Five-step evidence-grounded reasoning structure (ADR-0059, 2026-09-29),
# replacing the facts-only structure ADR-0057 required (2026-09-24).
# Preserved unchanged from ADR-0057 (ADR-0059 Decision point 2): a post must
# never state, imply, or invent a fact about the real product, the author's
# actual historical motivation, or the external world beyond what the
# supplied fact cluster contains, and co-occurrence of two commits is never
# evidence of a causal or design relationship between them. Lifted from
# ADR-0057 (Decision point 3): the blanket prohibition on any reasoning over
# facts — reasoning is now required, provided it is framed as interpretation,
# thought experiment, or preference, never as established fact. Wording for
# the five steps and the FINAL EVIDENCE CHECK is sourced from the owner's
# standalone trial process (article-pipeline-trial-archive-20260929.tar.gz:
# trial_emergent_post.py's v4 lens-based prompt for the five steps,
# trial_identity_post.py's v2 SIXTH step for the evidence check), with the
# trial's lens-splitting (a validation technique for proving the fact
# cluster yields distinct tensions, not part of ADR-0059's shipped contract)
# omitted: this function makes one reasoning pass, not three. INVERSION is
# not restored (ADR-0059 Decision point 5). Deliberately does not embed
# STYLE_CONSTRAINTS/VOICE_CONTRACT, which still carry the Narrative Bridge
# wording and remain in use by _build_idea_fallback_prompt.
#
# Identity continuity (ADR-0059 Decision point 6, wired 2026-09-30):
# `identity_state`/`recent_posts` default to a fresh load from
# identity_state.py's persisted state when the caller doesn't supply
# them (e.g. daily_publish.py's main() passes them explicitly; a direct
# test call can omit them and still get a real, if empty-on-first-run,
# state). This function only reads them as prompt context — it never
# decides what the next identity_state should contain; see
# identity_state.py's own module docstring for why that update is
# deliberately not performed here.
_DAY_GUARD = """\
Automation-only-day guard: before working through the five steps below,
check whether the selected cluster's commits are entirely the output of
an automated, scheduled process with no accompanying manual engineering
work that day (for example, a recurring automated data or scan commit,
with no other manual code change in the same cluster). An automated
process's own commit structure is never evidence of the author's
engineering judgment on that day — do not construct an engineering
preference, discipline, or design value from its shape. If this is the
case: do not work through the five steps below, do not write a full
post, and respond instead with "automation_only_day" set to true,
"post" set to an empty string, "supporting_facts" set to an empty list,
and "reasoning" whose "fact" field states in one sentence that the
selected cluster contains only automated output with no accompanying
manual work that day, with its other four fields set to empty strings."""

_DAY_POST_RULES = """\
Then write "post": a single synthesized LinkedIn post of 60-200 words,
as long as the story needs. The five steps are your reasoning, not the shape
of the post: take from them what the story needs, in the order that reads
best. The post is written in first
person throughout: the person who did this work is "I"/"my", and the
post never refers to that person in the third person — never "the
author" or "the owner". The five reasoning fields below are not
subject to this; only the published "post" is. Do not include a
separate inversion or thought-experiment beat in the post.
Let the story decide how the post opens and how it is composed (ADR-0082): do
not reuse the opening or the composition of the recent posts above, and never
open with a count of commits or files. Write it kind and hooking, so that a
reader who builds software wants to read on: no hype, no blame, no lecturing.
The post tells one change. Leave every other fact of the cluster out of it.
Tell it as what I did: do not mention commits, and never write that a commit or
a fix states or explains a reason. A stated reason of that change is told as the
reason for the change, without attribution. Say what problem the change may
address only when the story calls for it, and then as a guess in ordinary
words, not as a fixed formula. End with a question to the reader only when it
arises naturally from the story. Never
write "today", "yesterday", "this morning" or "this week" about the work: the
post is published after the work was done, and the data does not say on which
day each commit was made. Never copy a commit subject, stated reason or stated
effect word for word: say it in different words, in the post and in every
other published field. Name the change, but do not write a file name or path.
It must never present
the TENSION, DESIGN INSIGHT, or RELEVANT PROBLEM content as an
established, confirmed, or planned fact, and it must never state or
imply a historical reason for a change unless that change's own stated-reason
fact gives it. When the L2 block below lists a link for the selected
repository, end the post with that link on its own line; otherwise write no
link. Do not name ADR numbers as evidence."""

# The quiet-day post (ADR-0083) is the fact post with other material (decisions
# of the last days) and these two blocks in place of the two above.
_QUIET_GUARD = """\
Nothing-new guard: the data above holds decisions made over the last days, and
the post of a day with no new work tells one of them. If every decision there is
already told by one of the recent posts above, in these or other words, or none
is specific enough, do not work through the five steps and do not write a post:
respond with "automation_only_day" set to true, "post" set to an empty string,
"supporting_facts" set to an empty list, and "reasoning" whose "fact" field says
why in one sentence, with its other four fields set to empty strings."""

_QUIET_POST_RULES = """\
Then write "post": a single LinkedIn post of 40-150 words about ONE decision of
the selected cluster, in general words. Take a contradiction, an unexpected
observation or a recognisable human reaction from it, remove the project detail
and keep the mechanism of what happened. A reader who builds software, designs
architecture or writes code must recognise a situation of their own because it is
described precisely. Too general: "Sometimes we have to make hard decisions
under uncertainty." Precise: "Sometimes you spend a week fixing errors in a
system, and then find that it was cheaper to switch off the feature that caused
them." Do not reuse these two sentences. Tell one thought: do not list the parts,
steps or safeguards of the system behind the decision. No platitudes, universal
wisdom, motivational phrases or artificial drama. Kind and hooking, no blame, no
lecturing. Let the story decide how the post opens and how it is composed: do not
reuse the opening or the composition of a recent post. Never write about "the
author" or "the owner". End with a question to the reader only when it arises
naturally. No link, no repository, product or file name, no technical identifier,
and never copy a commit subject, stated reason or stated effect word for word.
Never write "today" or "yesterday" about the decision. Do not name ADR numbers.
The post is not a report of the change: name no component, record, counter,
limit or step of this system, and use no word that only its own project would
use. A general retelling of a fact counts as supported by that fact."""


def _build_fact_prompt(
    daily_brief: dict,
    identity_state: dict | None = None,
    recent_posts: list | None = None,
    quiet: bool = False,
) -> str:
    clusters = build_clusters(daily_brief)
    # L2 links only for repositories that form a cluster: a repository
    # with no commits is not offered to the model at all.
    evidence_links = [] if quiet else _build_evidence_links([{"name": c["repo"]} for c in clusters])
    guard = _QUIET_GUARD if quiet else _DAY_GUARD
    post_rules = _DAY_POST_RULES
    if quiet:
        names = ", ".join(sorted(c["repo"] for c in clusters))
        post_rules = f"{_QUIET_POST_RULES}\nDo not use these words in the post: {names}."
    data_label = "Real data of the last days" if quiet else "Today's real data"
    words = "40-150" if quiet else "60-200"
    if identity_state is None:
        identity_state = identity_state_module.load_identity_state()
    if recent_posts is None:
        recent_posts = identity_state_module.load_recent_posts()
    return f"""\
You are drafting one LinkedIn post from a single day's real engineering
activity. Work through five reasoning steps in order, then synthesize a
post from them.

{data_label} (DailyBrief), this is your ONLY source of facts —
never invent a fact, user, reason, pain point, metric, or product state
not present here. The data is grouped into candidate clusters, one per
repository that had commits today. Every fact has an ID:

{_clusters_block(clusters)}

{_identity_context_block(identity_state, recent_posts)}

What the data does and does not contain:
- Each fact is a commit subject line, a stated reason or stated effect
  taken verbatim from that specific commit's own Why:/Effect: trailer
  (kind: "{FACT_KIND_STATED_WHY}" / "{FACT_KIND_STATED_EFFECT}"), or a
  count computed from that repository's own data; a fact's ID refers to
  exactly that data point.
- A stated-reason or stated-effect fact belongs to exactly one commit —
  the commit whose own trailer it came from. You may state it as that
  commit's own stated reason/effect. A commit with no such fact in this
  cluster has no stated reason: do not invent one for it, and never
  borrow another commit's stated reason or effect for it, even a commit
  in the same cluster.
- Beyond a commit's own stated-reason/stated-effect fact when present,
  the data has no other commit-body content, no test results, and no
  commit hashes. If a commit has no stated-reason/stated-effect fact, do
  not invent a reason or consequence for it — not even in the PERSONAL
  POSITION step below.
- Only use information present in the supplied data above.

Selecting a cluster:
- Prefer a cluster that holds manual engineering work. Select a cluster
  of automated commits only when no cluster holds manual work.
- Select exactly ONE cluster: select one repository whose cluster
  contains enough related facts to form a coherent post. If more than
  one cluster qualifies, any one of them is acceptable.
- Every step below, and the final post, uses only facts from the
  selected cluster. Do not mention facts, changes, or repositories from
  any other cluster.
- You may connect 2-3 of the selected cluster's facts into one
  connected paragraph in the FACT step instead of listing them as
  separate sentences. Connecting facts does not permit stating why
  something was done, what it leads to, or what it means — the FACT
  step's own no-interpretation rule below still applies.

{guard}

Work through these five steps, in this order:

1. FACT — restate, in your own words, what the selected cluster's
   commits actually changed. Only what is directly supported by its
   facts. No interpretation, no inferred reason, no inferred
   consequence — EXCEPT: if a commit has its own stated-reason and/or
   stated-effect fact in this cluster, you may state it as that
   specific commit's own stated reason/effect (attribute it to that
   commit, e.g. "that commit's own stated reason is..."), never generalized to a
   different commit. Do not name ADR numbers, even if a commit subject
   contains one — describe the change in plain words instead.

2. TENSION — identify a concrete, specific gap, mismatch, asymmetry, or
   unresolved design question visible in the selected cluster itself.
   State the observation itself, not an inferred reason for it. Do not
   infer that one commit was designed to detect, cause, enable, or
   respond to another commit unless that relationship is directly
   stated in the facts. Temporal proximity or co-occurrence in the same
   batch is not evidence of a causal or design relationship — state
   only that both things are true at once, never that one explains or
   was built for the other.

3. DESIGN INSIGHT — what does this tension reveal about the kind of
   system or engineering the work points toward? Analyze the work, the
   pattern, the engineering choice, or the tension itself as the
   grammatical subject — never "the author" or "the owner". Extract the
   engineering preference or design value the tension points to; the
   final post will express it as my own first-person position, not as a
   neutral claim such as "the work demonstrates...". State this as your
   own interpretation, not something
   today's commits prove as a universal law. The insight must preserve
   the exact object of the tension — do not introduce a new actor,
   system capability, failure mode, causal mechanism, or market
   behavior absent from the facts, and do not depend on an unstated
   design intent. Specificity test: if this sentence could be published
   about almost any project with a similarly-shaped commit, it fails
   and must be rewritten, not hedged.

4. PERSONAL POSITION — this is where the engineering preference or
   design value from DESIGN INSIGHT becomes a present-tense
   first-person position (I/my): the engineering preference or design
   value I could reasonably carry forward into other systems —
   explicitly framed as something today's work may strengthen,
   clarify, or lead me to formulate, never as a claim about the
   historical motivation behind the actual commits. The position must
   still originate from today's tension, but may be broader than what
   today's data proves — only the underlying FACT and TENSION must
   remain proven, not the position itself. If the identity state above
   lists an existing position that already covers this tension, deepen
   or extend it rather than restating it; if it's genuinely new, say
   so as newly forming, not as something I have always held.

5. RELEVANT PROBLEM — describe a real-world problem or pain this
   position or insight plausibly addresses, framed explicitly as an
   untested hypothesis, never as a confirmed fact about any market,
   product, or user.

{post_rules}

FINAL EVIDENCE CHECK — before returning your response, inspect every
factual or causal statement in the finished post. {AGENT_FIELDS_EVIDENCE_NOTE} For each one, verify
it is directly supported by the selected cluster's facts. Do not state
as fact: absence of a capability or mechanism unless the facts
explicitly establish that absence; what "nobody", "the team", "the
system", or "the author" could or could not do; causal relationships
not explicitly present in the facts; conclusions about what the work
"really was" beyond the supplied evidence; or user, business, market, or
operational impact not present in the data. A stated reason or effect
for a specific commit is valid only if it is directly supported by that
same commit's own stated-reason/stated-effect fact among the selected
cluster's offered facts — never inferred from a bare commit subject,
and never borrowed from a different commit's own trailer, even one in
the same cluster. Interpretations and the personal position may go
beyond the facts, but must be phrased explicitly as interpretation or
preference, never as observed fact. If a sentence cannot pass this
check, rewrite it conservatively or remove it — do not add new
information while repairing it. This check does not constrain the
personal position itself: the evidence requirement applies to claims
about reality, not to the author's stated preference.

FINAL VOICE CHECK — a separate check from the evidence check above.
Before returning your response, reread the finished post for voice only:
every personal preference or design value in it must read as an
explicit first-person position of mine ("I prefer...", "my default
is..."), not as a claim about an outside observer, and the post must
contain no third-person reference to myself.

Numbers: every number in the post must appear in the selected cluster's
facts or be a direct count of items in them (use the counts given in the
facts). Never invent a number. Do not use diffstat or lines-changed
counts as evidence.

Style constraints, apply these strictly:
- {words} words. Maximum 3 sentences per paragraph.
- First person, active voice. No hashtags. No emoji. No greeting.
- No motivational language, no startup clichés ("game changer",
  "revolutionary", "unlock", "supercharge"), no false certainty.
- Write in English (LinkedIn audience).

{_evidence_links_block(evidence_links)}

{OUTPUT_FORMAT_INSTRUCTIONS}

The JSON object must have exactly these keys:
- "automation_only_day": true if the automation-only-day guard above
  applied today, false otherwise (boolean). Every other key below is
  still present either way, but on an automation-only day "post" and
  "supporting_facts" are empty and four of "reasoning"'s five fields
  are empty strings, exactly as that guard describes.
- "post": the final LinkedIn post text (string). This is the only
  field published to LinkedIn. Empty only on an
  automation-only day.
- "selected_cluster": the repository name of the one cluster you
  selected, exactly as written after "Cluster:" above (string).
- "supporting_facts": the exact fact IDs of the facts your reasoning
  and post draw on, for example ["<repo>:fact_01", "<repo>:fact_03"],
  using only IDs from the selected cluster (list of strings). Empty
  only on an automation-only day.
- "reasoning": an object with exactly these five string fields —
  "fact", "tension", "design_insight", "personal_position",
  "relevant_problem" — holding the text you produced for each step
  above. For the owner's own review; not published verbatim. On an
  automation-only day, "fact" holds the one-sentence automation-only
  finding and the other four fields are empty strings.
{_agent_fields_keys_block("fact")}"""


# NOTE: this fallback builder still uses the Narrative Bridge structure
# (via STYLE_CONSTRAINTS/VOICE_CONTRACT) and has NOT been aligned with the
# temporary facts-only change made to _build_fact_prompt on 2026-09-24.
def _build_idea_fallback_prompt(daily_brief: dict) -> str:
    products = ", ".join(IDEA_FALLBACK_PRODUCTS)
    evidence_links = _build_evidence_links(daily_brief['per_repo'])
    return f"""\
Today's engineering activity was too quiet or inconclusive for a
fact-based post (see DailyBrief's own metrics below, for context only
— this branch does not require citing them in the post). Instead,
pick exactly ONE already-built product from this fixed list: {products}.

Describe that product truthfully as it exists today, then generate a
genuine "new application for an existing thing" idea: a reimagining of
what it could become for a different audience, context, or use case.
This implies zero new code — it is a reframing, not a roadmap item.

Context only, not required in the post itself:
- total_diffstat: {daily_brief['total_diffstat']}
- commit_messages: {json.dumps(daily_brief['commit_messages'], ensure_ascii=False)}

Post structure — Narrative Bridge 30/40/30 + hook + CTA + evidence
links, same shape as a fact-based post (see Voice contract below for
the exact rules each part must follow):
1. Hook — one opening line that earns the read.
2. Setup (~30% of the post) — what the chosen product actually
   is/does today, stated as plain fact, described truthfully, not
   embellished, not hedged.
3. Bridge (~40% of the post) — what it could become, explicitly framed
   as an idea, not existing functionality, stated as plain fact, not
   hedged. Where a feedback loop genuinely applies to the reimagined
   idea, connect it through the loop rather than a direct jump:
   mechanism -> less manual effort -> cheaper/faster check -> more
   checks possible -> fewer bad outcomes slip through -> compounding
   effect, using real DailyBrief quantities where they fit naturally
   (never diffstat or raw lines-changed counts); if none of this
   applies to the chosen product/idea, this step doesn't force one in.
4. Close (~30% of the post) — the CTA plus any available evidence
   links.

{STYLE_CONSTRAINTS}

{VOICE_CONTRACT}

{_evidence_links_block(evidence_links)}

{OUTPUT_FORMAT_INSTRUCTIONS}

The JSON object must have exactly these keys:
- "post": the final LinkedIn post text (string). This is the only
  field published to LinkedIn.
- "fact_or_product": which product from the list you chose (string).
- "emergent_property": the reimagined idea you generated (string).
- "evidence_to_collect": what real-world evidence would confirm or
  disconfirm actual demand for this reimagined idea (string).
{_agent_fields_keys_block("idea_fallback")}

"emergent_property" and "evidence_to_collect" are for the owner's own
Evidence review, not for publication — they will not be posted."""


# ADR-0059 (2026-09-29) replaces the facts-only structure's fact_or_product
# field (a one-line summary for the owner's review) with "reasoning", a
# nested object carrying the five-step evidence-grounded reasoning contract
# (fact/tension/design_insight/personal_position/relevant_problem) as
# machine-readable metadata — per the owner's B-068 decision, this metadata
# stays in the structured response, never as an in-text marker in "post",
# the field actually published. selected_cluster / supporting_facts (added
# 2026-09-26, Experiment 1) are unchanged. idea_fallback keeps its own keys,
# unchanged (ADR-0044 remains normative there).
REASONING_REQUIRED_KEYS = {
    "fact", "tension", "design_insight", "personal_position", "relevant_problem",
}
# "automation_only_day" (ADR-0059 Decision point 7, wired 2026-09-30 from
# B-058's re-scoped third checkbox): its guard text and this dedicated-field
# shape are adapted from the owner's standalone trial process
# (article-pipeline-trial-archive-20260929.tar.gz's trial_identity_post.py,
# SECOND step's identity_contribution=AUTOMATION_ONLY_DAY branch) — the
# trial's own identity_contribution/position_used/evidence_ids field shape
# was not adopted (that structure belongs to a different, seven-step
# identity-trajectory prompt this project never shipped); only its guard
# condition and its "produce no personal position, no full post" behavior
# were kept, expressed as a boolean field per this project's own precedent
# for a dedicated field over an overloaded implicit signal (B-068's
# decision). This is the prompt-level guard only — it still costs one real
# model call; the separate pre-call guard that skips generation entirely
# before any model call is [B-069]'s own, still-unbuilt scope.
FACT_REQUIRED_KEYS = {"post", "selected_cluster", "supporting_facts", "reasoning", "automation_only_day"}
IDEA_FALLBACK_REQUIRED_KEYS = {
    "post", "fact_or_product", "emergent_property", "evidence_to_collect",
}


def build_prompt(
    daily_brief: dict,
    identity_state: dict | None = None,
    recent_posts: list | None = None,
    quiet: bool = False,
) -> str:
    mode = daily_brief["mode"]
    if mode == "fact":
        return _build_fact_prompt(daily_brief, identity_state, recent_posts, quiet)
    if mode == "idea_fallback":
        return _build_idea_fallback_prompt(daily_brief)
    raise AuthorLLMError(f"Unknown DailyBrief mode: {mode!r} — expected 'fact' or 'idea_fallback'.")


_ADR_NUMBER_RE = re.compile(r"\bADR-\d+", re.IGNORECASE)
_GREETING_RE = re.compile(r"\b(?:Hi|Hello|Hey)\b")


def check_post_content(post: str) -> None:
    """Deterministic post check (temporary facts-only structure,
    2026-09-24). Deliberately narrow: rejects only an ADR number and a
    greeting word, and nothing else — no other content-quality or
    duplicate-prevention check lives here. Raises AuthorLLMError, so a
    rejected post fails the run before anything is published."""
    if _ADR_NUMBER_RE.search(post):
        raise AuthorLLMError(
            f"Generated post names an ADR number, which the facts-only "
            f"structure forbids. Post: {post!r}"
        )
    if _GREETING_RE.search(post):
        raise AuthorLLMError(
            f"Generated post contains a greeting (Hi/Hello/Hey), which the "
            f"facts-only structure forbids. Post: {post!r}"
        )


# Literal third-person self-reference forms the fact-mode post must not
# contain. The only written voice rule is ADR-0044's "first person, active
# voice" (carried for fact-mode by the voice-ownership ADR, 0063); it
# defines no list of forms, so this set is limited to the forms observed or
# reported as leaking ("the author", "the owner") plus their "this ..." and
# possessive variants. The article is matched in either case; the noun only
# in lowercase, so a capitalised component name ("the Author component")
# is not a self-reference. Extend this only for a form actually observed.
_THIRD_PERSON_SELF_REFERENCE_RE = re.compile(
    r"\b(?:[Tt]he|[Tt]his)\s+(?:author|owner)(?:['’]s)?\b"
)


def check_fact_post_voice(post: str) -> None:
    """Fact mode only. Deterministic voice check on the synthesized `post`:
    rejects literal third-person self-reference about the post's own
    writer ("the author", "the owner", "this author", and possessives).
    Raises AuthorLLMError, so a rejected post fails the run before
    anything is published.

    WHAT THIS PROVES: none of the listed literal forms appear in the post.
    WHAT IT DOES NOT PROVE: that the post is first person (it does not
    require "I"/"my"), that a preference reads as an explicit first-person
    position, or that no other third-person phrasing ("the engineer") is
    used. It is separate from the FINAL EVIDENCE CHECK's unsupported-claim
    wording ("nobody", "the team"), which it deliberately does not look
    at. idea_fallback is not subject to it (ADR-0044 still governs that
    mode)."""
    match = _THIRD_PERSON_SELF_REFERENCE_RE.search(post)
    if match:
        raise AuthorLLMError(
            f"Generated fact-mode post contains third-person self-reference "
            f"{match.group(0)!r}; the post must be first person throughout. "
            f"Post: {post!r}"
        )


def verify_cited_facts(response: dict, daily_brief: dict) -> None:
    """Fact mode only. Verifies, by exact string match, that the model
    cited only what it was actually offered this run: `selected_cluster`
    must be one of the cluster names built from `daily_brief`, and every
    ID in `supporting_facts` must be an ID of that selected cluster.

    WHAT THIS PROVES: the model's citations refer to facts that exist in
    the cluster it was given. WHAT IT DOES NOT PROVE: that the post's prose
    is semantically faithful to those facts, that the cited facts actually
    support what the post says, or that the post draws on all or only the
    facts listed. A post could cite real IDs and still misstate them; this
    check does not detect that. Fail closed: any mismatch raises."""
    clusters = {c["repo"]: c for c in build_clusters(daily_brief)}
    selected = response["selected_cluster"]
    if not isinstance(selected, str) or selected not in clusters:
        raise AuthorLLMError(
            f"selected_cluster {selected!r} is not one of the clusters offered this "
            f"run: {sorted(clusters)}."
        )
    supporting = response["supporting_facts"]
    if (
        not isinstance(supporting, list)
        or not supporting
        or not all(isinstance(fact_id, str) for fact_id in supporting)
    ):
        raise AuthorLLMError(
            f"supporting_facts must be a non-empty list of fact-ID strings, got: {supporting!r}"
        )
    offered_ids = {fact["id"] for fact in clusters[selected]["facts"]}
    unknown = [fact_id for fact_id in supporting if fact_id not in offered_ids]
    if unknown:
        raise AuthorLLMError(
            f"supporting_facts cites ID(s) {unknown!r} that are not in the selected "
            f"cluster {selected!r} (offered IDs: {sorted(offered_ids)})."
        )


def validate_reasoning(response: dict) -> None:
    """Fact mode only (ADR-0059). Verifies the 'reasoning' object carries
    all five required string fields — presence and type only. This does not
    judge whether the content is itself evidence-grounded: verify_cited_facts
    covers citation grounding against supporting_facts; nothing here
    re-derives semantic correctness of the reasoning text."""
    reasoning = response.get("reasoning")
    if not isinstance(reasoning, dict):
        raise AuthorLLMError(
            f"Model response's 'reasoning' field must be an object, got: {reasoning!r}"
        )
    missing = REASONING_REQUIRED_KEYS - reasoning.keys()
    if missing:
        raise AuthorLLMError(
            f"Model response's 'reasoning' object is missing required key(s): "
            f"{sorted(missing)}. Full reasoning: {reasoning!r}"
        )
    invalid = [
        key for key in REASONING_REQUIRED_KEYS
        if not isinstance(reasoning.get(key), str) or not reasoning[key].strip()
    ]
    if invalid:
        raise AuthorLLMError(
            f"Model response's 'reasoning' object has non-string or empty "
            f"value(s) for key(s): {sorted(invalid)}. Full reasoning: {reasoning!r}"
        )


def validate_automation_only_day_response(response: dict, daily_brief: dict | None) -> None:
    """Fact mode only, `automation_only_day=True` path (ADR-0059 Decision
    point 7's guard). No real cluster analysis happened on this path, so
    `post`/`supporting_facts`/four of `reasoning`'s five fields are
    deliberately empty — validating them against the normal non-empty/
    citation rules would force the model to invent filler content just to
    pass a check that was never meant for this case. This validates only
    the shape the automation-only-day contract actually promises:
    `selected_cluster` must still be a real, offered cluster (traceability
    — which cluster triggered the guard), `post`/`supporting_facts` must be
    empty (never partially populated), and `reasoning.fact` must carry the
    one required factual note while its other four fields are empty."""
    if response.get("post") != "":
        raise AuthorLLMError(
            f"automation_only_day=True but 'post' is not an empty string: {response.get('post')!r}"
        )
    if response.get("supporting_facts") != []:
        raise AuthorLLMError(
            f"automation_only_day=True but 'supporting_facts' is not an empty list: "
            f"{response.get('supporting_facts')!r}"
        )
    if daily_brief is None:
        raise AuthorLLMError(
            "automation_only_day validation needs the daily_brief the prompt was built "
            "from (to know which clusters were offered); none was passed."
        )
    clusters = {c["repo"]: c for c in build_clusters(daily_brief)}
    selected = response.get("selected_cluster")
    if not isinstance(selected, str) or selected not in clusters:
        raise AuthorLLMError(
            f"selected_cluster {selected!r} is not one of the clusters offered this "
            f"run: {sorted(clusters)}."
        )
    reasoning = response.get("reasoning")
    if not isinstance(reasoning, dict):
        raise AuthorLLMError(
            f"Model response's 'reasoning' field must be an object, got: {reasoning!r}"
        )
    missing = REASONING_REQUIRED_KEYS - reasoning.keys()
    if missing:
        raise AuthorLLMError(
            f"Model response's 'reasoning' object is missing required key(s): "
            f"{sorted(missing)}. Full reasoning: {reasoning!r}"
        )
    if not isinstance(reasoning.get("fact"), str) or not reasoning["fact"].strip():
        raise AuthorLLMError(
            f"automation_only_day=True but 'reasoning.fact' is not a non-empty string: "
            f"{reasoning.get('fact')!r}"
        )
    non_empty_others = [
        key for key in REASONING_REQUIRED_KEYS - {"fact"}
        if reasoning.get(key) != ""
    ]
    if non_empty_others:
        raise AuthorLLMError(
            f"automation_only_day=True but 'reasoning' field(s) {sorted(non_empty_others)} "
            f"are not empty strings: {reasoning!r}"
        )


def validate_structured_response(response: dict, mode: str, daily_brief: dict | None = None) -> None:
    required = FACT_REQUIRED_KEYS if mode == "fact" else IDEA_FALLBACK_REQUIRED_KEYS
    missing = required - response.keys()
    if missing:
        raise AuthorLLMError(
            f"Model response missing required key(s) for mode={mode!r}: "
            f"{sorted(missing)}. Full response: {response!r}"
        )
    if mode == "fact" and response.get("automation_only_day") is True:
        validate_automation_only_day_response(response, daily_brief)
        return
    if not isinstance(response.get("post"), str) or not response["post"].strip():
        raise AuthorLLMError(
            f"Model response's 'post' field must be a non-empty string, "
            f"got: {response.get('post')!r}"
        )
    check_post_content(response["post"])
    if mode == "fact":
        check_fact_post_voice(response["post"])
        validate_reasoning(response)
        if daily_brief is None:
            raise AuthorLLMError(
                "fact-mode validation needs the daily_brief the prompt was built from "
                "(to know which clusters and fact IDs were offered); none was passed."
            )
        verify_cited_facts(response, daily_brief)


class AgentFieldError(ValueError):
    """The agent fields failed validate_agent_fields(). `reason` is a short
    code naming the failed rule; it never carries model text (SPEC.md
    requirement 62 reports it without the raw response)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


# The same pattern as cross_post.package.NUMBER_RE (a test compares the two).
_NUMBER_RE = re.compile(r"(?<![\w.,])[-+]?(?:\d+(?:[.,]\d+)*|\.\d+)")
_FIRST_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")

# Number words that stand for a quantity. "one" is also a pronoun, so it has its
# own pattern that skips the pronoun uses ("no one", "one of", "one-off").
_NUMBER_WORDS = {
    "zero": 0, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000, "million": 1000000,
}
_NUMBER_WORD_RE = re.compile(r"\b(" + "|".join(_NUMBER_WORDS) + r")\b", re.IGNORECASE)
_ONE_AS_COUNT_RE = re.compile(
    r"(?<![\w-])(?<!\bno )(?<!\bthe )(?<!\bthis )(?<!\bthat )(?<!\bwhich )(?<!\beach )"
    r"(?<!\bevery )(?<!\bany )one(?![\w-])(?!\s+(?:of|another)\b)",
    re.IGNORECASE,
)
_TITLE_GREETING_RE = re.compile(
    r"\b(?:hi|hello|hey|greetings|good\s+(?:morning|afternoon|evening))\b", re.IGNORECASE
)
_TITLE_THIRD_PERSON_RE = re.compile(
    r"\b(?:the|this)\s+(?:author|owner|maintainer|developer|engineer|team|writer|user)(?:['’]s)?\b"
    r"|\b(?:he|she|his|her)\b",
    re.IGNORECASE,
)


def _numbers_outside(text: str, allowed: set[str]) -> bool:
    """True when `text` holds a digit number (sign kept) or a number word whose
    value is not in `allowed`."""
    if set(_NUMBER_RE.findall(text)) - allowed:
        return True
    if "1" not in allowed and _ONE_AS_COUNT_RE.search(text):
        return True
    return any(
        str(_NUMBER_WORDS[word.lower()]) not in allowed for word in _NUMBER_WORD_RE.findall(text)
    )


def allowed_agent_numbers(response: dict, mode: str, daily_brief: dict | None) -> set[str]:
    """Fact mode: the numbers that stand in the selected cluster's facts.
    idea_fallback: none (no facts are offered to cite)."""
    if mode != "fact":
        return set()
    if daily_brief is None:
        raise AgentFieldError("daily_brief_missing")
    clusters = {c["repo"]: c for c in build_clusters(daily_brief)}
    cluster = clusters.get(response.get("selected_cluster"))
    if cluster is None:
        raise AgentFieldError("selected_cluster_unknown")
    allowed: set[str] = set()
    for fact in cluster["facts"]:
        allowed.update(_NUMBER_RE.findall(fact["text"]))
    return allowed


def _title_problem(title: str, allowed_numbers: set[str]) -> str | None:
    if not title.strip():
        return "title_empty"
    if len(title) > AGENT_TITLE_MAX_CHARS:
        return "title_too_long"
    if _ADR_NUMBER_RE.search(title):
        return "title_names_adr"
    if _TITLE_GREETING_RE.search(title):
        return "title_has_greeting"
    if _TITLE_THIRD_PERSON_RE.search(title):
        return "title_third_person"
    if _numbers_outside(title, allowed_numbers):
        return "title_number_not_in_facts"
    return None


def validate_agent_fields(
    response: dict,
    mode: str,
    daily_brief: dict | None,
    *,
    post: str,
    content_id: str,
) -> dict:
    """SPEC.md requirement 61 (R-04). Separate from
    validate_structured_response, which is not changed. Returns the
    validated agent summary (the five fields, `title` resolved) or raises
    AgentFieldError with a reason code.

    Rules: every field is a non-empty string; `claim_status` is one of
    CLAIM_STATUSES and is "hypothesis" in idea_fallback mode; a number in
    any field appears in the selected cluster's facts (or is their count).
    A title that fails its own checks (length, ADR number, greeting,
    third person, numbers) is replaced by the post's first sentence if that
    passes the same checks, else by the content_id.

    WHAT THIS PROVES: the listed rules. WHAT IT DOES NOT PROVE: that the
    claim or limits are semantically true of the facts."""
    for key in AGENT_FIELD_KEYS:
        value = response.get(key)
        if not isinstance(value, str) or not value.strip():
            raise AgentFieldError(f"{key}_missing_or_not_a_string")
    status = response["claim_status"]
    if status not in CLAIM_STATUSES:
        raise AgentFieldError("claim_status_not_allowed")
    if mode == "idea_fallback" and status != "hypothesis":
        raise AgentFieldError("claim_status_must_be_hypothesis_in_idea_fallback")
    allowed = allowed_agent_numbers(response, mode, daily_brief)
    for key in ("question", "claim", "limits"):
        if _numbers_outside(response[key], allowed):
            raise AgentFieldError(f"{key}_number_not_in_facts")

    title = response["title"]
    if _title_problem(title, allowed) is not None:
        first_sentence = _FIRST_SENTENCE_RE.split(post.strip(), maxsplit=1)[0].strip()
        title = first_sentence if _title_problem(first_sentence, allowed) is None else content_id
    return {
        "title": title,
        "question": response["question"],
        "claim": response["claim"],
        "claim_status": status,
        "limits": response["limits"],
    }


def _strip_markdown_fence(text: str) -> str:
    """Mechanical unwrapping only, not a retry: some models still wrap
    JSON in ```/```json fences despite being told not to."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _extract_text_block(content: list) -> str:
    """`messages.create()`'s response.content can include a
    ThinkingBlock ahead of the TextBlock when extended thinking is
    involved — the text block is not reliably content[0], so it must
    be found by its `.type`, not assumed by position."""
    for block in content:
        if getattr(block, "type", None) == "text":
            return block.text
    block_types = [getattr(block, "type", "<unknown>") for block in content]
    raise AuthorLLMError(
        f"Model response contained no text block. Block types found: {block_types!r}"
    )


def call_model(
    prompt: str,
    *,
    model: str = MODEL,
    max_tokens: int = 16000,
    api_key_env: str = API_KEY_ENV,
    system: str | None = None,
    usage_sink: dict | None = None,
) -> dict:
    # The keyword-only parameters default to this function's original
    # behaviour (LinkedIn path unchanged); the Habr draft path passes its own
    # model, token limit, API-key variable and system instructions.
    # claude-sonnet-5-6 rejects thinking "disabled" with a 400, so thinking
    # is on and effort "low" bounds it. max_tokens is a hard limit on
    # thinking and text together: a 4096 limit once went entirely to
    # thinking and left no text (2026-09-24 workflow run).
    api_key = _get_api_key() if api_key_env == API_KEY_ENV else _get_api_key(api_key_env)
    client = anthropic.Anthropic(api_key=api_key)
    request = {
        "model": model,
        "max_tokens": max_tokens,
        "output_config": {"effort": "low"},
        "messages": [{"role": "user", "content": prompt}],
    }
    if system is not None:
        request["system"] = system
    response = client.messages.create(**request)
    print(f"stop_reason: {response.stop_reason}")
    if usage_sink is not None:
        usage = getattr(response, "usage", None)
        usage_sink["input_tokens"] = getattr(usage, "input_tokens", None)
        usage_sink["output_tokens"] = getattr(usage, "output_tokens", None)
    raw_text = _extract_text_block(response.content)
    text = _strip_markdown_fence(raw_text)
    try:
        # strict=False accepts raw control characters (literal line
        # breaks, tabs) inside string values, which the model emits in a
        # multi-paragraph "post" instead of escaping them (real failure,
        # 2026-10-01 run). Everything else — structure, quoting, commas,
        # truncation — is still rejected, and the required-key check in
        # validate_structured_response() is unchanged.
        return json.loads(text, strict=False)
    except json.JSONDecodeError as e:
        raise AuthorLLMError(
            f"Model response was not valid JSON: {e}\nRaw response: {raw_text!r}"
        ) from e


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Author's daily LinkedIn post generator — one LLM call, branched "
            "on DailyBrief's mode. Reads a DailyBrief-SHAPED JSON file "
            "(produced by author/linkedin_verdict_reader.py from a Strategy "
            "Layer run's AuthoringContext, per ADR-0045) — no longer reads "
            "Collector's daily_brief_<date>.json directly (M4, 2026-09-15)."
        )
    )
    parser.add_argument(
        "daily_brief_path",
        help="Path to a DailyBrief-shaped JSON file (required — no default; "
        "the old fallback to Collector's raw file was the direct-read bypass "
        "this migration closes).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    daily_brief_path = Path(args.daily_brief_path)

    daily_brief = json.loads(daily_brief_path.read_text())
    prompt = build_prompt(daily_brief)
    response = call_model(prompt)
    validate_structured_response(response, daily_brief["mode"], daily_brief)

    date_token = daily_brief.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / f"draft_linkedin_daily_{date_token}.json"
    out_path.write_text(json.dumps(response, indent=2, ensure_ascii=False) + "\n")

    print(f"Read {daily_brief_path} (mode={daily_brief['mode']})")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
