"""Delivery adapters (SPEC.md requirements 63 to 68, 71, 72, 75). DEV and Pages
are simulated; the public repository is a local bare Git repository. No network,
no model call."""

import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

import pytest
import requests

from cross_post import deliver, package as pkg
from cross_post.render import extract_post_text
from cross_post.testsupport import FACT_RESPONSE, make_package

NOW = datetime(2026, 12, 25, 4, 0, tzinfo=timezone.utc)
NEW, OLD = "linkedin-2026-12-18", "linkedin-2026-12-17"
BASE = "https://example.github.io/knowledge"
ENV = {
    "CROSSPOST_AUTHOR": "Test Author",
    "CROSSPOST_LICENSE": "CC BY 4.0",
    "CROSSPOST_LICENSE_URL": "https://creativecommons.org/licenses/by/4.0/",
    "CROSSPOST_PAGES_BASE_URL": BASE,
    "CROSSPOST_AI_DISCLOSURE": "Written by an AI system for its author.",
    "CROSSPOST_PUBLIC_REPO_WEB_URL": "https://github.com/example/knowledge",
    "CROSSPOST_DEVTO_API_KEY": "test-key",
}
ALL = ("CROSSPOST_DEVTO_ENABLED", "CROSSPOST_GITHUB_MD_ENABLED", "CROSSPOST_GITHUB_PAGES_ENABLED")


class Response:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code, self._payload, self.text = status_code, payload, text

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def served_page(content_id):
    return f'<h2 id="cite-as">Cite as</h2>\n<p>Author. "T" ({content_id}), published.</p>\n<hr />'


class Http:
    """A DEV account and a Pages site. `post_result` and `list_result` replace
    the normal answer with a Response or an exception."""

    def __init__(self):
        self.articles, self.posts, self.gets = [], [], []
        self.post_result = None
        self.list_result = None
        self.pages_up = True

    def get(self, url, **kwargs):
        self.gets.append((url, kwargs.get("params")))
        if url.startswith(deliver.DEVTO_API):
            if isinstance(self.list_result, Exception):
                raise self.list_result
            if self.list_result is not None:
                return self.list_result
            page = kwargs["params"]["page"]
            size = kwargs["params"]["per_page"]
            return Response(200, self.articles[(page - 1) * size:page * size])
        if not self.pages_up:
            return Response(404)
        return Response(200, text=served_page(url.rsplit('/', 1)[-1][:-len('.html')]))

    def post(self, url, json=None, **kwargs):
        self.posts.append(json["article"])
        if isinstance(self.post_result, Exception):
            raise self.post_result
        if self.post_result is not None:
            return self.post_result
        article = {"id": len(self.articles) + 1, "url": f"https://dev.to/a/{len(self.articles) + 1}",
                   "canonical_url": json["article"]["canonical_url"],
                   "published_at": "2026-12-25T04:00:00Z"}
        self.articles.append(article)
        return Response(201, article)


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True,
                          encoding="utf-8").stdout


