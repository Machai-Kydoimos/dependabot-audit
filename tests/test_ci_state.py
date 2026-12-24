"""Regression tests for ci_state.py.

No network: `_gh` is the single seam every call goes through, so the fakes below
drive the real parsing, pagination and attribution logic and only the subprocess
is replaced.

Every case corresponds to a defect that shipped in `SKILL.md`'s Phase 6, or to a
failure the phase exists to detect. Three of the seven prose defects were here,
and all three were the same mistake — asking a real endpoint the wrong question
and getting a well-formed answer back, which is precisely what a test can pin and
a careful reading cannot.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import sys
import unittest
from typing import Any, ClassVar
from unittest import mock

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/dependabot-audit/scripts")
)

import ci_state
from ci_state import cli, main

HEAD = "h" * 40
PARENT = "p" * 40
BASE = "b" * 40
# The base branch's tip, which is not $BASE_SHA: the merge base is where the
# PR branched, this is where the branch it merges into has got to since.
BASE_TIP = "t" * 40


# After `page`'s default `base_committed`, so the ordinary context began *after*
# the base branch last moved and the staleness comparison stays quiet. A test
# about a moved base moves the base, not this.
STARTED = "2026-08-01T01:00:00Z"


def job_url(job: str) -> str:
    """An Actions check run's details URL, which is where its job id is."""
    return f"https://github.com/o/r/actions/runs/1/job/{job}"


def check_run(
    name: str,
    conclusion: str | None,
    *,
    required: bool = False,
    started: str | None = STARTED,
    url: str | None = None,
) -> dict[str, Any]:
    return {
        "name": name,
        "conclusion": conclusion,
        "isRequired": required,
        "startedAt": started,
        "detailsUrl": url,
    }


def status_context(
    context: str, state: str, *, required: bool = False, started: str | None = STARTED
) -> dict[str, Any]:
    return {"context": context, "state": state, "isRequired": required, "createdAt": started}


def page(
    nodes: list[dict[str, Any]],
    *,
    total: int | None = None,
    next_cursor: str | None = None,
    merge_state: str = "CLEAN",
    review: str = "APPROVED",
    rollup_state: str = "SUCCESS",
    oid: str = HEAD,
    committed: str = "2026-08-01T00:00:00Z",
    base_ref: str = "main",
    base_oid: str | None = BASE_TIP,
    base_committed: str | None = "2026-07-01T00:00:00Z",
    is_draft: bool | None = False,
    merged: bool | None = False,
) -> dict[str, Any]:
    """One GraphQL response. `total` defaults to the node count (nothing truncated).

    `base_committed` defaults to a month *before* the contexts start, which is the
    ordinary case: the base branch has not moved since CI ran. A test asking about
    a moved base pushes it past the start times, and `None` on either base field
    is the shape a repository with an unreadable base ref returns.
    """
    target: dict[str, Any] | None = None
    if base_oid is not None or base_committed is not None:
        target = {"oid": base_oid, "committedDate": base_committed}
    return {
        "data": {
            "repository": {
                "pullRequest": {
                    "mergeable": "MERGEABLE",
                    "mergeStateStatus": merge_state,
                    "isDraft": is_draft,
                    "merged": merged,
                    "reviewDecision": review,
                    "baseRef": {"name": base_ref, "target": target},
                    "commits": {
                        "nodes": [
                            {
                                "commit": {
                                    "oid": oid,
                                    "committedDate": committed,
                                    "statusCheckRollup": {
                                        "state": rollup_state,
                                        "contexts": {
                                            "totalCount": total
                                            if total is not None
                                            else len(nodes),
                                            "pageInfo": {
                                                "hasNextPage": next_cursor is not None,
                                                "endCursor": next_cursor,
                                            },
                                            "nodes": nodes,
                                        },
                                    },
                                }
                            }
                        ]
                    },
                }
            }
        }
    }


class CiStateHarness(unittest.TestCase):
    def _fake_gh(
        self,
        pages: list[dict[str, Any]],
        runs: dict[str, list[tuple[str, ...]]] | None = None,
        statuses: dict[str, list[tuple[str, ...]]] | None = None,
        dates: dict[str, str] | None = None,
        date_fails: bool = False,
        shaped: bool = True,
        jobs: dict[str, dict[str, Any]] | None = None,
    ) -> tuple[Any, list[str]]:
        """A `_gh` that dispatches on the call shape, plus the call log.

        `dates` serves the commit-timestamp read behind the attribution
        interval; `date_fails` makes that one call exit 2 the way a real `gh`
        failure does, which must weaken the row rather than end the phase.

        A `runs` row is `(name, result)`, or `(name, result, job)` where the test
        is about the job behind it. `jobs` serves those records, and a job that is
        not in it answers 404, as a third-party check's or an aged-out one's does.
        """
        runs = runs or {}
        statuses = statuses or {}
        dates = dates or {}
        jobs = jobs or {}
        calls: list[str] = []
        remaining: list[dict[str, Any]] = []

        def fake(args: list[str]) -> str:
            from ci_state import fail

            joined = " ".join(args)
            calls.append(joined)
            if "graphql" in joined:
                # Pagination needs a distinct response per call, so pop — but a
                # test may drive `main()` more than once (text and --json), and
                # re-issuing the same query has to return the same thing rather
                # than running the harness out of pages.
                return json.dumps(remaining.pop(0) if len(remaining) > 1 else remaining[0])
            for sha, rows in runs.items():
                if f"/commits/{sha}/check-runs" in joined:
                    # `shaped` mirrors the real `--jq has("conclusion")`: the
                    # projection reports whether the key was in the payload, so a
                    # null result and an absent key stop being the same row.
                    return "\n".join(
                        json.dumps(
                            {
                                "name": n,
                                "result": c,
                                "shaped": shaped,
                                "url": job_url(job[0]) if job else None,
                            }
                        )
                        for n, c, *job in rows
                    )
            if "/actions/jobs/" in joined:
                record = jobs.get(joined.split("/actions/jobs/")[1].split()[0])
                return json.dumps(record) if record else fail("`gh api` failed: HTTP 404")
            for sha, rows in statuses.items():
                if f"/commits/{sha}/status" in joined:
                    return "\n".join(
                        json.dumps({"name": n, "result": s, "shaped": shaped}) for n, s in rows
                    )
            if "committer.date" in joined:
                if date_fails:
                    fail("`gh api` failed: HTTP 404")
                return next((d for sha, d in dates.items() if f"/commits/{sha}" in joined), "")
            return ""

        def reset() -> None:
            remaining[:] = list(pages)

        reset()
        fake.reset = reset  # type: ignore[attr-defined]
        return fake, calls

    def _run(
        self, fake: Any, argv: list[str] | None = None, entry_point: Any = None
    ) -> tuple[Any, str, str]:
        if hasattr(fake, "reset"):
            fake.reset()
        args = argv if argv is not None else ["--parent", PARENT]
        full = [
            "ci_state.py", "--owner", "o", "--name", "r", "--number", "1",
            "--head-sha", HEAD, *args,
        ]  # fmt: skip
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch("ci_state._gh", fake),
            mock.patch.object(sys, "argv", full),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            try:
                code: int | str | None = (entry_point or main)()
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def _json(self, fake: Any, argv: list[str] | None = None) -> dict[str, Any]:
        args = [*(argv if argv is not None else ["--parent", PARENT]), "--json"]
        _, out, _ = self._run(fake, args)
        loaded: dict[str, Any] = json.loads(out)
        return loaded


