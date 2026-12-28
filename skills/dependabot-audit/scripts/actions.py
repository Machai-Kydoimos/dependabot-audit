#!/usr/bin/env python3
"""Phase 4 for GitHub Actions: what a new pin changes, and the tool it now installs.

An action cannot be run locally at two versions, so the method was its release notes and
a diff of `action.yml`, and neither says which tool an action installs. `fpga-board-sim`
#494 bumped setup-uv 10.4.0 -> 10.4.2: the notes speak of checksums and a mirror, the
manifest changed one description, and the uv its CI runs went from 0.13.9 to 0.13.12
(#218).
Every action keeps that version somewhere else, and a floating input is resolved while
the job runs, so no one read of the source answers for all of them.

**The job logs do.** A step's log opens with its pin and the inputs as the runner
resolved them, then names what it installs. For each action the PR moves:

  1. `action.yml` at both pins: the diff, and each input or output that changed against
     what this repository sets and reads;
  2. the step's log on this PR against the same job's nearest run on the old pin, by the
     versions each side names. Of a matrix one job is read, and it says of how many;
  3. for a tool that moved, the advisories its own repository publishes, placed at both
     versions with the row of Phase 7's table each selects, and its `changelog.py` range.

**The tool's own repository, because the usual places can be behind it.** On 2026-12-28
uv's listed GHSA-vjvj-3m3f-fgmm, which covers 0.13.9. GitHub's global database answered
404 for it, and OSV's records of the PyPI package had nothing.

**A version can move, and not by the pin.** `version: latest` is resolved when the job
runs, so the newer of the two versions has to have been out for a day before either run:
then both runs could have had it. The workflow can have set an input differently at the
time of the older run, and an action can read its version from a file of the repository.
Where any of these holds, the advisory a new version brings is `underivable`, and not
introduced.

**What was not observed is said.** A workflow that did not run on the PR, a log that is
gone, an old pin with no run near: each reads as "nothing moved" if left out. Of 54
public PRs bumping 18 actions, the logs of 34 could be compared, and in 14 no workflow
that holds the pin had run.

    actions.py --owner OWNER --name NAME --ref pr-<N> --base <merge base>
    actions.py --tool OWNER/REPO --from OLD --to NEW [--ran TIME]

The second form reads step 3 alone, for a tool whose log names no download address. The
first form prints that call, with the time of the earlier run.

Exit status: 0 = every action's manifest is identical at both pins, and every version
its step printed was printed on both. 1 = something changed or was not observed, each
named. 2 = could not run.

Requires Python 3.11+, `git` and `gh`. A job log needs a token that can read the
repository, and GitHub keeps one for 90 days.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import difflib
import json
import os
import posixpath
import re
import subprocess
import sys
import urllib.parse
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, NamedTuple, NoReturn

# The order of versions is Phase 1's, the placing of an advisory Phase 3's, and the
# matching of a job to its definition Phase 6's: one each, so no two phases disagree.
import audit
import changelog
import exercised
import runners
import vendored

TIMEOUT = 60
WORKFLOWS = exercised.WORKFLOWS
# Where a bot moves a pin: the workflows, and the actions this repository defines, in
# whatever directory. `top`, because a pathspec is read from the directory git runs in.
PINNED_IN = (":(top).github", ":(top,glob)**/action.yml", ":(top,glob)**/action.yaml")

JOBS = 16  # jobs compared per action
NEAREST = 6  # runs tried per workflow for the old pin, nearest in time first
THREADS = 12
SHOWN_DIFF = 60
SHOWN = 8
HOUR = datetime.timedelta(hours=1)
# rumdl published v0.2.73 an hour and a half before its files were there to install.
DAY = datetime.timedelta(days=1)

USES = re.compile(
    r"""^(?P<side>[-+])(?:[^#]*?[\s{,-])??uses:\s*["']?"""
    r"""(?P<action>[\w.-]+/[\w./-]+)@(?P<ref>[^\s"'#,}]+)"""
    r"""["']?\s*(?:#\s*(?P<comment>\S+))?"""
)
STAMP = re.compile(r"^\ufeff?\d{4}-\d\d-\d\dT\S+Z ?")
# What a terminal acts on: the colours the runner prints a command in, and whatever else
# a step wrote. gh's guard against it is off for a log, so it ends here.
CONTROL = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|[\x00-\x08\x0b-\x1f\x7f-\x9f]")
HEADER = "##[group]Run "
IMAGE = re.compile(r"##\[group\]Runner Image\n\S+ Image: (\S+)\n\S+ Version: (\S+)")

# What differs between any two runs, and is no version. An address is one by what stands
# around it: four numbers alone can be a version, as Java's 17.0.9.1 is.
NOISE = [
    (re.compile(pattern, re.IGNORECASE), name)
    for pattern, name in (
        (r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", "<id>"),
        (r"\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d\S*", "<time>"),
        (r"\b\d{8}\.\d{6}\.\d+\b", "<time>"),
        (r"\b[0-9a-f]{10,}\b", "<hash>"),
        (
            r"(?:(?<=\.\.\. )|(?<=, )|(?<=\|)|(?<=\()|(?<=trying ))"
            r"(?:\d{1,3}\.){3}\d{1,3}(?=$|,|\||:\d|\) port)",
            "<address>",
        ),
        (
            r"(?<![\w.])\d+(?:\.\d+)?\s?"
            r"(?:[kmg]i?b?s?(?:/s(?:ec)?)?|bytes|ms|s|secs?|seconds|m|min|%)(?!\w)",
            "<amount>",
        ),
    )
]
VERSION = re.compile(
    r"(?<![\d.])(?<![\d.][a-z])v?"
    r"(\d+\.\d+(?:\.\d+)*(?:-?(?:alpha|beta|rc|a|b|dev|post|nightly)\.?\d+)?)"
    r"(?!\w|\.\d)",
    re.IGNORECASE,
)
# A release download names its repository. setup-uv and ruff-action fetch from Astral's
# mirror of GitHub, whose path carries the repository without its owner. The tag is
# printed for the reader to run, and the log is the audited code's own words, so it
# holds nothing that a shell reads.
DOWNLOAD = re.compile(
    r"(?:github\.com/(?P<slug>[\w.-]+/[\w.-]+)|releases\.astral\.sh/github/(?P<astral>[\w.-]+))"
    r"/releases/download/(?P<tag>[\w.+@-]+)/"
)

CLAUSE = re.compile(r"(<=|>=|==?|<|>)\s*(v?\d[\w.+-]*)", re.IGNORECASE)
GLUE = re.compile(r"[\s,;&|]+|\band\b|\bor\b", re.IGNORECASE)

Key = tuple[Any, ...]


def fail(what: str) -> NoReturn:
    """Exit 2. Reserved for "could not run", never for "ran and found something"."""
    print(f"error: {what}", file=sys.stderr)
    raise SystemExit(2)


def _git(args: list[str], *, ok: tuple[int, ...] = (0,)) -> str:
    try:
        proc = subprocess.run(  # noqa: S603
            ["git", "-c", "core.quotePath=off", *args],  # noqa: S607
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=TIMEOUT,
        )
    except FileNotFoundError:
        fail("`git` is not on PATH")
    except subprocess.TimeoutExpired:
        fail(f"`git {' '.join(args[:2])}` exceeded {TIMEOUT}s")
    if proc.returncode not in ok:
        fail(f"`git {' '.join(args[:2])}` failed: {proc.stderr.strip()[:200]}")
    return proc.stdout


# Since 2.97.0 `gh api` refuses text with a terminal escape in it, which every job log has,
# unless this allows it. An older gh does not know the flag.
VERBATIM = "--allow-escape-sequences"
ABSENT = re.compile(r"\bHTTP 4(?:04|10)\b")


class Unread(Exception):
    """A call that failed, and not because what it asked for is not there."""


def _gh(args: list[str]) -> str | None:
    """`gh` stdout, or None where GitHub has no such thing: 404 for a tag with no release
    or a file under its other name, 410 for an expired log. Each caller says what that
    leaves open. A log is any bytes a job printed, hence `errors`."""
    try:
        proc = subprocess.run(  # noqa: S603
            ["gh", *args],  # noqa: S607
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=TIMEOUT,
        )
    except FileNotFoundError:
        fail("`gh` is not on PATH; the runs and their logs are GitHub's")
    except subprocess.TimeoutExpired:
        raise Unread(f"no answer in {TIMEOUT}s") from None
    if proc.returncode == 0:
        return proc.stdout
    if VERBATIM in args and "unknown flag" in proc.stderr:
        return _gh([arg for arg in args if arg != VERBATIM])
    if ABSENT.search(proc.stderr):
        return None
    said = proc.stderr.strip().partition("\n")[0].removeprefix("gh: ")
    raise Unread(said[:200] or f"gh exited {proc.returncode}")


Call = tuple[str, ...]


class Reader:
    """`gh api` answers: each asked once, and together where none waits on another. The
    actions a grouped PR moves run in the same jobs, and a log can be megabytes."""

    def __init__(self) -> None:
        self._kept: dict[Call, str | None] = {}
        self.failed: dict[Call, str] = {}  # and why: these read as absent above

    def __call__(self, *calls: Call) -> list[str | None]:
        new = [call for call in dict.fromkeys(calls) if call not in self._kept]
        if new:
            with ThreadPoolExecutor(THREADS) as pool:
                self._kept |= zip(new, pool.map(self._ask, new), strict=True)
        return [self._kept[call] for call in calls]

    def _ask(self, call: Call) -> str | None:
        try:
            return _gh(["api", *call])
        except Unread as exc:
            self.failed[call] = str(exc)
            return None

    def failures(self) -> list[str]:
        """One line, whatever each caller made of them: to a caller, a rate limit and a
        run that never was look the same."""
        reasons = list(self.failed.values())
        return [f"{len(reasons)} call(s) to GitHub failed, the first with: {reasons[0]}"
                ] if reasons else []  # fmt: skip

    def rows(self, call: Call) -> list[dict[str, Any]] | None:
        """The answer of a `--jq` filter that emits one object per line."""
        (out,) = self(call)
        return None if out is None else [json.loads(x) for x in out.splitlines() if x.strip()]


RUN = "{id, path, status, created_at, head_branch}"


def runs_at(repo: str, sha: str) -> Call:
    path = f"repos/{repo}/actions/runs?head_sha={sha}&per_page=100"
    return ("--paginate", path, "--jq", f".workflow_runs[] | {RUN}")


def runs_until(repo: str, workflow: str, last: datetime.datetime) -> Call:
    """The newest runs up to a moment, one page: that is where the nearest to it are."""
    path = (
        f"repos/{repo}/actions/workflows/{urllib.parse.quote(posixpath.basename(workflow))}/runs"
        f"?status=completed&per_page=20&created=*..{last:%Y-%m-%dT%H:%M:%SZ}"
    )
    return (path, "--jq", f".workflow_runs[] | {RUN}")


def jobs_of(repo: str, run: dict[str, Any]) -> Call:
    path = f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100"
    return ("--paginate", path, "--jq", ".jobs[] | {id, name, conclusion, steps: [.steps[]?.name]}")


def log_of(repo: str, job: dict[str, Any]) -> Call:
    """Per job. The archive of a whole run held 1 of its 26 jobs when it was tried."""
    return (f"repos/{repo}/actions/jobs/{job['id']}/logs", VERBATIM)


def manifests(action: str, ref: str) -> list[Call]:
    """Where its interface can be. A path to a YAML file is a reusable workflow. Raw,
    because above 1 MiB the JSON form answers 200 with no content."""
    owner, repo, *rest = action.split("/")
    inside = "/".join(rest)
    names = [posixpath.join(inside, name) for name in ("action.yml", "action.yaml")]
    return [
        ("-H", "Accept: application/vnd.github.raw", f"repos/{owner}/{repo}/contents/{n}?ref={ref}")
        for n in ([inside] if inside.endswith((".yml", ".yaml")) else names)
    ]


def released(slug: str, tag: str) -> Call:
    return (f"repos/{slug}/releases/tags/{tag}", "--jq", ".published_at")


def advisories_of(slug: str) -> Call:
    path = f"repos/{slug}/security-advisories?per_page=100"
    keys = "{ghsa_id, severity, summary, withdrawn_at, vulnerabilities}"
    return ("--paginate", path, "--jq", f".[] | {keys}")


# --- the pins the PR moves ----------------------------------------------------


class Bump(NamedTuple):
    action: str  # owner/repo, or owner/repo/path
    old: str  # each ref as the file writes it, which is how a log's header has it
    new: str
    was: str
    now: str
    files: tuple[str, ...]


def bumps(diff: str) -> tuple[list[Bump], list[str]]:
    """(the pins a `-U0` diff moves, those it adds with nothing to compare)."""
    moved: dict[tuple[str, str, str], Bump] = {}
    added: list[str] = []
    out: list[re.Match[str]] = []
    path = ""

    def shown(pin: re.Match[str]) -> str:
        ref = pin["ref"][:9] if re.fullmatch(r"[0-9a-f]{40}", pin["ref"]) else pin["ref"]
        return f"{ref} ({pin['comment']})" if pin["comment"] else ref

    for line in diff.splitlines():
        if line.startswith("+++ "):
            # git ends a path that holds a space with a tab.
            path = line[4:].rstrip("\t").removeprefix("b/")
        if line.startswith("@@"):
            out = []
        pin = USES.match(line)
        if not pin:
            continue
        if pin["side"] == "-":
            out.append(pin)
            continue
        same = [was for was in out if was["action"] == pin["action"]]
        if not same:
            added.append(f"{pin['action']}@{pin['ref']}")
            continue
        was = same[0]
        if len(same) > 1:  # the next added pin is the next removed one's
            out.remove(was)
        if was["ref"] == pin["ref"]:
            continue
        key = (pin["action"], was["ref"], pin["ref"])
        files = moved[key].files if key in moved else ()
        moved[key] = Bump(*key, shown(was), shown(pin), tuple(dict.fromkeys([*files, path])))
    return list(moved.values()), list(dict.fromkeys(added))


# --- 1. the interface ---------------------------------------------------------


def _table(document: Any, kind: str) -> dict[str, dict[str, Any]]:
    if isinstance(document, dict) and "runs" not in document:
        document = runners.triggers(document).get("workflow_call")
    found = document.get(kind) if isinstance(document, dict) else None
    if not isinstance(found, dict):
        return {}
    return {str(k): v if isinstance(v, dict) else {} for k, v in found.items()}


def users(action: str, documents: Iterable[Any]) -> list[dict[str, Any]]:
    """Every step of this repository that runs the action, at whatever pin, and every job
    that is one: a reusable workflow is called by a job, which holds its `with:`."""
    found = []
    for document in documents:
        jobs = [job for _, job in runners.jobs(document)]
        groups = [jobs, *(job.get("steps") for job in jobs)]
        if isinstance(document, dict) and isinstance(document.get("runs"), dict):
            groups.append(document["runs"].get("steps"))
        for steps in groups:
            found += [s for s in steps or [] if isinstance(s, dict) and _action(s) == action]
    return found


def _action(step: dict[str, Any]) -> str:
    return str(step.get("uses") or "").partition("@")[0].rstrip("/")


def _quoted(value: Any) -> str:
    return json.dumps("" if value is None else value, ensure_ascii=False)


def _changes(old: dict[str, Any] | None, new: dict[str, Any] | None) -> str:
    if new is None:
        return "removed"
    if old is None:
        return "added" + (f", default {_quoted(new['default'])}" if "default" in new else "")
    told = [
        f"{key} {_quoted(old.get(key))} -> {_quoted(new.get(key))}"
        for key in ("default", "required", "deprecationMessage")
        if old.get(key) != new.get(key)
    ]
    return ", ".join(told) or ("description changed" if old != new else "")


def interface(old: str, new: str, steps: list[dict[str, Any]], texts: Iterable[str]) -> list[str]:
    """What moved in the manifest, and whether anything here meets it."""
    try:
        before, after = runners.load(old), runners.load(new)
    except runners.Unreadable as exc:
        return [f"its inputs are unreadable here ({exc}), so read the diff against `with:`"]
    withs = [step["with"] for step in steps if isinstance(step.get("with"), dict)]
    lines = []
    for kind in ("inputs", "outputs"):
        a, b = _table(before, kind), _table(after, kind)
        for name in sorted(a.keys() | b.keys()):
            what = _changes(a.get(name), b.get(name))
            if not what:
                continue
            values = [str(w[name]) for w in withs if name in w]
            if kind == "outputs":
                read = any(re.search(rf"\boutputs\.{re.escape(name)}\b", text) for text in texts)
                here = "READ HERE, by its name" if read else "not read here"
            elif values:
                here = f"SET HERE, {', '.join(dict.fromkeys(v[:60] for v in values))}"
                if len(values) < len(steps):
                    here += f" in {len(values)} of {len(steps)} steps"
            else:
                flipped = name in a and name in b and "default" in what
                here = "not set here" + (", so the new default applies" if flipped else "")
            lines.append(f"{kind[:-1]} {name}: {what}; {here}")
    using = [
        (d.get("runs") or {}).get("using") if isinstance(d, dict) else None for d in (before, after)
    ]
    if using[0] != using[1]:
        lines.append(f"runs.using: {using[0]} -> {using[1]}")
    return lines


def manifest(action: str, ref: str, read: Reader) -> tuple[str, str] | None:
    """(its file name, its text) at that pin."""
    calls = manifests(action, ref)
    for call, text in zip(calls, read(*calls), strict=True):
        if text is not None:
            return posixpath.basename(call[-1].partition("?")[0]), text
    return None


def steady(bump: Bump, read: Reader) -> set[str]:
    """The inputs with one literal default at both pins. Where two runs differ in one of
    them, the workflow set it in one of the two, whatever it sets today."""
    tables = []
    for ref in (bump.old, bump.new):
        found = manifest(bump.action, ref, read)
        try:
            tables.append(_table(runners.load(found[1]) if found else None, "inputs"))
        except runners.Unreadable:
            return set()
    defaults = [{name: str(spec.get("default")) for name, spec in t.items()} for t in tables]
    return {name for name, _ in defaults[0].items() & defaults[1].items()
            if "${{" not in defaults[0][name]}  # fmt: skip


def entry(text: str) -> str:
    """The file or image the runner loads for it: the authority on what it does."""
    try:
        document = runners.load(text)
    except runners.Unreadable:
        return "unread"
    runs = document.get("runs") if isinstance(document, dict) else None
    if not isinstance(runs, dict):
        return "jobs of its own"  # a reusable workflow
    return str(runs.get("main") or runs.get("image") or runs.get("using"))


def report_interface(
    bump: Bump, texts: dict[str, str], documents: list[Any], read: Reader
) -> tuple[bool, list[str]]:
    """Print it. (whether anything changed, what could not be read)"""
    found = []
    for ref, shown in ((bump.old, bump.was), (bump.new, bump.now)):
        at = manifest(bump.action, ref, read)
        if at is None:
            return False, [f"no action.yml or action.yaml could be read at {shown}"]
        found.append(at)
    (name, old), (_, new) = found
    entries = " -> ".join(dict.fromkeys(entry(text) for text in (old, new)))
    print(f"  {name}: {'identical at both pins' if old == new else 'changed'}; runs {entries}")
    if old == new:
        return False, []
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0))[2:]
    for line in diff[:SHOWN_DIFF]:
        print(f"    {line}")
    if len(diff) > SHOWN_DIFF:
        print(f"    ... {len(diff) - SHOWN_DIFF} more line(s) of diff")
    for line in interface(old, new, users(bump.action, documents), texts.values()):
        print(f"    {line}")
    return True, []


