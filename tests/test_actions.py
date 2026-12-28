"""Regression tests for actions.py -- what a new action pin changes, and the tool it installs.

`fpga-board-sim` #494 bumped setup-uv 10.4.0 -> 10.4.2. The release notes speak of
checksums and a mirror setting, `action.yml` changed one description, and the uv its CI
installs went from 0.13.9 to 0.13.12 (#218). Nothing in the procedure asked.

The logs here are real, trimmed: that PR's Lint job, and the same job a minute later
on #495, which still had the old pin. No network: `_gh` is the single seam, and the
pull request is a real commit in a throwaway repository. `TestTheCallItself` runs `_gh`.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/dependabot-audit/scripts")
)

import actions
import vendored

OLD_LOG = """\
2026-12-21T13:08:17.2979367Z Removing credentials config '/home/runner/work/_temp/git-credentials-784a5e32-159b-4c53-a36b-0bdde3fde896.config'
2026-12-21T13:08:17.3325760Z ##[group]Run astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d
2026-12-21T13:08:17.3326978Z with:
2026-12-21T13:08:17.3328610Z   prune-cache: true
2026-12-21T13:08:17.3329379Z   version: latest-known
2026-12-21T13:08:17.3330186Z   require-checksums: true
2026-12-21T13:08:17.3330993Z   python-version: 3.12
2026-12-21T13:08:17.3340409Z   github-token: ***
2026-12-21T13:08:17.3341192Z   enable-cache: auto
2026-12-21T13:08:17.3346200Z   download-from-astral-mirror: true
2026-12-21T13:08:17.3349567Z env:
2026-12-21T13:08:17.3350269Z   UV_HTTP_RETRIES: 5
2026-12-21T13:08:17.3351035Z ##[endgroup]
2026-12-21T13:08:17.4812489Z Fetching manifest data from https://releases.astral.sh/github/versions/main/v1/uv.ndjson ...
2026-12-21T13:08:17.5658853Z Downloading uv from "https://releases.astral.sh/github/uv/releases/download/0.13.9/uv-x86_64-unknown-linux-gnu.tar.gz" ...
2026-12-21T13:08:17.7234600Z [command]/usr/bin/tar xz --warning=no-unknown-keyword --overwrite -C /home/runner/work/_temp/e74a38e4-6383-49b5-9e7c-886cbcb9a8a5 -f /home/runner/work/_temp/7f32899e-12a3-4442-826c-67a3148d1784
2026-12-21T13:08:18.1068810Z Added /opt/hostedtoolcache/uv-a7fbaff2b9a271d85c1bdb540941090fd1ce011797b4abeb48e4dcd39c2471d5/0.13.9/x86_64 to the path
2026-12-21T13:08:18.1121366Z Successfully installed uv version 0.13.9
2026-12-21T13:08:18.1199052Z Trying to restore cache from GitHub Actions cache with key: setup-uv-2-x86_64-unknown-linux-gnu-ubuntu-26.04-3.12-pruned-d368fa1e36d88403f94081f65a7c90ba91fc3fd988f8394e507d319cdd8c4169
2026-12-21T13:08:18.1765358Z No GitHub Actions cache found for key: setup-uv-2-x86_64-unknown-linux-gnu-ubuntu-26.04-3.12-pruned-d368fa1e36d88403f94081f65a7c90ba91fc3fd988f8394e507d319cdd8c4169
2026-12-21T13:08:18.2983756Z ##[group]Run uv sync --group dev
2026-12-21T13:08:18.2984182Z \x1b[36;1muv sync --group dev\x1b[0m
2026-12-21T13:08:26.1903926Z Post job cleanup.
"""

NEW_LOG = """\
2026-12-21T13:05:49.6127221Z Removing credentials config '/home/runner/work/_temp/git-credentials-adc8452a-e000-4481-a171-909369ba2cee.config'
2026-12-21T13:05:49.6510125Z ##[group]Run astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951
2026-12-21T13:05:49.6511513Z with:
2026-12-21T13:05:49.6513498Z   prune-cache: true
2026-12-21T13:05:49.6514353Z   version: latest-known
2026-12-21T13:05:49.6515265Z   require-checksums: true
2026-12-21T13:05:49.6516180Z   python-version: 3.12
2026-12-21T13:05:49.6528487Z   github-token: ***
2026-12-21T13:05:49.6529391Z   enable-cache: auto
2026-12-21T13:05:49.6535288Z   download-from-astral-mirror: true
2026-12-21T13:05:49.6539191Z env:
2026-12-21T13:05:49.6539974Z   UV_HTTP_RETRIES: 5
2026-12-21T13:05:49.6540913Z ##[endgroup]
2026-12-21T13:05:49.8378021Z Fetching manifest data from https://releases.astral.sh/github/versions/main/v1/uv.ndjson ...
2026-12-21T13:05:49.9294982Z Downloading uv from "https://releases.astral.sh/github/uv/releases/download/0.13.12/uv-x86_64-unknown-linux-gnu.tar.gz" ...
2026-12-21T13:05:50.1744113Z [command]/usr/bin/tar xz --warning=no-unknown-keyword --overwrite -C /home/runner/work/_temp/895150e5-d8d5-48dd-8b6b-f15d2ab100ad -f /home/runner/work/_temp/193d0d4a-f365-438e-aa6c-eb195fcc90ad
2026-12-21T13:05:50.5699833Z Added /opt/hostedtoolcache/uv-0bc2e0afabc7791518b20545e54bc5dec8c401b4063ce4b5060133a73210f8ee/0.13.12/x86_64 to the path
2026-12-21T13:05:50.5730595Z Successfully installed uv version 0.13.12
2026-12-21T13:05:50.5834683Z Trying to restore cache from GitHub Actions cache with key: setup-uv-2-x86_64-unknown-linux-gnu-ubuntu-26.04-3.12-pruned-1386deba238150bf263370e876dd1655f0d75b7d901bae049529a3f6ff513410
2026-12-21T13:05:50.7345836Z Cache hit for: setup-uv-2-x86_64-unknown-linux-gnu-ubuntu-26.04-3.12-pruned-1386deba238150bf263370e876dd1655f0d75b7d901bae049529a3f6ff513410
2026-12-21T13:05:51.2974338Z Received 2937696 of 2937696 (100.0%), 6.9 MBs/sec
2026-12-21T13:05:51.2975140Z Cache Size: ~3 MB (2937696 B)
2026-12-21T13:05:51.4360617Z ##[group]Run uv sync --group dev
2026-12-21T13:05:51.4361042Z \x1b[36;1muv sync --group dev\x1b[0m
2026-12-21T13:05:59.4584438Z Post job cleanup.
"""

# crate-ci/typos, a composite action, from two runs of one public repository: its own
# header, then a nested step with a header of its own. GitHub's address is on one line.
TYPOS = """\
2026-12-26T08:13:31.0000000Z ##[group]Run crate-ci/typos@{ref}
2026-12-26T08:13:31.0000001Z ##[endgroup]
2026-12-26T08:13:31.0000002Z ##[start-action display=Run $GITHUB_ACTION_PATH/action/entrypoint.sh;id=__crate-ci_typos.typos]
2026-12-26T08:13:31.0000003Z ##[group]Run $GITHUB_ACTION_PATH/action/entrypoint.sh
2026-12-26T08:13:31.0000004Z ##[endgroup]
2026-12-26T08:13:32.0000005Z --2026-12-26 08:13:32--  https://github.com/crate-ci/typos/releases/download/v{version}/typos-v{version}-x86_64-unknown-linux-musl.tar.gz
2026-12-26T08:13:32.0000006Z Resolving github.com (github.com)... {address}
2026-12-26T08:13:32.0000007Z 2026-12-26 08:13:32 ({speed} MB/s) - \u2018typos-v{version}-x86_64-unknown-linux-musl.tar.gz\u2019 saved [{size}/{size}]
2026-12-26T08:13:33.0000008Z ##[end-action id=__crate-ci_typos.typos;outcome=success;conclusion=success;duration_ms=1141]
2026-12-26T08:13:33.0000009Z ##[group]Run echo typos 9.9.9
"""

SETUP_UV = "astral-sh/setup-uv"
OLD, NEW = "1db35dd8eee11c5894872e0b383ae6c406cf738d", "36300bab3f61b84e19f32b6bd26b7897f3c7e951"
V10_0_1, V10_1_0 = (
    "20cfd1bf945f4377ade1205e4dbc17946fc9a30d",
    "bec219d24cd3e171d82865faccec33120bb574f4",
)

WORKFLOW = """\
name: CI
on:
  push:
    branches: [main]
  pull_request:
jobs:
  lint:
    name: Lint & type-check
    runs-on: ubuntu-latest
    steps:
      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d  # v10.4.0
        with:
          version: latest-known
          require-checksums: true
      - run: uv sync --group dev
  test:
    name: Test (${{ matrix.os }})
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d  # v10.4.0
        with:
          version: latest-known
"""

# The one line setup-uv's action.yml changed between the two pins, in its place.
MANIFEST = """\
name: "astral-sh/setup-uv"
description: "Set up your GitHub Actions workflow with a specific version of uv."
inputs:
  version:
    description: "The version of uv to install, e.g., `0.5.0`, `latest`, or `latest-known`."
    default: ""
  prune-cache:
    description: "Prune cache before saving."
    default: "true"
  download-from-astral-mirror:
    description: "Download uv from the Astral mirror instead of directly from GitHub Releases."
    default: "true"
outputs:
  uv-version:
    description: "The installed uv version. Useful when using latest."
runs:
  using: "node24"
  main: "dist/setup/index.cjs"
"""
REWORDED = MANIFEST.replace(
    "Download uv from the Astral mirror instead of directly from GitHub Releases.",
    "Use the Astral mirror for the default version manifest and uv release archives.",
)

# uv's own list on 2026-12-28, all nine, as `security-advisories` returned them.
# The first is in neither GitHub's global database nor OSV's PyPI records.
UV_ADVISORIES = [
    {
        "ghsa_id": ghsa, "severity": severity, "summary": summary, "withdrawn_at": None,
        "vulnerabilities": [
            {"package": {"ecosystem": "pip", "name": "uv"}, "vulnerable_version_range": affected,
             "patched_versions": patched}
        ],
    }
    for ghsa, severity, affected, patched, summary in [
        ("GHSA-vjvj-3m3f-fgmm", "low", ">=0.1.29, <=0.13.9", ">0.13.10",
         "ZIP payload obfuscation through conflicting compressed sizes"),
        ("GHSA-hq85-5cpj-mr62", "high", "<0.13.4", ">=0.13.4", "Removal of emSign root certificate"),
        ("GHSA-2cv4-cqwr-gwf7", "medium", ">= 0.12.7, < 0.12.18", ">= 0.12.18",
         "Path traversal on Windows through wheel extraction"),
        ("GHSA-4gg8-gxpx-9rph", "medium", "< 0.11.15", "0.11.15",
         "Arbitrary file write through entry point names"),
        ("GHSA-pjjw-68hj-v9mw", "low", "<= 0.11.5", "0.11.6",
         "Abitrary file deletion through RECORD entries"),
        ("GHSA-pqhf-p39g-3x64", "medium", "<= 0.9.5", "0.9.6",
         "ZIP payload obfuscation through parsing differentials"),
        ("GHSA-w476-p2h3-79g9", "low", "<= 0.9.4", "0.9.5",
         "Differential in tar extraction with PAX headers"),
        ("GHSA-7j9j-68r2-f35q", "low", "<= 0.8.21", "", "Path traversal in tar extraction"),
        ("GHSA-8qf3-x8v5-2pj8", "medium", "< 0.8.5", "0.8.6",
         "ZIP payload obfuscation through parsing differentials"),
    ]
]  # fmt: skip


def workflow_run(run_id, created, *, branch="main", status="completed", path="ci.yml"):
    return {
        "id": run_id, "path": f".github/workflows/{path}", "event": "pull_request",
        "status": status, "conclusion": "success", "created_at": created, "head_branch": branch,
    }  # fmt: skip


def job(job_id, name, conclusion="success"):
    return {"id": job_id, "name": name, "conclusion": conclusion}


class World(unittest.TestCase):
    """One pull request, and GitHub as this script's calls see it.

    The defaults are #494: the PR's run, and #495's a minute later on the old pin.
    """

    def setUp(self):
        self.workflows = {"ci.yml": WORKFLOW}
        self.bump = {OLD: NEW, "v10.4.0": "v10.4.2"}
        self.head_runs = [workflow_run(50807060939, "2026-12-21T13:05:37Z", branch="actions")]
        self.other_runs = [
            *self.head_runs,
            workflow_run(50807248842, "2026-12-21T13:06:40Z", branch="python-deps"),
            workflow_run(50007651129, "2026-12-17T08:11:54Z"),
        ]
        self.jobs = {
            50807060939: [job(1, "Lint & type-check"), job(2, "Test (ubuntu-latest)"),
                          job(3, "Test (windows-latest)")],
            50807248842: [job(11, "Lint & type-check"), job(12, "Test (ubuntu-latest)"),
                          job(13, "Test (windows-latest)")],
            50007651129: [job(21, "Lint & type-check"), job(22, "Test (ubuntu-latest)")],
        }  # fmt: skip
        self.logs: dict[int, str | None] = {
            **dict.fromkeys((1, 2, 3), NEW_LOG),
            **dict.fromkeys((11, 12, 13, 21, 22), OLD_LOG),
        }
        self.manifests = {OLD: MANIFEST, NEW: REWORDED}
        self.manifest_is = "action.yml"
        self.released = {"astral-sh/uv 0.13.12": "2026-12-01T22:25:48Z"}
        self.advisories = {"astral-sh/uv": UV_ADVISORIES}
        self.calls = []
        self.refused: dict[str, str] = {}  # the end of a path: why `gh` could not read it
        self.start = "."  # the directory it is run from
        self.config: dict[str, str] = {}

    def gh(self, args):
        path = next(a for a in args if a.startswith("repos/"))
        self.calls.append(path)
        for end, why in self.refused.items():
            if path.endswith(end):
                raise actions.Unread(why)
        if "/actions/runs?head_sha=" in path:
            self.assertIn(self.head, path, "the runs asked for are not the PR head's")
            return self.rows(self.head_runs)
        if "/actions/workflows/" in path:
            self.assertNotIn(" ", path, "a path the API would refuse")
            name = urllib.parse.unquote(path.split("/actions/workflows/")[1].split("/")[0])
            return self.rows([r for r in self.other_runs if r["path"].endswith("/" + name)])
        if "/jobs?" in path:
            return self.rows(self.jobs.get(int(path.split("/runs/")[1].split("/")[0]), []))
        if path.endswith("/logs"):
            return self.logs.get(int(path.split("/jobs/")[1].split("/")[0]))
        if "/contents/" in path:
            name, _, ref = path.split("/contents/")[1].partition("?ref=")
            return self.manifests.get(ref) if name == self.manifest_is else None
        if "/releases/tags/" in path:
            slug, _, tag = path.removeprefix("repos/").partition("/releases/tags/")
            return self.released.get(f"{slug} {tag}")
        if "/security-advisories" in path:
            found = self.advisories.get("/".join(path.split("/")[1:3]))
            return None if found is None else self.rows(found)
        raise AssertionError(f"an unexpected call: {args}")

    @staticmethod
    def rows(found):
        return "".join(json.dumps(row) + "\n" for row in found)

    def git(self, *args):
        done = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=self.tree, check=True, capture_output=True, text=True,
        )  # fmt: skip
        return done.stdout.strip()

    def audit(self, *extra):
        """Commit the workflows, then the bump, and run the script on the pair."""
        with tempfile.TemporaryDirectory() as tmp:
            self.tree = pathlib.Path(tmp)
            self.git("init", "-q", "-b", "main")
            for name, text in self.workflows.items():
                file = self.tree / (name if "/" in name else f".github/workflows/{name}")
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(text, encoding="utf-8")
            self.git("add", "-A")
            self.git("commit", "-qm", "base")
            base = self.git("rev-parse", "HEAD")
            self.git("switch", "-qc", "pr-1")
            for file in self.tree.rglob("*.yml"):
                text = file.read_text(encoding="utf-8")
                for was, now in self.bump.items():
                    text = text.replace(was, now)
                file.write_text(text, encoding="utf-8")
            self.git("commit", "-qam", "bump", "--allow-empty")
            self.head = self.git("rev-parse", "HEAD")
            for key, value in self.config.items():
                self.git("config", key, value)
            argv = ["--owner", "o", "--name", "r", "--ref", "pr-1", "--base", base, *extra]
            (self.tree / self.start).mkdir(parents=True, exist_ok=True)
            with contextlib.chdir(self.tree / self.start):
                return self.run_script(argv)

    def run_script(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch("actions._gh", self.gh),
            mock.patch.object(sys, "argv", ["actions.py", *argv]),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code: int | str | None
            try:
                code = actions.main()
            except SystemExit as exc:
                code = exc.code
        self.err = err.getvalue()
        return code, out.getvalue()

    def moves(self, old, new, old_uv, new_uv):
        """The same two logs, at other pins and other versions of uv."""
        self.bump = {OLD: new, "v10.4.0": "v-new"}
        self.workflows = {k: v.replace(OLD, old) for k, v in self.workflows.items()}
        self.bump = {old: new}
        self.manifests = {old: MANIFEST, new: MANIFEST}
        for number, text in self.logs.items():
            self.logs[number] = (
                str(text).replace(OLD, old).replace(NEW, new)
                .replace("0.13.12", new_uv).replace("0.13.9", old_uv)
            )  # fmt: skip


class TestTheKnownAnswerFrom494(World):
    """setup-uv 10.4.0 -> 10.4.2 moves uv 0.13.9 -> 0.13.12, and the PR still merges."""

    def test_the_tool_that_moved_is_named_with_its_repository(self):
        code, out = self.audit()
        self.assertEqual(code, 1, out + self.err)
        self.assertIn("astral-sh/setup-uv 1db35dd8e (v10.4.0) -> 36300bab3 (v10.4.2)", out)
        self.assertIn("moved: 0.13.9 -> 0.13.12", out)
        self.assertIn("astral-sh/uv 0.13.9 -> 0.13.12", out)

    def test_the_advisory_only_uvs_own_repository_lists_is_found(self):
        _, out = self.audit()
        self.assertIn("GHSA-vjvj-3m3f-fgmm", out)
        self.assertIn(f'"{vendored.FIXED_BY}" -> not a Hold', out)
        self.assertEqual(out.count("GHSA-"), 1, "an advisory covering neither version is listed")
        self.assertIn("0 Hold", out)
        self.assertNotIn("-> Hold", out)

    def test_the_range_is_the_one_the_changelog_loop_takes(self):
        _, out = self.audit()
        self.assertIn('changelog.py range: "astral-sh/uv 0.13.9 0.13.12"', out)

    def test_the_move_is_the_pins_and_not_the_dates(self):
        """0.13.12 was out 20 days before either run, and the old pin still installed 0.13.9."""
        _, out = self.audit()
        self.assertIn("2026-12-01", out)
        self.assertRegex(out, r"the pin moved it")

    def test_the_nearest_run_on_the_old_pin_is_the_one_compared(self):
        """#495's, a minute later, and not main's of four days before."""
        _, out = self.audit()
        self.assertIn("50807248842", out)
        self.assertNotIn("50007651129", out)
        self.assertRegex(out, r"python-deps, 1 min later")

    def test_a_matrix_is_one_job(self):
        """25 of that repository's 26 jobs run setup-uv, from 9 steps."""
        _, out = self.audit()
        self.assertIn("its log, 2 of 3 job(s) in ci.yml, one per matrix: run", out)
        self.assertEqual(sum(c.endswith("/logs") for c in self.calls), 4, self.calls)

    def test_the_interface_change_is_shown_against_what_this_repository_sets(self):
        _, out = self.audit()
        self.assertIn('+    description: "Use the Astral mirror for the default version', out)
        self.assertRegex(
            out, r"input download-from-astral-mirror: description changed; not set here"
        )


class TestTheKnownHold(World):
    """#218's known answer: `fpga-board-sim` #436's pins with `version: latest-known`. uv
    goes from 0.12.4 to 0.12.12, into the range of a path traversal on Windows."""

    def setUp(self):
        super().setUp()
        self.moves(V10_0_1, V10_1_0, "0.12.4", "0.12.12")
        self.released = {"astral-sh/uv 0.12.12": "2026-09-01T00:00:00Z"}

    def test_an_advisory_the_new_uv_walks_into_is_a_hold(self):
        code, out = self.audit()
        self.assertEqual(code, 1, out + self.err)
        flat = " ".join(out.split())
        self.assertRegex(
            flat, rf'GHSA-2cv4-cqwr-gwf7 medium .{{0,120}}row: "{vendored.INTRODUCED}" -> Hold'
        )
        self.assertIn("1 Hold", out)

    def test_the_two_it_already_had_are_standing(self):
        _, out = self.audit()
        self.assertEqual(out.count(f'"{vendored.STANDING}" ->'), 2, out)
        self.assertIn("GHSA-hq85-5cpj-mr62", out)
        self.assertIn("GHSA-vjvj-3m3f-fgmm", out)


class TestWhereTheDateCouldHaveMovedIt(World):
    """`version: latest` is resolved when the job runs. If the new version came out
    between the two runs, the old pin may install it today as well."""

    def setUp(self):
        super().setUp()
        self.moves(V10_0_1, V10_1_0, "0.12.4", "0.12.12")
        self.other_runs = [*self.head_runs, workflow_run(50007651129, "2026-12-17T08:11:54Z")]

    def test_a_release_between_the_runs_introduces_nothing_for_certain(self):
        self.released = {"astral-sh/uv 0.12.12": "2026-12-19T00:00:00Z"}
        code, out = self.audit()
        self.assertEqual(code, 1, out + self.err)
        self.assertNotIn("-> Hold", out)
        self.assertRegex(out, r"the date may have moved it")
        self.assertIn(f'"{vendored.UNDERIVABLE}" ->', out)
        self.assertIn(f'"{vendored.STANDING}" ->', out, "what covers both is settled by neither")

    def test_a_release_before_both_runs_is_the_pins_doing(self):
        self.released = {"astral-sh/uv 0.12.12": "2026-12-16T00:00:00Z"}
        _, out = self.audit()
        self.assertIn(f'"{vendored.INTRODUCED}" -> Hold', out)

    def test_a_release_that_day_is_not_yet_one_both_could_have_had(self):
        """rumdl v0.2.73's files were uploaded an hour and a half after it was published."""
        self.released = {"astral-sh/uv 0.12.12": "2026-12-17T06:00:00Z"}
        _, out = self.audit()
        self.assertNotIn("-> Hold", out)

    def test_the_newer_one_can_be_the_one_no_log_downloaded(self):
        """Found on the runner, it has no address, so its tag's spelling is not known."""
        self.moves(V10_0_1, V10_1_0, "0.12.4", "0.12.12")
        for number in (11, 12, 13, 21, 22):
            self.logs[number] = "\n".join(
                line for line in str(self.logs[number]).splitlines() if "Downloading uv" not in line
            ).replace("0.12.4", "0.12.20")
        self.released = {"astral-sh/uv v0.12.20": "2026-12-01T00:00:00Z"}
        _, out = self.audit()
        self.assertIn("v0.12.20 came out on 2026-12-01, at least a day before both runs", out)

    def test_an_unread_release_date_leaves_it_open(self):
        self.released = {}
        _, out = self.audit()
        self.assertNotIn("-> Hold", out)
        self.assertIn(f'"{vendored.UNDERIVABLE}" ->', out)

    def test_a_downgrade_is_judged_by_the_newer_version_too(self):
        """The old pin's run can be the later one. If the version it installed came out
        after this PR's run, the move back is the date's."""
        self.moves(V10_0_1, V10_1_0, "0.12.12", "0.12.4")
        self.setUp()
        self.moves(V10_0_1, V10_1_0, "0.12.12", "0.12.4")
        self.other_runs = [*self.head_runs, workflow_run(50007651129, "2026-12-24T08:11:54Z")]
        self.released = {"astral-sh/uv 0.12.12": "2026-12-22T00:00:00Z"}
        _, out = self.audit()
        self.assertRegex(out, r"the date may have moved it")


class TestNothingMoved(World):
    def setUp(self):
        super().setUp()
        self.moves(OLD, NEW, "0.13.12", "0.13.12")

    def test_the_same_versions_on_both_pins_is_the_only_clean_exit(self):
        code, out = self.audit()
        self.assertEqual(code, 0, out + self.err)
        self.assertRegex(out, r"every version the step printed \(\d+\) is named on both pins")
        self.assertIn("action.yml: identical", out)
        self.assertNotIn("security-advisories", " ".join(self.calls))

    def test_a_pr_that_moves_no_action_says_so(self):
        self.bump = {"Lint & type-check": "Lint and type-check"}
        code, out = self.audit()
        self.assertEqual(code, 0, out + self.err)
        self.assertIn("no action's pin moves", out)
        self.assertEqual(self.calls, [])


class TestNoPinIsMissed(World):
    """`no action's pin moves` is a clean exit, so what it did not look at is a clean bill."""

    def test_from_any_directory(self):
        self.workflows["./src/uv.toml"] = "x"
        self.workflows["./uv.toml"] = 'required-version = "==0.13.12"\n'
        self.start = "src"
        _, out = self.audit()
        self.assertIn("moved: 0.13.9 -> 0.13.12", out)
        self.assertIn("0.13.12 is written in uv.toml:1", out)

    def test_a_workflow_named_outside_ascii(self):
        """git writes such a path in quotes, its bytes escaped, unless it is told not to."""
        self.workflows = {"prüfung.yml": WORKFLOW}
        for run in self.other_runs:
            run["path"] = ".github/workflows/prüfung.yml"
        _, out = self.audit()
        self.assertIn("in .github/workflows/prüfung.yml\n", out)
        self.assertIn("moved: 0.13.9 -> 0.13.12", out)

    def test_an_action_kept_outside_dot_github(self):
        """epam/ai-dial-ci keeps its own under `actions/`, and Dependabot can be told to
        read any directory. A job runs it by its folder."""
        steps = WORKFLOW.split("    steps:\n")[1].split("      - run:")[0]
        self.workflows = {
            "ci.yml": WORKFLOW.replace(steps, "      - uses: ./tools/setup\n", 1),
            "tools/setup/action.yml": "runs:\n  using: composite\n  steps:\n" + steps,
        }
        self.workflows["ci.yml"] = self.workflows["ci.yml"].split("  test:\n")[0]
        for self.start in (".", "tools"):
            with self.subTest(start=self.start):
                _, out = self.audit()
                self.assertIn("in tools/setup/action.yml\n", out)
                self.assertIn("moved: 0.13.9 -> 0.13.12", out)

    def test_whatever_the_readers_git_is_set_to(self):
        self.workflows["./uv.toml"] = 'required-version = "==0.13.12"\n'
        for key, value in (("diff.noprefix", "true"), ("diff.dstPrefix", "new/"),
                           ("diff.external", "false"), ("color.ui", "always")):  # fmt: skip
            with self.subTest(key=key):
                self.config = {key: value}
                _, out = self.audit()
                self.assertIn("in .github/workflows/ci.yml\n", out)
                self.assertIn("moved: 0.13.9 -> 0.13.12", out)
                self.assertIn("0.13.12 is written in uv.toml:1,", out)

    def test_an_added_action_is_no_interface_change(self):
        self.bump["      - run: uv sync"] = (
            "      - uses: crate-ci/typos@v1.53.0\n      - run: uv sync"
        )
        code, out = self.audit()
        self.assertEqual(code, 1)
        self.assertIn("crate-ci/typos@v1.53.0  ADDED", out)
        self.assertRegex(out, r"RESULT: 1 action\(s\) bumped, 1 added: 1 interface change")
        self.bump = {k: v for k, v in self.bump.items() if "run: uv sync" in k}
        code, out = self.audit()
        self.assertEqual(code, 1, "an action nobody compared is not a clean bill")
        self.assertRegex(out, r"RESULT: 0 action\(s\) bumped, 1 added: 0 interface change")


class TestWhatWasNotObserved(World):
    """Each of these reads as `the tool did not move` unless it is said."""

    def unseen(self, reason):
        code, out = self.audit()
        self.assertEqual(code, 1, out + self.err)
        self.assertRegex(out, r"NOT OBSERVED[^\n]*\n?[^\n]*" + reason)
        self.assertRegex(out, r"RESULT:[^\n]*1 not observed")
        self.assertNotIn("named on both pins", out)

    def test_a_workflow_that_did_not_run_on_the_pr(self):
        """14 of 54 public actions PRs, measured: a release job, or a path filter."""
        self.head_runs = []
        self.unseen(r"ci\.yml did not run on this commit; it starts on: push \[branches: main")

    def test_a_commit_whose_runs_could_not_be_listed(self):
        with mock.patch.object(self, "rows", lambda found: None if found is self.head_runs else ""):
            self.unseen(r"the runs on this commit could not be listed")

    def test_a_run_whose_jobs_were_all_skipped(self):
        self.jobs[50807060939] = [job(1, "Lint & type-check", "skipped")]
        self.unseen(r"ci\.yml: no job that holds it was seen to run on this commit")

    def test_a_run_that_has_not_finished(self):
        self.head_runs = [workflow_run(50807060939, "2026-12-21T13:05:37Z", status="in_progress")]
        self.unseen(r"ci\.yml is in_progress")

    def test_a_job_whose_step_was_skipped(self):
        self.logs = dict.fromkeys(self.logs, "2026-12-21T13:05:49Z ##[group]Run uv sync\n")
        self.unseen(r"log has no step at this pin")

    def test_a_log_that_is_gone(self):
        self.logs = {}
        self.unseen(r"log is gone: GitHub keeps one for 90 days")

    def test_a_call_that_failed_says_why(self):
        """What every log read said on a gh newer than 2.96.0, and what a token without
        `actions: read` gets. Neither is a log that is gone."""
        self.refused = {"/logs": "Resource not accessible by integration (HTTP 403)"}
        code, out = self.audit()
        self.assertEqual(code, 1)
        self.assertRegex(out, r"NOT OBSERVED: ci\.yml: the job's log could not be read \(2 job")
        self.assertRegex(
            out, r"NOT OBSERVED: 2 call\(s\) to GitHub failed, the first with: Resource not acc"
        )
        self.assertIn("2 not observed", out)
        self.assertNotIn("90 days", out)

    def test_a_failed_call_is_named_even_where_nothing_else_is_missing(self):
        """The date of a release only places a move, so without it the rest still stands."""
        self.refused = {"/releases/tags/0.13.12": "API rate limit exceeded (HTTP 403)"}
        code, out = self.audit()
        self.assertEqual(code, 1)
        self.assertIn("0.13.9 -> 0.13.12", out)
        self.assertRegex(out, r"NOT OBSERVED: 1 call\(s\) to GitHub failed, .*: API rate limit exc")

    def test_the_old_pins_logs_are_gone(self):
        """There were runs on the old pin, so *no run on the old pin* would be false."""
        self.logs |= dict.fromkeys((11, 12, 13, 21, 22))
        self.unseen(
            r"ci\.yml: no log of the old pin among the 2 nearest runs \(4 log\(s\) gone or unread\)"
        )

    def test_older_runs_that_had_a_third_pin_are_no_lost_logs(self):
        self.logs |= dict.fromkeys((11, 12, 13, 21, 22), OLD_LOG.replace(OLD, V10_0_1))
        self.unseen(r"ci\.yml: no run on the old pin among the 2 nearest, in 2 job\(s\)")

    def test_no_run_on_the_old_pin(self):
        self.other_runs = self.head_runs
        self.unseen(r"ci\.yml: no other run of it was found")

    def test_the_versions_the_new_pin_installs_are_still_named(self):
        """With no old run to compare, the tool's version is known and its move is not."""
        self.other_runs = self.head_runs
        _, out = self.audit()
        self.assertIn("astral-sh/uv 0.13.12", out)

    def test_a_run_whose_job_record_names_another_pin_is_not_downloaded(self):
        """A step with no `name:` is listed as `Run <uses>`, so its pin is known unread."""
        for listed in self.jobs[50807248842]:
            listed["steps"] = ["Set up job", f"Run {SETUP_UV}@{V10_0_1}"]
        _, out = self.audit()
        self.assertIn("50007651129", out)
        read = {c.split("/jobs/")[1] for c in self.calls if c.endswith("/logs")}
        self.assertEqual(read, {"1/logs", "2/logs", "21/logs", "22/logs"})

    def test_an_expired_log_sends_it_to_the_next_run(self):
        """GitHub keeps logs for 90 days, and an expired one answers 410."""
        self.logs |= {11: None, 12: None, 13: None}
        _, out = self.audit()
        self.assertIn("50007651129", out)
        self.assertIn("moved: 0.13.9 -> 0.13.12", out)

    def test_an_unreadable_advisory_list_is_not_a_clean_one(self):
        self.advisories = {}
        code, out = self.audit()
        self.assertEqual(code, 1)
        self.assertRegex(out, r"NOT OBSERVED[^\n]*astral-sh/uv[^\n]*advisories")

    def test_a_withdrawn_advisory_is_not_one(self):
        self.advisories = {
            "astral-sh/uv": [
                {**row, "withdrawn_at": "2026-12-20T00:00:00Z"}
                if row["ghsa_id"] == "GHSA-vjvj-3m3f-fgmm"
                else row
                for row in UV_ADVISORIES
            ]
        }
        _, out = self.audit()
        self.assertIn("8 advisories in astral-sh/uv's own list, none on either version", out)

    def test_an_empty_list_says_whose_it_is(self):
        self.advisories = {"astral-sh/uv": []}
        _, out = self.audit()
        self.assertRegex(out, r"astral-sh/uv publishes no advisory of its own[^\n]*elsewhere")


class TestWhatRealRepositoriesTurnedUp(World):
    """Each from a public pull request the finished script was run on, 2026-12-28."""

    def test_a_workflow_with_a_space_in_its_name(self):
        """`unit testing and SAST.yml`. git ends such a path with a tab in the diff."""
        self.workflows = {"unit testing.yml": WORKFLOW}
        for run in self.other_runs:
            run["path"] = ".github/workflows/unit testing.yml"
        code, out = self.audit()
        self.assertEqual(code, 1, out + self.err)
        self.assertIn("in .github/workflows/unit testing.yml\n", out)
        self.assertIn("moved: 0.13.9 -> 0.13.12", out)

    def test_an_unreadable_workflow_matters_only_if_it_holds_the_action(self):
        anchored = (
            "on: push\njobs:\n  a: &x\n    runs-on: ubuntu-latest\n    steps:\n      - uses: {}\n"
        )
        self.workflows["other.yml"] = anchored.format("actions/checkout@v4")
        _, out = self.audit()
        self.assertNotIn("other.yml", out)
        self.workflows["other.yml"] = anchored.format(f"{SETUP_UV}@{OLD}")
        _, out = self.audit()
        self.assertEqual(out.count("other.yml is unreadable here"), 1, out)

    def test_an_input_the_manifest_moved_is_left_to_the_interface(self):
        """A flipped default is listed there, and codeql-action's `check-run-id` defaults to
        an expression, so it is another number in every run."""
        run_id = '  check-run-id:\n    default: "${{ job.check_run_id }}"\noutputs:\n'
        self.manifests = {
            OLD: MANIFEST.replace("outputs:\n", run_id),
            NEW: MANIFEST.replace("outputs:\n", run_id).replace(
                'saving."\n    default: "true"', 'saving."\n    default: "false"'
            ),
        }
        for number, text in self.logs.items():
            self.logs[number] = str(text).replace(
                "  prune-cache: true\n",
                f"  prune-cache: {'false' if number < 10 else 'true'}\n  check-run-id: {number}\n",
            )
        _, out = self.audit()
        self.assertIn('input prune-cache: default "true" -> "false"', out)
        self.assertNotIn("ran with", out)
        self.assertIn("the pin moved it", out)

    def test_a_version_on_one_side_only_is_a_finding(self):
        self.moves(OLD, NEW, "0.13.12", "0.13.12")
        line = "2026-12-21T13:05:50Z Also installed uvx-helper 9.8.7\n2026-12-21T13:05:50.6Z Post"
        for number in (1, 2, 3):
            self.logs[number] = str(self.logs[number]).replace(
                "2026-12-21T13:05:50.5834683Z ", line.split("\n")[0] + "\n2026-12-21T13:05:50Z "
            )
        code, out = self.audit()
        self.assertEqual(code, 1)
        self.assertIn("named on the new pin only: 9.8.7", out)
        self.assertRegex(out, r"RESULT:[^\n]* 1 version\(s\) moved")

    def test_jobs_that_say_the_same_are_said_once(self):
        """Eight workflows held setup-uv in one repository, and none showed a move."""
        self.workflows["docs.yml"] = WORKFLOW
        docs = workflow_run(9, "2026-12-21T13:05:37Z", path="docs.yml")
        old_docs = workflow_run(8, "2026-12-19T13:05:37Z", path="docs.yml", branch="docs-old")
        self.head_runs.append(docs)
        self.other_runs += [docs, old_docs]
        self.jobs |= {9: [job(31, "Lint & type-check")], 8: [job(32, "Lint & type-check")]}
        self.logs |= {31: NEW_LOG, 32: OLD_LOG}
        _, out = self.audit()
        self.assertEqual(out.count("moved: 0.13.9 -> 0.13.12"), 1, out)
        self.assertRegex(
            out, r"its log, 3 of 4 job\(s\) in ci\.yml, docs\.yml, one per matrix: run 9 against 8 "
        )
        self.assertRegex(out, r"docs-old, 2 days earlier, the furthest apart of 2 pairs")

    def test_the_workflows_that_did_not_run_beside_one_that_did_are_one_line(self):
        for name in ("release.yml", "nightly.yml"):
            self.workflows[name] = WORKFLOW.replace("  pull_request:\n", "")
        _, out = self.audit()
        self.assertRegex(
            out, r"NOT OBSERVED: nightly\.yml, release\.yml did not run on this commit"
        )
        self.assertRegex(out, r"RESULT:[^\n]*1 not observed")

    def test_a_log_that_names_no_version_shows_nothing_either_way(self):
        """`every version it names is named on both` is true of a log that names none."""
        self.moves(OLD, NEW, "0.13.12", "0.13.12")
        bare = "2026-12-21T13:05:49Z ##[group]Run astral-sh/setup-uv@{}\n2026-12-21T13:05:49Z ##[endgroup]\n2026-12-21T13:05:50Z done\n"
        for number in self.logs:
            self.logs[number] = bare.format(NEW if number < 10 else OLD)
        code, out = self.audit()
        self.assertEqual(code, 1, out + self.err)
        self.assertRegex(out, r"NOT OBSERVED: ci\.yml: the step printed no version on either pin")

    def test_two_runner_images_are_named(self):
        """1 of 31 pairs, and that one 69 days apart: a tool the image brings moves with it."""
        image = (
            "2026-12-21T13:05:40Z ##[group]Runner Image\n2026-12-21T13:05:40Z Image: ubuntu-{}\n"
            "2026-12-21T13:05:40Z Version: {}\n2026-12-21T13:05:40Z ##[endgroup]\n"
        )
        same = image.format("26.04", "20261214.36.1")
        self.logs = {number: same + str(text) for number, text in self.logs.items()}
        _, out = self.audit()
        self.assertNotIn("runner image", out)
        for number in (11, 12, 13):
            self.logs[number] = image.format("24.04", "20261004.327.1") + OLD_LOG
        _, out = self.audit()
        self.assertIn("runner image ubuntu-24.04 20261004.327.1 -> ubuntu-26.04 20261214.36.1", out)

    def test_the_count_is_every_jobs_and_not_the_firsts(self):
        """`every version (1)` is weak evidence, so one job's 6 may not stand for another's 3."""
        self.moves(OLD, NEW, "0.13.12", "0.13.12")
        for number in (2, 12):
            self.logs[number] = str(self.logs[number]).replace("0.13.12", "0.13.12 1.2.3 4.5.6")
        _, out = self.audit()
        self.assertRegex(out, r"every version the step printed \((\d) to (\d+)\) is named")


class TestTheLogIsWrittenByTheCodeUnderAudit(World):
    """The range it prints goes into a `for r in "..."` that the reader runs."""

    def test_no_tag_carries_anything_a_shell_reads(self):
        for hostile in ("0.13.12$(id)", "0.13.12`id`", "0.13.12;id", '0.13.12"&&id', "0.13.12|id"):
            with self.subTest(tag=hostile):
                for number in (1, 2, 3):
                    self.logs[number] = NEW_LOG.replace(
                        "/download/0.13.12/", f"/download/{hostile}/"
                    )
                _, out = self.audit()
                for line in out.splitlines():
                    if "changelog.py" in line or "--tool" in line:
                        self.assertNotRegex(line, r"[$`;|&]|id")
                self.assertIn("moved: 0.13.9 -> 0.13.12", out, "the move itself is still named")

    def test_no_repository_it_names_leaves_its_own_path(self):
        for number in (1, 2, 3):
            self.logs[number] = NEW_LOG.replace(
                "https://releases.astral.sh/github/uv/", "https://github.com/../../"
            )
        _, out = self.audit()
        self.assertNotIn("..", " ".join(c for c in self.calls if "actions/" not in c))
        self.assertIn("moved: 0.13.9 -> 0.13.12", out)


class TestTheNearestRunIsNotThePrsOwn(World):
    def test_a_rebased_prs_earlier_runs_do_not_crowd_out_the_old_pin(self):
        """Six runs of the PR's own branch in its first hour, each on the new pin."""
        self.other_runs = [
            *self.head_runs,
            *(
                workflow_run(100 + n, f"2026-12-21T13:0{n}:00Z", branch="actions")
                for n in range(1, 7)
            ),
            workflow_run(50007651129, "2026-12-17T08:11:54Z"),
        ]
        _, out = self.audit()
        self.assertIn("50007651129", out)
        self.assertIn("moved: 0.13.9 -> 0.13.12", out)

    def test_the_jobs_past_the_cap_are_counted_as_unread(self):
        """fpga-board-sim runs checkout in 13 jobs, so a cap that says nothing hides one."""
        many = 25
        block = WORKFLOW.split("  lint:\n")[1].split("  test:\n")[0]
        self.workflows["ci.yml"] = WORKFLOW.split("  lint:\n")[0] + "".join(
            f"  j{n}:\n" + block.replace("Lint & type-check", f"Job {n}") for n in range(many)
        )
        self.jobs = {
            50807060939: [job(100 + n, f"Job {n}") for n in range(many)],
            50807248842: [job(200 + n, f"Job {n}") for n in range(many)],
        }
        self.logs = {n: NEW_LOG if n < 200 else OLD_LOG for n in range(100, 200 + many)}
        _, out = self.audit()
        read = sum(c.endswith("/logs") for c in self.calls)
        self.assertEqual(read, 2 * actions.JOBS)
        self.assertGreaterEqual(actions.JOBS, 13)
        self.assertRegex(out, rf"NOT OBSERVED: {many - actions.JOBS} more job\(s\) hold it")


class TestTheWorkflowsOwnSettingIsNotThePins(World):
    """The old run can predate a change to `with:`. fpga-board-sim's #493 set `version:
    latest-known` on every step, and a run from before it took the newest uv."""

    def unset(self, *numbers):
        for number in numbers:
            self.logs[number] = OLD_LOG.replace("  version: latest-known\n", "  version: \n")

    def test_a_run_with_the_same_settings_is_preferred_to_a_nearer_one(self):
        self.unset(11, 12, 13)
        _, out = self.audit()
        self.assertIn("50007651129", out)
        self.assertNotIn("50807248842", out)

    def test_one_job_set_differently_does_not_cloud_the_others(self):
        self.other_runs = self.other_runs[:2]
        self.unset(11)
        _, out = self.audit()
        self.assertIn(f'"{vendored.FIXED_BY}" -> not a Hold', out)
        self.assertIn("the pin moved it", out)

    def test_that_jobs_run_does_not_date_the_others(self):
        """Its nearest run is from before the release, and theirs is not."""
        self.jobs[50807248842] = self.jobs[50807248842][1:]
        self.unset(21)
        self.released = {"astral-sh/uv 0.13.12": "2026-12-18T00:00:00Z"}
        _, out = self.audit()
        self.assertIn("50007651129", out)
        self.assertIn("the pin moved it", out)

    def test_an_input_only_the_older_workflow_set(self):
        """Nothing in the workflow as it stands names it. Its default is the same at both
        pins, so a value that differs was written by somebody."""
        self.moves(V10_0_1, V10_1_0, "0.12.4", "0.12.12")
        self.workflows = {k: v.replace("          version: latest-known\n", "")
                          for k, v in self.workflows.items()}  # fmt: skip
        for number, text in self.logs.items():
            self.logs[number] = str(text).replace(
                "version: latest-known", "version: " + ("" if number < 10 else "0.12.4")
            )
        _, out = self.audit()
        self.assertRegex(out, r"ran with version: '0\.12\.4' -> ''")
        self.assertRegex(out, r"set differently by the workflow: version")
        self.assertNotIn("-> Hold", out)

    def test_with_no_other_run_the_difference_is_named_and_nothing_is_introduced(self):
        self.moves(V10_0_1, V10_1_0, "0.12.4", "0.12.12")
        for number in (11, 12, 13, 21, 22):
            old = str(self.logs[number])
            self.logs[number] = old.replace("version: latest-known", "version: ")
        _, out = self.audit()
        self.assertRegex(out, r"set differently by the workflow: version")
        self.assertRegex(out, r"ran with version: '' -> 'latest-known'")
        self.assertNotIn("-> Hold", out)


class TestAVersionThisRepositoryWritesItself(World):
    """ruff-action takes ruff from the project's own files. A sibling PR that bumps ruff
    there runs the old pin a minute away, and the two logs differ by its doing."""

    def setUp(self):
        super().setUp()
        self.moves(V10_0_1, V10_1_0, "0.12.4", "0.12.12")
        self.released = {"astral-sh/uv 0.12.12": "2026-12-01T00:00:00Z"}

    def test_it_is_not_the_pins_doing(self):
        self.workflows["./uv.toml"] = '# the uv we run\nrequired-version = "==0.12.12"\n'
        _, out = self.audit()
        self.assertIn("0.12.12 is written in uv.toml:2", out)
        self.assertNotIn("-> Hold", out)

    def test_what_only_looks_like_it_is_not_it(self):
        """A longer version, a changelog, and the comment beside a pin that is numbered
        like its tool, as typos' and trivy's are."""
        self.workflows["./other.lock"] = 'a = "10.12.12"\nb = "0.12.12.1"\nc = "0.12.120"\n'
        self.workflows["./CHANGELOG.md"] = "CI now runs uv 0.12.12\n"
        self.workflows["ci.yml"] = self.workflows["ci.yml"].replace("# v10.4.0", "# v0.12.12")
        _, out = self.audit()
        self.assertIn("the pin moved it", out)
        self.assertIn(f'"{vendored.INTRODUCED}" -> Hold', out)


class TestSeveralActionsShareTheirLogs(World):
    """A grouped PR moves several actions that run in the same jobs."""

    def test_each_log_is_downloaded_once(self):
        self.workflows = {
            "ci.yml": WORKFLOW.replace(
                "      - run: uv sync --group dev\n",
                "      - uses: crate-ci/typos@v1.49.0\n      - run: uv sync --group dev\n",
            )
        }
        self.bump["v1.49.0"] = "v1.53.0"
        old = TYPOS.format(
            ref="v1.49.0", version="1.49.0", address="48.200.82.112", speed=137, size=8129126
        )
        new = TYPOS.format(
            ref="v1.53.0", version="1.53.0", address="20.169.109.160", speed=388, size=8315447
        )
        self.logs |= {1: NEW_LOG + new, 11: OLD_LOG + old}
        self.manifests |= {"v1.49.0": MANIFEST, "v1.53.0": MANIFEST}
        self.advisories["crate-ci/typos"] = []
        _, out = self.audit()
        logs = [c for c in self.calls if c.endswith("/logs")]
        self.assertEqual(len(logs), len(set(logs)), logs)
        self.assertIn("crate-ci/typos 1.49.0 -> 1.53.0", out)
        self.assertIn("astral-sh/uv 0.13.9 -> 0.13.12", out)
        self.assertNotIn("48.200.82.112", out)


class TestTheBumpsAreReadFromTheDiff(unittest.TestCase):
    def bumps(self, *lines):
        head = "diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml\n--- a/x\n+++ b/.github/workflows/ci.yml\n@@ -1 +1 @@\n"
        return actions.bumps(head + "\n".join(lines) + "\n")

    def test_each_old_pin_is_paired_with_the_new_one_in_its_place(self):
        moved, added = self.bumps(
            f"-      - uses: astral-sh/setup-uv@{OLD}  # v10.4.0",
            f"+      - uses: astral-sh/setup-uv@{NEW}  # v10.4.2",
        )
        self.assertEqual(added, [])
        self.assertEqual([(b.action, b.old, b.new) for b in moved], [(SETUP_UV, OLD, NEW)])
        self.assertEqual(moved[0].files, (".github/workflows/ci.yml",))

    def test_two_old_pins_of_one_action_each_have_their_own(self):
        moved, _ = self.bumps(
            "-      - uses: actions/checkout@v5",
            "-      - uses: actions/checkout@v6",
            "+      - uses: actions/checkout@v7",
            "+      - uses: actions/checkout@v7",
        )
        self.assertEqual([(b.old, b.new) for b in moved], [("v5", "v7"), ("v6", "v7")])

    def test_a_path_inside_the_repository_is_part_of_the_action(self):
        moved, _ = self.bumps(
            "-        uses: github/codeql-action/init@v3",
            "+        uses: github/codeql-action/init@v4",
        )
        self.assertEqual(moved[0].action, "github/codeql-action/init")

    def test_two_actions_in_one_hunk_are_not_crossed(self):
        moved, _ = self.bumps(
            "-      - uses: a/x@v1", "-      - uses: a/y@v5",
            "+      - uses: a/x@v2", "+      - uses: a/y@v6",
        )  # fmt: skip
        self.assertEqual(
            sorted((b.action, b.old, b.new) for b in moved),
            [("a/x", "v1", "v2"), ("a/y", "v5", "v6")],
        )

    def test_an_action_with_no_old_pin_is_added_and_not_compared(self):
        moved, added = self.bumps("-      - uses: a/x@v1", "+      - uses: b/y@v2")
        self.assertEqual(moved, [])
        self.assertEqual(added, ["b/y@v2"])

    def test_a_step_written_on_one_line(self):
        moved, _ = self.bumps(
            "-      - {name: uv, uses: astral-sh/setup-uv@v10.4.0, with: {version: latest}}",
            "+      - {name: uv, uses: astral-sh/setup-uv@v10.4.2, with: {version: latest}}",
            "-      - {uses: actions/checkout@v6}",
            "+      - {uses: actions/checkout@v7}",
            "-      # uses: astral-sh/ruff-action@v3",
            "+      # uses: astral-sh/ruff-action@v4",
        )
        self.assertEqual(
            [(b.action, b.old, b.new) for b in moved],
            [(SETUP_UV, "v10.4.0", "v10.4.2"), ("actions/checkout", "v6", "v7")],
        )

    def test_a_changed_comment_moves_no_pin(self):
        moved, added = self.bumps("-      - uses: a/x@v1  # one", "+      - uses: a/x@v1  # two")
        self.assertEqual((moved, added), ([], []))


class TestAStepIsCutOutOfItsJobsLog(unittest.TestCase):
    def test_it_ends_where_the_next_one_starts(self):
        (step,) = actions.steps_in(NEW_LOG, f"{SETUP_UV}@{NEW}")
        self.assertIn("Successfully installed uv version 0.13.12", step)
        self.assertFalse([line for line in step if "uv sync" in line or "credentials" in line])

    def test_a_nested_step_belongs_to_the_action_that_runs_it(self):
        """zizmor-action, typos and install-action are composite: the first header after
        their own is their own entry point's, and reading stopped there names no version."""
        log = TYPOS.format(ref="v1.53.0", version="1.53.0", address="1.1.1.1", speed=1, size=1)
        (step,) = actions.steps_in(log, "crate-ci/typos@v1.53.0")
        self.assertTrue([line for line in step if "releases/download/v1.53.0" in line])
        self.assertFalse([line for line in step if "9.9.9" in line], "the next step was read too")

    def test_the_last_step_ends_with_the_job(self):
        """A linter is often the last one, and every action's clean-up is printed after it."""
        tail = "2026-12-26T08:14:00Z Post job cleanup.\n2026-12-26T08:14:01Z git version 2.56.1\n"
        log = TYPOS.format(ref="v1", version="1.0.0", address="1.2.3.4", speed=1, size=2)
        log = log.replace("2026-12-26T08:13:33.0000009Z ##[group]Run echo typos 9.9.9\n", tail)
        (step,) = actions.steps_in(log, "crate-ci/typos@v1")
        self.assertNotIn("2.56.1", "\n".join(step))

    def test_a_step_inside_another_action_ends_with_it(self):
        log = (
            "T ##[group]Run ./tools/setup\nT ##[endgroup]\n"
            "T ##[start-action display=uv;id=a.b]\nT ##[group]Run astral-sh/setup-uv@v1\n"
            "T ##[endgroup]\nT uv 0.13.12\nT ##[end-action id=a.b;outcome=success]\n"
            "T the outer action says 7.7.7\n"
        ).replace("T ", "2026-12-26T08:14:00Z ")
        (step,) = actions.steps_in(log, "astral-sh/setup-uv@v1")
        self.assertIn("uv 0.13.12", step)
        self.assertNotIn("7.7.7", "\n".join(step))

    def test_every_step_at_that_pin_is_read(self):
        steps = actions.steps_in(NEW_LOG + NEW_LOG, f"{SETUP_UV}@{NEW}")
        self.assertEqual(len(steps), 2)

    def test_another_pin_is_another_step(self):
        self.assertEqual(actions.steps_in(NEW_LOG, f"{SETUP_UV}@{OLD}"), [])

    def test_the_inputs_are_the_ones_the_runner_resolved(self):
        (step,) = actions.steps_in(NEW_LOG, f"{SETUP_UV}@{NEW}")
        ran = actions.ran_with(step)
        self.assertEqual(ran["version"], "latest-known")
        self.assertEqual(ran["enable-cache"], "auto", "a default the workflow never wrote")
        self.assertNotIn("UV_HTTP_RETRIES", ran, "that is the job's `env:`")

    def test_an_input_over_several_lines_stays_one_input(self):
        step = [
            "##[group]Run a/b@v1",
            "with:",
            "  script: one",
            "two: 2",
            "  last: x",
            "##[endgroup]",
        ]
        self.assertEqual(actions.ran_with(step), {"script": "one\ntwo: 2", "last": "x"})


class TestWhatMovedIsReadFromTheVersionsEachSideNames(unittest.TestCase):
    def compare(self, old, new):
        frame = ["##[group]Run a/b@v1", "##[endgroup]"]
        return actions.compare([[*frame, *old]], [[*frame, *new]])

    def test_a_shared_line_pairs_the_two(self):
        moves = self.compare(["Installed zizmor v1.31.1"], ["Installed zizmor v1.33.1"])
        self.assertEqual(list(moves.pairs), [("1.31.1", "1.33.1")])
        self.assertEqual((moves.gone, moves.came), ([], []))

    def test_a_reworded_log_pairs_by_the_repository_it_downloads_from(self):
        """lychee-action v1 -> v2 shares no line that carries the version."""
        at = "https://github.com/lycheeverse/lychee/releases/download"
        moves = self.compare(
            [f'curl -sLO "{at}/v0.15.0/lychee-v0.15.0-x86_64.tar.gz"'],
            [f"Downloading {at}/lychee-v0.24.2/lychee-x86_64.tar.gz"],
        )
        self.assertEqual(list(moves.pairs), [("0.15.0", "0.24.2")])

    def test_a_reworded_log_with_the_same_versions_moved_nothing(self):
        """ruff-action v3 -> v4.1.0 began to print a download line, for the same ruff."""
        moves = self.compare(
            ["Successfully installed ruff version 0.17.8"],
            ["Downloading ruff from https://releases.astral.sh/github/ruff/releases/download/0.17.8/r.tgz",
             "Successfully installed ruff version 0.17.8"],
        )  # fmt: skip
        self.assertEqual((dict(moves.pairs), moves.gone, moves.came), ({}, [], []))
        self.assertEqual(moves.same, 1)

    def test_a_version_named_on_one_side_only_is_said_and_not_dropped(self):
        moves = self.compare(["Using tool 1.2.3"], ["tool: 1.4.0 ready"])
        self.assertEqual((dict(moves.pairs), moves.gone, moves.came), ({}, ["1.2.3"], ["1.4.0"]))

    def test_what_differs_between_any_two_runs_is_not_a_version(self):
        moves = self.compare(
            ["Resolving github.com... 48.200.82.112", "Received 5 of 5 (100.0%), 6.9 MBs/sec",
             "took 0.98s", "Added /opt/uv-a7fbaff2b9a271d85c1b/x", "2026-12-26 08:13:32 (1.37 MB/s)",
             "image 20261214.103215.7"],
            ["Resolving github.com... 20.169.109.160", "Received 5 of 5 (99.1%), 8.9 MBs/sec",
             "took 1.22s", "Added /opt/uv-0bc2e0afabc7791518b2/x", "2026-12-26 08:09:50 (3.88 MB/s)",
             "image 20261221.110415.2"],
        )  # fmt: skip
        self.assertEqual((dict(moves.pairs), moves.gone, moves.came, moves.same), ({}, [], [], 0))

    def test_a_line_is_the_same_line_whatever_the_run_put_in_it(self):
        """A path under a random name, a cache's hash: the version beside it still pairs."""
        for old, new in (
            ("in /tmp/e74a38e4-6383-49b5-9e7c-886cbcb9a8a5/", "in /tmp/895150e5-d8d5-48dd-8b6b-f15d2ab100ad/"),
            ("in /opt/a7fbaff2b9a271d85c1bdb540941090f/", "in /opt/0bc2e0afabc7791518b20545e54bc5de/"),
            ("at 2026-12-21T13:05:49.123+00:00", "at 2026-12-22T14:06:50.456+00:00"),
        ):  # fmt: skip
            with self.subTest(old=old):
                moves = self.compare([f"uv 0.1.2 {old}"], [f"uv 0.1.3 {new}"])
                self.assertEqual(list(moves.pairs), [("0.1.2", "0.1.3")])
                self.assertEqual((moves.gone, moves.came), ([], []))

    def test_four_numbers_are_a_version_where_nothing_says_address(self):
        """Corretto's 17.0.9.1. Masked by its shape alone it would vanish from both sides,
        and the step would read as naming nothing that moved."""
        moves = self.compare(["Resolved Java 17.0.9.1"], ["Resolved Java 17.0.10.7"])
        self.assertEqual(list(moves.pairs), [("17.0.9.1", "17.0.10.7")])
        for old, new in (
            ("Connecting to github.com|48.200.82.112|:443...", "Connecting to github.com|1.2.3.4|:443..."),
            ("Trying 48.200.82.112:443...", "Trying 1.2.3.4:443..."),
            ("Connected to github.com (48.200.82.112) port 443", "Connected to github.com (1.2.3.4) port 443"),
            ("Resolving a... 48.200.82.112, 48.200.82.113, ...", "Resolving a... 1.2.3.4, 1.2.3.5, ..."),
        ):  # fmt: skip
            with self.subTest(old=old):
                self.assertEqual(self.compare([old], [new]), actions.Moves({}, [], [], 0))

    def test_the_inputs_are_not_the_tools(self):
        step = ["##[group]Run a/b@v1", "with:", "  version: 0.9.2", "##[endgroup]", "ok 1.0.0"]
        moves = actions.compare([[line.replace("0.9.2", "0.8.0") for line in step]], [step])
        self.assertEqual((dict(moves.pairs), moves.gone, moves.came), ({}, [], []))


class TestAMaintainersRangeIsFreeText(unittest.TestCase):
    """1,261 ranges from 48 tool repositories. An unread one is unread, never clean."""

    def says(self, version, *entries):
        listed = [
            {"package": {"name": name}, "vulnerable_version_range": affected,
             "patched_versions": patched}
            for name, affected, patched in entries
        ]  # fmt: skip
        return actions.affects({"vulnerabilities": listed}, version)

    def test_the_shapes_the_lists_use(self):
        for text, version, expected in [
            (">=0.1.29, <=0.13.9", "0.13.9", True),
            (">=0.1.29, <=0.13.9", "0.13.12", False),
            (">= 0.12.7, < 0.12.18", "0.12.4", False),
            ("<0.13.4", "0.13.4", False),
            ("= 1.86.0", "1.86.0", True),
            ("<7.33.4 || >=8.0.0 <8.6.8", "8.1.0", True),
            ("<7.33.4 || >=8.0.0 <8.6.8", "7.33.4", False),
            (">= 10.0.0, < 15.21.2, >= 16.0.0, < 16.3.0", "15.22.0", False),
            (">= 4.0.0 and < 4.39.7", "v4.39.6", True),
            ("< 45.0.0-beta.6", "45.0.0-alpha.3", True),
        ]:
            with self.subTest(text=text, version=version):
                self.assertIs(self.says(version, ("t", text, "")), expected)

    def test_what_it_cannot_read_it_does_not_answer(self):
        for text in ("2.0.0-2.16.10, 3.0.0-3.3.1", "all", "", None, "V1 < 1.46.3; V2 < 2.39.2",
                     "< 0.9, >= 0.5",
                     "4f76fff97879ee8f9b2d0dcfd43e686ff8757c69", "< codeql-bundle-20210304"):  # fmt: skip
            with self.subTest(text=text):
                self.assertIsNone(self.says("1.0.0", ("t", text, "")))
        self.assertIsNone(self.says("nightly", ("t", "< 2.0", "")), "nor a version")
        self.assertIsNone(actions.affects({"vulnerabilities": []}, "1.0.0"), "nor no range at all")

    def test_a_range_with_no_end_ends_at_the_patched_version(self):
        """cli/cli's GHSA-8cg3-r6g9-fpg2 is `>= v2.10.0`, patched in v2.96.0. Its range
        alone puts every later release in it, so a bump into one would Hold."""
        entry = ("cli", ">= v2.10.0", "v2.96.0")
        self.assertIs(self.says("2.95.0", entry), True)
        self.assertIs(self.says("2.96.0", entry), False)
        self.assertIs(self.says("2.106.0", entry), False)
        self.assertIsNone(self.says("1.12.20", ("t", ">=1.8.0", "1.13.13, 1.12.15")), "which line?")
        self.assertIs(self.says("2.106.0", ("cli", ">= v2.10.0", "")), True, "no fix is out")

    def test_two_upper_bounds_and_no_lower_one_are_two_lines(self):
        """opentofu's `< 1.11.14, < 1.12.6`: 1.11.14 is fixed, and below 1.12.6."""
        for entries in (
            [("t", "< 1.11.14, < 1.12.6", "")],
            [("aws v1", "<= 1.45.27", "1.45.28"), ("aws v2", "<= 2.35.2", "2.35.3")],
        ):
            with self.subTest(entries=entries):
                self.assertIs(self.says("1.10.0", *entries), True)
                self.assertIsNone(self.says("1.45.28" if len(entries) > 1 else "1.11.14", *entries))
                self.assertIs(self.says("3.0.0", *entries), False)

    def test_packages_that_disagree_are_left_to_the_reader(self):
        """nektos/act's covers a second package at every version."""
        entries = [("act", "<= 0.2.85", "0.2.86"), ("act_runner", ">= 0.0.1", "")]
        self.assertIsNone(self.says("0.2.98", *entries))

    def test_one_packages_entries_are_alternatives(self):
        entries = [("grpc", ">= 1.84.0, < 1.84.5", ""), ("grpc", ">= 1.85.0, < 1.85.5", "")]
        self.assertIs(self.says("1.85.1", *entries), True)
        self.assertIs(self.says("1.84.7", *entries), False)


class TestTheInterface(World):
    """The hand-run `diff` this replaces, plus the half it left to the reader: whether
    this repository sets the input that changed."""

    def interface(self, old, new):
        self.moves(OLD, NEW, "0.13.12", "0.13.12")
        self.manifests = {OLD: old, NEW: new}
        return self.audit()

    def test_a_flipped_default_this_repository_does_not_set(self):
        """setup-uv 8.3.2 -> 9.0.0, `prune-cache`."""
        flipped = MANIFEST.replace(
            'saving."\n    default: "true"', 'saving."\n    default: "false"'
        )
        code, out = self.interface(MANIFEST, flipped)
        self.assertEqual(code, 1, out + self.err)
        self.assertRegex(
            out,
            r'input prune-cache: default "true" -> "false"; not set here, so the new default applies',
        )

    def test_a_removed_input_this_repository_sets(self):
        removed = MANIFEST.replace("  version:\n", "  uv-version:\n", 1)
        _, out = self.interface(MANIFEST, removed)
        self.assertRegex(out, r"input version: removed; SET HERE, latest-known")
        self.assertRegex(out, r'input uv-version: added, default ""')

    def test_the_runtime_and_the_outputs(self):
        changed = MANIFEST.replace("node24", "node28").replace("  uv-version:", "  version-of-uv:")
        self.workflows["ci.yml"] = WORKFLOW.replace(
            "uv sync --group dev", "echo ${{ steps.uv.outputs.uv-version }}"
        )
        _, out = self.interface(MANIFEST, changed)
        self.assertIn("runs.using: node24 -> node28", out)
        self.assertRegex(out, r"output uv-version: removed; READ HERE")
        self.assertRegex(out, r"output version-of-uv: added")

    def test_the_file_that_runs_is_named(self):
        """Where the notes and the manifest disagree, the bundle settles it, and the
        reader needs its path at both pins."""
        old = MANIFEST.replace("dist/setup/index.cjs", "dist/index.js")
        self.assertIn("action.yml: changed; runs dist/index.js -> dist/setup/index.cjs",
                      self.interface(old, MANIFEST)[1])  # fmt: skip
        self.assertIn("identical at both pins; runs dist/setup/index.cjs",
                      self.interface(MANIFEST, MANIFEST)[1])  # fmt: skip
        steps = MANIFEST.replace(
            'using: "node24"\n  main: "dist/setup/index.cjs"', "using: composite"
        )
        self.assertIn("runs composite", self.interface(steps, steps)[1])

    def test_the_manifests_other_name(self):
        self.manifest_is = "action.yaml"
        _, out = self.interface(MANIFEST, REWORDED)
        self.assertIn("action.yaml: changed; runs dist/setup/index.cjs", out)

    def test_a_reusable_workflow_is_its_own_manifest(self):
        """A job runs it, not a step, and what it takes is under `workflow_call`."""
        shared = "on:\n  workflow_call:\n    inputs:\n      {}:\n        type: string\njobs: {{}}\n"
        self.workflows = {
            "ci.yml": "on: [pull_request]\njobs:\n  all:\n"
            "    uses: o/shared/.github/workflows/check.yml@v1\n    with:\n      level: high\n"
        }
        self.bump = {"@v1": "@v2"}
        self.manifest_is = ".github/workflows/check.yml"
        self.manifests = {"v1": shared.format("level"), "v2": shared.format("depth")}
        code, out = self.audit()
        self.assertEqual(code, 1)
        self.assertIn("check.yml: changed; runs jobs of its own", out)
        self.assertRegex(out, r"input level: removed; SET HERE, high")
        self.assertIn("no job here runs it as a step", out)

    def test_a_manifest_that_could_not_be_read_is_not_an_unchanged_one(self):
        """Two failed reads once diffed as two empty files, and exited 0."""
        code, out = self.interface(None, None)
        self.assertEqual(code, 1, out + self.err)
        self.assertRegex(out, r"NOT OBSERVED[^\n]*action\.yml")
        self.assertNotIn("identical", out)


class TestAToolItsLogDoesNotPlace(World):
    """zizmor-action runs an image and prints no address, so the reader names the
    repository, and the same script reads its advisories."""

    def test_the_log_names_the_versions_and_the_call_to_make(self):
        zizmor = "2026-12-27T07:03:40Z  INFO zizmor: zizmor v{}\n"
        keep = "2026-12-27T07:03:39Z ##[group]Run astral-sh/setup-uv@{}\n2026-12-27T07:03:39Z ##[endgroup]\n"
        for number in self.logs:
            new = number < 10
            self.logs[number] = keep.format(NEW if new else OLD) + zizmor.format(
                "1.33.1" if new else "1.31.1"
            )
        _, out = self.audit()
        self.assertIn("moved: 1.31.1 -> 1.33.1", out)
        self.assertRegex(
            out,
            r"--tool <owner>/<repo> --from 1\.31\.1 --to 1\.33\.1 --ran 2026-12-21T13:05:37Z\n",
        )
        self.assertNotIn("security-advisories", " ".join(self.calls))

    def test_the_tool_call_places_each_advisory(self):
        argv = ["--tool", "astral-sh/uv", "--from", "0.12.4", "--to", "0.12.12"]
        code, out = self.run_script(argv)
        self.assertEqual(code, 1, out + self.err)
        self.assertIn(f'"{vendored.INTRODUCED}" -> Hold', out)
        self.assertIn('changelog.py range: "astral-sh/uv 0.12.4 0.12.12"', out)
        self.assertRegex(out, r"RESULT: 9 advisories listed, 0 not observed\.[^\n]* 1 Hold")
        self.assertNotIn("interface change", out, "this form reads no action")

    def test_a_list_the_tool_call_could_not_read_is_not_a_clean_one(self):
        self.advisories = {}
        argv = ["--tool", "astral-sh/uv", "--from", "0.13.12", "--to", "0.14.0"]
        code, out = self.run_script(argv)
        self.assertEqual(code, 1)
        self.assertIn("NOT OBSERVED: astral-sh/uv's own advisories could not be listed", out)
        self.assertNotIn("call(s) to GitHub failed", out, "a repository without a list is a 404")
        self.refused = {"/security-advisories?per_page=100": "HTTP 502"}
        _, out = self.run_script(argv)
        self.assertIn("NOT OBSERVED: 1 call(s) to GitHub failed, the first with: HTTP 502", out)

    def test_the_tool_call_asks_whether_the_date_moved_it(self):
        argv = ["--tool", "astral-sh/uv", "--from", "0.12.4", "--to", "0.12.12", "--ran"]
        for tag in ("0.12.12", "v0.12.12"):
            for day, moved_by in (
                ("2026-12-19", "the pin moved it"),
                ("2026-12-22", "the date may"),
            ):
                with self.subTest(tag=tag, day=day):
                    self.released = {f"astral-sh/uv {tag}": f"{day}T00:00:00Z"}
                    _, out = self.run_script([*argv, "2026-12-21T13:05:37Z"])
                    self.assertIn(moved_by, out)
                    self.assertEqual("-> Hold" in out, moved_by == "the pin moved it", out)
                    _, out = self.run_script([*argv, "2026-12-21"])
                    self.assertIn(moved_by, out, "a day with no time is UTC's")
        self.released = {}
        _, out = self.run_script([*argv, "2026-12-21T13:05:37Z"])
        self.assertIn("no release date was read for 0.12.12", out)
        self.assertNotIn("-> Hold", out)

    def test_a_tool_none_of_whose_advisories_cover_it_exits_0(self):
        argv = ["--tool", "astral-sh/uv", "--from", "0.13.12", "--to", "0.14.0"]
        code, out = self.run_script(argv)
        self.assertEqual(code, 0, out + self.err)
        self.assertRegex(out, r"9 advisories in astral-sh/uv's own list, none on either version")


class TestWhatItCannotRunItDoesNotAnswer(World):
    def test_a_ref_that_is_not_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.tree = pathlib.Path(tmp)
            self.git("init", "-q")
            with contextlib.chdir(tmp):
                code, _ = self.run_script(
                    ["--owner", "o", "--name", "r", "--ref", "pr-1", "--base", OLD]
                )
        self.assertEqual(code, 2)
        self.assertIn("error:", self.err)

    def test_half_a_call_is_a_usage_error(self):
        pair = ["--from", "1.0", "--to", "1.1"]
        for argv in (
            ["--owner", "o"],
            ["--tool", "a/b"],
            [],
            ["--tool", "../..", *pair],
            ["--tool", "a/b", *pair, "--ran", "yesterday"],
        ):
            with self.subTest(argv=argv):
                code, _ = self.run_script(argv)
                self.assertEqual(code, 2)

    def test_nothing_a_terminal_acts_on_is_passed_on(self):
        """gh's own guard against it is lifted for a log, so this is the only one left."""
        self.logs = {
            number: str(text).replace(
                "Downloading uv", "\x1b]0;title\x07\x1b[2J\x9b1mDownloading \x1b[1muv\x1b[0m"
            )
            for number, text in self.logs.items()
        }
        code, out = self.audit()
        self.assertEqual(code, 1)
        self.assertIn('Downloading uv from "https://releases.astral.sh', out)
        self.assertEqual([c for c in out if not (c.isprintable() or c == "\n")], [])

    def test_a_crash_is_never_a_finding(self):
        with (
            mock.patch("actions.main", side_effect=RuntimeError("boom")),
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit) as raised,
        ):
            actions.cli()
        self.assertEqual(raised.exception.code, 2)


class TestTheCallItself(unittest.TestCase):
    """The rest of this file replaces `_gh`, so it could not see that a current `gh`
    refuses every job log. The first live run did. Here `_gh` runs, against stand-ins
    that answer as gh 2.96.0 and 2.108.0 did on 2026-12-28 for one of this repository's
    own logs."""

    FLAG = 'for a in "$@"; do [ "$a" = --allow-escape-sequences ] && allowed=1; done\n'
    OLDER = (
        'if [ "$allowed" ]; then echo "unknown flag: --allow-escape-sequences" >&2; exit 1; fi\n'
    )
    NEWER = (
        'if [ -z "$allowed" ]; then echo "the response contains terminal escape sequences; '
        'pass --allow-escape-sequences to output it anyway" >&2; exit 1; fi\n'
    )
    LOG = "\ufeff2026-12-21T13:05:51Z \x1b[36;1muv sync\x1b[0m\n"

    def call(self, script):
        with tempfile.TemporaryDirectory() as tmp:
            gh = pathlib.Path(tmp, "gh")
            gh.write_text(f"#!/bin/sh\n{script}", encoding="utf-8")
            gh.chmod(0o755)
            with mock.patch.dict(os.environ, {"PATH": f"{tmp}:{os.environ['PATH']}"}):
                return actions._gh(["api", *actions.log_of("o/r", {"id": 1})])

    def test_a_log_is_read_by_a_gh_on_either_side_of_the_flag(self):
        """2.97.0 refuses text with an escape in it unless the flag is there, and the
        runner prints every command in colour. 2.96.0 does not know the flag."""
        show = f"cat <<'END'\n{self.LOG}END\n"
        for gh, answers in (("2.96.0", self.OLDER), ("2.108.0", self.NEWER)):
            with self.subTest(gh=gh):
                self.assertEqual(self.call(self.FLAG + answers + show), self.LOG)

    def test_what_is_not_there_is_no_failure(self):
        for said in ("gh: Not Found (HTTP 404)", "gh: Server Error (HTTP 410)", "gh: HTTP 410"):
            with self.subTest(said=said):
                self.assertIsNone(self.call(f"echo '{said}' >&2; exit 1"))

    def test_any_other_failure_raises_with_its_reason(self):
        for script, why in (
            ("echo 'gh: Must have admin rights (HTTP 403)' >&2; exit 1", "Must have admin rights"),
            ("echo 'gh: HTTP 502' >&2; echo 'more' >&2; exit 1", r"^HTTP 502$"),
            ("exit 4", "gh exited 4"),
        ):
            with self.subTest(why=why), self.assertRaisesRegex(actions.Unread, why):
                self.call(script)

    def test_a_call_that_hangs_raises_too(self):
        with (
            mock.patch("actions.TIMEOUT", 0.05),
            self.assertRaisesRegex(actions.Unread, "no answer in"),
        ):
            self.call("exec sleep 5")


if __name__ == "__main__":
    unittest.main()