class TestTheRequiredSetComesFromTheApi(CiStateHarness):
    """Phase 6 once shipped one repo's check names in a runnable snippet.

    Reused against a repo whose checks are named anything else, the match yields
    nothing for every context — indistinguishable from "no required checks
    configured". The phase then verifies nothing while the report says CI was
    checked. Counting rows does not catch it, because the count agrees with the
    wrong list.
    """

    def test_only_the_contexts_github_marks_required_are_required(self):
        fake, _ = self._fake_gh([
            page([
                check_run("Test (Python 3.11)", "SUCCESS", required=True),
                check_run("Lint & type-check", "SUCCESS", required=True),
                check_run("coverage/coveralls", "SUCCESS"),
                check_run("optional-fuzz", "FAILURE"),
            ])
        ])  # fmt: skip
        report = self._json(fake)
        self.assertEqual([c["name"] for c in report["required"]],
                         ["Test (Python 3.11)", "Lint & type-check"])  # fmt: skip
        self.assertEqual(report["required_red"], [], "a non-required red must not gate merge")

    def test_a_name_with_spaces_and_an_ampersand_survives_whole(self):
        """`awk '{print $1}'` turns `Lint & type-check` into `Lint`."""
        fake, _ = self._fake_gh([page([check_run("Lint & type-check", "FAILURE", required=True)])])
        report = self._json(fake)
        self.assertEqual(report["required_red"][0]["name"], "Lint & type-check")

    def test_the_base_query_never_reaches_for_gh_run_list(self):
        """`gh run list --json name` returns the *workflow* name, one row reading
        `CI`, while the contexts here are job names like `test (ubuntu-latest)`.
        Matching one against the other is empty for every matrix job, and an empty
        result reads as "no run at the base" — so the obvious query fails in
        exactly the direction this comparison exists to correct."""
        fake, calls = self._fake_gh(
            [page([check_run("test (ubuntu-latest)", "FAILURE", required=True)])],
            runs={PARENT: [("test (ubuntu-latest)", "FAILURE")]},
        )
        self._run(fake)
        self.assertTrue(calls, "no calls were made")
        for call in calls:
            self.assertNotIn("run list", call)
        self.assertTrue(any("/check-runs" in c for c in calls), "must read check-runs by name")


class TestTruncationIsUnderivableRatherThanEmpty(CiStateHarness):
    """`contexts(first:100)` is a page. A required check at 101 is simply absent.

    Same shape as the hand-joined required list `isRequired` replaced, one level
    up: the missing contexts read as passing, and no count catches it because
    there is no authored list to count against.
    """

    def test_a_truncated_list_is_not_reported_as_complete(self):
        nodes = [check_run(f"job-{i}", "SUCCESS") for i in range(100)]
        # hasNextPage true but no cursor: it cannot be followed, and must not be
        # passed off as the whole list either.
        truncated = page(nodes, total=150)
        truncated["data"]["repository"]["pullRequest"]["commits"]["nodes"][0]["commit"][
            "statusCheckRollup"
        ]["contexts"]["pageInfo"] = {"hasNextPage": True, "endCursor": None}
        fake, _ = self._fake_gh([truncated])
        code, out, _ = self._run(fake)
        self.assertIn("TRUNCATED", out)
        self.assertIn("UNDERIVABLE", out)
        self.assertEqual(code, 0, "truncation is not itself a red check")

    def test_pagination_is_followed_to_exhaustion(self):
        first = [check_run(f"job-{i}", "SUCCESS") for i in range(100)]
        second = [check_run(f"job-{i}", "SUCCESS") for i in range(100, 150)]
        fake, calls = self._fake_gh([
            page(first, total=150, next_cursor="CUR"),
            page(second, total=150),
        ])  # fmt: skip
        report = self._json(fake)
        self.assertEqual(len(report["contexts"]), 150)
        self.assertTrue(report["complete"])
        self.assertEqual(sum("graphql" in c for c in calls), 2, "the second page was not fetched")
        self.assertTrue(any("cursor=CUR" in c for c in calls), "the cursor was not passed")


class TestARedCheckIsAttributedBeforeItCarriesAVerdict(CiStateHarness):
    """Observed on `BIRSAx2/mdcat` #6, replayed again for this script.

    `test (ubuntu-latest)` red beside two green siblings reads exactly like a
    bump breaking one platform. It was a rustdoc intra-doc-link error under
    `#[deny(warnings)]`, failing identically on the base. A Hold driven by that
    row is correct only by accident and unfalsifiable in the report: every cell
    true, the causal claim never established.

    It is also the direction that costs least to be wrong in, so it draws the
    least scrutiny — a false Hold looks conservative.
    """

    RED: ClassVar[list[dict[str, Any]]] = [
        check_run("test (ubuntu-latest)", "FAILURE", required=True)
    ]

    def test_red_at_the_parent_too_is_pre_existing(self):
        fake, _ = self._fake_gh(
            [page(self.RED, rollup_state="FAILURE")],
            runs={PARENT: [("test (ubuntu-latest)", "failure")]},
        )
        code, out, _ = self._run(fake)
        report_label = "pre-existing"
        self.assertIn(report_label.upper(), out)
        self.assertIn("must not produce a", out)
        self.assertEqual(code, 1, "a red required check is still a finding to report")

    def test_green_at_the_parent_is_attributable(self):
        fake, _ = self._fake_gh(
            [page(self.RED, rollup_state="FAILURE")],
            runs={PARENT: [("test (ubuntu-latest)", "success")]},
        )
        _, out, _ = self._run(fake)
        self.assertIn("ATTRIBUTABLE", out)
        self.assertNotIn("PRE-EXISTING", out)

    def test_a_parent_with_no_runs_falls_back_to_base_and_says_it_is_weaker(self):
        """This repo's own PR #26: `pr-26^` is an intermediate commit of the
        branch and carries zero check runs, so the parent has nothing to compare
        against while the merge base, being on the default branch, does.

        The fallback answers a *different* question — red at `$BASE_SHA` means red
        before this **branch**, so everything below the bump is inside the claim.
        Reaching for it is legitimate; passing it off as the parent's answer is
        the failure."""
        fake, _ = self._fake_gh(
            [page(self.RED, rollup_state="FAILURE")],
            runs={BASE: [("test (ubuntu-latest)", "failure")]},
        )
        report = self._json(fake, ["--parent", PARENT, "--base-sha", BASE])
        attr = report["red"][0]["attribution"]
        self.assertEqual(attr["label"], "pre-existing")
        self.assertTrue(attr["weakened"], "the weaker basis must be marked as such")
        self.assertIn("branch", attr["basis"])
        _, out, _ = self._run(fake, ["--parent", PARENT, "--base-sha", BASE])
        self.assertIn("weakened basis", out, "the report must say the claim is weaker")

    def test_a_check_absent_at_the_parent_is_underivable_not_attributable(self):
        """Names drift between branches: `mdcat`'s `main` reports `test` and
        `test-windows` where the PR reports `test (ubuntu-latest)`. A name match
        against a distant commit finds nothing and reads as "never ran", which
        would hand the red row back to the bump by default."""
        fake, _ = self._fake_gh(
            [page(self.RED, rollup_state="FAILURE")],
            runs={PARENT: [("test", "success"), ("test-windows", "success")]},
        )
        report = self._json(fake)
        self.assertEqual(report["red"][0]["attribution"]["label"], "underivable")

    def test_the_whole_name_list_at_the_comparison_point_is_printed(self):
        """Comparing one name is how drift reads as absence; show them all."""
        fake, _ = self._fake_gh(
            [page(self.RED, rollup_state="FAILURE")],
            runs={PARENT: [("test", "success"), ("test-windows", "success")]},
        )
        _, out, _ = self._run(fake)
        self.assertIn("test-windows", out)
        self.assertIn("drift", out)

    def test_a_red_status_context_is_attributed_from_the_status_list(self):
        """CheckRun and StatusContext live in separate lists at a commit, so
        reading only `check-runs` answers correctly about half the possible reds."""
        fake, _ = self._fake_gh(
            [page([status_context("ci/circleci", "FAILURE", required=True)],
                  rollup_state="FAILURE")],
            statuses={PARENT: [("ci/circleci", "failure")]},
        )  # fmt: skip
        report = self._json(fake)
        self.assertEqual(report["red"][0]["kind"], "StatusContext")
        self.assertEqual(report["red"][0]["attribution"]["label"], "pre-existing")