# --- 2. the step's own log ----------------------------------------------------


def steps_in(log: str, uses: str) -> list[list[str]]:
    """Each step of a job's log that ran `uses`, from its header to the next step's.

    A composite action's steps have headers of their own, between a `start-action` and
    an `end-action` marker. They are part of it: stopped at the first of them, the log
    of typos, zizmor-action or install-action names no version at all.
    """
    found: list[list[str]] = []
    now: list[str] | None = None
    depth = own = 0
    for raw in log.splitlines():
        line = CONTROL.sub("", STAMP.sub("", raw, count=1))
        if line.startswith("##[start-action "):
            depth += 1
        elif line.startswith("##[end-action "):
            depth -= 1
            if depth < own:
                now = None
        elif line.startswith(HEADER):
            if depth <= own:
                now = None
            if now is None and line.removeprefix(HEADER).strip() == uses:
                now, own = [], depth
                found.append(now)
        elif line.startswith("Post job cleanup."):
            now = None
        if now is not None:
            now.append(line)
    return found


def ran_with(step: list[str]) -> dict[str, str]:
    """The inputs the runner resolved, the manifest's defaults included."""
    inputs: dict[str, str] = {}
    last = ""
    for line in step[1:]:
        if line == "env:" or line.startswith("##["):
            break
        key = re.match(r"^  ([\w.-]+): ?(.*)$", line)
        if key:
            last = key[1]
            inputs[last] = key[2]
        elif last:
            inputs[last] += "\n" + line
    return inputs