class World:
    def __init__(self, tmp_path):
        self.store = tmp_path / "registry"
        self.remote = tmp_path / "public.git"
        self.checkout = tmp_path / "public"
        subprocess.run(["git", "init", "--quiet", "--bare", "-b", "main", str(self.remote)], check=True)
        subprocess.run(["git", "clone", "--quiet", str(self.remote), str(self.checkout)], check=True,
                       capture_output=True)
        for key, value in (("user.name", "test"), ("user.email", "test@example.invalid"),
                           ("core.hooksPath", "/dev/null"), ("commit.gpgsign", "false")):
            git(self.checkout, "config", key, value)
        git(self.checkout, "symbolic-ref", "HEAD", "refs/heads/main")
        git(self.checkout, "commit", "--quiet", "--allow-empty", "-m", "start")
        git(self.checkout, "push", "--quiet", "origin", "main")
        self.http = Http()
        self.sleeps = []

    def add(self, content_id=NEW, **overrides):
        package = make_package(content_id=content_id, **overrides)
        pkg.write_package(package, self.store / "packages")
        return package

    def run(self, switches=ALL, now=NOW, **env):
        settings = deliver.Settings.from_env({
            **ENV, "REGISTRY_OUTPUT_DIR": str(self.store / "output"),
            "CROSSPOST_PUBLIC_REPO_DIR": str(self.checkout),
            **{name: "true" for name in switches}, **env,
        })
        return deliver.Delivery(settings, http=self.http, now=now, sleep=self.sleeps.append).run()

    def state(self, channel, content_id=NEW):
        path = self.store / "delivery" / f"{channel}-{content_id}.json"
        return json.loads(path.read_text(encoding="utf-8"))["state"] if path.exists() else None

    def record(self, record_id):
        path = self.store / "output" / f"{record_id}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def published(self, name):
        return git(self.remote, "show", f"main:{name}")

    def remote_files(self):
        return git(self.remote, "ls-tree", "-r", "--name-only", "main").split()


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def test_R_07_one_run_delivers_every_channel_and_a_rerun_writes_nothing(world):
    world.add()
    report = world.run()

    assert report.exit_code == 0, report.lines()
    assert {world.state(c) for c in deliver.SWITCHES} == {"confirmed"}
    assert world.remote_files() == [f"materials/{NEW}.json", f"materials/{NEW}.md"]
    head = git(world.remote, "rev-parse", "main")

    assert world.run(now=NOW + timedelta(days=1)).exit_code == 0
    assert len(world.http.posts) == 1 and git(world.remote, "rev-parse", "main") == head


def test_R_11_each_channel_gets_its_own_record_with_the_package_values(world):
    package = world.add()
    world.run()

    records = {name: world.record(f"{name}-2026-12-18") for name in ("devto", "github-md", "github-pages")}
    assert [r["platform"] for r in records.values()] == ["devto", "github_md", "github_pages"]
    for record in records.values():
        assert record["gate_status"] == "pass" and record["claim_id"] == package["claim_id"]
        assert record["gate_version"] == package["gate_version"]
    assert records["devto"]["url"] == "https://dev.to/a/1"
    assert records["github-pages"]["url"] == f"{BASE}/materials/{NEW}.html"
    assert records["github-md"]["url"] == f"https://github.com/example/knowledge/blob/main/materials/{NEW}.md"
    assert world.record(NEW) is None  # the LinkedIn record is not written here


def test_R_11_a_confirmed_state_without_a_record_gets_it_on_the_next_run(world):
    world.add()
    world.run()
    (world.store / "output" / "devto-2026-12-18.json").unlink()

    world.run(now=NOW + timedelta(days=1))

    assert world.record("devto-2026-12-18")["url"] == "https://dev.to/a/1"
    assert len(world.http.posts) == 1


def test_R_14_the_dev_article_discloses_ai_and_keeps_the_post_text(world):
    world.add()
    world.run()

    article = world.http.posts[0]
    assert article["ai_disclosure_level"] == "fully_autonomous"
    assert ENV["CROSSPOST_AI_DISCLOSURE"] in article["body_markdown"]
    assert article["canonical_url"] == f"{BASE}/materials/{NEW}.html"
    assert extract_post_text(article["body_markdown"]) == FACT_RESPONSE["post"]
    assert extract_post_text(world.published(f"materials/{NEW}.md")) == FACT_RESPONSE["post"]


@pytest.mark.parametrize("switches", [(), ("CROSSPOST_DEVTO_ENABLED",)])
def test_R_07_a_channel_that_is_off_makes_no_write(world, switches):
    world.add()
    world.run(switches=switches)

    assert world.remote_files() == []
    assert len(world.http.posts) == len(switches)


def test_R_06_an_open_safety_pause_stops_every_channel(world, monkeypatch):
    world.add()
    monkeypatch.setattr(deliver, "check_safety_pause_state", lambda: deliver.SafetyPauseState.OPEN)

    report = world.run()

    assert report.skipped == "SAFETY_PAUSE is OPEN"
    assert not world.http.posts and not world.http.gets and world.remote_files() == []