class TestAJobNoRunnerPickedUpIsNotEvidence(CiStateHarness):
    """A job that never ran is filed `CANCELLED`, and so is one that timed out.

    On 2026-12-21 both open bot PRs on `fpga-board-sim`, #494 and #495, carried a
    macOS job that GitHub gave up on: *"not acquired by Runner of type hosted even
    after multiple attempts"*. The same job was green at the parent, so the row read
    ATTRIBUTABLE and sent the reader to the failing step's log at both commits. There
    was no step and no log. On a required check, Phase 7's table Holds on that label.

    #424 is the control: six jobs there read `CANCELLED` because they ran into their
    `timeout-minutes`, which a bump can cause.
    """

    # The jobs' own records, cut to the fields that could tell the two apart.
    # `steps` cannot: it is empty on all three.
    NEVER: ClassVar[dict[str, dict[str, Any]]] = {
        "0, fpga-board-sim #494": {
            "id": 156795402219, "conclusion": "cancelled",
            "runner_id": 0, "runner_name": "", "steps": [],
        },
        "null, astral-sh/ruff": {
            "id": 159575701883, "conclusion": "cancelled",
            "runner_id": None, "runner_name": None, "steps": [],
        },
    }  # fmt: skip
    TIMED_OUT: ClassVar[dict[str, Any]] = {
        "id": 101754600524, "conclusion": "cancelled",
        "runner_id": 1000013143, "runner_name": "GitHub Actions 1000013143", "steps": [],
    }  # fmt: skip

    def _cancelled(self, record: dict[str, Any] | None, **kw: Any) -> tuple[Any, list[str]]:
        """A red check on the PR whose job is `record`, green at the parent."""
        return self._fake_gh(
            [page([check_run("macos", "CANCELLED", required=True, url=job_url("9"))])],
            runs=kw.pop("runs", {PARENT: [("macos", "success")]}),
            jobs={"9": record} if record else {},
            **kw,
        )

    def _label(self, fake: Any, argv: list[str] | None = None) -> str:
        label: str = self._json(fake, argv)["red"][0]["attribution"]["label"]
        return label

    def test_a_job_that_never_ran_is_not_blamed_on_the_bump(self):
        """Both shapes, because the PRs it was found on carry only the first: `0` on
        `fpga-board-sim`, `null` on `astral-sh/ruff` and `python/mypy`."""
        for shape, record in self.NEVER.items():
            with self.subTest(shape=shape):
                fake, _ = self._cancelled(record)
                self.assertEqual(self._label(fake), "underivable")
                _, out, _ = self._run(fake)
                self.assertNotIn("ATTRIBUTABLE", out)

    def test_the_row_says_what_to_do_instead_of_reading_a_log(self):
        fake, _ = self._cancelled(self.NEVER["0, fpga-board-sim #494"])
        _, out, _ = self._run(fake)
        flat = " ".join(out.split())
        self.assertIn("no runner ever picked this job up", flat)
        self.assertIn("Re-run the job", flat)
        self.assertNotIn("Read the failing step's log", flat, "there is no log to read")

    def test_it_is_still_a_finding_where_the_check_is_required(self):
        """Not evidence about the bump, and still what stops the merge."""
        fake, _ = self._cancelled(self.NEVER["0, fpga-board-sim #494"])
        code, out, _ = self._run(fake)
        self.assertEqual(code, 1)
        self.assertIn("1 required check(s) failing", out)

    def test_a_timeout_stays_attributable(self):
        """The control. Same result, same empty `steps`, and it did run."""
        fake, _ = self._cancelled(self.TIMED_OUT)
        self.assertEqual(self._label(fake), "attributable")

    def test_an_unread_job_leaves_the_label_alone(self):
        """Neither a failed read nor a payload without the key says "no runner"."""
        keyless = {k: v for k, v in self.TIMED_OUT.items() if k != "runner_id"}
        for why, record in {"404": None, "no runner_id key": keyless}.items():
            with self.subTest(why=why):
                fake, _ = self._cancelled(record)
                self.assertEqual(self._label(fake), "attributable")
                code, _, _ = self._run(fake)
                self.assertEqual(code, 1, "a job that could not be read is not exit 2")

    def _red_at_the_base_too(self, sha: str, record: dict[str, Any]) -> Any:
        """The PR's own job ran and failed; the comparison commit's is `record`."""
        fake, _ = self._fake_gh(
            [page([check_run("macos", "FAILURE", required=True, url=job_url("9"))])],
            runs={sha: [("macos", "cancelled", "8")]},
            jobs={"9": {**self.TIMED_OUT, "conclusion": "failure"}, "8": record},
        )
        return fake

    def test_a_base_job_that_never_ran_does_not_excuse_the_bump(self):
        """The other direction, and the unsafe one: PRE-EXISTING says the bump must
        not be Held for this. Five of `fpga-board-sim`'s last 21 bot PRs branched
        from a commit with a red job no runner had picked up."""
        for sha, argv in ((PARENT, ["--parent", PARENT]), (BASE, ["--base-sha", BASE])):
            for shape, record in self.NEVER.items():
                with self.subTest(at=sha[0], shape=shape):
                    fake = self._red_at_the_base_too(sha, record)
                    self.assertEqual(self._label(fake, argv), "underivable")
                    _, out, _ = self._run(fake, argv)
                    self.assertNotIn("PRE-EXISTING", out)
                    self.assertIn("no runner picked that job up", " ".join(out.split()))

    def test_a_base_job_that_ran_still_does(self):
        """The control: red at the parent, on a runner, is what pre-existing means."""
        fake = self._red_at_the_base_too(PARENT, self.TIMED_OUT)
        self.assertEqual(self._label(fake), "pre-existing")

    def test_only_a_job_is_asked_about(self):
        """CodeQL's check run is not an Actions job, so its URL names none."""
        url = "https://github.com/o/r/runs/156795323490"
        fake, calls = self._fake_gh(
            [page([check_run("CodeQL", "FAILURE", url=url)])],
            runs={PARENT: [("CodeQL", "success")]},
        )
        _, out, _ = self._run(fake)
        self.assertIn("ATTRIBUTABLE", out)
        self.assertFalse([c for c in calls if "/actions/jobs/" in c])

    def test_both_reads_ask_for_the_url_the_job_id_comes_from(self):
        """The fakes supply it whatever the query says, so the query is pinned."""
        self.assertIn("detailsUrl", ci_state.ROLLUP_QUERY)
        fake, calls = self._cancelled(self.TIMED_OUT)
        self._run(fake)
        reads = [c for c in calls if "/check-runs" in c]
        self.assertTrue(reads)
        self.assertTrue(all("url: .details_url" in c for c in reads), reads)


