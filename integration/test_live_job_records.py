"""The standing guard on how GitHub says that a job never ran.

`ci_state.py` voids a red check whose job no runner picked up, because nothing in it
ran. GitHub files such a job `CANCELLED`, which is also what it calls a job that ran
into its `timeout-minutes`, and a bump can cause that one. Three facts about GitHub
tell the two apart, and none of them can be checked offline:

- a check run's `detailsUrl` carries the id of the job behind it;
- that id reads the job's record on the REST endpoint;
- `runner_id` there is `0` or `null` for a job that never ran, and only for one.

If any of them moves, the script goes back to calling the row *attributable* without
a word, since a job it cannot read changes no label.

The two PRs are closed and have both kinds between them. When GitHub drops their
runs, this fails on the read rather than passing on nothing: pick two newer PRs.

    RUN_NETWORK_TESTS=1 python3 -m unittest discover -s integration -v
"""

from __future__ import annotations

import os
import pathlib
import sys
import unittest
from typing import Any

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/dependabot-audit/scripts")
)

import ci_state

live = unittest.skipUnless(
    os.environ.get("RUN_NETWORK_TESTS"),
    "set RUN_NETWORK_TESTS=1; this queries api.github.com",
)

REPO = ("Machai-Kydoimos", "fpga-board-sim")


@live
class TestTheTwoKindsOfCancelledAreToldApart(unittest.TestCase):
    def _cancelled(self, number: int) -> list[dict[str, Any]]:
        """The PR's cancelled checks, each with its job's own record beside it."""
        contexts = ci_state.rollup(*REPO, number)["contexts"]
        found = [c for c in contexts if c["result"] == "CANCELLED"]
        self.assertTrue(found, f"#{number} has no cancelled check any more; pick a newer PR")
        for ctx in found:
            self.assertTrue(ctx["job"], f"no job id in the details URL of {ctx['name']!r}")
            ctx["record"] = ci_state._gh_json([
                "api", f"repos/{'/'.join(REPO)}/actions/jobs/{ctx['job']}",
            ])  # fmt: skip
            self.assertIn("runner_id", ctx["record"], "the record no longer has the key")
        return found

    def test_no_runner_took_these(self) -> None:
        """#489: two macOS jobs GitHub could not find a runner for."""
        for ctx in self._cancelled(489):
            with self.subTest(check=ctx["name"]):
                self.assertTrue(ci_state.never_started(*REPO, ctx["job"]), ctx["record"])

    def test_these_ran_into_their_timeout(self) -> None:
        """#424, the control: the same result, on a runner."""
        for ctx in self._cancelled(424):
            with self.subTest(check=ctx["name"]):
                self.assertTrue(ctx["record"]["runner_id"])
                self.assertFalse(ci_state.never_started(*REPO, ctx["job"]), ctx["record"])


if __name__ == "__main__":
    unittest.main()