def _printed(steps: list[list[str]]) -> list[str]:
    """What the steps printed, after the block at the head of each that lists its inputs."""
    lines = []
    for step in steps:
        ends = (i for i, line in enumerate(step) if line.startswith("##[endgroup]"))
        lines += step[next(ends, 0) + 1 :]
    return lines


def downloads(steps: list[list[str]]) -> dict[str, dict[str, str]]:
    """{repository: {version: the tag}} for every release these steps fetched."""
    found: dict[str, dict[str, str]] = {}
    for line in _printed(steps):
        for hit in DOWNLOAD.finditer(line):
            version = VERSION.search(hit["tag"])
            slug = hit["slug"] or f"astral-sh/{hit['astral']}"
            if version and changelog.valid_slug(slug):
                found.setdefault(slug, {})[version[1]] = hit["tag"]
    return found


def image_of(log: str) -> str:
    """The runner image a job ran on: a step can find a tool there and fetch none."""
    found = IMAGE.search(log, 0, 20_000)
    return " ".join(found.groups()) if found else ""


class Moves(NamedTuple):
    pairs: dict[tuple[str, str], str]  # (old, new): the line on the new side that shows it
    gone: list[str]  # named on the old pin only, and paired with nothing
    came: list[str]
    same: int


def compare(old: list[list[str]], new: list[list[str]]) -> Moves:
    """The versions the logs of one job's steps name at two pins, set against each other.

    By version and not by line, because an action rewords its log between majors: a
    version on one side only is a finding whatever the line looks like, and "every
    version is named on both" holds however they are worded. A line that reads the same
    but for its versions pairs them; so does one repository downloaded on both sides.
    """

    def named(steps: list[list[str]]) -> dict[str, dict[tuple[str, ...], str]]:
        found: dict[str, dict[tuple[str, ...], str]] = {}
        for line in _printed(steps):
            text = line
            for pattern, name in NOISE:
                text = pattern.sub(name, text)
            versions = tuple(VERSION.findall(text))
            if versions:
                shape = re.sub(r"\d+", "<n>", VERSION.sub("<v>", text)).strip()
                found.setdefault(shape, {}).setdefault(versions, line.strip())
        return found

    before, after = named(old), named(new)
    olds = {v for lines in before.values() for versions in lines for v in versions}
    news = {v for lines in after.values() for versions in lines for v in versions}
    gone, came = olds - news, news - olds
    pairs: dict[tuple[str, str], str] = {}
    for shape, lines in after.items():  # in the log's order: a download comes first
        if len(lines) == len(before.get(shape, {})) == 1:
            ((versions, line),) = lines.items()
            ((others, _),) = before[shape].items()
            for was, now in zip(others, versions, strict=False):
                if was != now and (was in gone or now in came):
                    pairs.setdefault((was, now), line)
    fetched = downloads(old)
    for slug, tags in downloads(new).items():
        if len(tags) == len(fetched.get(slug, {})) == 1:
            pair = (next(iter(fetched[slug])), next(iter(tags)))
            if pair[0] != pair[1]:
                pairs.setdefault(pair, f"{slug} {tags[pair[1]]}")
    gone -= {was for was, _ in pairs}
    came -= {now for _, now in pairs}
    return Moves(pairs, sorted(gone), sorted(came), len(olds & news))


