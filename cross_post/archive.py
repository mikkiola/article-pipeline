"""Archive dry run (SPEC.md requirement 74, R-17): rebuild one package from the
history of `registry-data`, with no model call and no write.

Usage: python3 cross_post/archive.py --dry-run --repo <checkout of registry-data>

A pair is a LinkedIn record and the post text that the same commit appended to
`state/recent_posts.json`. Records from before that file have no text. The
history keeps the pairs; nothing is copied anywhere. Bulk delivery of the
archive needs the day-7 experiment result and the Owner's word, so this module
has no delivery and no write mode, and its packages are not `agent_ready`.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from cross_post import package as pkg  # noqa: E402

_POSTS_FILE = "state/recent_posts.json"
_RECORD_RE = re.compile(r"^output/linkedin-\d{4}-\d{2}-\d{2}\.json$")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                          encoding="utf-8", timeout=60).stdout


def restore_pairs(repo: Path) -> list[tuple[dict, str]]:
    """(record, post text), oldest first. A commit counts when it adds exactly
    one LinkedIn record and changes the post list."""
    pairs = []
    log = _git(repo, "log", "--reverse", "--format=%x00%H", "--name-status", "--no-renames")
    for block in log.split("\0")[1:]:
        lines = block.split()
        commit, changes = lines[0], list(zip(lines[1::2], lines[2::2]))
        records = [path for status, path in changes if status == "A" and _RECORD_RE.match(path)]
        if len(records) != 1 or not any(path == _POSTS_FILE for _, path in changes):
            continue
        posts = json.loads(_git(repo, "show", f"{commit}:{_POSTS_FILE}"))
        pairs.append((json.loads(_git(repo, "show", f"{commit}:{records[0]}")), posts[-1]))
    return pairs


def build_archive_package(record: dict, post: str) -> dict:
    """A package of `origin` unknown. The history holds no mode, evidence or
    agent fields, and none is invented (C-06)."""
    event = _DATE_RE.search(record["claim_id"]) or _DATE_RE.search(record["content_id"])
    return {
        "schema_version": pkg.SCHEMA_VERSION,
        "content_id": record["content_id"],
        "mode": "unknown",
        "date_event": event.group(0),
        "date_published": record["published_at"][:10],
        "origin": "unknown",
        "agent_ready": False,
        "agent_summary": None,
        "agent_failure_reason": "archive_without_agent_fields",
        "post": post,
        "evidence": {"commits": [], "numbers": []},
        "claim_id": record["claim_id"],
        "gate_policy": record["gate_policy"],
        "gate_version": record["gate_version"],
        "gate_evaluated_at": record["gate_evaluated_at"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", required=True,
                        help="the only mode: nothing is written")
    parser.add_argument("--repo", required=True, type=Path, help="checkout of registry-data")
    args = parser.parse_args(argv)
    try:
        pairs = restore_pairs(args.repo)
        if not pairs:
            raise ValueError("no pair")
        package = build_archive_package(*pairs[-1])
    except (subprocess.SubprocessError, OSError, ValueError, KeyError, IndexError, AttributeError) as error:
        print(f"archive dry run failed: {type(error).__name__}")
        return 1
    print(f"pairs: {len(pairs)}")
    print(f"first: {pairs[0][0]['content_id']}  last: {pairs[-1][0]['content_id']}")
    print(f"package built: {package['content_id']} origin={package['origin']} "
          f"agent_ready={package['agent_ready']} post_characters={len(package['post'])}")
    print("nothing was written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
