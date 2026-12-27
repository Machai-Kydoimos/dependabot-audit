"""Regression tests for currency.py -- Phase 2's gap, dated the way the bot dates it.

No network and no git: `_gh`, `_git` and `_json_url` are the seams, and the fakes
behind them answer from recorded data. Each case is a way the gap question went
wrong or could go wrong, measured on a real PR (#187):

- two replays of `fpga-board-sim` #436 took different rows on one gap;
- `audit.py`'s first-file date calls the bot behind on #443, where it was waiting;
- a configured cooldown, a Renovate PR or a moving major tag, where the 3-day
  default or a plain version comparison would answer wrongly.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import pathlib
import re
import subprocess
import sys
import unittest
from typing import Any
from unittest import mock

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/dependabot-audit/scripts")
)

import currency
from currency import main

# pypi.org's JSON API for rumdl and ruff, recorded 2026-09-30: every file of each
# version, in the order the API lists them. The bot reads the last one (#187).
RUMDL_FILES = {
    "0.2.75": [
        {
            "filename": "rumdl-0.2.75-py3-none-macosx_10_12_x86_64.whl",
            "upload_time_iso_8601": "2026-09-20T20:06:26.082069Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.75-py3-none-macosx_11_0_arm64.whl",
            "upload_time_iso_8601": "2026-09-20T20:06:18.619049Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.75-py3-none-manylinux_2_28_aarch64.whl",
            "upload_time_iso_8601": "2026-09-20T20:06:21.561516Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.75-py3-none-manylinux_2_28_x86_64.whl",
            "upload_time_iso_8601": "2026-09-20T20:06:30.971342Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.75-py3-none-musllinux_1_2_aarch64.whl",
            "upload_time_iso_8601": "2026-09-20T20:06:23.932826Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.75-py3-none-musllinux_1_2_x86_64.whl",
            "upload_time_iso_8601": "2026-09-20T20:06:33.316069Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.75-py3-none-win_amd64.whl",
            "upload_time_iso_8601": "2026-09-20T20:06:28.613245Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.75.tar.gz",
            "upload_time_iso_8601": "2026-09-20T20:06:35.700686Z",
            "yanked": False,
        },
    ],
    "0.2.76": [
        {
            "filename": "rumdl-0.2.76-py3-none-macosx_10_12_x86_64.whl",
            "upload_time_iso_8601": "2026-09-23T08:25:13.057029Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.76-py3-none-macosx_11_0_arm64.whl",
            "upload_time_iso_8601": "2026-09-23T08:25:07.425988Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.76-py3-none-manylinux_2_28_aarch64.whl",
            "upload_time_iso_8601": "2026-09-23T08:25:09.350623Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.76-py3-none-manylinux_2_28_x86_64.whl",
            "upload_time_iso_8601": "2026-09-23T08:25:16.724888Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.76-py3-none-musllinux_1_2_aarch64.whl",
            "upload_time_iso_8601": "2026-09-23T08:25:11.141877Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.76-py3-none-musllinux_1_2_x86_64.whl",
            "upload_time_iso_8601": "2026-09-23T08:25:18.638558Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.76-py3-none-win_amd64.whl",
            "upload_time_iso_8601": "2026-09-23T08:25:14.780148Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.76.tar.gz",
            "upload_time_iso_8601": "2026-09-23T01:24:12.485459Z",
            "yanked": False,
        },
    ],
    "0.2.77": [
        {
            "filename": "rumdl-0.2.77-py3-none-macosx_10_12_x86_64.whl",
            "upload_time_iso_8601": "2026-09-23T13:25:47.365791Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.77-py3-none-macosx_11_0_arm64.whl",
            "upload_time_iso_8601": "2026-09-23T13:25:41.335279Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.77-py3-none-manylinux_2_28_aarch64.whl",
            "upload_time_iso_8601": "2026-09-23T13:25:43.728000Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.77-py3-none-manylinux_2_28_x86_64.whl",
            "upload_time_iso_8601": "2026-09-23T13:25:50.740023Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.77-py3-none-musllinux_1_2_aarch64.whl",
            "upload_time_iso_8601": "2026-09-23T13:25:45.589954Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.77-py3-none-musllinux_1_2_x86_64.whl",
            "upload_time_iso_8601": "2026-09-23T13:25:52.284568Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.77-py3-none-win_amd64.whl",
            "upload_time_iso_8601": "2026-09-23T13:25:48.960844Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.77.tar.gz",
            "upload_time_iso_8601": "2026-09-26T14:54:23.375878Z",
            "yanked": False,
        },
    ],
    "0.2.78": [
        {
            "filename": "rumdl-0.2.78-py3-none-macosx_10_12_x86_64.whl",
            "upload_time_iso_8601": "2026-09-29T15:28:36.873067Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.78-py3-none-macosx_11_0_arm64.whl",
            "upload_time_iso_8601": "2026-09-29T15:28:29.599897Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.78-py3-none-manylinux_2_28_aarch64.whl",
            "upload_time_iso_8601": "2026-09-29T15:28:32.561418Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.78-py3-none-manylinux_2_28_x86_64.whl",
            "upload_time_iso_8601": "2026-09-29T15:28:41.760970Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.78-py3-none-musllinux_1_2_aarch64.whl",
            "upload_time_iso_8601": "2026-09-29T15:28:34.591934Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.78-py3-none-musllinux_1_2_x86_64.whl",
            "upload_time_iso_8601": "2026-09-29T15:28:44.238686Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.78-py3-none-win_amd64.whl",
            "upload_time_iso_8601": "2026-09-29T15:28:39.280167Z",
            "yanked": False,
        },
        {
            "filename": "rumdl-0.2.78.tar.gz",
            "upload_time_iso_8601": "2026-09-29T15:28:46.705837Z",
            "yanked": False,
        },
    ],
}
RUFF_FILES = {
    "0.16.8": [
        {
            "filename": "ruff-0.16.8-py3-none-linux_armv6l.whl",
            "upload_time_iso_8601": "2026-09-16T15:53:57.605047Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-macosx_10_12_x86_64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:01.140172Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-macosx_11_0_arm64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:03.998574Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:06.804373Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-manylinux_2_17_armv7l.manylinux2014_armv7l.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:09.552612Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-manylinux_2_17_i686.manylinux2014_i686.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:12.152853Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-manylinux_2_17_ppc64le.manylinux2014_ppc64le.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:15.489463Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-manylinux_2_17_s390x.manylinux2014_s390x.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:18.160442Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:20.743932Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-manylinux_2_31_riscv64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:23.497281Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-musllinux_1_2_aarch64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:26.185214Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-musllinux_1_2_armv7l.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:29.278735Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-musllinux_1_2_i686.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:32.036786Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-musllinux_1_2_x86_64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:34.838921Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-win32.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:37.470525Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-win_amd64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:40.488357Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8-py3-none-win_arm64.whl",
            "upload_time_iso_8601": "2026-09-16T15:54:43.332603Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.8.tar.gz",
            "upload_time_iso_8601": "2026-09-16T15:54:46.688031Z",
            "yanked": False,
        },
    ],
    "0.16.9": [
        {
            "filename": "ruff-0.16.9-py3-none-linux_armv6l.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:13.045587Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-macosx_10_12_x86_64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:16.049486Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-macosx_11_0_arm64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:17.957358Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:19.942251Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-manylinux_2_17_armv7l.manylinux2014_armv7l.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:21.872940Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-manylinux_2_17_i686.manylinux2014_i686.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:24.229986Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-manylinux_2_17_ppc64le.manylinux2014_ppc64le.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:26.307580Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-manylinux_2_17_s390x.manylinux2014_s390x.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:28.350957Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:30.624820Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-manylinux_2_31_riscv64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:32.439274Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-musllinux_1_2_aarch64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:34.581301Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-musllinux_1_2_armv7l.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:36.796345Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-musllinux_1_2_i686.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:38.857223Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-musllinux_1_2_x86_64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:41.042165Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-win32.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:43.025323Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-win_amd64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:44.944561Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9-py3-none-win_arm64.whl",
            "upload_time_iso_8601": "2026-09-24T20:37:46.882829Z",
            "yanked": False,
        },
        {
            "filename": "ruff-0.16.9.tar.gz",
            "upload_time_iso_8601": "2026-09-24T20:37:49.416437Z",
            "yanked": False,
        },
    ],
}

# `fpga-board-sim`'s .github/dependabot.yml, recorded 2026-09-30 at main (20e39a9).
FBS_DEPENDABOT = (
    'version: 2\nupdates:\n  - package-ecosystem: "github-actions"\n    directory: "/"\n'
    '    schedule:\n      interval: "weekly"\n  - package-ecosystem: "uv"\n    directory: "/"\n'
    '    schedule:\n      interval: "weekly"\n    groups:\n      python-deps:\n'
    '        patterns: ["*"]\n        update-types: ["minor", "patch"]\n'
)

# astral-sh/setup-uv's v10 releases, `published_at` as the API gave it on 2026-09-30.
SETUP_UV = [
    ("v10.2.0", "2026-09-21T13:15:15Z"),
    ("v10.1.0", "2026-09-10T19:20:03Z"),
    ("v10.0.1", "2026-08-14T08:55:32Z"),
    ("v10.0.0", "2026-08-12T12:58:19Z"),
]
# #436's ci.yml pin, before and after, recorded from its diff.
PIN_BEFORE = (
    "      - uses: astral-sh/setup-uv@20cfd1bf945f4377ade1205e4dbc17946fc9a30d  # v10.0.1\n"
)
PIN_AFTER = "      - uses: astral-sh/setup-uv@bec219d24cd3e171d82865faccec33120bb574f4  # v10.1.0\n"


# This repository's .github/dependabot.yml with its comments left out.
OWN_DEPENDABOT = (
    "version: 2\nupdates:\n  - package-ecosystem: github-actions\n    directory: /\n"
    "    schedule:\n      interval: monthly\n\n  - package-ecosystem: pre-commit\n"
    "    directory: /\n    schedule:\n      interval: monthly\n"
)

# Two hook repositories' tags and releases, recorded 2026-12-25. `mirrors-mypy` has
# never published a release, so its tags' own dates are the only ones there are.
RUFF_HOOK, MYPY_HOOK = "astral-sh/ruff-pre-commit", "pre-commit/mirrors-mypy"
RUFF_HOOK_TAGS = [
    ("v0.17.8", "2026-12-17T17:09:31Z"),
    ("v0.17.7", "2026-12-10T16:25:41Z"),
    ("v0.17.6", "2026-11-19T15:58:17Z"),
    ("v0.17.5", "2026-11-12T17:56:24Z"),
    ("v0.16.10", "2026-10-01T18:04:56Z"),
    ("v0.16.9", "2026-09-24T20:39:20Z"),
]
RUFF_HOOK_RELEASES = [
    ("v0.17.8", "2026-12-17T17:09:37Z"),
    ("v0.17.7", "2026-12-10T16:25:47Z"),
    ("v0.17.6", "2026-11-19T15:58:20Z"),
    ("v0.17.5", "2026-11-12T17:56:28Z"),
    ("v0.16.10", "2026-10-01T18:05:03Z"),
    ("v0.16.9", "2026-09-24T20:39:26Z"),
]
MYPY_HOOK_TAGS = [
    ("v2.5.0", "2026-12-16T19:00:38Z"),
    ("v2.4.1", "2026-10-29T15:19:11Z"),
    ("v2.4.0", "2026-10-02T14:49:04Z"),
    ("v2.3.1", "2026-08-15T08:50:33Z"),
]
# What each installs, trimmed: ruff's from `pyproject.toml`, mypy's from `setup.py`.
RUFF_HOOK_PYPROJECT = '[project]\nname = "ruff-pre-commit"\ndependencies = ["ruff=={}"]\n'
MYPY_HOOK_SETUP = "from setuptools import setup\nsetup(install_requires=['mypy=={}'])\n"
PYTHON_HOOK = "- id: x\n  entry: x\n  language: python\n"


def hook_config(ruff: str = "v0.16.9", mypy: str = "v2.3.1") -> str:
    """This repository's config, trimmed to what a bump can reach."""
    return (
        f"repos:\n  - repo: https://github.com/{RUFF_HOOK}\n    rev: {ruff}\n"
        "    hooks:\n      - id: ruff-check\n        args: [--fix]\n"
        f"  - repo: https://github.com/{MYPY_HOOK}\n    rev: {mypy}\n"
        "    hooks:\n      - id: mypy\n  - repo: local\n    hooks:\n      - id: unittest\n"
    )