def when(stamp: object) -> datetime.datetime:
    moment = datetime.datetime.fromisoformat(str(stamp))
    return moment if moment.tzinfo else moment.replace(tzinfo=datetime.UTC)


def apart(first: object, second: object) -> str:
    """How long after `first` the second came, in the unit that says it."""
    minutes = round((when(second) - when(first)).total_seconds() / 60)
    size, side = abs(minutes), "later" if minutes >= 0 else "earlier"
    if size < 120:
        return f"{size} min {side}"
    return f"{size // 60} h {side}" if size < 48 * 60 else f"{size // 1440} days {side}"


@dataclass
class Seen:
    """One job's steps at the new pin, and the same job's at the old one."""

    path: str
    run: dict[str, Any]
    job: dict[str, Any]
    sets: set[str]  # the inputs that differ between two runs by the workflow's doing only
    names: set[str] = field(default_factory=set)  # this job's, and its matrix's others
    steps: list[list[str]] = field(default_factory=list)
    other: dict[str, Any] = field(default_factory=dict)
    olds: list[list[str]] = field(default_factory=list)
    images: tuple[str, str] = ("", "")  # the older run's, and this one's

    def set_apart(self, olds: list[list[str]]) -> set[str]:
        """The inputs this repository set differently at the time of that older run."""
        return {
            name
            for old, new in zip(olds, self.steps, strict=False)
            for name in self.sets
            if ran_with(old).get(name, "") != ran_with(new).get(name, "")
        }

    def settled(self) -> bool:
        return bool(self.olds) and not self.set_apart(self.olds)