class TestAnAttributableRowSaysWhatItRestsOn(CiStateHarness):
    """`ATTRIBUTABLE` is the only label that produces a Hold, and said least.

    `PRE-EXISTING` ships with a caveat and `underivable` gets a paragraph;
    attribution was a bare assertion. Observed on `fpga-board-sim` #332,
    `actions/checkout` 7.0.0 -> 7.0.1:

        RED  Board-data drift  FAILURE  [CheckRun]
             ATTRIBUTABLE — green at 3a5b0b4ed (pr-<N>^)

    Every cell true. The causal reading it invites is false. That job re-syncs
    generated board sources from *other people's repositories* through the API
    and requires a zero diff; the cause was an upstream ref moving, fixed in that
    repo's own #335 and #336. `actions/checkout` 7.0.1 is "skip running unsafe pr
    check if input is default", "trim only ascii whitespace for branch" and
    "escape values passed to `--unset`" — none of which changes what
    `litex-boards` serves.

    **The comparison could not have settled it.** `pr-332^` is from
    2026-07-23T20:07:40Z and the head from 2026-07-27T13:09:25Z — **3d 17h**, on
    a check whose inputs live upstream. `PRE-EXISTING` survives that gap: if the
    check was already red the bump is exonerated regardless of what else moved.
    `ATTRIBUTABLE` does not — green-then-red across 3d 17h is consistent with the
    bump, with an upstream change, with a runner image roll, or with a flake, and
    the comparison distinguishes none of them. That asymmetry is the defect: the
    two labels are not equally strong evidence and were presented as though they
    were.

    No Hold fired only because `Board-data drift` is not required. Had the repo
    marked it so, this would have Held a security backport released across six
    majors inside 34 minutes, on an upstream board-data change. The guard was the
    audited repo's branch-protection configuration, not anything in the procedure.
    """

    RED: ClassVar[list[dict[str, Any]]] = [check_run("Board-data drift", "FAILURE", required=True)]

    def _attributable(
        self, *, head: str = "2026-07-27T13:09:25Z", parent: str | None = None
    ) -> Any:
        return self._fake_gh(
            [page(self.RED, rollup_state="FAILURE", committed=head)],
            runs={PARENT: [("Board-data drift", "success")]},
            dates={PARENT: parent} if parent is not None else {PARENT: "2026-07-23T20:07:40Z"},
        )[0]

    def test_the_interval_the_comparison_spans_is_printed(self):
        """Minutes apart on a one-commit bot PR is a strong claim; most of a week
        is not. The reader cannot discount what they are not shown."""
        _, out, _ = self._run(self._attributable())
        self.assertIn("ATTRIBUTABLE", out)
        self.assertIn("3d 17h", out, "the row must say how far apart the two commits are")

    def test_the_attributable_row_carries_a_hedge(self):
        """As the other two labels do. This is the one that can carry a Hold."""
        _, out, _ = self._run(self._attributable())
        self.assertIn("CONSISTENT WITH", out)
        self.assertIn("log at both commits", out)

    def test_a_pre_existing_row_is_not_hedged_the_same_way(self):
        """It survives a wide interval by construction: if the check was already
        red, the bump is exonerated whatever else moved in between. Hedging both
        identically would train the reader to discount the row that matters."""
        fake, _ = self._fake_gh(
            [page(self.RED, rollup_state="FAILURE")],
            runs={PARENT: [("Board-data drift", "failure")]},
            dates={PARENT: "2026-07-23T20:07:40Z"},
        )
        _, out, _ = self._run(fake)
        self.assertIn("PRE-EXISTING", out)
        self.assertNotIn("CONSISTENT WITH", out)

    def test_an_underivable_interval_says_so_rather_than_reading_as_minutes(self):
        """Phase 0's third state, one artifact along. A missing interval must not
        be indistinguishable from a tight one — that is the whole complaint about
        the unhedged row, reproduced in the hedge."""
        _, out, _ = self._run(self._attributable(parent=""))
        self.assertIn("ATTRIBUTABLE", out)
        self.assertIn("interval underivable", out.lower())
        self.assertIn("CONSISTENT WITH", out, "the hedge does not depend on the interval")

    def test_a_failed_date_read_does_not_end_the_phase(self):
        """The interval is a hedge on a claim, not the claim. A read that cannot
        be made weakens the row; it must not turn Phase 6 into an exit 2."""
        fake, _ = self._fake_gh(
            [page(self.RED, rollup_state="FAILURE")],
            runs={PARENT: [("Board-data drift", "success")]},
            date_fails=True,
        )
        code, out, _ = self._run(fake)
        self.assertEqual(code, 1, "a red required check is a finding, not a failure to run")
        self.assertIn("ATTRIBUTABLE", out)


class TestMergeStateIsReadAsThreeStates(CiStateHarness):
    """`isRequired` only sees contexts that *reported*.

    A required check that never ran is absent from the list entirely — the
    failure the hand-written join existed to catch. `mergeStateStatus` closes it,
    because an unsatisfied required check yields `BLOCKED` and never `CLEAN`.
    """

    def test_a_green_rollup_with_blocked_is_still_a_finding(self):
        """Verified on a real PR: 39 contexts, 3 required, every one SUCCESS,
        rollup SUCCESS — and mergeStateStatus BLOCKED with reviewDecision
        REVIEW_REQUIRED. A procedure that stops at the required contexts reports
        all-green and recommends a merge GitHub will refuse."""
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)],
                 merge_state="BLOCKED", review="REVIEW_REQUIRED")
        ])  # fmt: skip
        code, out, _ = self._run(fake)
        self.assertEqual(code, 1)
        self.assertIn("REVIEW_REQUIRED", out)

    def test_unstable_is_mergeable(self):
        """Every *required* check green and something non-required unsettled."""
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True),
                  check_run("flaky", "FAILURE")], merge_state="UNSTABLE")
        ])  # fmt: skip
        code, _, _ = self._run(fake)
        self.assertEqual(code, 0, "UNSTABLE means nothing *required* is unsatisfied")

    def test_unknown_is_not_nothing_blocks(self):
        """It is what a merged PR returns, and what an open one returns before
        GitHub has computed it. Not established, not clear.

        Both halves matter, and the second was added after this test passed a
        live run that was wrong. `UNKNOWN` is deliberately in neither `BLOCKING`
        nor `MERGEABLE`, so a first cut at "have I heard of this value?" asked
        `not in CLASSIFIED` and reported every merged PR as an **unrecognised**
        value — "the classification is out of date; please report it" — on the
        single most routine replay there is. This test did not notice, because
        the unrecognised branch's text also contains "not established". Pinning
        the shared phrase was pinning nothing.
        """
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)], merge_state="UNKNOWN")
        ])  # fmt: skip
        report = self._json(fake)
        self.assertTrue(report["merge_state_underivable"])
        self.assertFalse(
            report["merge_state_unrecognised"],
            "UNKNOWN is a value this script reads, not one it has never heard of",
        )
        _, out, _ = self._run(fake)
        flat = " ".join(out.split())
        self.assertIn("mergeStateStatus is UNKNOWN: computed lazily", flat)
        self.assertNotIn("please report it", flat, "UNKNOWN is not a bug report")

    def test_zero_required_with_blocked_is_underivable_not_unenforced(self):
        fake, _ = self._fake_gh([page([check_run("test", "SUCCESS")], merge_state="BLOCKED")])
        _, out, _ = self._run(fake)
        self.assertIn("UNDERIVABLE", out)
        self.assertNotIn("enforces\n     nothing", out)

    def test_zero_required_with_nothing_blocking_is_a_real_finding(self):
        fake, _ = self._fake_gh([page([check_run("test", "SUCCESS")])])
        code, out, _ = self._run(fake)
        self.assertEqual(code, 0)
        self.assertIn("enforces", out)

    def test_zero_required_with_an_unknown_merge_state_claims_nothing(self):
        """Found by replaying this repo's own #26, not by reasoning about it.

        The script printed both of these, four lines apart:

            !! mergeStateStatus is UNKNOWN ... *not established*, not 'nothing blocks'
            -- zero required contexts, and nothing blocks: this repo enforces nothing

        The second asserts the very thing the first says was never established.
        `blocked` is False both when the merge state is genuinely clear and when
        it is UNKNOWN, so the zero-required branch read a two-state answer off a
        three-state field — the exact collapse the whole discipline exists to
        prevent, reproduced inside the script written to enforce it.

        "This repo enforces nothing" is a strong claim about a repository. It
        needs the merge state to have been *read*, not merely to be un-blocking.
        """
        fake, _ = self._fake_gh([page([check_run("test", "SUCCESS")], merge_state="UNKNOWN")])
        _, out, _ = self._run(fake)
        self.assertNotIn(
            "enforces",
            out,
            "an unestablished merge state cannot support 'this repo enforces nothing'",
        )
        self.assertIn("UNDERIVABLE", out)