def one_file(stamp: str) -> list[dict[str, Any]]:
    return [{"upload_time_iso_8601": stamp, "yanked": False}]


def uv_lock(**versions: str) -> str:
    blocks = [
        f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
        'source = { registry = "https://pypi.org/simple" }\n'
        for name, version in versions.items()
    ]
    return "version = 1\n\n" + "\n".join(blocks)


class World:
    """GitHub, PyPI and one repository's refs -- all in memory."""

    def __init__(self, created: str, author: str = "dependabot[bot]") -> None:
        self.pr = (created, author)
        self.files: dict[tuple[str, str], str] = {}
        self.releases: dict[str, list[tuple[str, str]]] = {}
        # Tags GitHub's release list flags as pre-releases, whatever their names say.
        self.flagged: set[str] = set()
        self.tags: dict[str, list[tuple[str, str]]] = {}
        # Repositories whose tags are listed and whose tag dates do not come back.
        self.undated: set[str] = set()
        # A hook repository's files: {(slug, path, rev): text}.
        self.hooks: dict[tuple[str, str, str], str] = {}
        # Files of a hook repository whose read fails, rather than finding nothing.
        self.unread: set[str] = set()
        self.pypi: dict[str, dict[str, list[dict[str, Any]]]] = {}

    def gh(self, args: list[str]) -> str | None:
        joined = " ".join(args)
        if "/pulls/" in joined:
            return None if self.pr[0] == "" else f"{self.pr[0]}\t{self.pr[1]}\n"
        for slug, tags in self.tags.items():
            if f"repos/{slug}/git/matching-refs/tags/" in joined:
                return "".join(f"refs/tags/{tag}\n" for tag, _ in tags)
        if "graphql" in args:
            slug = "/".join(a[2:] for a in args if a.startswith(("o=", "n=")))
            if slug in self.undated:
                return None
            asked = set(re.findall(r'"refs/tags/([^"]+)"', joined))
            return "".join(f"{tag}\t{at}\n" for tag, at in self.tags[slug] if tag in asked)
        for slug, rows in self.releases.items():
            if f"repos/{slug}/releases" in joined:
                return "".join(
                    f"{tag}\t{stamp}\t{'true' if tag in self.flagged else 'false'}\n"
                    for tag, stamp in rows
                )
        return None

    def hook_file(self, args: list[str]) -> tuple[int, str]:
        """`precommit._gh`: a file of a hook repository at a rev, or a 404."""
        slug, _, rest = args[1].removeprefix("repos/").partition("/contents/")
        path, _, rev = rest.partition("?ref=")
        if path in self.unread:
            return 1, ""
        text = self.hooks.get((slug, path, rev))
        return (1, '{"message":"Not Found"}') if text is None else (0, text)

    def git(self, args: list[str]) -> tuple[int, str]:
        if args[0] == "show":
            ref, _, path = args[1].partition(":")
            text = self.files.get((ref, path))
            return (0, text) if text is not None else (128, "")
        if args[0] == "ls-tree":
            ref, _, directory = args[-1].partition(":")
            names = sorted(
                path.rsplit("/", 1)[1]
                for (at, path) in self.files
                if at == ref and path.startswith(directory + "/")
            )
            return (0, "\n".join(names) + "\n") if names else (128, "")
        if args[0] == "diff":
            old, new = (
                {path: text for (at, path), text in self.files.items() if at == ref}
                for ref in args[-2:]
            )
            moved = sorted(p for p in old.keys() | new.keys() if old.get(p) != new.get(p))
            return 0, "".join(f"{path}\0" for path in moved)
        return 128, ""

    def json_url(self, url: str) -> Any:
        name = url.rstrip("/").split("/")[-2]
        if name not in self.pypi:
            raise currency.Unreadable(f"{url}: HTTP 404")
        return {"releases": self.pypi[name]}