def ran(read: Reader, repo: str, run: dict[str, Any]) -> list[dict[str, Any]]:
    """The run's jobs that ran their steps, by their conclusion."""
    found = read.rows(jobs_of(repo, run)) or []
    return [job for job in found if job.get("conclusion") in exercised.RAN]


def nearest(read: Reader, repo: str, path: str, run: dict[str, Any]) -> list[dict[str, Any]]:
    """The workflow's runs nearest this one in time. Those of the PR's own branch come
    last: after a rebase or two they are the nearest, and they have the new pin."""
    moment = when(run["created_at"])
    found = read.rows(runs_until(repo, path, moment + HOUR)) or []

    def distance(other: dict[str, Any]) -> tuple[bool, datetime.timedelta]:
        own = other.get("head_branch") == run.get("head_branch")
        return own, abs(when(other["created_at"]) - moment)

    return sorted((one for one in found if one["id"] != run["id"]), key=distance)[:NEAREST]


def seen_on(
    bump: Bump, texts: dict[str, str], read: Reader, repo: str, head: str
) -> tuple[list[Seen], list[str]]:
    """(the jobs of this commit that ran the new pin, why the others show nothing)"""
    runs = read.rows(runs_at(repo, head))
    if runs is None:
        return [], ["the runs on this commit could not be listed"]
    uses = f"{bump.action}@{bump.new}"
    # An action of this repository's own is run by its folder, and its step holds the pin.
    own = {f"./{posixpath.dirname(f)}".rstrip("/") for f in bump.files if WORKFLOWS not in f}
    unseen: list[str] = []
    idle: dict[str, str] = {}  # a workflow that holds it and did not run here, and what starts it
    held: dict[str, tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]] = {}
    for path in (p for p in texts if p.startswith(f"{WORKFLOWS}/")):
        name = posixpath.basename(path)
        defined, _ = exercised.jobs_in(path, dict(texts))
        wanted = [
            job
            for job in defined
            if any(s.get("uses") == uses or _action(s) in own for s in job["steps"])
        ]
        mine = [run for run in runs if run.get("path") == path]
        done = [run for run in mine if run.get("status") == "completed"]
        if wanted and not mine:
            starts = runners.triggers(runners.load(texts[path]))
            if set(starts) != {"workflow_call"}:  # those jobs run under their caller's name
                on = ", ".join(runners.describe(event, spec) for event, spec in starts.items())
                idle[name] = on or "nothing"
        elif wanted and not done:
            unseen.append(f"{name} is {mine[0].get('status')}: read it again when it is done")
        elif wanted:
            held[path] = defined, wanted, done
    if not (held or idle or unseen):
        unseen.append("no job here runs it as a step, so no log shows it")

    # The old pin's runs are asked for beside this commit's jobs: neither waits.
    read(
        *(jobs_of(repo, run) for _, _, done in held.values() for run in done),
        *(runs_until(repo, p, when(d[0]["created_at"]) + HOUR) for p, (_, _, d) in held.items()),
    )
    seen: list[Seen] = []
    by_default = steady(bump, read)
    for path, (defined, wanted, done) in held.items():
        picked: dict[str, Seen] = {}
        for run in done:
            for job in ran(read, repo, run):
                match = exercised.best_match(str(job.get("name")), defined)
                if isinstance(match, dict) and match in wanted:
                    sets = {str(k) for s in users(bump.action, [{"jobs": {"": match}}])
                            for k in s.get("with") or {}}  # fmt: skip
                    first = Seen(path, run, job, sets | by_default)
                    picked.setdefault(match["shown"], first).names.add(str(job["name"]))
        if not picked:
            unseen.append(
                f"{posixpath.basename(path)}: no job that holds it was seen to run on this commit"
            )
        seen += picked.values()
    if len(seen) > JOBS:
        unseen.append(f"{len(seen) - JOBS} more job(s) hold it than the {JOBS} read")
    seen = seen[:JOBS]
    near = {one.path: nearest(read, repo, one.path, one.run)[:1] for one in seen}
    calls = [log_of(repo, one.job) for one in seen]
    logs = read(*calls, *(jobs_of(repo, run) for first in near.values() for run in first))
    reasons = collections.Counter[str]()
    for one, call, log in zip(seen, calls, logs, strict=False):
        one.steps, one.images = steps_in(log or "", uses), ("", image_of(log or ""))
        if not one.steps:
            why = "has no step at this pin: it was skipped"
            if log is None:
                gone = "is gone: GitHub keeps one for 90 days"
                why = "could not be read" if call in read.failed else gone
            reasons[f"{posixpath.basename(one.path)}: the job's log {why}"] += 1
    unseen += [f"{why} ({n} job(s))" for why, n in reasons.items()]
    seen = [one for one in seen if one.steps]
    if idle and seen:  # the pin was seen at work, so where else it is held is one line
        unseen.append(f"{_capped(list(idle))} did not run on this commit, and hold(s) it too")
    else:
        unseen += [f"{n} did not run on this commit; it starts on: {on}" for n, on in idle.items()]
    return seen, unseen