@pytest.mark.parametrize("result", [
    requests.Timeout(), requests.ConnectionError(), Response(500), Response(302), Response(408),
    Response(201, ValueError("broken body")), Response(201, {"url": "https://dev.to/a/1"}),
])
def test_R_08_an_unread_result_is_unknown_and_not_repeated_in_the_run(world, result):
    world.add()
    world.http.post_result = result

    report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert report.exit_code == 1 and len(world.http.posts) == 1
    assert world.state("devto") == "unknown" and world.record("devto-2026-12-18") is None


def test_R_08_an_unknown_result_is_checked_before_a_new_request(world):
    world.add()
    world.http.post_result = requests.Timeout()
    world.run(switches=("CROSSPOST_DEVTO_ENABLED",))
    # DEV did create the article although the answer was lost.
    world.http.articles.append({"id": 7, "url": "https://dev.to/a/7", "published_at": "2026-12-25T04:00:00Z",
                                "canonical_url": f"{BASE}/materials/{NEW}.html"})
    world.http.post_result = None

    world.run(switches=("CROSSPOST_DEVTO_ENABLED",), now=NOW + timedelta(days=1))

    assert len(world.http.posts) == 1 and world.state("devto") == "confirmed"
    assert world.record("devto-2026-12-18")["url"] == "https://dev.to/a/7"


def test_R_08_a_rejection_is_a_channel_failure_not_unknown(world):
    world.add()
    world.http.post_result = Response(422)

    report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert world.state("devto") == "ready"
    assert report.failures == [f"devto {NEW}: rejected_422"] and report.auth_failures == []


def test_R_09_the_walk_reads_every_page_before_a_request(world, monkeypatch):
    monkeypatch.setattr(deliver, "DEVTO_PER_PAGE", 2)
    world.add()
    world.http.articles = [{"id": n, "url": "u", "canonical_url": f"other-{n}"} for n in range(4)]
    world.http.articles.append({"id": 9, "url": "https://dev.to/a/9", "published_at": "2026-12-20T04:00:00Z",
                                "canonical_url": f"{BASE}/materials/{NEW}.html"})

    world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert [p["page"] for _, p in world.http.gets] == [1, 2, 3]
    assert not world.http.posts and world.state("devto") == "confirmed"


@pytest.mark.parametrize("listing", [
    requests.Timeout(), Response(500), Response(200, {"error": "x"}), Response(200, ValueError()),
])
def test_R_09_an_incomplete_walk_makes_no_post(world, listing):
    world.add()
    world.http.list_result = listing

    report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert not world.http.posts and report.exit_code == 1
    assert world.state("devto") is None


@pytest.mark.parametrize("status", [401, 403])
def test_R_10_an_auth_error_is_counted_apart_and_other_channels_go_on(world, status):
    world.add()
    world.http.list_result = Response(status)

    report = world.run()

    assert report.auth_failures == [f"devto: listing_incomplete:status_{status}"]
    assert report.failures == []
    assert world.state("github_md") == "confirmed" and world.state("github_pages") == "confirmed"


def test_R_10_a_broken_repository_does_not_stop_dev(world):
    world.add()
    git(world.checkout, "remote", "set-url", "origin", str(world.remote) + "-missing")

    report = world.run()

    assert world.state("devto") == "confirmed"
    assert any(line.startswith(f"github {NEW}: git fetch") for line in report.failures)


def test_R_10_an_unreadable_state_file_stops_only_its_own_write(world):
    world.add()
    (world.store / "delivery").mkdir(parents=True)
    (world.store / "delivery" / f"devto-{NEW}.json").write_text("not json", encoding="utf-8")

    report = world.run()

    assert not world.http.posts and report.exit_code == 1
    assert world.state("github_md") == "confirmed"


def test_R_15_dev_takes_the_newest_one_per_day_and_github_takes_all(world):
    world.add(OLD)
    world.add(NEW)

    world.run()
    world.run()

    assert [a["canonical_url"] for a in world.http.posts] == [f"{BASE}/materials/{NEW}.html"]
    assert len(world.remote_files()) == 4
    assert world.state("github_md", OLD) == "confirmed" and world.state("github_pages", OLD) == "confirmed"

    world.run(now=NOW + timedelta(days=1))
    assert [a["canonical_url"] for a in world.http.posts][1:] == [f"{BASE}/materials/{OLD}.html"]


