"""Regression tests for discover.py.

No network: `_gh` is the single seam every call goes through, so the fakes below
drive the real derivation, branch-point and classification logic and only the
subprocess is replaced.

Phase 0's two shipped defects were both in `$BASE_SHA` — a rewritten base sending
`git merge-base` back nineteen months, and a merged PR collapsing the base onto
the head. Both fail into a *plausible* value rather than an error, which is what
makes them worth a script and worth these cases.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import itertools
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from typing import Any, ClassVar
from unittest import mock

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/dependabot-audit/scripts")
)

from discover import COVERED, UNDERIVABLE, cli, main, scope

HEAD = "h" * 40
BASE = "b" * 40
MERGE_BASE = "m" * 40
BOT = "dependabot[bot]"


def commit(sha: str, author: str, *, parents: int = 1, subject: str = "bump x") -> dict[str, Any]:
    return {
        "sha": sha,
        "author": {"login": author},
        "parents": [{"sha": "x" * 40}] * parents,
        "commit": {"message": subject, "author": {"name": author}},
    }


def repo(**perms: bool) -> dict[str, Any]:
    base = {"admin": False, "maintain": False, "push": True, "triage": False, "pull": True}
    base.update(perms)
    return {"default_branch": "main", "permissions": base}


def pull(
    *, author: str = BOT, fork: bool = False, merged: bool = False, state: str = "open"
) -> dict[str, Any]:
    return {
        "user": {"login": author},
        "head": {"sha": HEAD, "repo": {"fork": fork}},
        "base": {"sha": BASE},
        "merged": merged,
        "state": state,
        "created_at": "2026-08-01T00:00:00Z",
    }


def changed(filename: str, patch: str | None = None) -> dict[str, Any]:
    """One entry of the API's `files` array. `patch` absent is the real shape.

    GitHub omits `patch` for a binary file, and for any file whose diff exceeds
    its size limit. An omitted patch is the case the gate must not read as "no
    lines beyond the pin".
    """
    record: dict[str, Any] = {"filename": filename, "status": "modified"}
    if patch is not None:
        record["patch"] = patch
    return record


def uses_bump(action: str = "actions/checkout") -> str:
    """The whole content of an ordinary actions bump's diff for one file."""
    return (
        "@@ -12,7 +12,7 @@ jobs:\n"
        "     steps:\n"
        f"-      - uses: {action}@" + "a" * 40 + "  # v7.0.0\n"
        f"+      - uses: {action}@" + "b" * 40 + "  # v7.0.1\n"
        "       - run: make\n"
    )


def rev_bump(old: str = "v0.16.2", new: str = "v0.16.5") -> str:
    """The whole content of an ordinary `pre-commit` bump's diff.

    Copied from this repo's own #99, which is the shape Dependabot's `pre-commit`
    ecosystem emits: one `rev:` line, in one file, with context either side.
    """
    return (
        "@@ -14,7 +14,7 @@\n"
        " repos:\n"
        "   - repo: https://github.com/astral-sh/ruff-pre-commit\n"
        f"-    rev: {old}\n"
        f"+    rev: {new}\n"
        "     hooks:\n"
        "       - id: ruff-check\n"
    )


class DiscoverHarness(unittest.TestCase):
    def _fake(
        self,
        *,
        repo_json: dict[str, Any] | None = None,
        pull_json: dict[str, Any] | None = None,
        merge_base: str | None = MERGE_BASE,
        commits: list[dict[str, Any]] | None = None,
        force_pushes: int = 0,
        events_unshaped: bool = False,
        fails: tuple[str, ...] = (),
        commit_files: dict[str, list[dict[str, Any]]] | None = None,
        compare_files: list[dict[str, Any]] | None = None,
    ) -> tuple[Any, list[str]]:
        """A `_gh` returning (exit code, stdout), dispatching on the call shape.

        `fails` names substrings whose call should report a non-zero exit *and*
        an error body on stdout — which is what `gh` really does, and the whole
        reason the script gates on the code rather than on the text.
        """
        repo_json = repo() if repo_json is None else repo_json
        pull_json = pull() if pull_json is None else pull_json
        commits = [commit(HEAD, BOT)] if commits is None else commits
        events = [{"event": "base_ref_force_pushed", "actor": {"login": "someone"},
                   "created_at": "2026-08-02T00:00:00Z"}] * force_pushes  # fmt: skip
        if events_unshaped:
            # The endpoint answering, at exit 0, with rows this script cannot
            # read — `event` renamed. Not an error, and not an empty list.
            events = [{"kind": "base_ref_force_pushed", "actor": {"login": "someone"}}]
        calls: list[str] = []

        # An ordinary bump, so the pre-existing cases model one. A fake with no
        # files hands the gate an empty list, which is correctly underivable and
        # would make every unrelated case fail for the wrong reason.
        default_files = [changed("uv.lock"), changed("pyproject.toml")]

        def fake(args: list[str]) -> tuple[int, str]:
            joined = " ".join(args)
            calls.append(joined)
            error = json.dumps({"message": "Not Found", "status": "404"})
            for marker in fails:
                if marker in joined:
                    return 1, error
            # The single-commit call is `repos/O/N/commits/<sha>` and the list is
            # `repos/O/N/pulls/N/commits` — both contain "/commits", so the
            # single one has to be matched first or it falls through to the list
            # and the gate reads a commit array as a file array.
            if "/commits/" in joined:
                sha = joined.rsplit("/commits/", 1)[1].split()[0]
                served = default_files if commit_files is None else commit_files.get(sha, [])
                return 0, json.dumps({"files": served})
            # `/commits` before `/pulls/`: the commits call is a `/pulls/N/commits`
            # URL with `--paginate` after it, so an `endswith` check misses and it
            # falls through to the pull body.
            if "/commits" in joined:
                return 0, json.dumps(commits)
            if "/pulls/" in joined:
                return 0, json.dumps(pull_json)
            if "/compare/" in joined:
                body: dict[str, Any] = {}
                if merge_base is not None:
                    body["merge_base_commit"] = {"sha": merge_base}
                if compare_files is not None:
                    body["files"] = compare_files
                return 0, json.dumps(body)
            if "/issues/" in joined:
                return 0, json.dumps(events)
            return 0, json.dumps(repo_json)

        return fake, calls

    def _run(
        self, fake: Any, extra: list[str] | None = None, entry_point: Any = None
    ) -> tuple[Any, str, str]:
        argv = ["discover.py", "--repo", "o/r", "--number", "1", *(extra or [])]
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch("discover._gh", fake),
            mock.patch.object(sys, "argv", argv),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            try:
                code: int | str | None = (entry_point or main)()
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def _json(self, fake: Any) -> dict[str, Any]:
        _, out, _ = self._run(fake, ["--json"])
        loaded: dict[str, Any] = json.loads(out)
        return loaded