class TestBehindIsNotAClearMerge(CiStateHarness):
    """`BEHIND` was in neither set, and "neither" fell through to *mergeable*.

    Found by auditing #118 rather than by reasoning about it. `BLOCKING` was an
    allowlist of three over a **closed** eight-value enum, so every value the
    author had not thought of read as "nothing blocks". Measured on the shape
    that produced it — zero required contexts, `mergeStateStatus: BEHIND`:

        -- zero required contexts, and nothing blocks: this repo enforces
           nothing, which changes what a green run is worth.
        RESULT: CLEAN — 0 required check(s) failing, merge state BEHIND

    Both claims are false, and the second borrows GitHub's own word for a state
    this PR is not in. GitHub returns `BEHIND` only where the base **requires**
    branches to be up to date, so it is evidence the repo enforces something.

    This is also the ordinary state of the second PR in a queue: land one bot PR
    and every sibling goes `BEHIND`, which is the situation #118 was filed from.
    """

    def test_behind_blocks_the_merge(self):
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)], merge_state="BEHIND")
        ])  # fmt: skip
        report = self._json(fake)
        self.assertTrue(report["blocked"], "GitHub will refuse this merge")
        code, out, _ = self._run(fake)
        self.assertEqual(code, 1, "a merge GitHub refuses is a finding, not a clean run")
        self.assertNotIn("RESULT: CLEAN", out)

    def test_behind_says_the_update_invalidates_the_audit(self):
        """The remedy moves the head, which is what makes this different from
        every other blocking state: pressing the button GitHub offers replaces
        the commit all of Phases 1-5 describe.

        Matched against the **collapsed** output. The render wraps at column ~72,
        so every phrase worth pinning straddles a newline and a literal `assertIn`
        silently pins whichever fragment happens to sit on one line — this test
        passed a mutation that deleted the claim, because `MOVES THE` survived on
        the line above it.
        """
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)], merge_state="BEHIND")
        ])  # fmt: skip
        _, out, _ = self._run(fake)
        flat = " ".join(out.split())
        self.assertIn("Updating the branch MOVES THE HEAD", flat)
        self.assertIn("every row of this audit describes the commit before it", flat)
        self.assertIn("run cleanup.py, then the audit again from Phase 0", flat)
        self.assertIn("sibling", flat, "the ordinary cause is landing another bot PR")

    def test_zero_required_and_behind_is_not_nothing_enforced(self):
        """The exact pair of sentences the audit in #118 produced by hand."""
        fake, _ = self._fake_gh([page([check_run("t", "SUCCESS")], merge_state="BEHIND")])
        _, out, _ = self._run(fake)
        flat = " ".join(out.split())
        self.assertNotIn(
            "this repo enforces nothing",
            flat,
            "a base that requires up-to-date branches enforces something",
        )
        self.assertIn("NOT 'nothing enforced'", flat)


class TestTheMergeStateEnumIsClassifiedExhaustively(CiStateHarness):
    """The negative control, and the reason the fix is not one more name in a set.

    An allowlist over a closed enum answers "is it blocking?" with "is it one of
    the three I listed?", and every other value — including one GitHub adds next
    year — reads as clear. Classifying exhaustively makes *unrecognised* its own
    answer, so the failure mode of being out of date is silence about the state
    rather than a false claim about it. `integration/test_live_merge_state.py`
    is what notices the enum growing; these are what notice the handling.
    """

    def test_the_two_sets_are_disjoint(self):
        self.assertEqual(ci_state.BLOCKING & ci_state.MERGEABLE, frozenset())

    def test_classified_is_exactly_the_union(self):
        self.assertEqual(ci_state.CLASSIFIED, ci_state.BLOCKING | ci_state.MERGEABLE)

    def test_known_covers_the_unestablished_value_too(self):
        """`CLASSIFIED` answers "does this block?"; `KNOWN` answers "have I heard
        of this?". They are different questions and UNKNOWN answers them
        differently — which is exactly what collapsing them got wrong."""
        self.assertNotIn("UNKNOWN", ci_state.CLASSIFIED)
        self.assertIn("UNKNOWN", ci_state.KNOWN)
        self.assertEqual(ci_state.KNOWN, ci_state.CLASSIFIED | ci_state.UNESTABLISHED)

    def test_every_enum_value_is_classified_or_deliberately_not(self):
        """The enum as introspected on 2026-09-16, written out so that a value
        arriving in it has to be put somewhere by hand. UNKNOWN is deliberately
        in neither set: "not established" is a third answer, not a third set."""
        enum = {
            "BEHIND", "BLOCKED", "CLEAN", "DIRTY",
            "DRAFT", "HAS_HOOKS", "UNKNOWN", "UNSTABLE",
        }  # fmt: skip
        self.assertEqual(enum - ci_state.CLASSIFIED, {"UNKNOWN"})

    def test_an_unrecognised_value_is_underivable_not_clear(self):
        """The load-bearing one. A checker that only ever sees values it knows
        reports green forever, so this feeds it one it cannot know."""
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)], merge_state="MERGE_QUEUED")
        ])  # fmt: skip
        report = self._json(fake)
        self.assertTrue(report["merge_state_unrecognised"])
        self.assertTrue(
            report["merge_state_underivable"],
            "a value this script cannot read is not a value it may call clear",
        )
        _, out, _ = self._run(fake)
        flat = " ".join(out.split())
        self.assertIn("MERGE_QUEUED", flat, "name it, so the report is actionable")
        self.assertIn("please report it", flat, "this one *is* a bug report")
        self.assertNotIn(
            "computed lazily",
            flat,
            "an unheard-of value is not GitHub saying 'not yet'; the two "
            "diagnoses are different and must not share a branch",
        )
        self.assertNotIn("RESULT: CLEAN", flat)

    def test_a_recognised_mergeable_value_stays_quiet(self):
        """The other half of the control: a guard that fires on everything is
        the same as one that fires on nothing."""
        for state in sorted(ci_state.MERGEABLE):
            with self.subTest(state=state):
                fake, _ = self._fake_gh([
                    page([check_run("test", "SUCCESS", required=True)], merge_state=state)
                ])  # fmt: skip
                report = self._json(fake)
                self.assertFalse(report["merge_state_unrecognised"])
                self.assertFalse(report["blocked"])
                code, out, _ = self._run(fake)
                self.assertEqual(code, 0)
                self.assertIn("RESULT: CLEAN", out)