def pair_up(bump: Bump, seen: list[Seen], read: Reader, repo: str) -> list[str]:
    """Find each job's nearest run on the old pin. Returns why a job has none.

    A run in which this repository set the inputs as it does now is preferred: against
    any other, a version can differ because the workflow did.
    """
    uses = f"{bump.action}@{bump.old}"
    unseen = []
    for path in dict.fromkeys(one.path for one in seen):
        jobs = [one for one in seen if one.path == path]
        near = nearest(read, repo, path, jobs[0].run)
        lost = collections.Counter[str]()
        for run in near:
            here = []
            by_name = {job["name"]: job for job in ran(read, repo, run)}
            for one in jobs:
                job = by_name.get(one.job["name"])
                # GitHub names a step with no `name:` by its pin, which rules a run out unread.
                pins = [s for s in (job or {}).get("steps") or [] if f" {bump.action}@" in s]
                if job and not one.settled() and (not pins or f"Run {uses}" in pins):
                    here.append((one, job))
            for (one, _), log in zip(here, read(*(log_of(repo, j) for _, j in here)), strict=True):
                olds = steps_in(log or "", uses)
                lost[one.job["name"]] += log is None
                if olds and (not one.olds or not one.set_apart(olds)):
                    one.other, one.olds = run, olds
                    one.images = image_of(log or ""), one.images[1]
            if all(one.settled() for one in jobs):
                break
        alone = [one.job["name"] for one in jobs if not one.olds]
        if alone:
            why = f"no run on the old pin among the {len(near)} nearest"
            if not near:
                why = "no other run of it was found"
            elif logs := sum(lost[name] for name in alone):
                why = (
                    f"no log of the old pin among the {len(near)} nearest runs "
                    f"({logs} log(s) gone or unread)"
                )
            unseen.append(
                f"{posixpath.basename(path)}: {why}, in {len(alone)} job(s), so what moved is "
                f"not known"
            )
    return unseen


# --- 3. a tool that moved -----------------------------------------------------


def order(version: str) -> Key | None:
    try:
        return audit._version_key(version)
    except ValueError:
        return None


def newest(*versions: str) -> str:
    return max(versions, key=lambda version: order(version) or ())


class Span(NamedTuple):
    low: Key | None
    from_low: bool
    high: Key | None
    to_high: bool

    def holds(self, here: Key) -> bool:
        above = self.low is None or here > self.low or (self.from_low and here == self.low)
        below = self.high is None or here < self.high or (self.to_high and here == self.high)
        return above and below


def spans(text: str | None) -> list[Span] | None:
    """The stretches a maintainer's range names, or None where any of it is not read.

    The field is free text: of 1,261 ranges in 48 tools' repositories, 121 are not a
    plain list of comparisons. Every one has to be read whole or not at all.
    """
    clauses = CLAUSE.findall(text or "")
    if not clauses or GLUE.sub("", CLAUSE.sub("", text or "")):
        return None
    found: list[Span] = []
    low: tuple[Key, bool] | None = None
    for sign, written in clauses:
        key = order(written)
        if key is None:
            return None
        if sign.startswith(">"):
            if low:
                found.append(Span(low[0], low[1], None, False))
            low = (key, sign == ">=")
        elif sign.startswith("="):
            found.append(Span(key, True, key, True))
        else:
            floor, included = low or (None, False)
            found.append(Span(floor, included, key, sign == "<="))
            low = None
    if low:
        # `< 2.0, >= 1.0` is one stretch written backwards, and read as two it is
        # every version there is.
        if any(span.low is None and span.high and low[0] <= span.high for span in found):
            return None
        found.append(Span(low[0], low[1], None, False))
    return found


def affects(advisory: dict[str, Any], version: str) -> bool | None:
    """Does it cover this version? None where its text does not say.

    - A range with no end ends at the patched version. cli/cli's GHSA-8cg3-r6g9-fpg2 is
      `>= v2.10.0`, patched in v2.96.0: alone, it covers every release after the fix.
    - Two upper bounds with no lower one are two release lines, and one's fix is below
      the other's bound: `< 1.11.14, < 1.12.6` at 1.11.14.
    - Entries for several packages that disagree: only a reader knows which is the tool.
    """
    here = order(version)
    entries = advisory.get("vulnerabilities") or []
    if here is None or not entries:
        return None
    answers: dict[str, bool] = {}
    bounded: list[bool] = []
    floorless: list[bool] = []
    for entry in entries:
        found = spans(entry.get("vulnerable_version_range"))
        if found is None:
            return None
        patched = [order(v) for v in VERSION.findall(entry.get("patched_versions") or "")]
        fixed = sorted(key for key in patched if key is not None)
        name = str((entry.get("package") or {}).get("name"))
        for span in found:
            hit = span.holds(here)
            if hit and span.high is None and fixed and here >= fixed[0]:
                if here < fixed[-1]:
                    return None
                hit = False
            (floorless if span.low is None else bounded).append(hit)
            answers[name] = answers.get(name, False) or hit
    if not any(bounded) and any(floorless) and not all(floorless):
        return None
    if len(set(answers.values())) > 1:
        return None
    return any(answers.values())


def place(
    slug: str, old: str, new: str, read: Reader, *, decided: bool
) -> tuple[list[str], int | None]:
    """Print the tool's own advisories. (the verdict each selects, how many are listed)

    `decided` is whether the pin is known to be what moved it. Where it is not, the
    default branch may install the new version already, so nothing is introduced or
    fixed for certain.
    """
    listed = read.rows(advisories_of(slug))
    if listed is None:
        return [], None
    current = [advisory for advisory in listed if not advisory.get("withdrawn_at")]
    rows = []
    for advisory in current:
        was, now = affects(advisory, old), affects(advisory, new)
        if was is not False or now is not False:
            rows.append((advisory, {"current": was if decided or was == now else None,
                                    "proposed": now}))  # fmt: skip
    if current:
        count = len(rows) or "none"
        print(f"    {len(current)} advisories in {slug}'s own list, {count} on either version")
    else:
        print(f"    {slug} publishes no advisory of its own, which is not none elsewhere")
    for advisory, present in rows:
        ranges = dict.fromkeys(
            str(entry.get("vulnerable_version_range"))
            + (f" (patched: {entry['patched_versions']})" if entry.get("patched_versions") else "")
            for entry in advisory.get("vulnerabilities") or [{}]
        )
        print(f"      {advisory['ghsa_id']}  {advisory.get('severity')}  {'; '.join(ranges)}")
        print(f"        {advisory.get('summary')}")
        print(f"        row: {vendored.row(present)}")
    return [vendored.selects(present) for _, present in rows], len(current)