class TestTheBranchPointIsProvedRatherThanAssumed(DiscoverHarness):
    """`git merge-base` always returns *a* commit, even a badly wrong one.

    Observed: a two-file `Cargo.toml` / `Cargo.lock` bump whose merge-base diff
    was 14 files and 3,682 deletions, appearing to delete the repo's entire
    vendored `supply-chain/` tree. The base branch had been force-pushed eleven
    minutes after the PR opened, and `merge-base` fell back to an ancestor
    nineteen months earlier.
    """

    def test_a_force_push_event_is_the_authority(self):
        fake, _ = self._fake(
            force_pushes=1,
            commits=[commit("c1", "a-human"), commit(HEAD, BOT)],
        )
        report = self._json(fake)
        self.assertEqual(report["branch_point"]["verdict"], "rewritten")
        self.assertIn("base_ref_force_pushed", report["branch_point"]["why"])

    def test_a_rewritten_base_names_both_substitutions(self):
        """ "The base was rewritten" and "this bump reaches beyond the manifest"
        produce the same diff and are not the same finding."""
        fake, _ = self._fake(force_pushes=1)
        _, out, _ = self._run(fake)
        self.assertIn(
            "reads the bot's own commits",
            out,
            "Phase 1 needs no substitution from 0.29.0 — a commit carries its own "
            "diff, so there is no range to be wrong about. Saying it still takes "
            "`pr-<N>^..pr-<N>` would send a reader to build a range by hand",
        )
        self.assertIn("tip-<N>", out)

    def test_a_merge_commit_head_does_not_trigger_the_substitution(self):
        """Measured on `cli/cli` #14049, whose head is a maintainer's merge of
        the base branch *into* the bot's. Zero force-push events, and a correct
        two-file scope diff from the merge base. Read as a moved base it would
        substitute the `pr-<N>^` diff — 20 files, 1,101 lines — and halt the
        audit on a bump that changes four workflow lines."""
        fake, _ = self._fake(
            commits=[commit("c1", BOT), commit(HEAD, "a-human", parents=2, subject="Merge branch")]
        )
        report = self._json(fake)
        self.assertEqual(report["branch_point"]["verdict"], "ok")
        self.assertTrue(report["branch_point"]["head_is_merge_commit"])
        self.assertIn(
            "merge commit",
            report["branch_point"]["why"],
            "an `ok` verdict reached for the wrong reason is the "
            "individually-accurate, collectively-misleading shape — the reader "
            "needs to know it is `pr-<N>^` that is unusable here, not the base",
        )
        _, out, _ = self._run(fake)
        self.assertIn("Do NOT substitute", out)

    def test_a_merge_commit_head_outranks_a_human_commit_below_it(self):
        """Order matters, and only this shape exposes it.

        `cli/cli` #14049 is a bot commit under a maintainer's merge, so the
        corroboration scan finds nothing and any ordering works. Put a *human*
        one-parent commit on the branch as well and the two rules disagree:
        read as `suspect` the report says the base may have moved, when what
        actually happened is someone merged the base *into* the branch and the
        merge base is exactly right.
        """
        fake, _ = self._fake(
            commits=[
                commit("c1", "a-human"),
                commit("c2", BOT),
                commit(HEAD, "a-human", parents=2, subject="Merge branch 'main' into dependabot/x"),
            ]
        )
        report = self._json(fake)
        self.assertEqual(
            report["branch_point"]["verdict"],
            "ok",
            "a merged-in base leaves the merge base correct; the corroboration "
            "scan must not outrank the two-parent head",
        )

    def test_a_human_commit_under_the_bots_without_a_force_push_is_suspect(self):
        """Corroboration without the authority. A genuine bot PR is one commit by
        the bot, so a human commit under it is anomalous — but a merge of the base
        *into* the branch looks similar and leaves the merge base correct, so this
        is not enough to substitute on."""
        fake, _ = self._fake(commits=[commit("c1", "a-human"), commit(HEAD, BOT)])
        report = self._json(fake)
        self.assertEqual(report["branch_point"]["verdict"], "suspect")

    def test_a_human_pr_is_not_suspect_for_having_human_commits(self):
        """Found by replaying this plugin's own #26, not by reasoning about it.

        The corroboration signal is "a non-bot commit above the base", and on a
        *human* PR that is the definition of the PR rather than an anomaly. Every
        PR in this repository fired it — five human commits, no force-push,
        reported as `SUSPECT` on a branch nobody had touched.

        The signal only carries information when the PR is bot-authored, because
        that is the only case where "one commit, by the bot" is the expectation it
        departs from. Applied to a human PR it manufactures a finding on every
        single one, which is the fastest way to train a reader to skip the row.
        """
        fake, _ = self._fake(
            pull_json=pull(author="a-human"),
            commits=[commit("c1", "a-human"), commit("c2", "a-human"), commit(HEAD, "a-human")],
        )
        report = self._json(fake)
        self.assertEqual(
            report["branch_point"]["verdict"],
            "ok",
            "a human PR's human commits are not evidence the base moved",
        )
        self.assertNotIn(
            "non-bot commits above the base",
            " ".join(report["findings"]),
        )

    def test_a_human_prs_ok_verdict_is_not_explained_as_a_bot_branch(self):
        """The first fix got the verdict right and the reason wrong.

        Suppressing the corroboration scan on human PRs dropped `#26` into the
        `else` branch, whose text reads "every commit above the base is the
        bot's" — false on a PR with no bot commits at all. A correct verdict
        carried by a false sentence is the same family as the unattributed red
        check: every cell true except the one doing the work.
        """
        fake, _ = self._fake(
            pull_json=pull(author="a-human"),
            commits=[commit("c1", "a-human"), commit(HEAD, "a-human")],
        )
        why = self._json(fake)["branch_point"]["why"]
        self.assertNotIn(
            "every commit above the base is the bot's",
            why,
            "there are no bot commits on this branch to say that about",
        )
        self.assertIn("not a bot PR", why)

    def test_an_unreadable_event_list_is_underivable_not_ok(self):
        """The precondition did not hold, which is the third state — not "no
        force-push happened"."""
        fake, _ = self._fake(fails=("/issues/",))
        report = self._json(fake)
        self.assertEqual(report["branch_point"]["verdict"], "underivable")
        self.assertIn(
            "could not establish whether the merge base is the branch point",
            report["findings"],
        )


class TestTheMergeBaseSurvivesThePrHavingLanded(DiscoverHarness):
    """A merged PR's head is an ancestor of the default branch, so a merge base
    taken against that branch *is* the head — Phase 1's scope diff comes back
    empty, Phase 4 measures the PR against itself, and Phase 6 cross-checks the
    head against itself. All three report the reassuring answer.

    Taken from GitHub's `compare` endpoint it is the real branch point in both
    states. Verified live on `cli/cli` #14049 (merged) and #14148 (open).
    """

    def test_the_base_comes_from_compare_and_not_from_the_head(self):
        fake, calls = self._fake(pull_json=pull(merged=True, state="closed"))
        report = self._json(fake)
        self.assertEqual(report["base_sha"], MERGE_BASE)
        self.assertNotEqual(report["base_sha"], report["head_sha"])
        self.assertTrue(any("/compare/" in c for c in calls))
        self.assertEqual(report["pr_state"], "MERGED")

    def test_an_unreadable_compare_leaves_the_base_underivable(self):
        fake, _ = self._fake(fails=("/compare/",))
        report = self._json(fake)
        self.assertIsNone(report["base_sha"])
        self.assertTrue(any("$BASE_SHA is underivable" in f for f in report["findings"]))