class TestTheBaseComparisonAssertsItsOwnPrecondition(CiStateHarness):
    """#118 Part C, at the site where a lost key buys the *unsafe* answer.

    `--jq '{name, result: .conclusion}'` emits `result: null` both when a check is
    genuinely pending and when `conclusion` is **gone from the payload**, and the
    two are opposite facts. Collapsed, every row at the comparison point reads
    PENDING, which is not in `FAILING`, so `attribute()` labels every red check
    **attributable** — a Hold on the bump manufactured from a field nobody read,
    with no failing call anywhere and exit 0 throughout.

    `attribute()`'s own docstring names that direction: *"a false Hold is the
    direction that costs least to be wrong in and therefore draws the least
    scrutiny — it looks conservative, so nobody goes back to check."*

    The projection now carries `has("conclusion")`, and a row without the key is
    **dropped** rather than defaulted, so the row falls to `underivable` — the
    honest answer and the safe direction.
    """

    def _red_with_base(self, *, shaped: bool) -> tuple[Any, list[str]]:
        return self._fake_gh(
            [page([check_run("test", "FAILURE", required=True)])],
            runs={PARENT: [("test", "SUCCESS")]},
            shaped=shaped,
        )

    def test_a_shaped_payload_still_attributes(self):
        """The control. Green at the parent, red at the head, key present — this
        must stay `attributable`, or the guard has eaten the feature."""
        fake, _ = self._red_with_base(shaped=True)
        _, out, _ = self._run(fake)
        self.assertIn("ATTRIBUTABLE", out)

    def test_an_unshaped_payload_does_not_manufacture_a_hold(self):
        """The load-bearing one, and it fails in the *safe* direction: not
        `attributable`, because nothing was read that could support it."""
        fake, _ = self._red_with_base(shaped=False)
        _, out, _ = self._run(fake)
        self.assertNotIn("ATTRIBUTABLE", out)
        self.assertIn("UNDERIVABLE", out.upper())

    def test_the_unshaped_payload_is_recorded(self):
        fake, _ = self._red_with_base(shaped=False)
        report = self._json(fake)
        self.assertTrue(report["base_results_unshaped"])

    def test_a_shaped_payload_is_not_flagged(self):
        fake, _ = self._red_with_base(shaped=True)
        report = self._json(fake)
        self.assertFalse(report["base_results_unshaped"])

    def test_no_runs_at_all_is_not_an_unshaped_payload(self):
        """Empty is a real answer — a commit that predates the workflow — and a
        guard that cannot tell it from a changed payload fires on every PR whose
        parent never ran, which retires the signal."""
        fake, _ = self._fake_gh(
            [page([check_run("test", "FAILURE", required=True)])],
            runs={PARENT: []},
        )
        report = self._json(fake)
        self.assertFalse(
            report["base_results_unshaped"],
            "no rows is not the same fact as rows that carry no result key",
        )


class TestDriftIsNotDerivableAfterTheMerge(CiStateHarness):
    """`base_drift` fired on **every** merged-PR replay, and could not not (#122).

    Once a PR merges, the base tip *is* its own merge commit, dated at merge time
    and so necessarily after its own checks started. The comparison has one
    possible outcome. Measured on `fpga-board-sim` #437, whose 33 contexts all
    came out stale against `88ec4c267` — #437's own merge commit, at the same
    instant the PR merged:

        !! THE BASE MOVED UNDER THESE RESULTS — main moved to 88ec4c267 ...
           [33 context names]
           Simulate the merge and re-gate before a red row carries a Hold

    The row is not wrong, it is void: the action names a decision already made.
    And replaying merged PRs is most of the live exercise this plugin gets, so
    the loudest signal in the phase was firing on most runs — which is how a
    reader learns to skip it, aimed at the row added to catch a real Hold on
    this plugin's own #99.
    """

    def _merged(self, **kw):
        started = "2026-08-02T00:00:00Z"
        return self._fake_gh([
            page([check_run("test", "SUCCESS", required=True, started=started)],
                 base_committed="2026-08-03T00:00:00Z", **kw)
        ])  # fmt: skip

    def test_a_merged_pr_reports_drift_as_not_applicable(self):
        fake, _ = self._merged(merged=True)
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "merged")

    def test_the_void_warning_is_gone(self):
        """The whole point: not merely requalified, but no longer shouting."""
        fake, _ = self._merged(merged=True)
        _, out, _ = self._run(fake)
        flat = " ".join(out.split())
        self.assertNotIn("THE BASE MOVED UNDER THESE RESULTS", flat)
        self.assertIn("base staleness N/A", flat)

    def test_an_open_pr_still_gets_the_warning(self):
        """The other half of the control. A guard that fires on everything and a
        guard that fires on nothing are the same guard — and #99, the case this
        signal was built for, is an *open* PR whose base moved."""
        fake, _ = self._merged(merged=False)
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "yes")
        _, out, _ = self._run(fake)
        self.assertIn("THE BASE MOVED UNDER THESE RESULTS", " ".join(out.split()))

    def test_an_absent_merged_field_does_not_assert_still_open(self):
        """`merged` is `Boolean!`, so this should be unreachable — which is what
        was said about `isRequired` being present, in #118."""
        fake, _ = self._merged(merged=None)
        report = self._json(fake)
        self.assertIsNone(report["merged"])
        self.assertEqual(
            report["base_drift"]["state"], "yes",
            "an unread field must not silently buy the quiet path",
        )  # fmt: skip


class TestDraftIsReadFromTheFieldThatIsNotDeprecated(CiStateHarness):
    """`mergeStateStatus: DRAFT` is deprecated, and the query now reads both.

    Found by `integration/test_live_merge_state.py` on its first live run, which
    is the whole argument for that file: introspection reports the deprecation
    *before* the value disappears, where a functional test cannot notice until it
    already has. GitHub's own text —

        DRAFT state will be removed from this enum and `isDraft` should be used
        instead. Use PullRequest.isDraft instead. Removal on 2021-01-01 UTC.

    — carries an announced removal five years past, which is why this is a
    warning window and not an emergency. When the enum value does go, a draft PR
    stops being reported as blocked by the half that reads it, and the failure is
    the silent kind: a draft reads as mergeable.
    """

    def test_a_draft_is_blocked_by_the_enum_value(self):
        """While the deprecated value still answers, it still counts."""
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)],
                 merge_state="DRAFT", is_draft=True)
        ])  # fmt: skip
        code, _, _ = self._run(fake)
        self.assertEqual(code, 1)

    def test_a_draft_is_blocked_once_the_enum_value_is_gone(self):
        """The regression this exists for: `isDraft` true and the enum saying
        something else, which is exactly what removal will look like."""
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)],
                 merge_state="CLEAN", is_draft=True)
        ])  # fmt: skip
        report = self._json(fake)
        self.assertTrue(report["blocked"], "a draft PR cannot be merged")
        code, out, _ = self._run(fake)
        self.assertEqual(code, 1)
        self.assertNotIn("RESULT: CLEAN", out)

    def test_a_non_draft_is_unaffected(self):
        """A guard that fires on everything is the same as one that fires on
        nothing, and every ordinary bump PR goes through this path."""
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)],
                 merge_state="CLEAN", is_draft=False)
        ])  # fmt: skip
        code, out, _ = self._run(fake)
        self.assertEqual(code, 0)
        self.assertIn("RESULT: CLEAN", out)

    def test_a_missing_isdraft_does_not_assert_not_a_draft(self):
        """`bool(None)` is False, and "not a draft" is not something an absent
        field established. The schema says `Boolean!` so this should be
        unreachable — which is the same thing that was said about `isRequired`
        being present, in #118."""
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)],
                 merge_state="CLEAN", is_draft=None)
        ])  # fmt: skip
        report = self._json(fake)
        self.assertIsNone(report["is_draft"], "absent must survive as absent")