class Harness(unittest.TestCase):
    def run_main(self, world: World, number: int = 443, *extra: str) -> tuple[int, str]:
        argv = [
            "currency.py", "--owner", "Machai-Kydoimos", "--name", "fpga-board-sim",
            "--number", str(number), "--ref", f"pr-{number}", "--base", "base",
            "--created-at", world.pr[0], *extra,
        ]  # fmt: skip
        out = io.StringIO()
        with (
            mock.patch("currency._gh", world.gh),
            mock.patch("changelog._gh", world.gh),
            mock.patch("currency._git", world.git),
            mock.patch("currency._json_url", world.json_url),
            mock.patch("precommit._gh", world.hook_file),
            mock.patch.object(sys, "argv", argv),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            try:
                code: int | str | None = main()
            except SystemExit as exc:
                code = exc.code
        return int(code or 0), out.getvalue()

    def pr_443(self, author: str = "dependabot[bot]") -> World:
        """ruff 0.16.8 -> 0.16.9 and rumdl 0.2.75 -> 0.2.76, opened 2026-09-28T13:10:04Z."""
        world = World("2026-09-28T13:10:04Z", author)
        world.files[("base", "uv.lock")] = uv_lock(ruff="0.16.8", rumdl="0.2.75")
        world.files[("pr-443", "uv.lock")] = uv_lock(ruff="0.16.9", rumdl="0.2.76")
        world.files[("base", ".github/dependabot.yml")] = FBS_DEPENDABOT
        world.pypi = {"rumdl": RUMDL_FILES, "ruff": RUFF_FILES}
        return world

    def pr_436(self) -> World:
        world = World("2026-09-14T13:07:45Z")
        world.files[("base", ".github/workflows/ci.yml")] = PIN_BEFORE
        world.files[("pr-436", ".github/workflows/ci.yml")] = PIN_AFTER
        world.files[("base", ".github/dependabot.yml")] = FBS_DEPENDABOT
        world.releases["astral-sh/setup-uv"] = SETUP_UV
        return world

    def pr_442(self) -> World:
        world = World("2026-09-28T13:07:43Z")
        world.files[("base", ".github/workflows/ci.yml")] = PIN_AFTER
        world.files[("pr-442", ".github/workflows/ci.yml")] = PIN_AFTER.replace(
            "bec219d24cd3e171d82865faccec33120bb574f4  # v10.1.0",
            "c18668ad3cf93ea998bef934396af7bb5c839dc7  # v10.2.0",
        )
        world.files[("base", ".github/dependabot.yml")] = FBS_DEPENDABOT
        world.releases["astral-sh/setup-uv"] = SETUP_UV
        return world

    def hook_pr(self, number: int, created: str, **revs: str) -> World:
        """One of this repository's own hook PRs, against the config it opened on."""
        world = World(created)
        world.files[("base", ".pre-commit-config.yaml")] = hook_config()
        world.files[(f"pr-{number}", ".pre-commit-config.yaml")] = hook_config(**revs)
        world.files[("base", ".github/dependabot.yml")] = OWN_DEPENDABOT
        world.tags = {RUFF_HOOK: RUFF_HOOK_TAGS, MYPY_HOOK: MYPY_HOOK_TAGS}
        world.releases = {RUFF_HOOK: RUFF_HOOK_RELEASES, MYPY_HOOK: []}
        for tag, _ in RUFF_HOOK_TAGS:
            world.hooks[(RUFF_HOOK, ".pre-commit-hooks.yaml", tag)] = PYTHON_HOOK
            world.hooks[(RUFF_HOOK, "pyproject.toml", tag)] = RUFF_HOOK_PYPROJECT.format(tag[1:])
        for tag, _ in MYPY_HOOK_TAGS:
            world.hooks[(MYPY_HOOK, ".pre-commit-hooks.yaml", tag)] = PYTHON_HOOK
            world.hooks[(MYPY_HOOK, "setup.py", tag)] = MYPY_HOOK_SETUP.format(tag[1:])
        world.pypi = {
            "ruff": {"0.17.8": one_file("2026-12-17T17:07:24Z")},
            "mypy": {"2.5.0": one_file("2026-12-16T15:54:11Z")},
        }
        return world

    def pr_206(self) -> World:
        """ruff-pre-commit v0.16.9 -> v0.17.6."""
        return self.hook_pr(206, "2026-12-01T01:11:18Z", ruff="v0.17.6")

    def pr_205(self) -> World:
        """mirrors-mypy v2.3.1 -> v2.4.1."""
        return self.hook_pr(205, "2026-12-01T01:11:15Z", mypy="v2.4.1")


class TestTheBotsDateIsTheLastFileListed(Harness):
    def test_rumdl_0_2_77_was_inside_the_window_on_443(self):
        """Its wheels landed 2026-09-23T13:25Z and its sdist, listed last,
        2026-09-26T14:54Z. By the first file the bot was behind; it was waiting,
        and it proposed 0.2.76."""
        code, out = self.run_main(self.pr_443())
        self.assertEqual(code, 1, out)
        line = next(ln for ln in out.splitlines() if ln.strip().startswith("0.2.77"))
        self.assertIn("2026-09-26T14:54:23Z", line)
        self.assertIn("inside the window when the PR opened: the bot was waiting", line)
        self.assertIn("its first file landed 2026-09-23T13:25:41Z", out)
        self.assertNotIn("passed it over", out)

    def test_it_is_the_last_listed_file_and_not_the_latest_upload(self):
        """rumdl 0.2.76's sdist is listed last and was uploaded first, at 01:24:12;
        its last wheel landed at 08:25:18. The bot reads the listed one. #438's
        moment, a PR taking rumdl 0.2.74 -> 0.2.75."""
        world = self.pr_443()
        world.pr = ("2026-09-21T13:11:46Z", "dependabot[bot]")
        world.files[("base", "uv.lock")] = uv_lock(ruff="0.16.9", rumdl="0.2.74")
        world.files[("pr-443", "uv.lock")] = uv_lock(ruff="0.16.9", rumdl="0.2.75")
        _, out = self.run_main(world)
        line = next(ln for ln in out.splitlines() if ln.strip().startswith("0.2.76"))
        self.assertIn("2026-09-23T01:24:12Z", line)
        self.assertNotIn("08:25:18", out)


class TestTheRowIsTheTables(Harness):
    def test_releases_after_the_pr_opened_offer_no_follow_up(self):
        """#436: v10.2.0 came a week after the PR opened. The 0.56.0 replay said
        merge as-is; the 0.57.0 replay said merge, then follow up."""
        code, out = self.run_main(self.pr_436(), 436)
        self.assertEqual(code, 1, out)
        self.assertIn("after the PR opened: this proposal predates it", out)
        self.assertIn('"A gap exists inside the cooldown window" -> no follow-up for it', out)
        # Neither row decides the merge, which sits above them in the table (#207),
        # and a bot run after the PR can weigh a release and still not deliver it:
        # fpga-board-sim's refresh jobs did, for #488 and #489 (#208).
        self.assertNotIn("merge as-is", out)
        self.assertNotIn("never weighed", out)

    def test_a_release_the_bot_passed_over_selects_the_follow_up_row(self):
        world = self.pr_443()
        world.pr = ("2026-10-09T00:00:00Z", "dependabot[bot]")
        code, out = self.run_main(world)
        self.assertEqual(code, 1, out)
        self.assertIn("outside the window when the PR opened: the bot passed it over", out)
        self.assertIn('"A gap exists, outside the cooldown" -> follow up, to 0.2.78', out)
        self.assertNotIn("merge as-is", out)

    def test_the_target_is_the_newest_release_the_bot_passed_over(self):
        """On 2026-10-01T00:00Z, 0.2.77 was over three days old and 0.2.78 was not."""
        world = self.pr_443()
        world.pr = ("2026-10-01T00:00:00Z", "dependabot[bot]")
        _, out = self.run_main(world)
        self.assertIn("follow up, to 0.2.77", out)

    def test_a_yanked_release_is_not_a_candidate(self):
        """The bot filters yanked versions before it looks at dates."""
        world = self.pr_443()
        world.pypi = {
            "ruff": RUFF_FILES,
            "rumdl": {
                v: [dict(f, yanked=(v == "0.2.78")) for f in files]
                for v, files in RUMDL_FILES.items()
            },
        }
        _, out = self.run_main(world)
        self.assertIn("rumdl 0.2.75 -> 0.2.76: 1 newer release(s)", out)
        self.assertIn("yanked, so not a candidate: 0.2.78", out)

    def test_nothing_newer_is_current(self):
        """#442 proposes v10.2.0, the newest release."""
        code, out = self.run_main(self.pr_442(), 442)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT: CURRENT", out)


class TestTheDefaultWindowIsNeverAssumed(Harness):
    def test_a_default_days_block_sets_the_window(self):
        """cli/cli sets `cooldown: default-days: 3` and nothing else (#13996)."""
        world = self.pr_443()
        world.files[("base", ".github/dependabot.yml")] = FBS_DEPENDABOT + (
            "    cooldown:\n      default-days: 7\n"
        )
        _, out = self.run_main(world)
        self.assertIn("window: `cooldown: default-days: 7`", out)
        self.assertIn("boundary 2026-09-21T13:10:04Z", out)

    def test_a_richer_cooldown_block_makes_the_labels_underivable(self):
        world = self.pr_443()
        world.files[("base", ".github/dependabot.yml")] = FBS_DEPENDABOT + (
            "    cooldown:\n      default-days: 7\n      semver-major-days: 30\n"
        )
        code, out = self.run_main(world)
        self.assertEqual(code, 1, out)
        self.assertIn("its `cooldown:` block sets more than `default-days`", out)
        self.assertIn("window underivable, so not placed", out)
        self.assertIn("underivable: a release above could not be placed", out)

    def test_the_config_is_read_at_the_base_and_not_the_prs_ref(self):
        """The PR's own tree cannot choose the window it is judged by."""
        world = self.pr_443()
        world.files[("pr-443", ".github/dependabot.yml")] = FBS_DEPENDABOT + (
            "    cooldown:\n      default-days: 30\n"
        )
        _, out = self.run_main(world)
        self.assertIn("Dependabot's default", out)

    def test_a_renovate_pr_is_not_given_dependabots_window(self):
        code, out = self.run_main(self.pr_443("renovate[bot]"))
        self.assertEqual(code, 1, out)
        self.assertIn("a Renovate PR, and its `minimumReleaseAge` is not computed here", out)
        self.assertNotIn("the bot was waiting", out)

    def test_an_ecosystem_the_config_does_not_list_is_underivable(self):
        world = self.pr_443()
        world.files[("base", ".github/dependabot.yml")] = FBS_DEPENDABOT.split(
            '  - package-ecosystem: "uv"'
        )[0]
        _, out = self.run_main(world)
        self.assertIn("no `updates` entry for uv or pip", out)


class TestAHookIsDatedByItsTag(Harness):
    """#195. A PR that moved only a hook printed `NOTHING MOVED` at exit 0, and named a
    hand step whose command returns no date. #193's audit improvised one, and on #205 and
    #206 the exit said *current* over a gap."""

    def test_206_has_a_gap_and_says_so(self) -> None:
        code, out = self.run_main(self.pr_206(), 206)
        self.assertEqual(code, 1, out)
        self.assertIn(f"{RUFF_HOOK} v0.16.9 -> v0.17.6: 2 newer release(s)", out)
        line = next(ln for ln in out.splitlines() if ln.strip().startswith("v0.17.7"))
        self.assertIn("2026-12-10T16:25:47Z", line, "the release's date, not the tag's :41")
        self.assertIn("after the PR opened: this proposal predates it", line)
        self.assertIn('"A gap exists inside the cooldown window" -> no follow-up for it', out)
        self.assertIn("RESULT: GAP -- 1 of 1 moved dependency", out)
        self.assertNotIn("NOTHING MOVED", out)
        self.assertNotIn(MYPY_HOOK, out, "a hook that did not move has no row")

    def test_205_is_dated_by_its_tag_where_there_is_no_release(self) -> None:
        code, out = self.run_main(self.pr_205(), 205)
        self.assertEqual(code, 1, out)
        self.assertIn(f"{MYPY_HOOK} v2.3.1 -> v2.4.1: 1 newer release(s)", out)
        line = next(ln for ln in out.splitlines() if ln.strip().startswith("v2.5.0"))
        self.assertIn("2026-12-16T19:00:38Z", line)

    def test_the_window_places_each_tag(self) -> None:
        """Opened three days after v0.17.7 and two after v0.17.8."""
        world = self.hook_pr(9, "2026-12-20T01:11:18Z", ruff="v0.17.6")
        _, out = self.run_main(world, 9)
        self.assertIn('"A gap exists, outside the cooldown" -> follow up, to v0.17.7', out)
        line = next(ln for ln in out.splitlines() if ln.strip().startswith("v0.17.8"))
        self.assertIn("inside the window when the PR opened", line)

    def test_the_newest_tag_is_current(self) -> None:
        world = self.hook_pr(9, "2026-12-24T01:11:18Z", ruff="v0.17.8")
        code, out = self.run_main(world, 9)
        self.assertEqual(code, 0, out)
        self.assertIn(f"{RUFF_HOOK} v0.16.9 -> v0.17.8: the latest", out)
        self.assertIn("RESULT: CURRENT", out)

    def test_versions_are_compared_as_numbers(self) -> None:
        """A tag list has no version order: a backport is tagged after a later line, and
        `v0.9.0` sorts after `v0.17.6` as text."""
        world = self.pr_206()
        world.tags[RUFF_HOOK] = [
            ("v0.16.11", "2026-12-24T00:00:00Z"),
            ("v0.9.0", "2026-12-23T00:00:00Z"),
            *RUFF_HOOK_TAGS,
        ]
        _, out = self.run_main(world, 206)
        self.assertIn("2 newer release(s)", out)
        self.assertNotIn("v0.16.11", out)
        self.assertNotIn("v0.9.0", out)

    def test_what_is_not_a_final_version_is_not_a_candidate(self) -> None:
        """By its name, or by GitHub's flag on a release whose name is a plain one."""
        world = self.pr_206()
        later = "2026-12-24T00:00:00Z"
        world.tags[RUFF_HOOK] = [
            ("v0.18.0rc1", later), ("nightly", later), ("v0.18.0", later), *RUFF_HOOK_TAGS,
        ]  # fmt: skip
        world.releases[RUFF_HOOK] = [("v0.18.0", later), *RUFF_HOOK_RELEASES]
        world.flagged = {"v0.18.0"}
        _, out = self.run_main(world, 206)
        self.assertIn("2 newer release(s)", out)
        self.assertNotIn("v0.18.0", out)
        self.assertNotIn("nightly", out)

    def test_a_frozen_pin_is_read_by_the_version_beside_it(self) -> None:
        """What `pre-commit autoupdate --freeze` writes: 101 of 280 public pins."""
        world = self.pr_206()
        old, new = "a" * 40, "b" * 40
        for ref, sha, tag in (("base", old, "v0.16.9"), ("pr-206", new, "v0.17.6")):
            world.files[(ref, ".pre-commit-config.yaml")] = hook_config(f"{sha}  # frozen: {tag}")
            for name in (".pre-commit-hooks.yaml", "pyproject.toml"):
                # Served at the SHA alone: what runs is the commit, not the comment.
                world.hooks[(RUFF_HOOK, name, sha)] = world.hooks.pop((RUFF_HOOK, name, tag))
        code, out = self.run_main(world, 206)
        self.assertEqual(code, 1, out)
        self.assertIn(f"{RUFF_HOOK} v0.16.9 -> v0.17.6: 2 newer release(s)", out)
        self.assertIn('"ruff 0.16.9 0.17.6"', out)

    def test_a_config_below_the_root_is_read(self) -> None:
        world = self.pr_206()
        for ref in ("base", "pr-206"):
            text = world.files.pop((ref, ".pre-commit-config.yaml"))
            world.files[(ref, "tools/.pre-commit-config.yaml")] = text
        _, out = self.run_main(world, 206)
        self.assertIn(f"{RUFF_HOOK} v0.16.9 -> v0.17.6: 2 newer release(s)", out)

    def test_a_tag_written_differently_is_listed_and_named(self) -> None:
        """The bot proposes only a tag shaped like the pin. `validate-pyproject` went
        from `0.26` to `v0.27`, the one case in 79 public hook repositories, and a pin
        on the old shape would otherwise read as the latest for good."""
        world = self.hook_pr(9, "2026-12-24T01:11:18Z", ruff="v0.17.8")
        world.tags[RUFF_HOOK] = [("0.18.0", "2026-12-18T00:00:00Z"), *RUFF_HOOK_TAGS]
        code, out = self.run_main(world, 9)
        self.assertEqual(code, 1, out)
        self.assertIn("0.18.0: not written the way the pin is", out)

    def test_a_moving_tag_beside_a_release_is_one_version(self) -> None:
        world = self.pr_206()
        world.tags[RUFF_HOOK] = [
            ("v1", "2026-12-18T00:00:00Z"), ("v1.0.0", "2026-12-18T00:00:00Z"), *RUFF_HOOK_TAGS,
        ]  # fmt: skip
        _, out = self.run_main(world, 206)
        self.assertIn("3 newer release(s)", out)
        self.assertNotIn("not written the way the pin is", out)

    def test_the_default_branch_pin_is_printed(self) -> None:
        world = self.pr_206()
        world.files[("origin/main", ".pre-commit-config.yaml")] = hook_config("v0.17.7")
        _, out = self.run_main(world, 206, "--default", "origin/main")
        self.assertIn("origin/main pins v0.17.7 now", out)


class TestAHookIsReadToTheToolItInstalls(Harness):
    """The second half of the question: the `rev:` names a tag, and what runs is the
    version the hook repository's own packaging pins at it."""

    def test_the_installed_versions_and_the_registrys_newest(self) -> None:
        _, out = self.run_main(self.pr_206(), 206)
        self.assertIn("installs ruff 0.16.9 -> 0.17.6, and 0.17.8 at v0.17.8", out)
        self.assertIn("PyPI's newest is 0.17.8", out)

    def test_the_changelog_ranges_name_the_tool(self) -> None:
        _, out = self.run_main(self.pr_206(), 206)
        self.assertIn(
            'changelog.py ranges, adopted and gap: "ruff 0.16.9 0.17.6" "ruff 0.17.6 0.17.8 --gap"',
            out,
        )

    def test_a_mirror_behind_its_tool_is_not_current(self) -> None:
        """The newest tag installs 0.17.8 and PyPI has a later one: nothing to bump to
        yet, and not the latest either."""
        world = self.hook_pr(9, "2026-12-24T01:11:18Z", ruff="v0.17.8")
        world.pypi["ruff"]["0.17.9"] = one_file("2026-12-23T00:00:00Z")
        code, out = self.run_main(world, 9)
        self.assertEqual(code, 1, out)
        self.assertIn("PyPI's newest is 0.17.9", out)
        self.assertIn("no tag installs 0.17.9 yet", out)
        self.assertNotIn("RESULT: CURRENT", out)

    def test_a_registry_that_does_not_answer_is_not_current(self) -> None:
        world = self.hook_pr(9, "2026-12-24T01:11:18Z", ruff="v0.17.8")
        del world.pypi["ruff"]
        code, out = self.run_main(world, 9)
        self.assertEqual(code, 1, out)
        self.assertIn("PyPI's newest was not read", out)

    def test_what_it_installs_that_did_not_come_back_is_not_current(self) -> None:
        """Read as a repository that pins nothing, it was its own tool and the latest."""
        world = self.hook_pr(9, "2026-12-24T01:11:18Z", ruff="v0.17.8")
        world.unread = {"pyproject.toml"}
        code, out = self.run_main(world, 9)
        self.assertEqual(code, 1, out)
        self.assertIn("installs: not read -- pyproject.toml of astral-sh/ruff-pre-commit", out)
        self.assertNotIn("changelog.py ranges", out)

    def test_a_tool_on_another_registry_is_the_boundary(self) -> None:
        """`mirrors-prettier` pins npm's prettier. A range over the mirror's own commits
        would say nothing about it and look like an answer."""
        world = self.pr_206()
        for key in [k for k in world.hooks if k[0] == RUFF_HOOK]:
            del world.hooks[key]
            if key[1] == ".pre-commit-hooks.yaml":
                world.hooks[key] = (
                    "- id: prettier\n  entry: prettier\n  language: node\n"
                    f'  additional_dependencies: ["prettier@{key[2][1:]}"]\n'
                )
        _, out = self.run_main(world, 206)
        self.assertIn("installs: no PyPI package named", out)
        self.assertIn("prettier 0.17.6, for node hooks, so it is not on PyPI", out)
        self.assertNotIn("changelog.py ranges", out)
        world.tags[RUFF_HOOK] = [t for t in RUFF_HOOK_TAGS if t[0] in ("v0.17.6", "v0.16.9")]
        code, out = self.run_main(world, 206)
        self.assertIn("v0.16.9 -> v0.17.6: the latest", out)
        self.assertEqual(code, 1, "the newest rev, over a registry nothing here read")

    def test_a_hook_the_pr_adds_has_no_version_before(self) -> None:
        world = self.pr_206()
        key = ("base", ".pre-commit-config.yaml")
        world.files[key] = world.files[key].replace(RUFF_HOOK, "o/another")
        _, out = self.run_main(world, 206)
        self.assertIn(f"{RUFF_HOOK} (new) -> v0.17.6", out)
        self.assertIn("installs ruff (new) -> 0.17.6", out)
        self.assertIn('changelog.py ranges, adopted and gap: "ruff 0.17.6 0.17.8 --gap"', out)

    def test_a_hook_that_is_its_own_tool_is_read_by_its_tags(self) -> None:
        """`isort` and `codespell` pin nothing: the repository is the tool."""
        world = self.pr_206()
        for key in [k for k in world.hooks if k[1] == "pyproject.toml"]:
            del world.hooks[key]
        _, out = self.run_main(world, 206)
        self.assertIn("installs: no PyPI package named", out)
        self.assertIn(f'"{RUFF_HOOK} v0.16.9 v0.17.6" "{RUFF_HOOK} v0.17.6 v0.17.8 --gap"', out)


class TestAHookThatCannotBeReadIsNotCurrent(Harness):
    def refused(self, world: World, number: int = 206) -> str:
        code, out = self.run_main(world, number)
        self.assertEqual(code, 1, out)
        self.assertNotIn("the latest\n", out)
        self.assertNotIn("NOTHING MOVED", out)
        return out

    def test_a_tag_list_that_failed(self) -> None:
        world = self.pr_206()
        del world.tags[RUFF_HOOK]
        self.assertIn(f"UNDERIVABLE -- the tags of {RUFF_HOOK}", self.refused(world))

    def test_tag_dates_that_failed(self) -> None:
        """The names come in one call and the dates in another."""
        world = self.pr_206()
        world.undated.add(RUFF_HOOK)
        self.assertIn(f"UNDERIVABLE -- the tags of {RUFF_HOOK}", self.refused(world))

    def test_a_release_list_that_failed(self) -> None:
        """Its dates would silently become the tags' own, and a flagged pre-release a
        candidate."""
        world = self.pr_206()
        del world.releases[RUFF_HOOK]
        self.assertIn(f"UNDERIVABLE -- gh api repos/{RUFF_HOOK}/releases", self.refused(world))

    def test_a_repository_that_is_not_on_github(self) -> None:
        world = self.pr_206()
        for ref in ("base", "pr-206"):
            key = (ref, ".pre-commit-config.yaml")
            world.files[key] = world.files[key].replace("https://github.com/", "https://x.invalid/")
        self.assertIn("UNDERIVABLE -- it is not a GitHub repository", self.refused(world))

    def test_a_pin_that_names_no_version(self) -> None:
        world = self.hook_pr(206, "2026-12-01T01:11:18Z", ruff="nightly")
        self.assertIn("claims 'nightly', which names no version", self.refused(world))

    def test_a_config_the_reader_refuses(self) -> None:
        world = self.pr_206()
        world.files[("pr-206", ".pre-commit-config.yaml")] = "repos: [{repo: a, rev: b}]\n"
        self.assertIn("UNDERIVABLE -- .pre-commit-config.yaml", self.refused(world))

    def test_a_config_that_changed_and_moved_no_rev(self) -> None:
        """Dependabot bumps a hook's `additional_dependencies` too."""
        world = self.pr_206()
        key = ("base", ".pre-commit-config.yaml")
        world.files[("pr-206", key[1])] = world.files[key].replace("[--fix]", "[--fix, --preview]")
        self.assertIn("no `rev:` moved", self.refused(world))

    def test_a_diff_that_failed_exits_2(self) -> None:
        world = self.pr_206()
        answer = world.git
        world.git = lambda args: (  # type: ignore[method-assign]
            (128, "") if args[0] == "diff" else answer(args)
        )
        code, _ = self.run_main(world, 206)
        self.assertEqual(code, 2)


class TestAnActionIsDatedByItsRelease(Harness):
    def test_a_moving_major_is_a_gap_only_above_its_major(self):
        """`nickg/setup-nvc@<sha>  # v1` picks up v1.x by itself."""
        world = World("2026-09-28T13:07:43Z")
        sha_a, sha_b = "a" * 40, "b" * 40
        world.files[("base", ".github/workflows/ci.yml")] = f"  - uses: o/nvc@{sha_a}  # v1\n"
        world.files[("pr-9", ".github/workflows/ci.yml")] = f"  - uses: o/nvc@{sha_b}  # v1\n"
        world.files[("base", ".github/dependabot.yml")] = FBS_DEPENDABOT
        world.releases["o/nvc"] = [
            ("v2.0.0", "2026-09-01T00:00:00Z"),
            ("v1.3.0", "2026-08-01T00:00:00Z"),
            ("v1.2.0", "2026-07-01T00:00:00Z"),
        ]
        _, out = self.run_main(world, 9)
        self.assertIn("o/nvc v1 -> v1: 1 newer release(s)", out)
        self.assertIn("v2.0.0", out)
        self.assertNotIn("v1.3.0", out)

    def test_a_subpath_action_is_its_repository(self):
        """`actions.md`: `github/codeql-action/init@...` is how that action is pinned."""
        found = currency.USES.match(
            "      - uses: github/codeql-action/init@" + "c" * 40 + "  # v4.31.0"
        )
        assert found is not None
        self.assertEqual(found.group("slug"), "github/codeql-action")
        self.assertEqual(
            currency.version_of((found.group("ref"), found.group("comment"))), "v4.31.0"
        )

    def test_a_failed_release_read_is_underivable(self):
        world = self.pr_436()
        del world.releases["astral-sh/setup-uv"]
        code, out = self.run_main(world, 436)
        self.assertEqual(code, 1, out)
        self.assertIn("UNDERIVABLE -- gh api repos/astral-sh/setup-uv/releases failed", out)

    def test_gh_is_read_by_its_status_not_its_stdout(self):
        """`gh` writes a 404's body to stdout, so a capture holds
        `{"message":"Not Found"}` and looks like an answer (#39's shape)."""
        failed = subprocess.CompletedProcess(["gh"], 1, stdout='{"message":"Not Found"}', stderr="")
        with mock.patch("currency.subprocess.run", return_value=failed):
            self.assertIsNone(currency._gh(["api", "repos/git/git/releases"]))

    def test_an_action_with_no_releases_is_underivable(self):
        world = self.pr_436()
        world.releases["astral-sh/setup-uv"] = []
        code, out = self.run_main(world, 436)
        self.assertEqual(code, 1, out)
        self.assertIn("UNDERIVABLE -- the action publishes no releases", out)


class TestTheDefaultBranchSaysWhatLanded(Harness):
    def test_the_default_branch_pin_is_printed(self):
        """#179: both #438 replays improvised `git show origin/main:uv.lock | grep`."""
        world = self.pr_443()
        world.files[("origin/main", "uv.lock")] = uv_lock(ruff="0.16.8", rumdl="0.2.78")
        _, out = self.run_main(world, 443, "--default", "origin/main")
        self.assertIn("origin/main pins 0.2.78 now", out)
        self.assertIn("origin/main pins 0.16.8 now", out)

    def test_an_actions_default_pin_is_printed(self):
        world = self.pr_436()
        world.files[("origin/main", ".github/workflows/ci.yml")] = PIN_AFTER
        _, out = self.run_main(world, 436, "--default", "origin/main")
        self.assertIn("origin/main pins v10.1.0 now", out)

    def test_without_default_nothing_is_claimed_about_it(self):
        _, out = self.run_main(self.pr_443())
        self.assertNotIn("pins", out)


class TestItSaysWhatToReadNext(Harness):
    def test_the_changelog_ranges_are_the_adopted_ones_and_the_gaps(self):
        _, out = self.run_main(self.pr_443())
        self.assertIn(
            'changelog.py ranges, adopted and gap: "ruff 0.16.8 0.16.9" '
            '"rumdl 0.2.75 0.2.76" "rumdl 0.2.76 0.2.78 --gap"',
            out,
        )

    def test_a_tool_the_lockfile_and_a_hook_both_move_is_read_once(self):
        """A multi-ecosystem group bumps ruff in `uv.lock` and in its hook together, and
        the loop fetches a changelog for every range printed."""
        world = self.pr_206()
        world.files[("base", "uv.lock")] = uv_lock(ruff="0.16.9")
        world.files[("pr-206", "uv.lock")] = uv_lock(ruff="0.17.6")
        world.pypi["ruff"] = {
            "0.16.9": one_file("2026-09-24T20:37:49Z"),
            "0.17.6": one_file("2026-11-19T15:56:27Z"),
            "0.17.8": one_file("2026-12-17T17:07:24Z"),
        }
        code, out = self.run_main(world, 206)
        self.assertIn(
            "changelog.py ranges, adopted and gap: "
            '"ruff 0.16.9 0.17.6" "ruff 0.17.6 0.17.8 --gap"\n',
            out,
        )
        self.assertIn("RESULT: GAP -- 2 of 2 moved dependencies trail the latest", out)
        self.assertEqual(code, 1)

    def test_the_row_is_conditional_on_what_outranks_it(self):
        """The #438 replay under 0.59.0's first cut quoted `gap inside the cooldown
        window` for rumdl and dropped it from the follow-up, over 37 fix-mode lines."""
        _, out = self.run_main(self.pr_443())
        self.assertIn(
            "row, unless the gap carries a Security entry or a fix-mode fix: "
            '"A gap exists inside the cooldown window"',
            out,
        )

    def test_the_rows_that_outrank_it_are_named(self):
        _, out = self.run_main(self.pr_443())
        self.assertIn("A `Security` entry or a fix-mode fix in a gap takes its own row", out)

    def test_a_pr_that_moves_nothing_says_what_it_looked_for(self) -> None:
        world = self.pr_206()
        world.files[("pr-206", ".pre-commit-config.yaml")] = hook_config()
        code, out = self.run_main(world, 206)
        self.assertEqual(code, 0, out)
        self.assertIn("NOTHING MOVED -- no uv.lock package, workflow pin or hook `rev:`", out)


class TestWhatCannotBeReadIsNotCurrent(Harness):
    def test_an_unreadable_pr_exits_2(self):
        world = self.pr_443()
        world.pr = ("", "")
        code, _ = self.run_main(world)
        self.assertEqual(code, 2)

    def test_a_handoff_from_another_moment_exits_2(self):
        """A stale phase0.env would label every release against the wrong opening."""
        world = self.pr_443()
        code, _ = self.run_main(world, 443, "--created-at", "2026-09-21T13:11:46Z")
        self.assertEqual(code, 2)

    def test_a_package_pypi_cannot_serve_is_underivable(self):
        world = self.pr_443()
        del world.pypi["rumdl"]
        code, out = self.run_main(world)
        self.assertEqual(code, 1, out)
        self.assertIn("rumdl 0.2.75 -> 0.2.76: UNDERIVABLE", out)

    def test_a_private_registry_is_not_read_as_pypi(self):
        world = self.pr_443()
        for ref in ("base", "pr-443"):
            world.files[(ref, "uv.lock")] = world.files[(ref, "uv.lock")].replace(
                "https://pypi.org/simple", "https://pypi.example.invalid/simple"
            )
        code, out = self.run_main(world)
        self.assertEqual(code, 1, out)
        self.assertIn("reads pypi.org's JSON API only", out)


if __name__ == "__main__":
    unittest.main()