class TestTheScopeDiffIsSplitByAuthorship(DiscoverHarness):
    """A bot PR's branch is not always all bot, and Phase 1 gated on the union.

    `fpga-board-sim` #334: the bot's bump, then a maintainer's `style: reformat
    docs for ruff 0.16's markdown code-fence formatting` **on the bot's own
    branch** so a required CI check goes green again, then a merge of `main`.
    Phase 0 read the authorship of all three and printed `HUMAN` against two.
    Phase 1 then took its diff from the merge base, saw eight files, and fired
    the scope gate — reported as "this bump reaches beyond the manifest and
    lockfile", which is not what happened. Merging it was correct.

    The cost is more than the wrong verdict: the gate stops the audit **before
    Phase 4**, and Phase 4 is the phase that would have measured this very bump.
    ruff 0.15.22 -> 0.16.0 is this plugin's founding Phase 4 observation occurring
    for real, and Phase 4 measures on the merge base precisely because a PR
    carrying the fixup reports no difference on its own tree. Of the five PRs in
    that batch it is the only one where Phase 4 had something to find, and the
    only one where it did not run.

    Same family as #19 and the same shape — the gate stopping the audit for a
    reason that is not true, in language that reads exactly like a bump reaching
    into source. #19 was a rewritten base; this is a human commit on the bot's
    own branch. They present identically and take different fixes.
    """

    BOT_SHA = "1" * 40
    HUMAN_SHA = "2" * 40
    MERGE_SHA = "3" * 40

    def _mixed(self) -> Any:
        """#334's branch shape: bot, human, then a merge of the base branch."""
        fake, _ = self._fake(
            commits=[
                commit(self.BOT_SHA, BOT, subject="chore(deps-dev): Bump the python-deps group"),
                commit(self.HUMAN_SHA, "a-human", subject="style: reformat docs for ruff 0.16"),
                commit(
                    self.MERGE_SHA, "a-human", parents=2, subject="Merge remote-tracking branch"
                ),
            ]
        )
        return fake

    def test_the_two_halves_are_emitted_for_phase_1_to_gate_on(self):
        _, out, _ = self._run(self._mixed(), ["--shell"])
        self.assertNotIn(
            "BOT_COMMITS=",
            out,
            "the bot half stopped crossing in 0.29.0: `$SCOPE_GATE` is the answer the "
            "loop that consumed it was computing, and emitting both leaves the shell "
            "holding everything it needs to roll a second gate by hand",
        )
        self.assertIn(
            "SCOPE_GATE=clean",
            out,
            "the gate is about what the *bump* changed, and only the bot's own commits "
            "are that — here the human's two commits touch nothing the gate may see",
        )
        self.assertIn(
            f'HUMAN_COMMITS="{self.HUMAN_SHA} {self.MERGE_SHA}"',
            out,
            "a maintainer's commit on this branch is a finding to report, not a "
            "Hold — and it has to reach Phase 1 to be reported at all",
        )

    def test_a_merge_commit_is_carried_into_the_split_but_not_into_the_verdict(self):
        """The commit list has two consumers and they filter differently.

        The branch-point scan drops two-parent commits deliberately — someone
        merging the base *into* the branch leaves the merge base correct, and
        substituting there halts the audit on `cli/cli` #14049's four workflow
        lines. Reusing that `parents == 1` filter for the authorship split would
        be the obvious move and is wrong: `git show` on a clean merge prints
        nothing, and on an **evil** merge prints what the merge itself changed.
        Dropping merges makes that invisible; carrying them costs nothing.
        """
        _, out, _ = self._run(self._mixed(), ["--shell"])
        self.assertIn(self.MERGE_SHA, out, "an evil merge would be invisible to Phase 1")
        report = self._json(self._mixed())
        self.assertEqual(
            report["branch_point"]["verdict"],
            "ok",
            "and the same merge must still leave the merge base alone",
        )

    def test_the_emitted_shas_are_full_length(self):
        """The report truncates to nine characters for reading; a ref handed to
        `git show` is Phase 0's own rule about transcribing SHAs, one artifact
        along. Rendered short and emitted short are different requirements."""
        report = self._json(self._mixed())
        self.assertEqual(report["branch_point"]["commits_above_base"][0]["sha"], self.BOT_SHA)
        _, out, _ = self._run(self._mixed())
        self.assertIn(self.BOT_SHA[:9], out, "the human-readable report still abbreviates")

    def test_an_unreadable_commit_list_leaves_both_unset(self):
        """Phase 0's third state. The split is underivable, not empty, and Phase
        1's fallback is the old whole-diff gate."""
        fake, _ = self._fake(fails=("/commits",))
        _, out, _ = self._run(fake, ["--shell"])
        self.assertNotRegex(out, r"(?m)^HUMAN_COMMITS=")
        self.assertIn("# HUMAN_COMMITS", out, "an underivable output is emitted commented-out")
        self.assertIn(
            "SCOPE_GATE=underivable",
            out,
            "and the half that used to be Phase 1's loop says so in its own three "
            "states rather than handing over an empty list that iterates zero times",
        )

    def test_no_bot_commits_leaves_the_gate_list_unset_rather_than_empty(self):
        """The dangerous shape, and the reason this cannot be a plain join.

        `for c in $BOT_COMMITS` over an empty string iterates zero times, so the
        file list comes back empty and the gate passes **trivially** — reporting
        clean rather than erroring, on the one phase whose entire job is to
        refuse. Unset instead: Phase 1 then falls back to the merge-base diff and
        says the split was underivable.
        """
        fake, _ = self._fake(
            pull_json=pull(author="someone"),
            commits=[commit(HEAD, "someone")],
        )
        _, out, _ = self._run(fake, ["--shell"])
        self.assertNotRegex(
            out,
            r"(?m)^BOT_COMMITS=",
            "an empty gate list is worse than no gate list: it passes silently",
        )