class TestTheResultLineNeverOutrunsWhatWasRead(CiStateHarness):
    """ "CLEAN" is GitHub's word for one specific `mergeStateStatus`, and the line
    prints the real one beside it. Saying `RESULT: CLEAN ... merge state UNKNOWN`
    asserts at the bottom of the report the thing a warning four lines up says
    was never established — the #26 complaint, moved to the summary line.

    The exit code deliberately does not move with the wording: a merged PR
    returns UNKNOWN, replaying one is routine, and exiting 1 on every replay is
    how a signal stops being read.
    """

    def test_an_unestablished_merge_state_is_not_reported_clean(self):
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)], merge_state="UNKNOWN")
        ])  # fmt: skip
        code, out, _ = self._run(fake)
        self.assertEqual(code, 0, "a merged-PR replay must not start exiting 1")
        self.assertNotIn("RESULT: CLEAN", out)
        self.assertIn("NEVER ESTABLISHED", out)

    def test_a_read_and_clear_merge_state_still_reports_clean(self):
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True)], merge_state="CLEAN")
        ])  # fmt: skip
        code, out, _ = self._run(fake)
        self.assertEqual(code, 0)
        self.assertIn("RESULT: CLEAN", out)


class TestNeutralResultsAreNotFailures(CiStateHarness):
    """Normal on diffs that do not touch the scanned surface.

    Two ways to get this wrong and they are not the same. Counting NEUTRAL as
    **failing** turns a clean bump into a Hold. Counting it as **unsettled**
    reports a settled check as still pending — quieter, and it still puts a row
    in front of the reader that says something untrue. The first mutation check
    of this case only caught the first, which is how the second got asserted.
    """

    def _neutral(self):
        fake, _ = self._fake_gh([
            page([check_run("CodeQL", "NEUTRAL", required=True),
                  check_run("secret-scan", "SKIPPED", required=True)])
        ])  # fmt: skip
        return fake

    def test_a_skipped_security_scan_is_not_red(self):
        code, _, _ = self._run(self._neutral())
        self.assertEqual(code, 0)
        self.assertEqual(self._json(self._neutral())["red"], [])

    def test_a_skipped_security_scan_is_not_unsettled_either(self):
        """NEUTRAL and SKIPPED are conclusions. The check finished."""
        report = self._json(self._neutral())
        self.assertEqual(
            [c["name"] for c in report["unsettled"]],
            [],
            "a concluded check reported as pending is a row that says something untrue",
        )
        _, out, _ = self._run(self._neutral())
        self.assertNotIn("not settled", out)


class TestAnExpectedStatusIsNotAPass(CiStateHarness):
    """`EXPECTED` is a StatusState: a status nothing has reported yet (#135).

    From 0.14.0 to 0.45.0 it sat in `PASSING` with no reason given, where `gh`
    itself buckets it pending. Read as a pass, a required status that never
    reported printed `OK` beside the green ones and stayed out of the not-settled
    line — the one row that tells a reader something is still outstanding.

    No measurement has yet seen GitHub return it in a rollup: an unreported
    requirement under a ruleset gets no row at all. So this pins the reading, not
    a reproduction, and the fixture is the shape GitHub would have to send.
    """

    def _expected(self):
        fake, _ = self._fake_gh([
            page([check_run("test", "SUCCESS", required=True),
                  status_context("docs/readthedocs.org:proj", "EXPECTED", required=True)])
        ])  # fmt: skip
        return fake

    def test_an_expected_status_is_not_settled(self):
        report = self._json(self._expected())
        self.assertEqual(
            [c["name"] for c in report["unsettled"]],
            ["docs/readthedocs.org:proj"],
            "a status nothing has reported is outstanding, not concluded",
        )
        _, out, _ = self._run(self._expected())
        self.assertIn("1 context(s) not settled: docs/readthedocs.org:proj", out)

    def test_an_expected_required_status_does_not_print_ok(self):
        _, out, _ = self._run(self._expected())
        self.assertNotIn("OK  required  docs/readthedocs.org:proj", out)
        self.assertIn("OK  required  test  SUCCESS", out, "the control row must still pass")

    def test_an_expected_status_is_not_red_either(self):
        """Not a pass, and not a failure: nothing has run that could fail."""
        report = self._json(self._expected())
        self.assertEqual(report["red"], [])
        self.assertEqual(report["required_red"], [])


class TestTheRollupBelongsToTheCommitUnderAudit(CiStateHarness):
    def test_a_rollup_for_another_commit_is_flagged(self):
        """Bots rebase. A rollup for the new head, read into a report whose other
        rows describe the old one, silently asserts they agree."""
        fake, _ = self._fake_gh([page([check_run("test", "SUCCESS", required=True)], oid="z" * 40)])
        _, out, _ = self._run(fake)
        self.assertIn("DIFFERENT COMMIT", out)
        self.assertIn(
            "run cleanup.py, then the audit again from Phase 0",
            " ".join(out.split()),
            "the row that finds the head moved has to say what to do about it (#216)",
        )


class TestFailureIsNotAFinding(CiStateHarness):
    """Exit 1 means CI carries a finding. A crash exits 1 too unless guarded, so
    without the boundary an unparseable response reports as a red required check."""

    def test_a_failed_gh_call_exits_2(self):
        def fake(args: list[str]) -> str:
            from ci_state import fail

            fail("`gh api` failed: HTTP 403")

        code, out, err = self._run(fake)
        self.assertEqual(code, 2)
        self.assertNotIn("RESULT", out)
        self.assertIn("403", err)

    def test_unparseable_json_exits_2(self):
        def broken(args: list[str]) -> str:
            return "not json at all"

        code, _, err = self._run(broken)
        self.assertEqual(code, 2)
        self.assertIn("unparseable", err)

    def test_an_unforeseen_exception_exits_2_not_1(self):
        def boom(args: list[str]) -> str:
            raise RuntimeError("boom")

        code, out, err = self._run(boom, entry_point=cli)
        self.assertEqual(code, 2)
        self.assertIn("RuntimeError", err)
        self.assertNotIn("RESULT", out)

    def test_the_guard_does_not_swallow_a_real_finding(self):
        """SystemExit re-raises first, or exit 1 and exit 2 both become 2."""
        fake, _ = self._fake_gh([
            page([check_run("test", "FAILURE", required=True)], rollup_state="FAILURE")
        ])  # fmt: skip
        code, out, _ = self._run(fake, ["--parent", PARENT], entry_point=cli)
        self.assertEqual(code, 1)
        self.assertIn("RESULT: NEEDS REVIEW", out)

    def test_a_missing_pull_request_exits_2(self):
        fake, _ = self._fake_gh([{"data": {"repository": {"pullRequest": None}}}])
        code, _, err = self._run(fake)
        self.assertEqual(code, 2)
        self.assertIn("not readable", err)


