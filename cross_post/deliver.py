"""Delivery of stored packages to the agent channels (SPEC.md requirements 63 to
68, 71, 72 and 75): GitHub Markdown, GitHub Pages and DEV.

Run as a step of its own after the daily publication. It reads the packages of
the Registry store, makes no model call, and writes outside only for a material
whose rendered artifacts passed the projection rules and the secret scan.

State: one file per channel and material under the delivery directory. `ready`
is the absence of an attempt, `unknown` is an attempt whose result was not
read, `confirmed` is final. `sent` exists only inside a run; `unknown` is saved
before a request, so a run that breaks off leaves `unknown`.

Pace: DEV gets at most one publication per UTC day, the newest material first;
the GitHub channels get every pending material. Archive materials (`origin` other than `known`) are held: bulk
delivery of the archive needs the Owner's separate word.

Channels are off unless their switch is "true". Configuration comes from the
environment (`Settings.from_env`); nothing has an installation-specific default.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
for _path in (_REPO_ROOT, _REPO_ROOT / "linkedin_publisher"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import requests  # noqa: E402

from cross_post import package as pkg  # noqa: E402
from cross_post import projection as proj  # noqa: E402
from cross_post import render  # noqa: E402
from safety_pause import SafetyPauseState, check_safety_pause_state  # noqa: E402


def _load_registry():
    """The Registry contract and writer, loaded by path: the bare module name
    `contract` also belongs to strategy_layer, so it is bound only while the
    writer is imported."""

    def load(name: str, path: Path):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module

    directory = _REPO_ROOT / "publication_registry"
    previous = sys.modules.get("contract")
    contract = load("delivery_registry_contract", directory / "contract.py")
    sys.modules["contract"] = contract
    try:
        writer = load("delivery_registry_writer", directory / "writer.py")
    finally:
        if previous is None:
            del sys.modules["contract"]
        else:
            sys.modules["contract"] = previous
    return contract.PublicationRecord, writer


PublicationRecord, registry_writer = _load_registry()

DEVTO, GITHUB_MD, GITHUB_PAGES = "devto", "github_md", "github_pages"
SWITCHES = {
    GITHUB_MD: "CROSSPOST_GITHUB_MD_ENABLED",
    GITHUB_PAGES: "CROSSPOST_GITHUB_PAGES_ENABLED",
    DEVTO: "CROSSPOST_DEVTO_ENABLED",
}
_RECORD_PREFIX = {DEVTO: "devto", GITHUB_MD: "github-md", GITHUB_PAGES: "github-pages"}
_CONTENT_ID_RE = re.compile(r"^linkedin-(\d{4}-\d{2}-\d{2})$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# DEV and Jekyll run these as template code and would change the text.
_TEMPLATE_MARKS = ("{{", "{%")
# The rendered "Cite as" section of a page, up to the next rule or heading.
_CITE_AS_RE = re.compile(r"<h2[^>]*>\s*Cite as\s*</h2>(.*?)(?=<hr|<h[1-6]|</body|\Z)", re.DOTALL)

DEVTO_API = "https://dev.to/api/articles"
DEVTO_PER_PAGE = 1000
DEVTO_MAX_PAGES = 20
HTTP_TIMEOUT_SECONDS = 30
GIT_TIMEOUT_SECONDS = 60
PAGE_ATTEMPTS = 6
PAGE_DELAY_SECONDS = 20


class StateError(RuntimeError):
    """A state file exists and cannot be used. No write for that material."""


class ListingIncomplete(RuntimeError):
    """The walk over the DEV articles did not reach its end. No POST."""


class RepositoryError(RuntimeError):
    """A git command on the public repository failed."""


@dataclass
class Settings:
    enabled: tuple[str, ...]
    packages_dir: Path
    state_dir: Path
    registry_dir: str
    config: proj.PublicConfig | None
    config_problem: str | None
    devto_api_key: str
    repo_dir: Path | None
    repo_web_url: str

    @classmethod
    def from_env(cls, env) -> "Settings":
        registry_dir = env.get("REGISTRY_OUTPUT_DIR") or str(_REPO_ROOT / "publication_registry" / "output")
        config, problem = None, None
        try:
            config = proj.PublicConfig(
                author=env.get("CROSSPOST_AUTHOR", ""),
                license=env.get("CROSSPOST_LICENSE", ""),
                license_url=env.get("CROSSPOST_LICENSE_URL", ""),
                pages_base_url=env.get("CROSSPOST_PAGES_BASE_URL", ""),
                ai_disclosure=env.get("CROSSPOST_AI_DISCLOSURE", ""),
            )
        except proj.ProjectionError as error:
            problem = str(error)
        repo_dir = env.get("CROSSPOST_PUBLIC_REPO_DIR")
        return cls(
            enabled=tuple(c for c, name in SWITCHES.items() if env.get(name) == "true"),
            packages_dir=Path(env.get("PACKAGES_DIR") or pkg.package_dir(registry_dir)),
            state_dir=Path(env.get("DELIVERY_STATE_DIR") or Path(registry_dir).parent / "delivery"),
            registry_dir=registry_dir,
            config=config,
            config_problem=problem,
            devto_api_key=env.get("CROSSPOST_DEVTO_API_KEY", ""),
            repo_dir=Path(repo_dir) if repo_dir else None,
            repo_web_url=env.get("CROSSPOST_PUBLIC_REPO_WEB_URL", "").rstrip("/"),
        )


def _utc_day(stamp) -> str | None:
    """The UTC date of an ISO 8601 time, or None when there is none."""
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%Y-%m-%d")
    except (AttributeError, ValueError):
        return None


def _is_publication(article) -> bool:
    """A DEV article that readers can open: an id, a public URL, and no sign
    that it is a draft."""
    return (
        isinstance(article, dict)
        and isinstance(article.get("id"), int)
        and isinstance(article.get("url"), str)
        and article["url"].startswith("https://")
        and article.get("published") is not False
        and ("published_at" not in article or article["published_at"] is not None)
    )


@dataclass
class Material:
    content_id: str
    projection: dict
    rendered: render.RenderedMaterial

    @property
    def files(self) -> dict[str, str]:
        base = f"materials/{self.content_id}"
        return {f"{base}.md": self.rendered.markdown, f"{base}.json": self.rendered.json_text}


@dataclass
class Report:
    """Holds reason codes, ids, URLs and status numbers only; never a response
    body or a matched text."""

    confirmed: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    auth_failures: list[str] = field(default_factory=list)
    held: list[str] = field(default_factory=list)
    not_ready: list[str] = field(default_factory=list)
    skipped: str | None = None
    newest_held: bool = False

    @property
    def exit_code(self) -> int:
        return 1 if self.failures or self.auth_failures or self.newest_held else 0

    def lines(self) -> list[str]:
        head = [f"delivery skipped: {self.skipped}"] if self.skipped else []
        return head + [
            f"confirmed: {self.confirmed}",
            f"pending: {self.pending}",
            f"failures: {self.failures}",
            f"auth_failures: {self.auth_failures}",
            f"held_materials: {self.held}",
            f"agent_not_ready_materials: {len(self.not_ready)}",
            f"agent_not_ready_reasons: {self.not_ready}",
        ]


class PublicRepo:
    """The checkout of the public repository. Publication is one commit and a
    push; what counts as published is the content of the remote branch."""

    def __init__(self, path: Path):
        self.path = path
        self.branch = ""

    def _git(self, *args: str) -> str:
        try:
            done = subprocess.run(
                ["git", "-C", str(self.path), *args], capture_output=True, encoding="utf-8",
                timeout=GIT_TIMEOUT_SECONDS,
            )
        except (OSError, subprocess.TimeoutExpired, UnicodeDecodeError) as error:
            raise RepositoryError(f"git {args[0]}: {type(error).__name__}") from error
        if done.returncode != 0:
            raise RepositoryError(f"git {args[0]} exited {done.returncode}")
        return done.stdout

    def fetch(self) -> None:
        self.branch = self.branch or self._git("symbolic-ref", "--short", "HEAD").strip()
        self._git("fetch", "--quiet", "origin", self.branch)

    def compare(self, files: dict[str, str]) -> str:
        """"same": every file is on the remote with this content. "different":
        a file is there with other content. "absent" otherwise."""
        ref = f"origin/{self.branch}"
        missing = 0
        for name, text in files.items():
            if not self._git("ls-tree", "--name-only", ref, "--", name).strip():
                missing += 1
            elif self._git("show", f"{ref}:{name}") != text:
                return "different"
        return "absent" if missing else "same"

    def published_date(self, content_id: str) -> str | None:
        """`date_published` of the JSON file already on the remote, so that a
        run whose state was lost renders the same content again."""
        ref, name = f"origin/{self.branch}", f"materials/{content_id}.json"
        if not self._git("ls-tree", "--name-only", ref, "--", name).strip():
            return None
        try:
            value = json.loads(self._git("show", f"{ref}:{name}"))["date_published"]
        except (ValueError, KeyError, TypeError):
            return None
        return value if isinstance(value, str) and _DATE_RE.match(value) else None

    def was_published(self, name: str) -> bool:
        """True when the remote branch ever held the file."""
        return bool(self._git("log", "-1", "--format=%H", f"origin/{self.branch}", "--", name).strip())

    def publish(self, files: dict[str, str], message: str) -> None:
        self._git("merge", "--ff-only", "--quiet", f"origin/{self.branch}")
        for name, text in files.items():
            target = self.path / name
            if target.is_symlink() or target.parent.is_symlink():
                raise RepositoryError("a target path is a symbolic link")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
        self._git("add", "--", *files)
        if self._git("status", "--porcelain", "--", *files).strip():
            self._git("commit", "--quiet", "-m", message, "--", *files)
        self._git("push", "--quiet", "origin", f"HEAD:{self.branch}")

    def committed_at(self, name: str) -> datetime:
        stamp = self._git("log", "-1", "--format=%cI", f"origin/{self.branch}", "--", name).strip()
        return datetime.fromisoformat(stamp)


class Delivery:
    def __init__(self, settings: Settings, *, http=requests, now: datetime | None = None, sleep=time.sleep):
        self.settings = settings
        self.http = http
        self.now = now or datetime.now(timezone.utc)
        self.today = self.now.strftime("%Y-%m-%d")
        self.sleep = sleep
        self.report = Report()
        self.packages: dict[str, dict] = {}
        self._materials: dict[str, Material | None] = {}
        self._dates: dict[str, str] = {}
        self._remote_dates: dict[str, str] = {}

    # --- state and records -------------------------------------------------

    def _state_path(self, channel: str, content_id: str) -> Path:
        return self.settings.state_dir / f"{channel}-{content_id}.json"

    def state(self, channel: str, content_id: str) -> dict:
        try:
            data = json.loads(self._state_path(channel, content_id).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"state": "ready"}
        except (OSError, ValueError) as error:
            raise StateError(f"unreadable state of {channel} {content_id}") from error
        if not isinstance(data, dict) or data.get("state") not in ("ready", "unknown", "confirmed"):
            raise StateError(f"invalid state of {channel} {content_id}")
        return data

    def save_state(self, channel: str, content_id: str, state: str, **values) -> None:
        data = {"channel": channel, "content_id": content_id, "state": state, **values}
        published_on = self._dates.get(content_id) or self.state(channel, content_id).get("published_on")
        if published_on:
            data["published_on"] = published_on
        path = self._state_path(channel, content_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".state-", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
        os.replace(tmp, path)

    def record_id(self, channel: str, content_id: str) -> str:
        return f"{_RECORD_PREFIX[channel]}-{_CONTENT_ID_RE.match(content_id).group(1)}"

    def is_done(self, channel: str, content_id: str) -> bool:
        """Confirmed by the state file or by a `pass` Registry record. A
        confirmed state without a record gets its record here."""
        state = self.state(channel, content_id)
        record = registry_writer.read_record(self.record_id(channel, content_id))
        if state["state"] == "confirmed":
            if record is None:
                self._write_record(channel, content_id, state["url"],
                                   datetime.fromisoformat(state["published_at"]))
            return True
        return record is not None and record.gate_status == "pass"

    def _state_or_ready(self, channel: str, content_id: str) -> dict:
        """The state of another channel: its broken file stops its own writes
        only."""
        try:
            return self.state(channel, content_id)
        except StateError:
            return {"state": "ready"}

    def _write_record(self, channel: str, content_id: str, url: str, published_at: datetime) -> bool:
        package = self.packages[content_id]
        try:
            registry_writer.write_record(PublicationRecord(
                content_id=self.record_id(channel, content_id),
                platform=channel,
                url=url,
                published_at=published_at,
                claim_id=package["claim_id"],
                gate_policy=package["gate_policy"],
                gate_version=package["gate_version"],
                gate_status="pass",
                gate_evaluated_at=datetime.fromisoformat(package["gate_evaluated_at"]),
            ))
        except Exception as error:  # noqa: BLE001 — retried by the next run
            self.report.failures.append(f"{channel} {content_id}: registry_record:{type(error).__name__}")
            return False
        return True

    def confirm(self, channel: str, content_id: str, url: str, published_at: datetime, **values) -> None:
        """The record comes first: without it the channel stays `unknown`, and
        the next run finds the publication again and repeats only the record."""
        previous = self.state(channel, content_id)
        if not self._write_record(channel, content_id, url, published_at):
            self.save_state(channel, content_id, "unknown",
                            **{k: previous[k] for k in ("attempted_on", "pushed") if k in previous})
            return
        kept = {k: previous[k] for k in ("attempted_on", "pushed") if k in previous}
        self.save_state(channel, content_id, "confirmed", url=url,
                        published_at=published_at.isoformat(), **{**kept, **values})
        self.report.confirmed.append(f"{channel} {content_id} {url}")

    # --- materials ---------------------------------------------------------

    def publication_date(self, content_id: str) -> str:
        """The `date_published` of the public material (requirement 59): the
        date already used for a channel or published in the repository, else
        the day of the LinkedIn publication, else today. The package holds the day it was built, which
        is not the publication day when the first publish attempt failed."""
        for channel in SWITCHES:
            try:
                published_on = self.state(channel, content_id).get("published_on")
            except StateError:
                continue  # stops the writes of that channel only
            if published_on:
                return published_on
        if content_id in self._remote_dates:
            return self._remote_dates[content_id]
        record = registry_writer.read_record(content_id)
        if record is not None and record.gate_status == "pass":
            return record.published_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
        return self.today

    def load_packages(self) -> list[str]:
        """The ids of the deliverable packages, newest first. Fills the report
        with the ones that are not ready or cannot be read."""
        if not self.settings.packages_dir.is_dir():
            return []
        eligible = []
        for path in sorted(self.settings.packages_dir.glob("*.json"), reverse=True):
            content_id = path.stem
            try:
                package = pkg.read_package(content_id, self.settings.packages_dir)
                if not _CONTENT_ID_RE.match(content_id) or package.get("content_id") != content_id:
                    raise ValueError("content_id")
            except Exception as error:  # noqa: BLE001 — one bad file does not stop the others
                self.report.failures.append(f"package {path.name}: unusable:{type(error).__name__}")
                continue
            if package.get("agent_ready") is not True:
                self.report.not_ready.append(f"{content_id}: {package.get('agent_failure_reason')}")
            elif package.get("origin") != "known":
                self.report.held.append(f"{content_id}: archive_delivery_not_permitted")
            else:
                self.packages[content_id] = package
                eligible.append(content_id)
        return eligible

    def material(self, content_id: str) -> Material | None:
        """The rendered and scanned material, or None when it must not leave.
        Every channel takes its text from here, so a refusal stops all
        external writes of the material."""
        if content_id in self._materials:
            return self._materials[content_id]
        material, reason = None, None
        try:
            self._dates[content_id] = self.publication_date(content_id)
            package = dict(self.packages[content_id], date_published=self._dates[content_id])
            projection = proj.build_projection(package, self.settings.config)
            rendered = render.render_material(projection)
            if any(render.extract_post_text(text) != package["post"]
                   for text in (rendered.markdown, rendered.body_markdown)):
                reason = "post_text_differs"
            elif any(mark in rendered.markdown for mark in _TEMPLATE_MARKS):
                reason = "template_syntax_in_text"
            else:
                proj.scan_material(rendered)
                material = Material(content_id, projection, rendered)
        except proj.SecretFoundError:
            reason = "secret_scan_blocked"
        except (proj.ProjectionError, render.RenderError) as error:
            reason = str(error)  # names a field and a rule, never the text
        except Exception as error:  # noqa: BLE001 — no verdict is not a pass
            reason = f"not_publishable:{type(error).__name__}"
        if reason:
            self.report.held.append(f"{content_id}: {reason}")
            if content_id == max(self.packages):
                self.report.newest_held = True
        self._materials[content_id] = material
        return material

    # --- GitHub Markdown and Pages -----------------------------------------

    def deliver_repository(self, content_ids: list[str]) -> None:
        """Puts the files of pending materials into the public repository and
        confirms the Markdown channel. Both GitHub channels need the files;
        each is accounted for separately."""
        channels = [c for c in (GITHUB_MD, GITHUB_PAGES) if c in self.settings.enabled]
        if not channels:
            return
        if not self.settings.repo_dir or not self.settings.repo_web_url:
            self.report.failures.append("github: repository_not_configured")
            return
        repo = PublicRepo(self.settings.repo_dir)
        fetched = False
        for content_id in content_ids:
            try:
                pending = []
                for channel in channels:
                    try:
                        if not self.is_done(channel, content_id):
                            pending.append(channel)
                    except Exception as error:  # noqa: BLE001 — stops this channel only
                        self.report.failures.append(f"{channel} {content_id}: {type(error).__name__}")
                if not pending:
                    continue
                pushed_before = (self._state_or_ready(GITHUB_MD, content_id)["state"] == "confirmed"
                                 or self._state_or_ready(GITHUB_PAGES, content_id).get("pushed", False))
                if pushed_before and GITHUB_MD not in pending:
                    continue  # only the page check is left
                if not fetched:
                    repo.fetch()
                    fetched = True
                published_on = repo.published_date(content_id)
                if published_on:
                    self._remote_dates[content_id] = published_on
                material = self.material(content_id)
                if material is None:
                    continue
                found = repo.compare(material.files)
                if found == "different":
                    for channel in pending:
                        self.save_state(channel, content_id, "unknown", reason="remote_content_differs")
                    self.report.failures.append(f"github {content_id}: remote_content_differs")
                    continue
                if found == "absent":
                    if pushed_before or any(repo.was_published(name) for name in material.files):
                        continue  # published once and removed since; not put back
                    for channel in pending:
                        self.save_state(channel, content_id, "unknown")
                    try:
                        repo.publish(material.files, f"publish {content_id}")
                    except RepositoryError:
                        repo.fetch()
                        if repo.compare(material.files) != "same":
                            raise
                    else:
                        repo.fetch()
                        if repo.compare(material.files) != "same":
                            raise RepositoryError("the pushed files are not on the remote")
                if GITHUB_PAGES in pending:
                    self.save_state(GITHUB_PAGES, content_id, "unknown", pushed=True)
                if GITHUB_MD in pending:
                    name = f"materials/{content_id}.md"
                    self.confirm(GITHUB_MD, content_id, f"{self.settings.repo_web_url}/blob/{repo.branch}/{name}",
                                 repo.committed_at(name))
            except RepositoryError as error:
                self.report.failures.append(f"github {content_id}: {error}")
                return
            except Exception as error:  # noqa: BLE001 — one material does not stop the others
                self.report.failures.append(f"github {content_id}: {type(error).__name__}")

    def _page_is_served(self, url: str, content_id: str) -> bool:
        try:
            response = self.http.get(url, timeout=HTTP_TIMEOUT_SECONDS)
            return response.status_code == 200 and any(
                f"({content_id})" in block for block in _CITE_AS_RE.findall(response.text))
        except requests.RequestException:
            return False

    def check_pages(self, content_ids: list[str]) -> None:
        """A page is confirmed only by a 200 answer whose "Cite as" block holds
        the content_id (requirement 75). A page not served yet stays `unknown` for the next
        run; only the newest one is waited for."""
        if GITHUB_PAGES not in self.settings.enabled:
            return
        waited = False
        for content_id in content_ids:
            try:
                if self.is_done(GITHUB_PAGES, content_id):
                    continue
                if not (self.state(GITHUB_PAGES, content_id).get("pushed")
                        or self._state_or_ready(GITHUB_MD, content_id)["state"] == "confirmed"):
                    continue  # the files of this material are not published yet
                url = proj.canonical_url(self.settings.config, content_id)
                attempts = 1 if waited else PAGE_ATTEMPTS
                waited = True
                for attempt in range(attempts):
                    if attempt:
                        self.sleep(PAGE_DELAY_SECONDS)
                    if self._page_is_served(url, content_id):
                        self.confirm(GITHUB_PAGES, content_id, url, self.now)
                        break
                else:
                    self.report.pending.append(f"{GITHUB_PAGES} {content_id}: page_not_served_yet")
            except Exception as error:  # noqa: BLE001
                self.report.failures.append(f"{GITHUB_PAGES} {content_id}: {type(error).__name__}")

    # --- DEV ---------------------------------------------------------------

    def _devto_headers(self) -> dict:
        return {"api-key": self.settings.devto_api_key, "Accept": "application/vnd.forem.api-v1+json",
                "User-Agent": "article-pipeline"}

    def _record_status(self, content_id: str, status: int) -> None:
        line = f"{DEVTO} {content_id}: rejected_{status}"
        (self.report.auth_failures if status in (401, 403) else self.report.failures).append(line)

    def devto_articles(self) -> dict[str, dict]:
        """Every article of the account by canonical URL (requirement 66).
        Raises ListingIncomplete unless a page shorter than the page size was
        reached."""
        articles: dict[str, dict] = {}
        for page in range(1, DEVTO_MAX_PAGES + 1):
            try:
                response = self.http.get(
                    f"{DEVTO_API}/me/all", params={"per_page": DEVTO_PER_PAGE, "page": page},
                    headers=self._devto_headers(), timeout=HTTP_TIMEOUT_SECONDS, allow_redirects=False,
                )
                if response.status_code != 200:
                    raise ListingIncomplete(f"status_{response.status_code}")
                items = response.json()
            except (requests.RequestException, ValueError) as error:
                raise ListingIncomplete(type(error).__name__) from error
            if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
                raise ListingIncomplete("not_a_list")
            for item in items:
                canonical = item.get("canonical_url")
                if not isinstance(item.get("id"), int) or not isinstance(canonical, str) or not canonical:
                    raise ListingIncomplete("unusable_item")  # it cannot be matched
                articles[canonical.rstrip("/")] = item
            if len(items) < DEVTO_PER_PAGE:
                return articles
        raise ListingIncomplete("too_many_pages")

    def _published_today(self, articles: dict[str, dict]) -> bool:
        """DEV has had its publication of the day: an attempt recorded here, an
        article of the account, or a Registry record (requirement 72). The last
        two hold when the state of an earlier run was lost. An unreadable state
        may hide an attempt of today, so it counts as one."""
        if any(_utc_day(a.get("published_at")) == self.today for a in articles.values()):
            return True
        for content_id in self.packages:
            try:
                attempted_on = self.state(DEVTO, content_id).get("attempted_on")
            except StateError:
                return True
            if attempted_on == self.today:
                return True
            record = registry_writer.read_record(self.record_id(DEVTO, content_id))
            if record is not None and record.published_at.astimezone(timezone.utc).strftime("%Y-%m-%d") == self.today:
                return True
        return False

    def _confirm_article(self, content_id: str, article: dict) -> None:
        """Confirms only an article that readers can open; anything else is held
        as `unknown`: no record, and no second request while it is listed."""
        if not _is_publication(article):
            state = self.state(DEVTO, content_id)
            self.save_state(DEVTO, content_id, "unknown", reason="not_published",
                            **{k: state[k] for k in ("attempted_on",) if k in state})
            self.report.failures.append(f"{DEVTO} {content_id}: not_a_publication")
            return
        stamp = article.get("published_at")
        published_at = datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else self.now
        self.confirm(DEVTO, content_id, article["url"], published_at, id=article["id"])

    def deliver_devto(self, content_ids: list[str]) -> None:
        if DEVTO not in self.settings.enabled:
            return
        if not self.settings.devto_api_key:
            self.report.auth_failures.append(f"{DEVTO}: credentials_missing")
            return
        pending = []
        for content_id in content_ids:
            try:
                if not self.is_done(DEVTO, content_id):
                    pending.append(content_id)
            except Exception as error:  # noqa: BLE001 — unreadable state or record: no write
                self.report.failures.append(f"{DEVTO} {content_id}: {type(error).__name__}")
        if not pending:
            return
        try:
            articles = self.devto_articles()
        except ListingIncomplete as error:
            line = f"{DEVTO}: listing_incomplete:{error}"
            (self.report.auth_failures if str(error) in ("status_401", "status_403")
             else self.report.failures).append(line)
            return
        missing = []
        for content_id in pending:
            article = articles.get(proj.canonical_url(self.settings.config, content_id).rstrip("/"))
            if article is None:
                missing.append(content_id)
                state = self.state(DEVTO, content_id)
                if state["state"] == "unknown":
                    self.save_state(DEVTO, content_id, "ready",
                                    **{k: state[k] for k in ("attempted_on",) if k in state})
                continue
            try:
                self._confirm_article(content_id, article)
            except Exception as error:  # noqa: BLE001
                self.report.failures.append(f"{DEVTO} {content_id}: {type(error).__name__}")
        if self._published_today(articles):
            self.report.pending.extend(f"{DEVTO} {c}: daily_limit" for c in missing)
            return
        for content_id in missing:
            material = self.material(content_id)
            if material is not None:
                self.post_article(material)
                return

    def post_article(self, material: Material) -> None:
        content_id = material.content_id
        payload = {"article": {
            "title": material.projection["title"],
            "body_markdown": material.rendered.body_markdown,
            "published": True,
            "canonical_url": material.projection["canonical_url"],
            "ai_disclosure_level": "fully_autonomous",
        }}
        # Saved before the request: a run that breaks off leaves `unknown`.
        self.save_state(DEVTO, content_id, "unknown", attempted_on=self.today)
        article, status = None, None
        try:
            response = self.http.post(DEVTO_API, json=payload, headers=self._devto_headers(),
                                      timeout=HTTP_TIMEOUT_SECONDS, allow_redirects=False)
            status = response.status_code
            if status in (200, 201):
                article = response.json()
        except (requests.RequestException, ValueError):
            pass
        if isinstance(article, dict):
            try:
                self._confirm_article(content_id, article)
            except Exception as error:  # noqa: BLE001 — stays unknown; the next run finds it
                self.report.failures.append(f"{DEVTO} {content_id}: {type(error).__name__}")
        elif status is not None and 400 <= status < 500 and status != 408:
            self.save_state(DEVTO, content_id, "ready", reason=f"rejected_{status}")
            self._record_status(content_id, status)
        else:
            self.report.failures.append(f"{DEVTO} {content_id}: unknown_result")

    # --- the run -----------------------------------------------------------

    def run(self) -> Report:
        if not self.settings.enabled:
            self.report.skipped = "every channel is off"
            return self.report
        if check_safety_pause_state() == SafetyPauseState.OPEN:
            self.report.skipped = "SAFETY_PAUSE is OPEN"
            return self.report
        if self.settings.config is None:
            self.report.failures.append(f"configuration: {self.settings.config_problem}")
            return self.report
        registry_writer.OUTPUT_DIR = self.settings.registry_dir
        content_ids = self.load_packages()
        for step in (self.deliver_repository, self.check_pages, self.deliver_devto):
            try:
                step(content_ids)
            except Exception as error:  # noqa: BLE001 — a failed channel does not stop the others
                self.report.failures.append(f"{step.__name__}: {type(error).__name__}")
        return self.report


def main() -> int:
    report = Delivery(Settings.from_env(os.environ)).run()
    for line in report.lines():
        print(line)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