def written_at(version: str, ref: str) -> str:
    """Where this repository writes that version itself, or "". Its pins are not that,
    nor is prose: an action can be numbered like its tool, and a changelog sets nothing."""
    everywhere = (":(top)", ":(top,exclude)*.md", ":(top,exclude)*.rst")
    found = _git(
        ["grep", "--full-name", "--no-color", "-nIF", "-e", version, ref, "--", *everywhere],
        ok=(0, 1),
    )
    whole = re.compile(rf"(?<![\w.])v?{re.escape(version)}(?!\w|\.\d)")
    for line in found.splitlines():
        hit = re.match(r"(.+?:\d+):(.*)", line.removeprefix(f"{ref}:"))
        if hit and whole.search(hit[2]) and not re.search(r"\buses:", hit[2]):
            return hit[1]
    return ""


def dated(slug: str, tags: list[str], first: object, read: Reader) -> tuple[bool, str]:
    """Could the earlier run have had it too? The first of these tags that is a release
    answers, and `first` is when that run started."""
    stamps = read(*(released(slug, tag) for tag in tags))
    for tag, stamp in zip(tags, stamps, strict=True):
        if stamp and stamp.strip():
            out = f"{tag} came out on {stamp[:10]},"
            if when(stamp.strip()) + DAY <= when(first):
                return True, f"{out} at least a day before both runs, so the pin moved it"
            return False, f"{out} not a day before both runs, so the date may have moved it"
    return False, f"no release date was read for {tags[0]}, so the date may have moved it"


def decided_by(
    slug: str, tags: list[str], new: str, jobs: list[Seen], ref: str, read: Reader
) -> tuple[bool, str]:
    """(whether the pin is what moved it, why). `tags` spell the newer version, and `new`
    is the one this PR installs. One pair of runs with the same inputs is enough."""
    alike = [one for one in jobs if one.settled()]
    if not alike:
        names = sorted({name for one in jobs for name in one.set_apart(one.olds)})
        return False, f"set differently by the workflow: {', '.join(names)}, so it may be that"
    here = written_at(new, ref)
    if here:
        return False, f"{new} is written in {here}, so this repository may have moved it"
    return dated(slug, tags, earliest(alike), read)


def earliest(jobs: list[Seen]) -> str:
    return min((str(run["created_at"]) for one in jobs for run in (one.run, one.other)), key=when)


# --- the report ---------------------------------------------------------------


@dataclass
class Tally:
    """What the RESULT line counts."""

    changed: int = 0
    moved: int = 0
    unseen: int = 0
    rows: list[str] = field(default_factory=list)

    def missed(self, reasons: list[str]) -> None:
        for why in reasons:
            print(f"  NOT OBSERVED: {why}")
        self.unseen += len(reasons)

    def result(self, what: str) -> int:
        print(
            f"\nRESULT: {what}, {self.unseen} not observed. The advisories' rows select: "
            f"{self.rows.count(vendored.HOLD)} Hold, "
            f"{self.rows.count(vendored.NOT_A_HOLD)} {vendored.NOT_A_HOLD}."
        )
        return 1 if self.changed or self.moved or self.unseen or self.rows else 0


def _capped(items: list[str]) -> str:
    more = f" and {len(items) - SHOWN} more" if len(items) > SHOWN else ""
    return ", ".join(items[:SHOWN]) + more


def _against(jobs: list[Seen]) -> str:
    """The runs compared. Of several pairs, the one furthest apart: it proves the least."""
    pairs = {(one.run["id"], one.other["id"]): one for one in jobs}

    def distance(one: Seen) -> datetime.timedelta:
        return abs(when(one.other["created_at"]) - when(one.run["created_at"]))

    far = max(pairs.values(), key=distance)
    more = f", the furthest apart of {len(pairs)} pairs" if len(pairs) > 1 else ""
    was, now = far.images
    if was and now and was != now:
        more += f"; runner image {was} -> {now}, so what it preinstalls moved too"
    return (
        f"run {far.run['id']} against {far.other['id']} on the old pin "
        f"({far.other.get('head_branch')}, "
        f"{apart(far.run['created_at'], far.other['created_at'])}{more})"
    )


def report_runs(seen: list[Seen], tally: Tally) -> dict[tuple[str, str], list[Seen]]:
    """Print each comparison, the jobs that say the same together. {(old, new): jobs}"""
    groups: dict[str, list[tuple[Moves, Seen]]] = {}
    silent: dict[str, int] = {}
    for one in (one for one in seen if one.olds):
        moves = compare(one.olds, one.steps)
        if not (moves.pairs or moves.gone or moves.came or moves.same):
            name = posixpath.basename(one.path)
            silent[name] = silent.get(name, 0) + 1
            continue
        key = json.dumps(
            [list(moves.pairs), moves.gone, moves.came, sorted(one.set_apart(one.olds))]
        )
        groups.setdefault(key, []).append((moves, one))
    pairs: dict[tuple[str, str], list[Seen]] = {}
    lone: set[str] = set()
    for alike in groups.values():
        moves, jobs = alike[0][0], [one for _, one in alike]
        files = list(dict.fromkeys(posixpath.basename(one.path) for one in jobs))
        total = sum(len(one.names) for one in jobs)
        many = f"{len(jobs)} of {total}" if total > len(jobs) else str(total)
        where = _capped(files) + (", one per matrix" if total > len(jobs) else "")
        print(f"  its log, {many} job(s) in {where}: {_against(jobs)}")
        for name in sorted(jobs[0].set_apart(jobs[0].olds)):
            was, now = (ran_with(steps[0]).get(name, "") for steps in (jobs[0].olds, jobs[0].steps))
            print(f"    ran with {name}: {was[:80]!r} -> {now[:80]!r}")
        for (before, after), line in list(moves.pairs.items())[:SHOWN]:
            print(f"    moved: {before} -> {after}")
            print(f"      {line[:180]}")
        if len(moves.pairs) > SHOWN:
            print(f"    ... and {len(moves.pairs) - SHOWN} more moved")
        for side, versions in (("old", moves.gone), ("new", moves.came)):
            if versions:
                print(f"    named on the {side} pin only: {_capped(versions)}")
                lone.update(versions)
        if not (moves.pairs or moves.gone or moves.came):
            counts = sorted({each.same for each, _ in alike})
            count = " to ".join(str(n) for n in dict.fromkeys((counts[0], counts[-1])))
            print(f"    every version the step printed ({count}) is named on both pins")
        for pair in moves.pairs:
            pairs.setdefault(pair, []).extend(jobs)
    tally.moved += len(pairs) + len(lone)
    tally.missed([
        f"{name}: the step printed no version on either pin, so a tool moving would not show "
        f"({count} job(s))" for name, count in silent.items()
    ])  # fmt: skip
    return pairs