class TestNoCallIsMadeForAnAnswerNothingReads(CiStateHarness):
    """Four of five API calls on a green PR were fetched and never read.

    Measured with an instrumented `gh` on `PATH` against an all-green rollup:
    five calls out of the script, one of them consulted. The other four were
    `conclusions_at()` at the parent and at the base — `check-runs` (paginated)
    plus `status`, twice — issued before `analyse()` had computed
    `report["red"]`.

    Every consumer of those two dicts is gated on red: `attribute()` runs only
    in `for ctx in report["red"]`, and `parent_names` renders only under
    `if report["red"] and report["parent_names"]`. With nothing red, nothing
    reads either.

    `base` is redundant a second way, independent of the first: `attribute()`
    reads it only in the `if not parent` branch, so a red PR whose parent has
    runs never consults it either.

    The script already applied this guard one rung lower — "Only worth two calls
    when there is a red row for them to qualify", on `committed_at`, which is one
    unpaginated call each. The more expensive pair was never covered.

    Phase 7 requires CI rows to be re-derived on every report, *because* they are
    cheap. That is the argument this count has to keep true.
    """

    GREEN: ClassVar = [check_run("test", "SUCCESS", required=True)]
    RED: ClassVar = [check_run("test", "FAILURE", required=True)]

    def _calls_for(self, nodes, **kw):
        fake, calls = self._fake_gh([page(nodes)], **kw)
        self._run(fake, ["--parent", PARENT, "--base-sha", BASE])
        return calls

    def test_a_green_pr_asks_github_once(self):
        calls = self._calls_for(self.GREEN)
        extra = [c for c in calls if "graphql" not in c]
        self.assertEqual(
            extra,
            [],
            f"nothing is red, so no attribution row exists to qualify; these "
            f"{len(extra)} call(s) are fetched and never read: {extra}",
        )

    def test_a_red_pr_with_a_live_parent_never_reaches_for_the_base(self):
        calls = self._calls_for(self.RED, runs={PARENT: [("test", "SUCCESS")]})
        self.assertFalse(
            [c for c in calls if BASE in c],
            "the parent answered, and attribute() reads the base only when the "
            "parent has no runs at all — the fallback was fetched unconditionally",
        )

    def test_a_red_pr_with_no_runs_at_the_parent_still_falls_back(self):
        """The saving must not cost the fallback the comparison depends on."""
        calls = self._calls_for(self.RED, runs={BASE: [("test", "FAILURE")]})
        self.assertTrue(
            [c for c in calls if BASE in c],
            "with no runs at pr-<N>^ the merge base is the only comparison point "
            "left; skipping it would mark a real pre-existing failure underivable",
        )


if __name__ == "__main__":
    unittest.main()


class TestAStaleRedCanBelongToAMergeThatMoved(CiStateHarness):
    """A red check can be invalidated by the **base** moving, with no event on
    the PR to re-trigger it.

    CI runs on `refs/pull/<N>/merge` — the base merged with the head — so a fix
    landing on the default branch invalidates the result while nothing on the PR
    changes. `attribute()` cannot see it: its comparison is the head against
    `pr-<N>^`, and **both of those commits are unchanged**. It labels the row
    `attributable`, correctly, about a merge that no longer exists.

    Measured on this repo's own #99, which discriminates in both directions:

        pre-fix head 0ab4088   Lint & type-check FAILURE, started 2026-09-01T01:14:41Z
                               base tip 09911c1 landed  2026-09-03T17:43:31Z
                               -> 2d 16h too early to contain its own fix

        after the rebase       checks started           2026-09-03T18:43:34Z
                               base tip 515653a landed  2026-09-03T18:39:15Z
                               -> current; the comparison must stay quiet

    A report that stopped at Phase 6 carried a substantive Hold on a PR whose
    only blocker had already been repaired.

    Why the timestamp and not the merge ref: `potentialMergeCommit` and
    `refs/pull/<N>/merge` are both recomputed *lazily*, and querying `mergeable`
    is what pokes them — so by the time this script reads one it usually names
    the current base while the check results still do not. The commit dates are
    not recomputed by being read.
    """

    def _moved(self, nodes, **kw):
        """A base tip that landed *after* the contexts started."""
        return page(nodes, base_committed="2026-08-02T00:00:00Z", **kw)

    def test_a_base_that_landed_after_the_check_is_reported(self):
        fake, _ = self._fake_gh(
            [self._moved([check_run("Lint & type-check", "FAILURE", required=True)])],
            runs={PARENT: [("Lint & type-check", "SUCCESS")]},
            dates={PARENT: "2026-07-30T00:00:00Z"},
        )
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "yes")
        self.assertIn("Lint & type-check", report["base_drift"]["stale"])

    def test_the_attributable_row_says_the_merge_no_longer_exists(self):
        """The label stays `attributable` — both commits it compares are
        unchanged, so nothing about it is wrong. What is missing is that the
        result describes a merge that has been superseded, and that is what a
        reader takes the Hold from."""
        fake, _ = self._fake_gh(
            [self._moved([check_run("Lint & type-check", "FAILURE", required=True)])],
            runs={PARENT: [("Lint & type-check", "SUCCESS")]},
            dates={PARENT: "2026-07-30T00:00:00Z"},
        )
        _, out, _ = self._run(fake)
        self.assertIn("ATTRIBUTABLE", out, "the label itself is still correct")
        # Sliced at the row, not searched whole. The first draft of this asserted
        # over the entire output and went green against a `render()` with the
        # row-level line deleted -- the block-level warning higher up matched it.
        # A guard satisfied by a different print is the "written from the fix"
        # failure CONTRIBUTING names, and it took a mutation run to see it.
        # `\s+` and not a space: `render` wraps, and this phrase straddles a
        # newline. A literal-space regex reports the sentence as absent.
        row = out[out.index("  RED  ") :].lower()
        self.assertRegex(
            row,
            r"merge that no longer\s+exists",
            "the red row survives with no sign that the base moved under it, which "
            "is the report that Held #99 on a defect already fixed",
        )
        self.assertIn("procedural", row, "and it must say which kind of Hold that makes")

    def test_a_base_older_than_the_checks_stays_quiet(self):
        """The other half of the #99 measurement. A comparison that fires on
        every PR of an active repository is one a reader learns to skip."""
        fake, _ = self._fake_gh(
            [page([check_run("Lint & type-check", "FAILURE", required=True)])],
            runs={PARENT: [("Lint & type-check", "SUCCESS")]},
            dates={PARENT: "2026-07-30T00:00:00Z"},
        )
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "no")
        _, out, _ = self._run(fake)
        self.assertNotRegex(out.lower(), r"base .*moved|merge that no longer exists")

    def test_an_unreadable_base_is_underivable_rather_than_current(self):
        """Third state, and it is the one that matters. "Could not compare" must
        not arrive as "every check included the current base" — the same
        asymmetry as `$SCOPE_GATE` and the truncated context list."""
        fake, _ = self._fake_gh(
            [page([check_run("t", "FAILURE", required=True)], base_oid=None, base_committed=None)]
        )
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "underivable")

    def test_a_settled_context_with_no_start_time_is_underivable(self):
        """A null `startedAt` on a check that has already concluded leaves the
        comparison unmade for that row, and "unmade" is not "current"."""
        fake, _ = self._fake_gh([page([check_run("t", "FAILURE", required=True, started=None)])])
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "underivable")

    def test_a_queued_context_with_no_start_time_does_not_force_underivable(self):
        """A check that has not started has no start time and never will until it
        does. Reading that as underivable would fire on every PR with a pending
        job, which retires the signal."""
        fake, _ = self._fake_gh([
            page([
                check_run("done", "SUCCESS", required=True),
                check_run("queued", None, required=True, started=None),
            ])
        ])  # fmt: skip
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "no")

    def test_drift_alone_does_not_invent_a_finding(self):
        """Exit 1 means the CI state carries a finding. An all-green PR on a repo
        whose default branch moved has none, and flipping the code there would
        make every audit of an active repository exit 1."""
        fake, _ = self._fake_gh([self._moved([check_run("t", "SUCCESS", required=True)])])
        code, out, _ = self._run(fake)
        self.assertEqual(code, 0)
        self.assertIn("base", out.lower(), "quiet exit, but the reader still gets told")

    def test_a_status_context_is_compared_on_created_at(self):
        """The two context shapes name the field differently — `CheckRun` has
        `startedAt`, `StatusContext` has `createdAt` — and reading only the first
        leaves every status context permanently underivable."""
        fake, _ = self._fake_gh(
            [self._moved([status_context("ci/legacy", "FAILURE", required=True)])],
            statuses={PARENT: [("ci/legacy", "SUCCESS")]},
            dates={PARENT: "2026-07-30T00:00:00Z"},
        )
        report = self._json(fake)
        self.assertEqual(report["base_drift"]["state"], "yes")
        self.assertIn("ci/legacy", report["base_drift"]["stale"])
