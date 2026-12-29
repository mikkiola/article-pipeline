"""The post of a day with no manual work (ADR-0083).

On a day whose commits are all automated, the post speaks about one real
decision of the last days in general words: the reader recognises a situation
of their own, and the project detail stays out. It goes to LinkedIn only, so
it has no agent fields and no stored package.

The only source of facts is the commits of the last WINDOW_DAYS daily briefs
that carry a stated reason (`why`). Automated commits carry none."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from cross_post import projection
from daily_linkedin_author import AuthorLLMError, check_fact_post_voice, check_post_content

# The window the Owner named: "the last 5 days".
WINDOW_DAYS = 5

# A run of this many words copied from a commit text counts as project detail.
COPIED_WORDS = 6

_LINK_RE = re.compile(r"https?://|\bwww\.", re.IGNORECASE)
# The shape of a code identifier or a file: snake_case, name.ext, call(), a
# path, or an inner capital (KeyError, runSearches).
_IDENTIFIER_RE = re.compile(r"\w_\w|\b\w{2,}\.[A-Za-z]+\b|\w\(\)|\w{2,}/\w{2,}|\b\w*[a-z][A-Z]\w*")
_WORD_RE = re.compile(r"[\w']+")


def load_decisions(brief_dir: Path, date: str) -> tuple[list[dict], set[str], set[str]]:
    """(decisions, repository names, file names) from the briefs of `date` and the days
    before it. A day without a brief, or with an unreadable one, is skipped."""
    day = datetime.strptime(date, "%Y-%m-%d").date()
    decisions: list[dict] = []
    names: set[str] = set()
    files: set[str] = set()
    seen: set[str] = set()
    for back in range(WINDOW_DAYS):
        path = Path(brief_dir) / f"daily_brief_{(day - timedelta(days=back)).isoformat()}.json"
        try:
            brief = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as error:
            print(f"WARNING: quiet-day post skips {path.name}: {type(error).__name__}")
            continue
        for repo in brief.get("per_repo", []):
            for touched in repo.get("files_touched", []):
                files.update({touched, touched.rsplit("/", 1)[-1]})
        for entry in brief.get("commit_messages", []):
            names.add(entry["repo"])
            sha = entry.get("sha")
            if not entry.get("why") or (sha and sha in seen):
                continue
            seen.add(sha)
            decisions.append({
                "id": f"decision_{len(decisions) + 1:02d}",
                "sha": sha or entry["subject"],
                "change": entry["subject"],
                "why": entry["why"],
                "effect": entry.get("effect"),
            })
    return decisions, names, files


def _holds_project_detail(post: str, decisions: list[dict], repo_names: set[str], file_names: set[str]) -> str | None:
    """The reason the post holds project detail, or None. Every repository
    counts as private here: a quiet-day post names none. A detail told in
    plain words passes this check."""
    texts = [t for d in decisions for t in (d["change"], d["why"], d["effect"]) if t]
    try:
        projection.check_public_values({"post": post, "internal_terms": {
            "private_repos": sorted(repo_names), "commit_texts": texts, "file_names": sorted(file_names),
        }})
    except projection.ProjectionError as error:
        return "post_names_a_repository" if "repository" in str(error) else "post_copies_project_detail"
    if _IDENTIFIER_RE.search(post):
        return "post_holds_a_technical_name"
    words = [w.casefold() for w in _WORD_RE.findall(post)]
    runs = {" ".join(words[i:i + COPIED_WORDS]) for i in range(len(words) - COPIED_WORDS + 1)}
    for text in texts:
        source = f" {' '.join(w.casefold() for w in _WORD_RE.findall(text))} "
        if any(f" {run} " in source for run in runs):
            return "post_copies_project_detail"
    return None


def build_prompt(decisions: list[dict], recent_posts: list, repo_names: set[str]) -> str:
    listed = "\n".join(
        json.dumps({k: v for k, v in decision.items() if k != "sha"}, ensure_ascii=False)
        for decision in decisions
    )
    recent = "\n".join(f"{index}. {post}" for index, post in enumerate(recent_posts, start=1))
    return f"""\