class TestExecutionRequiresABotPrOnARepoYouControl(DiscoverHarness):
    def test_an_ordinary_bot_pr_on_your_own_repo_may_execute(self):
        fake, _ = self._fake()
        code, out, _ = self._run(fake)
        self.assertEqual(code, 0, "an ordinary bump is not a finding")
        self.assertIn("PHASES 4 AND 5 MAY RUN", out)

    def test_a_fork_pr_may_not(self):
        fake, _ = self._fake(pull_json=pull(fork=True))
        code, out, _ = self._run(fake)
        self.assertEqual(code, 1)
        self.assertIn("cross-repository", out)

    def test_a_human_authored_bump_may_not(self):
        fake, _ = self._fake(pull_json=pull(author="someone"))
        _, out, _ = self._run(fake)
        self.assertIn("not a bot", out)
        self.assertIn("USE --no-execute", out)

    def test_a_pull_only_account_may_not(self):
        fake, _ = self._fake(repo_json=repo(push=False))
        _, out, _ = self._run(fake)
        self.assertIn("no `push` here", out)

    def test_underivable_permissions_do_not_read_as_pull_only(self):
        """`gh` writes an API error body to stdout and still exits non-zero, so a
        caller reading only stdout gets `{"message": "Not Found"}` — at which
        point `push` is not true and reads exactly like a pull-only account.
        Failing closed is right; reporting "you lack push here" when the audit
        could not tell is not."""
        fake, _ = self._fake(repo_json={"default_branch": "main"})
        report = self._json(fake)
        self.assertIsNone(report["perms"])
        _, out, _ = self._run(fake)
        self.assertIn("underivable", out)
        self.assertNotIn("no `push` here", out)


class TestFailureIsNotAFinding(DiscoverHarness):
    """Exit 1 means Phase 0 found something. A crash exits 1 too unless guarded,
    so without the boundary an unparseable response reads as a rewritten base."""

    def test_an_unreadable_pull_request_exits_2(self):
        fake, _ = self._fake(fails=("/pulls/1",))
        code, out, err = self._run(fake)
        self.assertEqual(code, 2)
        self.assertNotIn("RESULT", out)
        self.assertIn("could not read", err)

    def test_an_unforeseen_exception_exits_2_not_1(self):
        def boom(args: list[str]) -> tuple[int, str]:
            raise RuntimeError("boom")

        code, out, err = self._run(boom, entry_point=cli)
        self.assertEqual(code, 2)
        self.assertIn("RuntimeError", err)
        self.assertNotIn("RESULT", out)

    def test_the_guard_does_not_swallow_a_real_finding(self):
        fake, _ = self._fake(force_pushes=1)
        code, out, _ = self._run(fake, entry_point=cli)
        self.assertEqual(code, 1)
        self.assertIn("RESULT: NEEDS REVIEW", out)

    def test_a_malformed_repo_argument_exits_2(self):
        fake, _ = self._fake()
        argv = ["discover.py", "--repo", "no-slash", "--number", "1"]
        with (
            mock.patch("discover._gh", fake),
            mock.patch.object(sys, "argv", argv),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()) as err,
            self.assertRaises(SystemExit) as raised,
        ):
            main()
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("OWNER/NAME", err.getvalue())