def report_tools(
    pairs: dict[tuple[str, str], list[Seen]], ref: str, read: Reader, tally: Tally
) -> None:
    """Print where each tool that moved stands."""
    nameless = []
    for (old, new), jobs in pairs.items():
        fetched = {
            version: (slug, tag)
            for one in jobs
            for slug, tags in downloads([*one.olds, *one.steps]).items()
            for version, tag in tags.items()
        }
        slug, _ = fetched.get(new) or fetched.get(old) or ("", "")
        if not slug:
            nameless.append((old, new))
            continue
        tags = {version: fetched.get(version, (slug, version))[1] for version in (old, new)}
        newer = newest(old, new)
        spelled = [tags[newer]] if newer in fetched else [newer, f"v{newer}"]
        read(*(released(slug, tag) for tag in spelled), advisories_of(slug))
        decided, why = decided_by(slug, spelled, new, jobs, ref, read)
        print(f"\n  {slug} {old} -> {new}: {why}")
        rows, listed = place(slug, old, new, read, decided=decided)
        tally.rows += rows
        if listed is None:
            tally.missed([f"{slug}'s own advisories could not be listed"])
        print(f'    changelog.py range: "{slug} {tags[old]} {tags[new]}"')
    if nameless:
        old, new = nameless[0]
        listed_as = _capped([f"{a} -> {b}" for a, b in nameless])
        print(f"\n  {listed_as}: no download address in the log names a repository. For a tool:")
        call = f"actions.py --tool <owner>/<repo> --from {old} --to {new}"
        print(f"    {call} --ran {earliest(pairs[old, new])}")


def main() -> int:
    parser = argparse.ArgumentParser(description="What a new action pin changes and installs")
    parser.add_argument("--owner")
    parser.add_argument("--name")
    parser.add_argument("--ref", help="the PR's own ref, pr-<N>")
    parser.add_argument("--base", help="$BASE_SHA, the merge base")
    parser.add_argument("--tool", metavar="OWNER/REPO", help="read this tool's advisories only")
    parser.add_argument("--from", dest="old", metavar="OLD")
    parser.add_argument("--to", dest="new", metavar="NEW")
    parser.add_argument(
        "--ran", type=when, metavar="TIME", help="when the earlier of the two runs started"
    )
    args = parser.parse_args()
    read, tally = Reader(), Tally()

    if args.tool:
        if not (args.old and args.new and changelog.valid_slug(args.tool)):
            parser.error("--tool takes OWNER/REPO, with --from and --to")
        decided, why = True, "taken as the pin's doing: no --ran to hold a release date to"
        if args.ran:
            newer = newest(args.old, args.new)
            decided, why = dated(args.tool, [newer, f"v{newer}"], args.ran, read)
        print(f"{args.tool} {args.old} -> {args.new}: {why}")
        tally.rows, listed = place(args.tool, args.old, args.new, read, decided=decided)
        if listed is None:
            tally.missed([f"{args.tool}'s own advisories could not be listed"])
        print(f'    changelog.py range: "{args.tool} {args.old} {args.new}"')
        tally.missed(read.failures())
        return tally.result(f"{listed or 'no'} advisories listed")
    if not (args.owner and args.name and args.ref and args.base):
        parser.error("--owner, --name, --ref and --base go together; or --tool, --from and --to")

    repo = f"{args.owner}/{args.name}"
    diff = _git([
        "diff", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", "-U0",
        args.base, args.ref, "--", *PINNED_IN,
    ])  # fmt: skip
    moved, added = bumps(diff)
    if not moved and not added:
        print(f"no action's pin moves between {args.base[:9]} and {args.ref}")
        return 0
    head = _git(["rev-parse", f"{args.ref}^{{commit}}"]).strip()
    tree = _git(["ls-tree", "-r", "--name-only", "--full-tree", args.ref, "--", WORKFLOWS])
    paths = [p for p in tree.splitlines() if re.fullmatch(rf"{WORKFLOWS}/[^/]+\.ya?ml", p)]
    paths = list(dict.fromkeys([*paths, *(f for bump in moved for f in bump.files)]))
    texts = {path: _git(["show", f"{args.ref}:{path}"]) for path in paths}
    documents, unreadable = [], {}
    for path, text in texts.items():
        try:
            documents.append(runners.load(text))
        except runners.Unreadable as exc:
            unreadable[path] = exc
    read(
        runs_at(repo, head),
        *(c for b in moved for ref in (b.old, b.new) for c in manifests(b.action, ref)),
    )
    for bump in moved:
        print(f"\n{bump.action} {bump.was} -> {bump.now}  in {', '.join(bump.files)}")
        changed, unread = report_interface(bump, texts, documents, read)
        tally.changed += changed
        seen, unseen = seen_on(bump, texts, read, repo, head)
        unseen += pair_up(bump, seen, read, repo)
        pairs = report_runs(seen, tally)
        alone = downloads([step for one in seen if not one.olds for step in one.steps])
        if alone:
            print(
                f"  the new pin installs {', '.join(f'{s} {v}' for s in alone for v in alone[s])}"
            )
        unread += [
            f"{path} is unreadable here, so neither what it sets nor its jobs are known: {exc}"
            for path, exc in unreadable.items()
            if f"{bump.action}@" in texts[path]
        ]
        tally.missed(unread + unseen)
        report_tools(pairs, args.ref, read, tally)
    for pin in added:
        print(f"\n{pin}  ADDED by this PR: there is no old pin to compare it with")
    tally.missed(read.failures())
    also = f", {len(added)} added" if added else ""
    code = tally.result(
        f"{len(moved)} action(s) bumped{also}: {tally.changed} interface change(s), "
        f"{tally.moved} version(s) moved"
    )
    return 1 if added else code


def cli() -> NoReturn:
    """Entry point. Anything unforeseen becomes exit 2, never exit 1."""
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:
        if os.environ.get("DEPENDABOT_AUDIT_DEBUG"):
            raise
        fail(f"unexpected {type(exc).__name__}: {exc} -- a bug, not a finding")


if __name__ == "__main__":
    cli()
