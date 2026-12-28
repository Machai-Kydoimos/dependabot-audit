"""The standing guard on what a GitHub job log says, and on uv's own advisory list.

`actions.py` learns which tool an action installs from the log of the step that ran it.
The hermetic suite fakes `gh` with trimmed logs, so it can only agree with what they
said on the day. Six facts are GitHub's to change:

- `gh api` hands a log over, colours and all. Since 2.97.0 that takes a flag, which the
  first run of this file on GitHub's own runner found, and an older `gh` rejects it;
- a step's block opens with `Run <uses>`, the pin included;
- `with:` under it lists the inputs as the runner resolved them, the manifest's names;
- the job's record lists a step without a `name:` under the same `Run <uses>`;
- the head of the log names the runner image;
- `created=*..<time>` cuts a workflow's runs at that time.

If one of them moves, the script says NOT OBSERVED about every bump, and nothing fails.

A log lasts 90 days, so no fixed run would do: these read the latest runs of this
repository's own CI. The advisories are uv's own, whose ranges do not change.

    RUN_NETWORK_TESTS=1 python3 -m unittest discover -s integration -v

Reading a log takes a token with `actions: read`, which `live.yml` grants.
"""

from __future__ import annotations

import datetime
import os
import pathlib
import shutil
import subprocess
import sys
import unittest
from typing import Any

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/dependabot-audit/scripts")
)

import actions
import runners

live = unittest.skipUnless(
    os.environ.get("RUN_NETWORK_TESTS") and shutil.which("gh"),
    "set RUN_NETWORK_TESTS=1, with gh on PATH; this reads GitHub's job logs",
)

REPO, CI = "Machai-Kydoimos/dependabot-audit", ".github/workflows/ci.yml"


@live
class TestWhatAJobsLogSays(unittest.TestCase):
    read: actions.Reader
    runs: list[dict[str, Any]]
    job: dict[str, Any]
    log: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.read = actions.Reader()
        now = datetime.datetime.now(datetime.UTC)
        cls.runs = cls.read.rows(actions.runs_until(REPO, CI, now)) or []
        cls.job = next(job for run in cls.runs for job in actions.ran(cls.read, REPO, run))
        cls.log = cls.read(actions.log_of(REPO, cls.job))[0] or ""

    def test_each_step_opens_with_its_pin_and_its_inputs(self):
        self.assertTrue(self.log, f"its log was not read: {self.read.failures() or 'gone'}")
        listed = [s.removeprefix("Run ") for s in self.job["steps"] if s.startswith("Run actions/")]
        self.assertTrue(listed, f"the job's record names no step by its pin: {self.job}")
        for uses in listed:
            with self.subTest(uses=uses):
                steps = actions.steps_in(self.log, uses)
                self.assertTrue(steps, "its log has no block that opens with that pin")
                action, _, ref = uses.partition("@")
                found = actions.manifest(action, ref, self.read)
                assert found is not None
                inputs = actions._table(runners.load(found[1]), "inputs")
                given = actions.ran_with(steps[0])
                self.assertTrue(given)
                self.assertLessEqual(given.keys(), inputs.keys())

    def test_the_runner_image_is_named(self):
        self.assertRegex(actions.image_of(self.log), r"^\S+ \d{8}\.")

    def test_the_runs_stop_at_the_moment_asked_for(self):
        self.assertGreater(len(self.runs), 1)
        moment = actions.when(self.runs[-1]["created_at"])
        found = actions.Reader().rows(actions.runs_until(REPO, CI, moment))
        assert found is not None
        self.assertEqual(found[0]["id"], self.runs[-1]["id"])


@live
class TestUvsOwnList(unittest.TestCase):
    """The first is in neither GitHub's global database nor OSV's PyPI records, on
    2026-12-28. If either has it now, that is no failure here."""

    def tool(self, old: str, new: str) -> str:
        done = subprocess.run(
            [sys.executable, actions.__file__, "--tool", "astral-sh/uv",
             "--from", old, "--to", new, "--ran", "2026-12-21T13:05:37Z"],
            capture_output=True, text=True, check=False, timeout=120,
        )  # fmt: skip
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        return " ".join(done.stdout.split())

    def test_the_bump_that_leaves_one_behind(self):
        """What `fpga-board-sim` #494 did."""
        out = self.tool("0.13.9", "0.13.12")
        self.assertRegex(out, r'GHSA-vjvj-3m3f-fgmm .* row: "fixed by this PR" -> not a Hold')
        self.assertIn("0 Hold", out)

    def test_the_bump_that_walks_into_one(self):
        out = self.tool("0.12.4", "0.12.12")
        self.assertRegex(out, r'GHSA-2cv4-cqwr-gwf7 .* row: "introduced by this PR" -> Hold')
        self.assertIn("1 Hold", out)


if __name__ == "__main__":
    unittest.main()