class TestThePhase1ScopeGateIsDerivedRatherThanJudged(DiscoverHarness):
    """Phase 1's gate decided whether Phases 4 and 5 get a shell, by eye.

    The bash block printed a sorted file list and the reader decided whether it
    was "only the manifest and the lockfile" or "only `uses:` lines". Both rules
    are mechanical, both fail quietly when misread, and the gate is the one
    branch in this procedure whose wrong answer hands a shell to code that
    should not have had one.

    Every case below is a failure the prose already names.
    """

    BOT_SHA = "1" * 40
    HUMAN_SHA = "2" * 40

    def _bot_pr(self, files: list[dict[str, Any]], **kw: Any) -> Any:
        fake, _ = self._fake(
            commits=[commit(self.BOT_SHA, BOT)],
            commit_files={self.BOT_SHA: files},
            **kw,
        )
        return fake

    def test_four_workflow_files_of_uses_lines_is_clean_scope(self):
        """The count-of-files trap, and the one that refuses the ordinary case.

        `actions.md`: "An action is pinned in every workflow that uses it, and a
        grouped bump moves several actions at once. Measured on `cli/cli`, all
        three merged: #14091 two files, #13981 three, #14147 four." A gate
        phrased as "one workflow file" refuses all three, in the report's
        language for a bump reaching into source.
        """
        fake = self._bot_pr(
            [
                changed(f".github/workflows/{name}.yml", uses_bump())
                for name in ("ci", "release", "docs", "nightly")
            ]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "clean")
        self.assertEqual(report["scope"]["ecosystem"], "github-actions")

    def test_a_changed_line_that_is_not_a_uses_line_fires_the_gate(self):
        """The invariant is the kind of line, so a `with:` edit is beyond it."""
        fake = self._bot_pr(
            [
                changed(
                    ".github/workflows/ci.yml",
                    "@@ -3,3 +3,4 @@\n"
                    "-      - uses: actions/setup-python@" + "a" * 40 + "  # v7.0.0\n"
                    "+      - uses: actions/setup-python@" + "b" * 40 + "  # v7.0.1\n"
                    "+        with:\n"
                    "+          python-version: '3.13'\n",
                )
            ]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "beyond")
        self.assertTrue(
            any("with:" in line for line in report["scope"]["beyond"]),
            "the gate has to name the line it fired on, or the report cannot say why",
        )

    def test_a_generated_workflows_pin_manifest_is_not_beyond_the_pin(self):
        """Measured on `cli/cli` #13981 and #14147, both merged actions bumps.

        `gh-aw` compiles a `.lock.yml` whose header records every action it
        pinned, so a correct bump changes the `uses:` line **and** the comment
        recording the same pin:

            @@ -44,7 +44,7 @@
             # Custom actions used:
            -#   - actions/checkout@9c091bb21b7c1c1d1991bb908d89e4e9dddfe3e0 # v7.0.0
            +#   - actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

        Read as a line beyond the pin, the gate fires on two of the three PRs
        `actions.md` cites as the measurement for its own rule — the same false
        Hold the file-count rule exists to prevent, reached a different way. A
        YAML comment cannot execute, and the pin it records is the one the
        `uses:` line already carried into the check.
        """
        fake = self._bot_pr(
            [
                changed(
                    ".github/workflows/issue-triage.lock.yml",
                    "@@ -44,7 +44,7 @@\n"
                    " # Custom actions used:\n"
                    "-#   - actions/checkout@" + "9" * 40 + " # v7.0.0\n"
                    "+#   - actions/checkout@" + "3" * 40 + " # v7.0.1\n"
                    "@@ -212,7 +212,7 @@ jobs:\n"
                    "-        uses: actions/checkout@" + "9" * 40 + " # v7.0.0\n"
                    "+        uses: actions/checkout@" + "3" * 40 + " # v7.0.1\n",
                )
            ]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "clean", report["scope"]["beyond"])
        self.assertEqual(
            report["scope"]["comment_lines"],
            2,
            "counted and reported rather than waved through: a comment manifest is "
            "how a generated workflow announces itself, which decides a Phase 7 row",
        )

    def test_a_manifest_and_lockfile_bump_is_clean_scope(self):
        fake = self._bot_pr([changed("uv.lock"), changed("pyproject.toml")])
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "clean")
        self.assertEqual(report["scope"]["ecosystem"], "uv.lock")

    def test_a_lockfile_bump_reaching_into_source_fires_the_gate(self):
        fake = self._bot_pr([changed("uv.lock"), changed("src/app/core.py")])
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "beyond")
        self.assertIn("src/app/core.py", report["scope"]["beyond"])

    def test_the_gate_reads_the_bots_commits_and_not_the_whole_branch(self):
        """`fpga-board-sim` #334, mechanised.

        A maintainer landed the fixup the bump required on the bot's own branch.
        Gated on the union the audit reported "this bump reaches beyond the
        manifest and lockfile", stopped before Phase 4 — and merging it was
        correct. The split already reached the shell in 0.28.0; the gate that
        consumes it was still the reader's.
        """
        fake, _ = self._fake(
            commits=[
                commit(self.BOT_SHA, BOT),
                commit(self.HUMAN_SHA, "a-human", subject="style: reformat docs"),
            ],
            commit_files={
                self.BOT_SHA: [changed("uv.lock"), changed("pyproject.toml")],
                self.HUMAN_SHA: [changed("docs/guide.md"), changed("src/app/core.py")],
            },
        )
        report = self._json(fake)
        self.assertEqual(
            report["scope"]["verdict"],
            "clean",
            "the human's files are a finding to report, never the bump's scope",
        )

    def test_a_file_whose_patch_the_api_withheld_is_underivable_not_clean(self):
        """No patch is no evidence, and no evidence is not evidence of nothing.

        GitHub omits `patch` for binary files and for any diff past its size
        limit. Read as "no lines beyond the pin" it passes the gate on the file
        least entitled to pass it.
        """
        fake = self._bot_pr(
            [
                changed(".github/workflows/ci.yml", uses_bump()),
                changed(".github/workflows/big.yml"),
            ]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "underivable")

    def test_a_file_nobody_could_read_does_not_hide_a_line_beyond_the_pin(self):
        """Until 0.65.0 the withheld patch was the whole answer, so the report said the
        gate could not be evaluated over a `run:` line it had read."""
        run = "@@ -30,3 +30,3 @@\n-      - run: make test\n+      - run: make test || true\n"
        fake = self._bot_pr(
            [changed(".github/workflows/ci.yml", run), changed(".github/workflows/big.yml")]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "beyond")
        self.assertIn(".github/workflows/ci.yml: - run: make test", report["scope"]["beyond"])
        self.assertIn("withheld the patch for .github/workflows/big.yml", report["scope"]["why"])

    def test_a_patch_withheld_in_one_commit_is_not_covered_by_another(self):
        """Two of the bot's commits touch one file and only one carries a patch.

        The union has to inherit the *withheld* state, not the readable one. A
        merged record that keeps the patch it does have reads as "these are the
        lines that changed", and the lines the API never sent are the ones the
        gate would have objected to.
        """
        second = "4" * 40
        fake, _ = self._fake(
            commits=[commit(self.BOT_SHA, BOT), commit(second, BOT)],
            commit_files={
                self.BOT_SHA: [changed(".github/workflows/ci.yml")],
                second: [changed(".github/workflows/ci.yml", uses_bump())],
            },
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "underivable", report["scope"]["why"])

    def test_an_empty_file_list_is_underivable_rather_than_clean(self):
        """The zero-iteration trap one artifact along.

        0.28.0 found `for c in $BOT_COMMITS` over an unset variable iterating
        zero times, so the gate's file list was empty and it passed. An empty
        list of changed files is the same shape: nothing to object to, and
        nothing established.
        """
        fake = self._bot_pr([])
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "underivable")

    def test_a_truncated_file_list_is_underivable_rather_than_clean(self):
        """The `contexts(first:100)` failure, in a different endpoint.

        The API caps a commit's `files` at 300 and says nothing about the rest,
        so file 301 is absent and indistinguishable from one that is in scope.
        """
        fake = self._bot_pr(
            [changed(f".github/workflows/w{i}.yml", uses_bump()) for i in range(300)]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "underivable")

    def test_a_manifest_with_no_lockfile_is_underivable_rather_than_a_silent_beyond(self):
        """A `pyproject.toml`-only bump — pip without a lockfile — names no ecosystem.

        Every changed file is a manifest this plugin knows, so the beyond list
        filters to empty; the verdict was `beyond` anyway. A gate that fires
        while naming nothing is the one shape a reader cannot act on, and it
        would reach the report as "this bump reaches beyond the manifest" with
        an empty list under it.
        """
        fake = self._bot_pr([changed("pyproject.toml")])
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "underivable")
        self.assertEqual(report["scope"]["beyond"], [])

    def test_an_unsupported_ecosystem_is_named_rather_than_gated(self):
        """A `Cargo.lock` is a boundary, not a scope finding.

        Followed faithfully against a real Cargo bump an improvised recipe
        returned matching checksums and a clean OSV batch, on a PR that raised
        the project's minimum Rust version past its own declared floor.
        """
        fake = self._bot_pr([changed("Cargo.lock"), changed("Cargo.toml")])
        report = self._json(fake)
        self.assertEqual(report["scope"]["ecosystem"], "unsupported")
        self.assertIn("Cargo.lock", report["scope"]["why"])

    def test_a_rewritten_base_with_no_split_leaves_the_scope_underivable(self):
        """#19's false Hold, in the fallback path.

        With `$BOT_COMMITS` underivable the gate falls back to the whole diff —
        and under a rewritten base that diff is the entire divergence, which is
        exactly the input that reported a two-file bump as fourteen files and
        3,682 deletions.
        """
        # `commits=None` means "use the harness default"; an unreadable list is
        # a failing call, which is the state the shell emits commented-out.
        fake, _ = self._fake(
            fails=("/pulls/1/commits",),
            force_pushes=1,
            compare_files=[changed("uv.lock"), changed("src/app/core.py")],
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "underivable")

    def test_the_gate_reaches_the_shell_for_phase_1_to_read(self):
        fake = self._bot_pr([changed("uv.lock"), changed("pyproject.toml")])
        _, out, _ = self._run(fake, ["--shell"])
        self.assertIn("ECOSYSTEM=uv.lock", out)
        self.assertIn("SCOPE_GATE=clean", out)

    def test_a_fired_gate_is_a_finding_and_a_clean_one_is_not(self):
        beyond = self._bot_pr([changed("uv.lock"), changed("src/app/core.py")])
        code, out, _ = self._run(beyond)
        self.assertEqual(code, 1)
        self.assertIn("=== scope: BEYOND", out)

        clean = self._bot_pr([changed("uv.lock"), changed("pyproject.toml")])
        code, out, _ = self._run(clean)
        self.assertEqual(code, 0)
        self.assertIn("=== scope: CLEAN", out)


if __name__ == "__main__":
    unittest.main()