Write one short LinkedIn post for a day with no new manual work.

Decisions of the last {WINDOW_DAYS} days. They are your ONLY source of facts:
{listed}

Recent published posts, most recent last:
{recent or "(none)"}

Take ONE decision. From it, take a contradiction, an unexpected observation or a
recognisable human reaction. Remove the project detail and keep the mechanism of
what happened. A reader who builds software, designs architecture or writes code
must recognise a situation of their own, because the familiar situation is
described precisely. Invent no event, number or result.

The level of precision wanted. Too general: "Sometimes we have to make hard
decisions under uncertainty." Precise: "Sometimes you spend a week fixing errors
in a system, and then find that it was cheaper to switch off the feature that
caused them." Do not reuse these two sentences.

Rules for the post:
- No platitudes, universal wisdom, motivational phrases or artificial drama.
- Kind and hooking. No blame, no lecturing.
- No link, no repository, product or file name, no technical identifier. Do not
  use these words: {", ".join(sorted(repo_names))}.
- Never copy a change, why or effect text word for word.
- End with a question to the reader only when it arises naturally.
- Let the story decide how the post opens and how it is composed. Do not reuse
  the opening or the composition of a recent post.
- Do not write "today" or "yesterday" about the decision.
- English, 40-150 words, no hashtags, no emoji, no greeting.

If every thought these decisions offer is already in a recent post, in these or
other words, or if none is specific enough, do not write a post.

Return only one JSON object with exactly these keys:
- "no_new_thought": true if you write no post, false otherwise (boolean).
- "source_decision": the id of the decision you used, or "" (string).
- "post": the post text, or "" (string).
"""


def check_response(
    response: dict, decisions: list[dict], repo_names: set[str], file_names: set[str]
) -> tuple[str | None, str | None]:
    """(post, None) for a usable post, else (None, reason). A broken response
    raises AuthorLLMError, so the run fails instead of passing as a skip."""
    if not isinstance(response, dict) or not isinstance(response.get("no_new_thought"), bool):
        raise AuthorLLMError("Quiet-day response has no boolean 'no_new_thought'.")
    if response["no_new_thought"]:
        return None, "no_new_thought"
    post = response.get("post")
    if not isinstance(post, str) or not post.strip():
        raise AuthorLLMError("Quiet-day response has no post text.")
    if response.get("source_decision") not in {decision["id"] for decision in decisions}:
        return None, "unknown_source_decision"
    if _LINK_RE.search(post):
        return None, "post_holds_a_link"
    detail = _holds_project_detail(post, decisions, repo_names, file_names)
    if detail:
        return None, detail
    try:
        check_post_content(post)
        check_fact_post_voice(post)
    except AuthorLLMError:
        return None, "post_breaks_a_voice_rule"
    return post, None


def _repeats(post: str, recent_posts: list) -> bool:
    """True when the post copies a run of words of a recent post. A thought
    retold in other words passes this check."""
    words = [w.casefold() for w in _WORD_RE.findall(post)]
    runs = {" ".join(words[i:i + COPIED_WORDS]) for i in range(len(words) - COPIED_WORDS + 1)}
    return any(
        f" {run} " in f" {' '.join(w.casefold() for w in _WORD_RE.findall(earlier))} "
        for earlier in recent_posts for run in runs
    )


def generate(
    decisions: list[dict], repo_names: set[str], file_names: set[str], recent_posts: list, call_model,
    used_shas: list | None = None,
) -> tuple[str | None, str | None, str | None]:
    """(post, None, commit) or (None, reason, None). A decision that already
    gave a post is not offered again; no decision left means no model call."""
    fresh = [d for d in decisions if d["sha"] not in set(used_shas or [])]
    if not fresh:
        return None, "no_decisions_in_window" if not decisions else "every_decision_already_told", None
    response = call_model(build_prompt(fresh, recent_posts, repo_names))
    post, reason = check_response(response, fresh, repo_names, file_names)
    if post is None:
        return None, reason, None
    if _repeats(post, recent_posts):
        return None, "post_repeats_a_recent_post", None
    return post, None, next(d["sha"] for d in fresh if d["id"] == response["source_decision"])
