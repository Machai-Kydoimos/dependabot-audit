"""currency.py against the registries, on the releases behind #187.

The hermetic suite answers from recordings, so it can only agree with what this
repo believes PyPI and GitHub serve, and with what it believes the bot reads. These
read the published ones:

  - rumdl 0.2.77 is dated by its last-listed file, the sdist uploaded three days
    after its wheels, and that is why Dependabot proposed 0.2.76 on
    `fpga-board-sim` #443;
  - astral-sh/setup-uv v10.2.0 is dated by its release's `published_at`;
  - across `fpga-board-sim`'s 19 uv PRs up to #444, no newer release was outside
    the 3-day window by the bot's date when the PR opened. That is the rule's own
    evidence, re-derived, and it fails if either the dating or the bot changes;
  - a hook repository that publishes no release is dated by its tag, and each of this
    repository's seven `pre-commit` PRs up to #206 proposed the newest tag that was
    outside the window by those dates (#195).

    RUN_NETWORK_TESTS=1 python3 -m unittest discover -s integration -v

Needs the network, and `gh` for the GitHub reads. Upload times and PR opening times
do not change once written.
"""

from __future__ import annotations

import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from typing import Any

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/dependabot-audit/scripts")
)

import audit
import currency

live = unittest.skipUnless(
    os.environ.get("RUN_NETWORK_TESTS"),
    "set RUN_NETWORK_TESTS=1; this reads PyPI's JSON API and GitHub's releases",
)

# `fpga-board-sim`'s Dependabot uv PRs up to #444, as 2026-09-30 found them.
FBS_UV_PRS = (94, 96, 100, 134, 136, 177, 225, 283, 334, 355, 359, 364, 365, 384, 424, 437,
              438, 443, 444)  # fmt: skip
# This repository's own `pre-commit` PRs up to #206, as 2026-12-25 found them.
HOOK_PRS = (98, 99, 193, 203, 204, 205, 206)


@live
class TestTheBotsDates(unittest.TestCase):
    def test_rumdl_0_2_77_is_dated_by_its_sdist(self) -> None:
        release = next(r for r in currency.pypi_releases("rumdl") if r.version == "0.2.77")
        self.assertEqual(currency.at(release.dated), "2026-09-26T14:54:23Z")
        self.assertEqual(currency.at(release.first), "2026-09-23T13:25:41Z")

    def test_setup_uv_v10_2_0_is_dated_by_its_release(self) -> None:
        found = dict(
            (release.version, currency.at(release.dated))
            for release, _ in currency.github_releases("astral-sh/setup-uv")
        )
        self.assertEqual(found.get("v10.2.0"), "2026-09-21T13:15:15Z")

    def test_a_hook_is_dated_by_its_release_and_else_by_its_tag(self) -> None:
        """`mirrors-mypy` has never published one. ruff's tag is six seconds older than
        its release, so the two are told apart."""
        for slug, tag, dated in (
            ("pre-commit/mirrors-mypy", "v2.4.1", "2026-10-29T15:19:11Z"),
            ("astral-sh/ruff-pre-commit", "v0.17.7", "2026-12-10T16:25:47Z"),
        ):
            with self.subTest(slug=slug):
                found = {r.version: currency.at(r.dated) for r in currency.hook_tags(slug)}
                self.assertEqual(found.get(tag), dated)


@live
class TestTheRuleExplainsTheBot(unittest.TestCase):
    WINDOW = datetime.timedelta(days=currency.DEFAULT_DAYS)

    def prs(self, repo: str, numbers: tuple[int, ...]) -> list[tuple[int, Any, str, str]]:
        """(number, when it opened, title, body) for each PR, read eight at a time."""

        def one(number: int) -> tuple[int, Any, str, str]:
            raw = subprocess.run(
                ["gh", "api", f"repos/Machai-Kydoimos/{repo}/pulls/{number}",
                 "--jq", "[.created_at, .title, .body] | @json"],
                capture_output=True, text=True, check=True, timeout=120,
            ).stdout  # fmt: skip
            stamp, title, body = json.loads(raw)
            return number, currency.when(stamp), title, body or ""

        with ThreadPoolExecutor(8) as pool:
            return list(pool.map(one, numbers))

    def test_no_newer_release_was_outside_the_window_when_a_pr_opened(self) -> None:
        moved = []
        for number, opened, title, body in self.prs("fpga-board-sim", FBS_UV_PRS):
            assert opened is not None
            moves = re.findall(r"Updates `([^`]+)` from \S+ to (\S+)", body)
            moves += re.findall(r"Bump (\S+) from \S+ to (\S+)", title)
            moved += [(number, opened, n, v) for n, v in {(n, v.rstrip(".")) for n, v in moves}]
        names = sorted({name for _, _, name, _ in moved})
        with ThreadPoolExecutor(8) as pool:
            releases = dict(zip(names, pool.map(currency.pypi_releases, names), strict=True))
        self.assertGreaterEqual(len(moved), len(FBS_UV_PRS), "a PR's own bump was not read")
        passed_over = []
        for number, opened, name, proposed in moved:
            key = audit._version_key(proposed)
            for release in releases[name]:
                newer = audit._version_key(release.version) > key
                existed = release.first is not None and release.first <= opened
                label = currency.label(release.dated, opened, self.WINDOW)
                if newer and existed and label == currency.OUTSIDE:
                    passed_over.append(f"#{number} {name} {release.version}")
        self.assertEqual(passed_over, [], "the bot proposed older than the rule says it could")

    def test_each_hook_pr_proposed_the_newest_tag_outside_the_window(self) -> None:
        tags: dict[str, list[currency.Release]] = {}
        wrong = []
        for number, opened, title, _ in self.prs("dependabot-audit", HOOK_PRS):
            moved = re.search(r"https://github\.com/(\S+) from \S+ to v?(\S+)", title)
            assert opened is not None and moved is not None, title
            slug, proposed = moved.groups()
            if slug not in tags:
                tags[slug] = currency.hook_tags(slug)
            eligible = [
                r.version
                for r in tags[slug]
                if currency.label(r.dated, opened, self.WINDOW) == currency.OUTSIDE
            ]
            newest = max(eligible, key=lambda v: currency.numbers_of(v) or ())
            if newest.removeprefix("v") != proposed:
                wrong.append(f"#{number} proposed {proposed}, and the rule says {newest}")
        self.assertEqual(wrong, [], "the bot did not pick what these dates say it would")