class TestAPreCommitBumpIsClassifiedAndGated(DiscoverHarness):
    """`.pre-commit-config.yaml` reached Phase 1 as `unknown` / `beyond`.

    Reported that way it says the bump *reached into source*, which is a finding
    about the PR. What had actually happened is that the plugin had no rule for
    the ecosystem -- the same confusion `UNSUPPORTED_LOCKFILES` exists to prevent
    one file type along, and the reason a Cargo bump is named rather than lumped
    in with `unknown`.

    This repo generates one such PR a month by construction: `.github/dependabot.yml`
    configures `github-actions` and `pre-commit`, and says these PRs are "the only
    end-to-end exercise this plugin gets". Half of that exercise landed on the
    refusal path. Filed as #109, and both live PRs are the fixtures -- #99 is a
    real defect the gate must not swallow, #98 a clean bump it must not flag.
    """

    BOT_SHA = "1" * 40

    def _bot_pr(self, files: list[dict[str, Any]], **kw: Any) -> Any:
        fake, _ = self._fake(
            commits=[commit(self.BOT_SHA, BOT)],
            commit_files={self.BOT_SHA: files},
            **kw,
        )
        return fake

    def test_a_config_only_bump_is_the_pre_commit_ecosystem(self):
        fake = self._bot_pr([changed(".pre-commit-config.yaml", rev_bump())])
        report = self._json(fake)
        self.assertEqual(report["scope"]["ecosystem"], "pre-commit")

    def test_a_lone_rev_line_is_clean_scope(self):
        """#99's actual diff. Before this it was `beyond` over an empty list,
        which is the one verdict a reader cannot act on -- it reaches the report
        as "this bump reaches past the manifest" naming nothing."""
        fake = self._bot_pr([changed(".pre-commit-config.yaml", rev_bump())])
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "clean")
        self.assertEqual(report["scope"]["beyond"], [])

    def test_a_changed_arg_is_beyond_the_pin(self):
        """The gate reads *lines*, like the actions one and unlike the lockfile
        one. A bump that also edits `args:` or `additional_dependencies:` changes
        what the hook does, and that is not something a version bump may do
        quietly."""
        patch = (
            "@@ -14,8 +14,8 @@\n"
            "   - repo: https://github.com/astral-sh/ruff-pre-commit\n"
            "-    rev: v0.16.2\n"
            "+    rev: v0.16.5\n"
            "     hooks:\n"
            "       - id: ruff-check\n"
            "-        args: [--fix]\n"
            "+        args: [--fix, --unsafe-fixes]\n"
        )
        fake = self._bot_pr([changed(".pre-commit-config.yaml", patch)])
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "beyond")
        self.assertTrue(
            any("args" in row for row in report["scope"]["beyond"]),
            f"the changed args line must be named: {report['scope']['beyond']}",
        )

    def test_a_withheld_patch_is_underivable_not_clean(self):
        """Same asymmetry as the actions branch, and for the same reason: this
        gate reads lines, so no lines to read is not "no lines beyond the pin"."""
        fake = self._bot_pr([changed(".pre-commit-config.yaml")])
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "underivable")

    def test_a_config_beside_source_still_fires_the_gate(self):
        source = "@@ -1,2 +1,2 @@\n-x = 1\n+x = 2\n"
        fake = self._bot_pr(
            [changed(".pre-commit-config.yaml", rev_bump()), changed("src/app/core.py", source)]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "beyond")
        self.assertTrue(
            any("src/app/core.py" in row for row in report["scope"]["beyond"]),
            f"the source line must be named: {report['scope']['beyond']}",
        )

    def test_source_is_beyond_the_pin_by_its_name_whether_or_not_its_patch_came(self):
        """Until 0.65.0 this was `underivable`, on the reasoning that this gate reads
        lines and there were none to read. What fires it is not a line: a hook bump has
        no business in `src/`, and the same file beside `uv.lock` was `beyond` by its
        name all along. A pin whose own patch was withheld is still `underivable`,
        above."""
        fake = self._bot_pr(
            [changed(".pre-commit-config.yaml", rev_bump()), changed("src/app/core.py")]
        )
        report = self._json(fake)
        self.assertEqual(report["scope"]["verdict"], "beyond")
        self.assertEqual(report["scope"]["beyond"], ["src/app/core.py"])

    def test_a_lockfile_beside_the_config_is_both_ecosystems(self):
        """Until 0.65.0 the lockfile won, for having the stronger Phase 1 method, and
        the config beside it was *beyond the pin*. Each has its method, so both run."""
        fake = self._bot_pr([changed("uv.lock"), changed(".pre-commit-config.yaml", rev_bump())])
        report = self._json(fake)
        self.assertEqual(report["scope"]["ecosystem"], "uv.lock pre-commit")
        self.assertEqual(report["scope"]["verdict"], "clean")

    def test_a_nested_config_is_found_by_basename(self):
        """`pre-commit` does not require the file at the root, and a repo with
        one per package is ordinary. Matching the full path misses it and the
        bump falls back to `unknown`."""
        fake = self._bot_pr([changed("tools/lint/.pre-commit-config.yaml", rev_bump())])
        report = self._json(fake)
        self.assertEqual(report["scope"]["ecosystem"], "pre-commit")


class TestTheForcePushScanAssertsItsOwnPrecondition(DiscoverHarness):
    """#118 Part C, at the site structurally identical to the defect in #118.

    `[e for e in events if e.get("event") == "base_ref_force_pushed"]` is the same
    shape as the `select(.isRequired == true)` that returned `[]` at exit 0 and was
    read as "this repo enforces no required checks". If `event` moved, every row
    yields `None`, the filter matches nothing, and `forced == []` — which is **not**
    `None`, so it misses the underivable branch and lands on

        "no force-push event, and every commit above the base is the bot's"

    a positively asserted *the base was not rewritten*, from a filter that matched
    nothing. The consequence is not cosmetic: `branch_point`'s verdict decides
    whether Phase 1 substitutes the `pr-<N>^` diff, which on `cli/cli` #14049 is
    the difference between a 2-file bump and 20 files / 1,101 lines.

    Empty stays a real answer — most PRs carry no events at all — so only a
    non-empty list carrying no `event` key is the finding.
    """

    def test_an_unshaped_event_list_is_underivable(self):
        fake, _ = self._fake(events_unshaped=True)
        report = self._json(fake)
        self.assertEqual(report["branch_point"]["verdict"], UNDERIVABLE)

    def test_it_says_the_shape_changed_not_that_the_call_failed(self):
        """The distinction is the finding. One is GitHub being unavailable, the
        other is this script being out of date, and a reader can act on only one."""
        fake, _ = self._fake(events_unshaped=True)
        why = self._json(fake)["branch_point"]["why"]
        self.assertIn("no `event` key", why)
        self.assertNotIn("could not be read", why)

    def test_an_empty_event_list_is_still_a_real_answer(self):
        """The negative control. Most PRs have no events, and a guard that cannot
        tell that from a changed payload marks every quiet PR underivable."""
        fake, _ = self._fake(force_pushes=0)
        self.assertEqual(self._json(fake)["branch_point"]["verdict"], "ok")

    def test_a_real_force_push_is_still_detected(self):
        """The other control: the guard must not eat the feature."""
        fake, _ = self._fake(force_pushes=1)
        self.assertEqual(self._json(fake)["branch_point"]["verdict"], "rewritten")


