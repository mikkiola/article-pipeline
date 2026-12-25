"""Archive dry run (SPEC.md requirement 74, R-17), on a temporary Git history
shaped like `registry-data`. No model call, no write outside tmp_path."""

import json
import subprocess

import pytest

from cross_post import archive


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True,
                          encoding="utf-8").stdout


def record(day):
    return {"content_id": f"linkedin-{day}", "platform": "linkedin", "url": "https://example.invalid/post",
            "published_at": f"{day}T03:00:00Z", "claim_id": f"collector:daily_brief:{day}:radar",
            "gate_policy": "bootstrap", "gate_version": "v1", "gate_status": "pass",
            "block_reason": None, "gate_evaluated_at": f"{day}T03:00:00Z"}


@pytest.fixture
def history(tmp_path):
    repo = tmp_path / "data"
    repo.mkdir()
    git(repo, "init", "--quiet", "-b", "registry-data")
    for key, value in (("user.name", "t"), ("user.email", "t@example.invalid"),
                       ("core.hooksPath", "/dev/null"), ("commit.gpgsign", "false")):
        git(repo, "config", key, value)
    (repo / "output").mkdir()
    (repo / "state").mkdir()
    posts = []

    def commit(day, post):
        (repo / "output" / f"linkedin-{day}.json").write_text(json.dumps(record(day)), encoding="utf-8")
        if post is not None:
            posts.append(post)
            (repo / "state" / "recent_posts.json").write_text(json.dumps(posts[-2:]), encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "--quiet", "-m", day)

    commit("2026-10-09", None)  # a record from before the post texts were kept
    for day, post in (("2026-10-10", "First."), ("2026-10-11", "Second."), ("2026-10-12", "Third.")):
        commit(day, post)
    return repo


def test_R_17_every_record_with_a_text_is_paired_with_it(history):
    pairs = archive.restore_pairs(history)

    assert [(r["content_id"], post) for r, post in pairs] == [
        ("linkedin-2026-10-10", "First."), ("linkedin-2026-10-11", "Second."),
        ("linkedin-2026-10-12", "Third."),
    ]


def test_R_17_a_package_holds_only_what_the_history_shows(history):
    package = archive.build_archive_package(*archive.restore_pairs(history)[0])

    assert package["origin"] == "unknown" and package["mode"] == "unknown"
    assert package["agent_ready"] is False and package["agent_summary"] is None
    assert package["post"] == "First." and package["date_event"] == "2026-10-10"
    assert package["evidence"] == {"commits": [], "numbers": []}


def test_R_17_the_dry_run_writes_nothing_and_prints_no_text(history, capsys):
    before = git(history, "status", "--porcelain"), git(history, "rev-parse", "HEAD")

    assert archive.main(["--dry-run", "--repo", str(history)]) == 0

    out = capsys.readouterr().out
    assert "pairs: 3" in out and "linkedin-2026-10-12" in out and "Third." not in out
    assert (git(history, "status", "--porcelain"), git(history, "rev-parse", "HEAD")) == before


@pytest.mark.parametrize("argv", [[], ["--repo", "x"]])
def test_R_17_without_the_dry_run_flag_nothing_runs(argv):
    with pytest.raises(SystemExit):
        archive.main(argv)


def test_R_17_a_history_without_pairs_fails(tmp_path):
    assert archive.main(["--dry-run", "--repo", str(tmp_path)]) == 1