def test_R_15_an_archive_material_is_held(world):
    package = make_package(content_id=OLD)
    pkg.write_package(dict(package, origin="unknown"), world.store / "packages")
    world.add(NEW)

    report = world.run()
    world.run(now=NOW + timedelta(days=1))

    assert f"{OLD}: archive_delivery_not_permitted" in report.held
    assert len(world.http.posts) == 1 and len(world.remote_files()) == 2


def test_R_05_a_not_ready_material_is_counted_and_not_delivered(world):
    world.add(summary=None, failure="title_too_long")

    report = world.run()

    assert report.not_ready == [f"{NEW}: title_too_long"] and report.exit_code == 0
    assert not world.http.posts and world.remote_files() == []


@pytest.mark.parametrize("post,reason", [
    ("I removed gh" + "p_" + "C" * 36, "secret_scan_blocked"),
    ("I wrote {% raw %} in a template.", "template_syntax_in_text"),
    ("I changed secret-private-repo today.", "post holds a private repository name"),
])
def test_R_12_a_refused_material_makes_no_external_write(world, post, reason):
    world.add(response=dict(FACT_RESPONSE, post=post), evidence={"commits": [], "numbers": []})

    report = world.run()

    assert report.held == [f"{NEW}: {reason}"] and report.exit_code == 1
    assert not world.http.posts and world.remote_files() == []


def test_R_08_a_file_with_other_content_is_unknown_and_not_overwritten(world):
    world.add()
    target = world.checkout / "materials" / f"{NEW}.md"
    target.parent.mkdir()
    target.write_text("someone else's text\n", encoding="utf-8")
    git(world.checkout, "add", "materials")
    git(world.checkout, "commit", "--quiet", "-m", "other")
    git(world.checkout, "push", "--quiet", "origin", "main")

    report = world.run(switches=ALL[1:])

    assert world.published(f"materials/{NEW}.md") == "someone else's text\n"
    assert world.state("github_md") == "unknown" and world.state("github_pages") == "unknown"
    assert report.failures == [f"github {NEW}: remote_content_differs"]


def test_R_08_a_rejected_push_is_unknown_and_succeeds_on_a_later_day(world):
    world.add()
    hook = world.remote / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)

    report = world.run(switches=ALL[1:])

    assert report.exit_code == 1 and world.state("github_md") == "unknown"
    assert world.record("github-md-2026-12-18") is None
    hook.unlink()
    git(world.checkout, "reset", "--quiet", "--hard", "origin/main")
    assert world.run(switches=ALL[1:], now=NOW + timedelta(days=1)).exit_code == 0
    assert world.state("github_md") == "confirmed" and world.state("github_pages") == "confirmed"


def test_R_16_a_removed_file_is_not_put_back(world):
    world.add()
    world.http.pages_up = False
    world.run(switches=("CROSSPOST_GITHUB_PAGES_ENABLED",))
    git(world.checkout, "rm", "--quiet", "-r", "materials")
    git(world.checkout, "commit", "--quiet", "-m", "remove")
    git(world.checkout, "push", "--quiet", "origin", "main")

    world.run(switches=ALL[1:], now=NOW + timedelta(days=1))

    assert world.remote_files() == []


def test_R_18_a_page_is_confirmed_only_by_200_with_the_content_id(world):
    world.add()
    world.http.pages_up = False

    report = world.run(switches=("CROSSPOST_GITHUB_PAGES_ENABLED",))

    assert world.state("github_pages") == "unknown" and report.exit_code == 0
    assert report.pending == [f"github_pages {NEW}: page_not_served_yet"]
    assert len(world.sleeps) == deliver.PAGE_ATTEMPTS - 1

    world.http.get = lambda url, **kwargs: Response(200, text="<p>another page</p>")
    world.run(switches=("CROSSPOST_GITHUB_PAGES_ENABLED",))
    assert world.state("github_pages") == "unknown"

    del world.http.get
    world.http.pages_up = True
    world.run(switches=("CROSSPOST_GITHUB_PAGES_ENABLED",))
    assert world.state("github_pages") == "confirmed"
    assert world.record("github-pages-2026-12-18")["gate_status"] == "pass"
    assert world.state("github_md") is None  # its switch is off