class TestOnePassWritesTheReportAndItsHandoff(DiscoverHarness):
    """#168: Phase 0 ran this script twice, and the two runs disagreed.

    The report run on `fpga-board-sim` #438 printed `$BASE_SHA (underivable)` and
    `RESULT: NEEDS REVIEW` at exit 1; the `--shell` run seconds later wrote a
    derived `BASE_SHA` at exit 0. The phases read only the handoff, so the audit
    was safe, and the report it quoted asserted something the audit never used.
    `_gh()` had dropped stderr, so the run wrote *"I don't know what caused the
    failed read"* and nobody else could say either.

    `--handoff FILE` prints the report and writes the handoff from one read, and
    a failed read keeps `gh`'s own reason.
    """

    def test_the_report_and_the_handoff_come_from_one_read(self):
        fake, calls = self._fake()
        with tempfile.TemporaryDirectory() as tmp:
            handoff = pathlib.Path(tmp, "phase0.env")
            code, out, _ = self._run(fake, ["--handoff", str(handoff)])
            written = handoff.read_text(encoding="utf-8")
        self.assertEqual(code, 0)
        self.assertIn("RESULT: ORDINARY", out)
        self.assertRegex(written, rf"(?m)^HEAD_SHA={HEAD}$")
        self.assertNotIn("RESULT", written)
        self.assertEqual(sum("/compare/" in c for c in calls), 1)

    def test_a_read_that_fails_once_cannot_make_them_disagree(self):
        """The #438 shape: `compare` fails on the first call and not the second."""
        fake, _ = self._fake()
        compares: list[str] = []

        def flaky(args: list[str]) -> tuple[int, str]:
            if any("/compare/" in a for a in args):
                compares.append(" ".join(args))
                if len(compares) == 1:
                    return 1, json.dumps({"message": "Server Error"})
            code, out = fake(args)
            return code, out

        with tempfile.TemporaryDirectory() as tmp:
            handoff = pathlib.Path(tmp, "phase0.env")
            code, out, _ = self._run(flaky, ["--handoff", str(handoff)])
            written = handoff.read_text(encoding="utf-8")
        self.assertEqual(len(compares), 1)
        self.assertEqual(code, 1)
        self.assertIn("$BASE_SHA is underivable", out)
        self.assertNotRegex(written, r"(?m)^BASE_SHA=")
        self.assertRegex(written, r"(?m)^# BASE_SHA is underivable")

    def test_a_run_that_cannot_complete_leaves_no_stale_handoff(self):
        """The redirect this replaces truncated the file before the script ran,
        so a failed run left it empty and every later block's `.` set nothing. A
        file written only on success would keep the last run's values instead —
        a plausible, stale `$HEAD_SHA`, which is worse than none."""
        fake, _ = self._fake(fails=("/pulls/1",))
        with tempfile.TemporaryDirectory() as tmp:
            handoff = pathlib.Path(tmp, "phase0.env")
            handoff.write_text(f"HEAD_SHA={'s' * 40}\n", encoding="utf-8")
            code, _, _ = self._run(fake, ["--handoff", str(handoff)])
            left = handoff.read_text(encoding="utf-8")
        self.assertEqual(code, 2)
        self.assertEqual(left, "")

    def test_gh_s_own_reason_reaches_the_report_and_the_handoff(self):
        """The real `_gh()` runs here; only `subprocess.run` is replaced."""
        fake, _ = self._fake(fails=("/compare/",))
        reason = "HTTP 502: Bad Gateway (https://api.github.com/repos/o/r/compare/b...h)"

        def run(argv: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
            code, out = fake(argv[1:])
            return subprocess.CompletedProcess(argv, code, out, f"{reason}\n" if code else "")

        argv = ["discover.py", "--repo", "o/r", "--number", "1"]
        with tempfile.TemporaryDirectory() as tmp:
            handoff = pathlib.Path(tmp, "phase0.env")
            out = io.StringIO()
            with (
                mock.patch("discover.subprocess.run", run),
                mock.patch.object(sys, "argv", [*argv, "--handoff", str(handoff)]),
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                code = main()
            written = handoff.read_text(encoding="utf-8")
        self.assertEqual(code, 1)
        self.assertIn(reason, out.getvalue())
        self.assertIn(reason, written)
        self.assertTrue(
            all(line.startswith("#") for line in written.splitlines() if reason in line),
            "a reason must never become an assignment",
        )


ARGS_BUMP = "@@ -20,3 +20,3 @@\n-        args: [--fix]\n+        args: [--fix, --unsafe-fixes]\n"
RUN_LINE = "@@ -30,3 +30,3 @@\n-      - run: make test\n+      - run: make test || true\n"


class TestAPullRequestCanMoveSeveralEcosystems(DiscoverHarness):
    """#192. Dependabot's `multi-ecosystem-groups` puts a repository's Python, Actions and
    hook bumps in one PR, in one commit. 0.64.0 judged all of it by one ecosystem's rule:
    on a real one, a workflow whose only change was two `uses:` lines was *beyond the
    pin* of the `uv.lock` beside it, and that is a Hold.

    **Widening a gate must not weaken it**, and this one decides whether the PR's code
    gets a shell. So the files are divided, each is judged by its own ecosystem's rule
    exactly as on its own, and the PR gets the most severe answer.
    """

    BOT_SHA = "1" * 40

    # One changed file of each kind: what a PR of that file alone is judged, and the
    # ecosystem it puts in `$ECOSYSTEM`, or "" for one that names none.
    KINDS: ClassVar[dict[str, tuple[dict[str, Any], str, str]]] = {
        "uv.lock": (changed("uv.lock"), "clean", "uv.lock"),
        "a manifest": (changed("pyproject.toml"), UNDERIVABLE, ""),
        "a workflow's pin": (
            changed(".github/workflows/ci.yml", uses_bump()), "clean", "github-actions",
        ),
        "a workflow's command": (
            changed(".github/workflows/test.yml", RUN_LINE), "beyond", "github-actions",
        ),
        "a workflow unread": (
            changed(".github/workflows/big.yml"), UNDERIVABLE, "github-actions",
        ),
        "a hook's pin": (changed(".pre-commit-config.yaml", rev_bump()), "clean", "pre-commit"),
        "a hook's flags": (
            changed("docs/.pre-commit-config.yaml", ARGS_BUMP), "beyond", "pre-commit",
        ),
        "a hook unread": (changed("big/.pre-commit-config.yaml"), UNDERIVABLE, "pre-commit"),
        "source": (changed("src/app/core.py", "@@ -1 +1 @@\n-x = 1\n+x = 2\n"), "beyond", ""),
        "another lockfile": (changed("Cargo.lock"), UNDERIVABLE, "unsupported"),
    }  # fmt: skip

    def _bot_pr(self, files: list[dict[str, Any]]) -> Any:
        fake, _ = self._fake(
            commits=[commit(self.BOT_SHA, BOT)], commit_files={self.BOT_SHA: files}
        )
        return fake

    def test_every_combination_takes_its_most_severe_files_answer(self) -> None:
        """All 1,023 of them. Two kinds read differently in company, and both are written
        out: a manifest is the lockfile's where the lockfile moved too, and a file nobody
        claims beside another ecosystem's lockfile may be that ecosystem's manifest."""
        severity = ("clean", UNDERIVABLE, "beyond")
        seen: set[str] = set()
        clean = 0
        for size in range(1, len(self.KINDS) + 1):
            for kinds in itertools.combinations(self.KINDS, size):
                alone = {kind: self.KINDS[kind][1] for kind in kinds}
                if "a manifest" in alone and "uv.lock" in alone:
                    alone["a manifest"] = "clean"
                if "source" in alone and "another lockfile" in alone:
                    alone["source"] = UNDERIVABLE
                got = scope([self.KINDS[kind][0] for kind in kinds], "the test")
                want = max(alone.values(), key=severity.index)
                self.assertEqual(got["verdict"], want, kinds)
                named = {self.KINDS[kind][2] for kind in kinds}
                order = [name for name in (*COVERED, "unsupported") if name in named]
                self.assertEqual(got["ecosystem"], " ".join(order) or "unknown", kinds)
                clean += want == "clean"
                seen |= set(got["ecosystem"].split())
        self.assertEqual(clean, 11, "of three pins and a manifest, less the manifest unlocked")
        self.assertEqual(seen, {*COVERED, "unsupported", "unknown"})

    def test_each_part_is_judged_as_it_is_on_its_own(self) -> None:
        """The other half of the same promise, over the same combinations: the answer for
        one ecosystem's files is the answer a PR of only those files gets."""
        for size in range(2, len(self.KINDS) + 1):
            for kinds in itertools.combinations(self.KINDS, size):
                files = {self.KINDS[k][0]["filename"]: self.KINDS[k][0] for k in kinds}
                got = scope(list(files.values()), "the test")
                self.assertEqual(sorted(f for part in got["parts"] for f in part["files"]),
                                 sorted(files), "each file is judged once")  # fmt: skip
                for part in got["parts"]:
                    own = scope([files[name] for name in part["files"]], "the test")
                    for key in ("verdict", "ecosystem", "beyond", "comment_lines"):
                        self.assertEqual(part[key], own[key], (kinds, part["ecosystem"], key))

    def test_a_real_one_is_clean_and_names_both(self) -> None:
        """The two files of a PR Dependabot opened on 2026-12-27 for a `uv` and a
        `github-actions` entry sharing one group. The workflow's patch is whole."""
        workflow = (
            "@@ -13,10 +13,10 @@ jobs:\n"
            "     name: Lint\n"
            "     runs-on: ubuntu-latest\n"
            "     steps:\n"
            "-      - uses: actions/checkout@9c091bb21b7c1c1d1991bb908d89e4e9dddfe3e0  # v7.0.0\n"
            "+      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1\n"
            "         with:\n"
            "           persist-credentials: false\n"
            "-      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d  # v10.4.0\n"
            "+      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951  # v10.4.2\n"
            "         with:\n"
            "           version: latest-known\n"
            "           require-checksums: true"
        )
        fake = self._bot_pr(
            [
                changed(".github/workflows/ci.yml", workflow),
                changed(
                    "uv.lock", '@@ -23,40 +23,40 @@\n-version = "0.17.6"\n+version = "0.17.8"\n'
                ),
            ]
        )
        code, out, _ = self._run(fake)
        self.assertEqual(code, 0, out)
        self.assertIn("=== scope: CLEAN  [uv.lock github-actions]", out)

    def test_a_line_beyond_one_pin_is_named_whatever_came_with_it(self) -> None:
        files = [changed("uv.lock"), changed(".github/workflows/ci.yml", RUN_LINE)]
        report = self._json(self._bot_pr(files))
        self.assertEqual(report["scope"]["verdict"], "beyond")
        self.assertIn(
            ".github/workflows/ci.yml: - run: make test || true", report["scope"]["beyond"]
        )
        self.assertIn("github-actions: a changed line is neither", report["scope"]["why"])
        self.assertNotIn("uv.lock:", report["scope"]["why"], "the lockfile's part is clean")

    def test_an_ecosystem_with_no_rule_here_leaves_the_others_named(self) -> None:
        """The boundary is that part's. The pins beside it still have their methods, and
        `Cargo.toml` is not a file this bump had no business in."""
        files = [
            changed("Cargo.lock"),
            changed("Cargo.toml"),
            changed(".github/workflows/ci.yml", uses_bump()),
        ]
        report = self._json(self._bot_pr(files))
        self.assertEqual(report["scope"]["ecosystem"], "github-actions unsupported")
        self.assertEqual(report["scope"]["verdict"], UNDERIVABLE)
        self.assertEqual(report["scope"]["beyond"], [])
        self.assertIn("Cargo.lock", report["scope"]["why"])

    def test_comments_are_counted_across_the_parts(self) -> None:
        manifest = "@@ -1,2 +1,2 @@\n-#   - a@1 # v1\n+#   - a@2 # v2\n"
        files = [
            changed(".github/workflows/x.lock.yml", manifest + uses_bump()),
            changed(".pre-commit-config.yaml", rev_bump() + "-# old\n+# new\n"),
        ]
        self.assertEqual(self._json(self._bot_pr(files))["scope"]["comment_lines"], 4)

    def test_the_handoff_gives_a_shell_every_name(self) -> None:
        """Sourced, because an unquoted list is a command: `ECOSYSTEM=uv.lock
        github-actions` runs `github-actions` and leaves the variable unset."""
        files = [changed("uv.lock"), changed(".github/workflows/ci.yml", uses_bump())]
        _, out, _ = self._run(self._bot_pr(files), ["--shell"])
        with tempfile.TemporaryDirectory() as tmp:
            handoff = pathlib.Path(tmp) / "phase0.env"
            handoff.write_text(out, encoding="utf-8")
            done = subprocess.run(
                ["bash", "-c", '. "$1"; printf "%s\n" "$ECOSYSTEM" "$SCOPE_GATE"', "-", str(handoff)],
                capture_output=True, text=True, check=False,
            )  # fmt: skip
        self.assertEqual((done.stdout, done.stderr), ("uv.lock github-actions\nclean\n", ""))

    def test_the_report_says_who_judged_what_and_what_runs_next(self) -> None:
        files = [changed("uv.lock"), changed(".github/workflows/ci.yml", RUN_LINE)]
        _, out, _ = self._run(self._bot_pr(files))
        flat = " ".join(out.split())
        self.assertIn("uv.lock: clean", flat)
        self.assertIn("github-actions: beyond", flat)
        self.assertIn("Phases 1 to 5 run each one's method", flat)
        self.assertIn("one verdict, the most severe", flat)
        _, one, _ = self._run(self._bot_pr([changed("uv.lock")]))
        self.assertNotIn("each one's method", " ".join(one.split()))