def test_R_18_pages_enabled_after_markdown_still_checks_the_page(world):
    world.add()
    world.run(switches=("CROSSPOST_GITHUB_MD_ENABLED",))

    world.run(switches=("CROSSPOST_GITHUB_PAGES_ENABLED",), now=NOW + timedelta(days=1))

    assert world.state("github_pages") == "confirmed"


def test_R_10_missing_configuration_writes_nothing_and_fails(world):
    world.add()

    report = world.run(CROSSPOST_AUTHOR="")

    assert report.exit_code == 1 and "configuration" in report.failures[0]
    assert not world.http.posts and world.remote_files() == []


def test_R_08_files_with_the_same_content_are_confirmed_without_a_second_commit(world):
    world.add()
    world.run(switches=("CROSSPOST_GITHUB_MD_ENABLED",))
    (world.store / "delivery" / f"github_md-{NEW}.json").unlink()
    (world.store / "output" / "github-md-2026-12-18.json").unlink()
    head = git(world.remote, "rev-parse", "main")

    world.run(switches=("CROSSPOST_GITHUB_MD_ENABLED",), now=NOW + timedelta(days=1))

    assert git(world.remote, "rev-parse", "main") == head
    assert world.state("github_md") == "confirmed" and world.record("github-md-2026-12-18")


def _linkedin_record(world, published_at):
    deliver.registry_writer.OUTPUT_DIR = str(world.store / "output")
    deliver.registry_writer.write_record(deliver.PublicationRecord(
        content_id=NEW, platform="linkedin", url="https://www.linkedin.com/feed/update/urn:li:share:1",
        published_at=published_at, claim_id="claim", gate_policy="bootstrap", gate_version="v1",
        gate_status="pass", gate_evaluated_at=published_at))


def test_R_12_date_published_is_the_day_of_the_linkedin_publication(world):
    world.add(date_published="2026-12-19")  # a package of a failed first attempt
    _linkedin_record(world, datetime(2026, 12, 20, 5, 0, tzinfo=timezone.utc))

    world.run()

    markdown = world.published(f"materials/{NEW}.md")
    assert "date: \"2026-12-20\"" in markdown or "date: 2026-12-20" in markdown
    assert "2026-12-19" not in markdown
    assert "2026-12-19" not in world.http.posts[0]["body_markdown"]


def test_R_12_without_a_linkedin_record_the_first_delivery_day_is_kept(world):
    world.add(date_published="2026-12-19")
    world.run(switches=("CROSSPOST_GITHUB_MD_ENABLED",))

    world.run(now=NOW + timedelta(days=2))

    assert "2026-12-25" in world.published(f"materials/{NEW}.md")
    assert "2026-12-19" not in world.published(f"materials/{NEW}.md")
    assert "2026-12-25" in world.http.posts[0]["body_markdown"]
    assert "2026-12-27" not in world.http.posts[0]["body_markdown"]


def test_R_15_a_publication_of_today_found_after_lost_state_counts(world):
    world.add(OLD)
    world.add(NEW)
    world.run(switches=("CROSSPOST_DEVTO_ENABLED",))
    shutil.rmtree(world.store / "delivery")
    shutil.rmtree(world.store / "output")

    world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert len(world.http.posts) == 1


@pytest.mark.parametrize("answer", [
    {"id": 1, "url": ""},
    {"id": 1, "url": "https://dev.to/a/1", "published": False},
    {"id": 1, "url": "https://dev.to/a/1", "published_at": None},
    {"id": 1, "url": "https://dev.to/a/1"},
    {"id": 1, "url": "https://dev.to/a/1", "published_at": "soon"},
])
def test_R_11_an_answer_without_a_publication_is_not_a_pass(world, answer):
    world.add()
    world.http.post_result = Response(201, answer)

    report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert world.state("devto") == "unknown" and world.record("devto-2026-12-18") is None
    assert report.exit_code == 1


def test_R_11_a_listed_draft_is_not_a_pass_and_is_not_posted_again(world):
    world.add()
    world.http.articles.append({"id": 3, "url": "https://dev.to/a/3", "published": False, "published_at": None,
                                "canonical_url": f"{BASE}/materials/{NEW}.html"})

    report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert not world.http.posts and world.record("devto-2026-12-18") is None
    assert report.exit_code == 1


@pytest.mark.parametrize("item", [{}, {"id": 1}, {"canonical_url": "x"}])
def test_R_09_an_unusable_list_item_makes_no_post(world, item):
    world.add()
    world.http.articles = [item]

    report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert not world.http.posts and report.exit_code == 1


def test_R_18_a_link_to_the_material_is_not_the_cite_as_block(world):
    world.add()
    world.http.get = lambda url, **kwargs: Response(200, text=f'<a href="/materials/{NEW}.html">{NEW}</a> ({NEW})')

    world.run(switches=("CROSSPOST_GITHUB_PAGES_ENABLED",))

    assert world.state("github_pages") == "unknown" and world.record("github-pages-2026-12-18") is None


def test_R_10_a_broken_state_of_a_channel_that_is_off_does_not_stop_the_others(world):
    world.add()
    (world.store / "delivery").mkdir(parents=True)
    (world.store / "delivery" / f"github_pages-{NEW}.json").write_text("{", encoding="utf-8")

    world.run(switches=("CROSSPOST_GITHUB_MD_ENABLED",))

    assert world.state("github_md") == "confirmed"

    world.run(switches=ALL[1:])
    assert world.state("github_md") == "confirmed"


def test_R_10_a_broken_pages_state_that_is_on_does_not_stop_markdown(world):
    world.add()
    (world.store / "delivery").mkdir(parents=True)
    (world.store / "delivery" / f"github_pages-{NEW}.json").write_text("{", encoding="utf-8")

    report = world.run(switches=ALL[1:])

    assert world.state("github_md") == "confirmed" and report.exit_code == 1


def test_R_16_a_removed_file_is_not_put_back_after_lost_state(world):
    world.add()
    world.run(switches=("CROSSPOST_GITHUB_MD_ENABLED",))
    git(world.checkout, "rm", "--quiet", "-r", "materials")
    git(world.checkout, "commit", "--quiet", "-m", "remove")
    git(world.checkout, "push", "--quiet", "origin", "main")
    shutil.rmtree(world.store / "delivery")
    shutil.rmtree(world.store / "output")

    world.run(switches=("CROSSPOST_GITHUB_MD_ENABLED",))

    assert world.remote_files() == []


def test_R_08_a_failed_record_write_is_not_confirmed_and_recovers(world, monkeypatch):
    world.add()

    def fail(record):
        raise OSError("disk")

    with monkeypatch.context() as patch:
        patch.setattr(deliver.registry_writer, "write_record", fail)
        report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))
    assert report.confirmed == [] and world.state("devto") == "unknown"

    world.run(switches=("CROSSPOST_DEVTO_ENABLED",), now=NOW + timedelta(days=1))

    assert world.state("devto") == "confirmed" and world.record("devto-2026-12-18")
    assert len(world.http.posts) == 1


def test_R_15_an_unreadable_dev_state_of_another_material_makes_no_post(world):
    world.add(OLD)
    world.add(NEW)
    (world.store / "delivery").mkdir(parents=True)
    (world.store / "delivery" / f"devto-{OLD}.json").write_text("{", encoding="utf-8")

    report = world.run(switches=("CROSSPOST_DEVTO_ENABLED",))

    assert not world.http.posts and report.exit_code == 1


@pytest.mark.parametrize("switch", ALL)
def test_R_16_switching_a_channel_off_stops_its_writes(world, switch):
    world.add()
    world.run(switches=[name for name in ALL if name != switch])

    channel = {name: channel for channel, name in deliver.SWITCHES.items()}[switch]
    assert world.state(channel) is None
    assert world.record(f"{channel.replace('_', '-')}-2026-12-18") is None


def test_R_16_the_github_files_are_public_while_either_github_channel_is_on(world):
    world.add()
    world.run(switches=("CROSSPOST_GITHUB_PAGES_ENABLED",))
    assert world.remote_files() == [f"materials/{NEW}.json", f"materials/{NEW}.md"]
