"""Consistency tests for SKILL.md, the half the other suites cannot reach.

Four defects have now shipped in the prose and nowhere else: Phase 6 improvised a
check-name parse; Phase 1 referenced a branch that Phase 5 created; Phase 4 ran
against a worktree that Phase 5 created; and Phase 6 filled a placeholder in with
one specific repo's required check names. Two of them are the same
forward-reference shape. Each was found by a human reading in order, and each was
answered by editing the prose — which is the same lever that produced them.

What is checkable here is narrow and still worth having: whether the document is
consistent **with itself**. Two gaps stay open around it, and they are different
gaps — a green run here is evidence of neither.

Whether the model *follows* the phases is behavioral and belongs in
`claude plugin eval`, which is unavailable on this account — the subcommand
prints a full `--help` and then refuses on stderr with an empty stdout, so
reading the help is not checking availability and neither is grepping the output.

Whether the prose is **true** is not checkable at all. Consistency is not
correctness: every case below can pass on a phase that names a real endpoint,
consumes a properly-derived Phase 0 output, and asks it the wrong question. That
shipped in 0.10.0 — six passing guards on a Phase 6 whose attribution query, run
against the one PR the finding came from, produced a false Hold. One of those
guards asserted the property that *was* the defect, because it was written from
the fix rather than from a measurement. Replaying the PR is what caught it, and
nothing in this file could have.

    a phase may not consume what a later phase creates
    the required-context list must be read from a Phase 0 artifact, never typed
    every path the prose names must exist
    the frontmatter key that withholds tools must be the one that works

Every one of those corresponds to a defect that shipped.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import ast
import itertools
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterator
from typing import ClassVar

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "skills/dependabot-audit"
SKILL = PLUGIN / "SKILL.md"

# Two classes here pin SKILL.md's tables against scripts' own vocabularies
# (`ci_state.py`'s merge states, `vendored.py`'s advisory places), so this file
# imports scripts. At module scope rather than inside the
# test: done lazily it passed only because `test_ci_state.py` had run first and
# left the path behind, and the class failed when run alone — an order-dependent
# green, which is the same defect as a guard that never fires.
sys.path.insert(0, str(PLUGIN / "scripts"))

# Names the skill is entitled to use without defining, so the forward-reference
# guard must not read them as outputs one phase owes another. `TMPDIR` joined them
# in 0.26.0: Phase 0 derives `$SCRATCH` under `${TMPDIR:-/tmp}` so the path is the
# same on every call, and macOS sets TMPDIR where Linux leaves it unset.
#
# `CLAUDE_PLUGIN_ROOT` is here on a different footing, and the comment used to say
# "the harness supplies them", which is measurably false — it is empty in every
# shell. What the harness supplies is the *substitution*, into `SKILL.md`'s text
# at load. So it resolves in this one file and the guard below is what keeps it
# there; everywhere else the plugin's scripts are reached through `$SCRIPTS`.
EXTERNAL = {"CLAUDE_PLUGIN_ROOT", "HOME", "PATH", "IFS", "TMPDIR"}

PHASE_HEADING = re.compile(r"^## Phase (\d+)\b", re.MULTILINE)
FENCE = re.compile(r"^```(\w*)\n(.*?)^```", re.MULTILINE | re.DOTALL)

# Shell only. jq and awk variables are lowercase or numeric ($req, $all, $2) and
# are deliberately outside this pattern — they are scoped to the line they appear
# on, not to the phase.
ASSIGNED = re.compile(r"(?:^|[\s(])([A-Z_][A-Z0-9_]*)=")
USED = re.compile(r"\$\{?([A-Z_][A-Z0-9_]*)\}?")

# `$SCRATCH/...` paths handed from one phase to another. `<` and `>` are in the
# class because `$SCRATCH/pr-<N>` is one of them.
SCRATCH_PATH = re.compile(r"\$SCRATCH/[A-Za-z0-9_.<>-]+")
MADE_BY_REDIRECT = re.compile(r">\s*\"?(\$SCRATCH/[A-Za-z0-9_.<>-]+)")
MADE_BY_WORKTREE = re.compile(
    # Flags may sit between `add` and the path (`--detach`, `-b <name>`).
    r"git worktree add\s+(?:-\S+\s+)*\"?(\$SCRATCH/[A-Za-z0-9_.<>-]+)"
)
# `discover.py --handoff FILE` writes the handoff itself, from the same read as the
# report (#168). Named narrowly: a generic `--out` would count reads as writes.
MADE_BY_FLAG = re.compile(r"--handoff\s+\"?(\$SCRATCH/[A-Za-z0-9_.<>-]+)")

# The fetched branch. Not preceded by a word character or a slash, so
# `$SCRATCH/pr-<N>` does not also read as a use of the ref.
REF_USED = re.compile(r"(?<![\w/])pr-<N>")
REF_MADE = re.compile(r"git fetch \S+ \"pull/<N>/head:pr-<N>\"")

# A path under the plugin root, as the prose names it when handing off to a
# script. Module-level because both the path-existence guard and `reachable()`
# read it, and two copies would drift.
PLUGIN_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_./-]+)")

# The same handoff as the reader now spells it outside Phase 0's bootstrap:
# `$SCRIPTS` is the Phase 0 output carrying this plugin's own `scripts/`. The
# optional `:?message` is bash's fail-on-unset, which the blocks use so an
# unsourced handoff stops rather than running `/ci_state.py`.
SCRIPTS_PATH = re.compile(r"\$\{?SCRIPTS(?::[^}]*)?\}?/([A-Za-z0-9_.-]+)")

# A reference the prose hands off to, e.g. `references/actions.md`.
REFERENCE = re.compile(r"references/([a-z0-9_-]+\.md)")


def phases(text: str) -> list[tuple[int, str]]:
    """(phase number, body) for each `## Phase N`, plus the preamble as -1."""
    marks = list(PHASE_HEADING.finditer(text))
    out = [(-1, text[: marks[0].start()])] if marks else []
    for i, mark in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out.append((int(mark.group(1)), text[mark.start() : end]))
    return out


def bash_blocks(body: str) -> list[str]:
    return [code for lang, code in FENCE.findall(body) if lang == "bash"]


def tables(body: str) -> list[list[str]]:
    """Contiguous runs of markdown table rows, one list per table.

    Phase 0's guidance is carried as much by its tables as by its prose, and a
    guard that scans the whole phase body cannot tell "this word appears
    somewhere" from "this word is a row in the table that decides the thing".
    """
    found: list[list[str]] = []
    current: list[str] = []
    for line in body.splitlines():
        if line.startswith("|"):
            current.append(line)
        elif current:
            found.append(current)
            current = []
    if current:
        found.append(current)
    return found


# A module that calls none of these executes nothing, so no string it holds can
# be a command — whatever that string happens to spell. `os` is deliberately not
# a module here: `verify_run.py` imports it for `os.environ`, and treating the
# import as capability would put every non-executing script back in scope.
_EXEC_MODULES = frozenset({"subprocess", "pty", "runpy", "multiprocessing"})
_EXEC_CALLS = (
    "subprocess.",
    "os.system",
    "os.popen",
    "os.exec",
    "os.spawn",
    "os.posix_spawn",
)


def _dotted(node: ast.AST) -> str:
    """`os.path.realpath` for the attribute chain, `""` for anything else."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def _can_execute(tree: ast.AST) -> bool:
    """Can this module run a command at all?

    Imports count as well as calls, because `from subprocess import run` leaves
    the call spelled `run(...)` with nothing dotted to match.
    """
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(a.name.split(".")[0] in _EXEC_MODULES for a in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] in _EXEC_MODULES:
                return True
        elif isinstance(node, ast.Call) and _dotted(node.func).startswith(_EXEC_CALLS):
            return True
    return False


def _code_only(source: str, *, printed: bool = True) -> str:
    """A Python module's executable text, with comments and docstrings removed.

    An AST round-trip drops comments for free; docstrings have to be taken off
    each scope explicitly. Both matter for the same reason: a guard asserting
    that a phase *asks GitHub which checks are required* must not be satisfied by
    a docstring that merely says so.

    `printed=False` additionally drops the string constants a script hands to
    `print()`. **That is for negative assertions only, and it is not the default.**
    What a script prints is output, not a call — `audit.py` tells the reader which
    command records the interpreter, and once `reachable()` began following
    scripts named in the ecosystem references, that sentence (then naming
    ``uv run python -V``) made the `--no-execute` guard fire on Phase 1: the guard
    that catches a phase *executing* the audited project, defeated by a phase
    *mentioning* it. Same failure the harness docstring names, one artifact over.

    It stays opt-in because printed text is exactly what several positive guards
    are about — Phase 6's hedge is asserted as `CONSISTENT WITH` in `reachable(6)`
    precisely so the hedge reaches the reader of the output and not only the
    reader of the prose. Stripping it by default silently retired that guard,
    which is how this parameter came to exist rather than a blanket rule.
    """
    tree = ast.parse(source)
    if not printed:
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "print"
            ):
                node.args = [
                    arg
                    for arg in node.args
                    if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str))
                ]
    for node in ast.walk(tree):
        if not isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        first = node.body[0] if node.body else None
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            node.body = node.body[1:] or [ast.Pass()]
    # #146. A script that executes nothing cannot carry a command in a string,
    # so its literals are prose and a guard must not read them as code. Adding
    # `verify_run.py` to Phase 7 made the `--no-execute` guard report that the
    # phase *builds the audited tree*, off a sentence explaining the trap the
    # script detects. 0.49.0 reworded the sentence; this fixes the reading.
    #
    # Only the literals of a non-executing module go. `subprocess.run(["uv",
    # "sync"])` carries its command in a string too, and that is the case the
    # guard exists for — measured: of the nine scripts, seven call
    # `subprocess.run` and keep every literal they hold.
    if not _can_execute(tree):
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                node.value = ""
    return ast.unparse(tree)


def _scripts_named_in(text: str) -> list[pathlib.Path]:
    """Every plugin script `text` invokes, under either spelling.

    Two exist because only one of them works in only one place. Phase 0
    bootstraps with `${CLAUDE_PLUGIN_ROOT}`, substituted into `SKILL.md`'s text at
    skill load; everything after it reads `$SCRIPTS` out of the handoff, because
    a file the harness never injects reaches the shell with the token intact and
    an empty variable.

    Kept in one function because `reachable()` and the path-existence guard both
    ask it, and because forgetting the second spelling is not a loud failure:
    converting Phase 6's `C=` line silently emptied `reachable(6)`, and four
    guards asserting on `ci_state.py`'s query went to matching nothing. That is
    the exact defect the `reachable()` docstring was written for, one spelling
    later.
    """
    found = []
    for rel in PLUGIN_PATH.findall(text):
        found.append(ROOT / rel)
    for name in SCRIPTS_PATH.findall(text):
        found.append(PLUGIN / "scripts" / name)
    return [p for p in found if p.suffix == ".py" and p.exists()]


def first_phase(hits: dict[str, list[int]], name: str) -> int:
    return min(hits[name])


class SkillHarness(unittest.TestCase):
    text: str
    phases: list[tuple[int, str]]
    shell: dict[int, str]

    @classmethod
    def setUpClass(cls):
        cls.text = SKILL.read_text(encoding="utf-8")
        cls.phases = phases(cls.text)
        # phase number -> the shell in it, concatenated
        cls.shell = {n: "\n".join(bash_blocks(body)) for n, body in cls.phases}

    def reachable(self, number: int, *, printed: bool = True) -> str:
        """What Phase N actually *runs*: its shell, plus every script it invokes.

        A guard that scans only the phase's own bash silently retires itself the
        moment the mechanism it protects moves into a script — and mechanising a
        phase is what this repo says to do when a trap keeps recurring, so that
        is not a hypothetical migration. Phase 6's query became `ci_state.py` and
        six guards would have gone green on an empty string.

        **Executable material only, never the prose.** The first version of this
        concatenated the phase body and immediately failed the `/protection`
        guard — on Phase 0's paragraph explaining why never to call that endpoint.
        A negative assertion over prose cannot tell a warning from an instruction,
        so it fires on the document that gets it right. These guards ask what a
        phase *calls*; the prose-content guards read the body directly and say so.

        One hop, deliberately, and not the whole repo: a guard that matches
        anything anywhere stops discriminating, which is how the `underivable`
        assertion once passed against the very prose it was written for.

        Scripts contribute their **code**, never their docstrings or comments —
        `_code_only` strips both. Mutation-checked and needed: `ci_state.py`'s
        module docstring names `isRequired`, `totalCount` and `check-runs` while
        explaining them, so deleting all three from the actual query left every
        guard green. A rule must not be satisfiable by a comment claiming it.

        **A script named in an ecosystem reference counts too.** Until 0.36.0
        this followed scripts named in `SKILL.md`'s own body and nowhere else,
        while `audit.py`, `gate_diff.py` and `changelog.py` are all invoked from
        `references/uv-lock.md` — so their code was in no phase's `reachable()`
        and a guard about any of them was reading the invocation line alone. That
        is the retirement this docstring warns about, sitting in the function
        that warns about it.
        """
        parts = [self.shell[number]]
        named = dict(self.phases)[number]
        for name, section in self._handoffs(number):
            del name
            parts.extend(bash_blocks(section))
            named += "\n" + section
        for path in _scripts_named_in(named):
            parts.append(_code_only(path.read_text(encoding="utf-8"), printed=printed))
        return "\n".join(parts)

    def _handoffs(self, number: int) -> list[tuple[str, str]]:
        """(filename, that file's `## Phase N` section) for each reference named.

        The ecosystem references are sectioned by phase precisely so this works:
        a phase hands off to `uv-lock.md` and `actions.md`, and the guard follows
        it to the matching section rather than to the whole file. Matching the
        whole file would let Phase 1's guard be satisfied by Phase 5's prose,
        which is the kind of slack that stops a guard discriminating.

        `report-template.md` carries no `## Phase N` headings, so it contributes
        nothing here — deliberately. It is cross-cutting, and a guard that swept it
        would match almost anything. A general `traps.md` used to sit in the same
        category; 0.17.0 retired it after measuring that no run ever fetched it.
        """
        found: list[tuple[str, str]] = []
        for name in REFERENCE.findall(dict(self.phases)[number]):
            ref = PLUGIN / "references" / name
            if not ref.exists():
                continue
            for n, section in phases(ref.read_text(encoding="utf-8")):
                if n == number:
                    found.append((name, section))
        return found

    def material(self, number: int) -> str:
        """Everything Phase N *says*: its body plus each reference's Phase N.

        The counterpart to `reachable`. Guards about what a phase asserts read
        this; guards about what it calls read `reachable`. Keeping them apart is
        what stops a negative assertion firing on a paragraph that warns against
        the very thing it forbids.
        """
        parts = [dict(self.phases)[number]]
        parts.extend(section for _, section in self._handoffs(number))
        return "\n".join(parts)

    def flat(self, number: int) -> str:
        """`material`, lowercased, with every run of whitespace collapsed to one
        space.

        `SKILL.md` is hard-wrapped, so any guard matching more than four or five
        words in a row is matching across a newline — and the wrap point moves
        whenever a word earlier in the paragraph changes. Three guards written
        the obvious way failed on their own fixed prose, and `.{0,400}` between
        two phrases silently matches nothing at all, because `re.search` has no
        DOTALL here. Flatten once, in the harness, rather than sprinkling the
        whitespace class through every guard.
        """
        return re.sub(r"\s+", " ", self.material(number)).lower()

    def _scan(self, pattern):
        """{match -> [phase numbers it appears in]}, in phase order."""
        found: dict[str, list[int]] = {}
        for number, code in sorted(self.shell.items()):
            for hit in pattern.findall(code):
                found.setdefault(hit, []).append(number)
        return found


class TestNoPhaseConsumesALaterPhase(SkillHarness):
    """The defect class that has shipped three times.

    Read in order — which is how the skill is meant to be read — a phase that
    uses something a later phase establishes cannot run. The failure is not
    silent, but the likely recovery is the model improvising, which is exactly
    what the phase ordering exists to prevent.
    """

    def test_no_variable_is_used_before_it_is_assigned(self):
        assigned = self._scan(ASSIGNED)
        used = self._scan(USED)
        for name, phases_using in used.items():
            if name in EXTERNAL:
                continue
            self.assertIn(name, assigned, f"${name} is used but never assigned")
            self.assertLessEqual(
                first_phase(assigned, name),
                min(phases_using),
                f"${name} is used in Phase {min(phases_using)} but first assigned in "
                f"Phase {first_phase(assigned, name)}",
            )

    def test_no_scratch_artifact_is_used_before_it_is_created(self):
        """The Phase 4 / Phase 5 worktree defect, and anything shaped like it."""
        made: dict[str, list[int]] = {}
        for number, code in sorted(self.shell.items()):
            for pattern in (MADE_BY_REDIRECT, MADE_BY_WORKTREE, MADE_BY_FLAG):
                for path in pattern.findall(code):
                    made.setdefault(path, []).append(number)
        for path, phases_using in self._scan(SCRATCH_PATH).items():
            self.assertIn(path, made, f"{path} is used but no phase creates it")
            self.assertLessEqual(
                first_phase(made, path),
                min(phases_using),
                f"{path} is used in Phase {min(phases_using)} but first created in "
                f"Phase {first_phase(made, path)}",
            )

    def test_the_pr_ref_is_fetched_before_any_phase_reads_it(self):
        """Phase 1 once read `pr-<N>` at a point where Phase 5 created it, so a
        literal reading audited the base branch instead of the PR."""
        fetched = [n for n, code in self.shell.items() if REF_MADE.search(code)]
        self.assertTrue(fetched, "no phase fetches pull/<N>/head:pr-<N>")
        reads = [n for n, code in self.shell.items() if REF_USED.search(code)]
        self.assertLessEqual(
            min(fetched),
            min(reads),
            f"pr-<N> is read in Phase {min(reads)} but fetched in Phase {min(fetched)}",
        )


class TestNoRepoSpecificLiterals(SkillHarness):
    """Phase 6 shipped one repo's required check names in a runnable snippet.

    Reused literally against a repo whose checks are named anything else, the
    match yields nothing for every context — which is indistinguishable from "no
    required checks configured". Phase 6 then verifies nothing while the report
    asserts CI was checked. Counting rows does not catch it, because the count
    still agrees with the wrong list.
    """

    # Two or more quoted literals inside brackets: a hardcoded list.
    LITERAL_LIST = re.compile(r"\[\s*\"[^\"]+\"\s*,\s*\"[^\"]+\"")

    def test_no_bash_block_hardcodes_a_list_of_names(self):
        for number, code in sorted(self.shell.items()):
            for hit in self.LITERAL_LIST.findall(code):
                # A visible placeholder is the convention everywhere else in the
                # file — `<N>`, `<ci>.yml`, `$DEFAULT` — and is fine here too.
                self.assertIn(
                    "<",
                    hit,
                    f"Phase {number} hardcodes a list where a placeholder or a "
                    f"Phase 0 artifact belongs: {hit}",
                )

    def test_phase_6_asks_the_api_which_contexts_are_required(self):
        """The structural half: the list is never authored, at any tier.

        This replaces an assertion that Phase 0 wrote `$SCRATCH/required.txt` and
        Phase 6 read it. That file is gone — it came from an `admin`-only call
        whose failure `gh` writes to *stdout*, so on a repo the auditor does not
        administer it held an error body that read as "no required checks". The
        property being guarded is unchanged: the required set comes from GitHub,
        not from the model. `isRequired` is that answer, and it is readable at
        `pull`.
        """
        self.assertIn(
            "isRequired",
            self.reachable(6),
            "Phase 6 must ask the API which contexts are required, not derive a list",
        )

    def test_no_phase_reads_required_checks_from_branch_protection(self):
        """The `admin`-only endpoint 404s without admin, and the body is stdout.

        A bare 404 is indistinguishable from an unprotected branch, so a redirect
        of this call produces a well-formed artifact asserting the opposite of the
        truth. Verified against a repo enforcing three required checks.
        """
        for number, _ in self.phases:
            self.assertNotIn(
                "/protection",
                self.reachable(number),
                f"Phase {number} calls branch protection for the required checks; "
                f"it needs admin and fails into a plausible value without it",
            )

    def test_phase_0_proves_the_merge_base_is_the_branch_point(self):
        """`git merge-base` always returns a commit, even a badly wrong one.

        When the base branch is force-pushed under an open PR the merge base
        falls back to a much older shared ancestor, and every later phase
        consumes it as fact: Phase 1's gate fires on files the bump never
        touched, and Phase 4 measures a tree the PR would never land on.
        Observed on a two-file bump whose merge-base diff was 14 files.

        `gh pr view --json files` is not a cross-check — GitHub computes the PR's
        file list from the merge base too, and agrees with the wrong answer.
        """
        reachable = self.reachable(0)
        self.assertIn(
            "base_ref_force_pushed",
            reachable,
            "Phase 0 must check whether the base branch was rewritten; a merge "
            "base cannot tell you on its own",
        )
        self.assertRegex(
            reachable,
            r"pulls/\{number\}/commits|pulls/<N>/commits|\$BASE_SHA\.\.pr-<N>",
            "Phase 0 must read the commits above the base; a genuine bot PR is "
            "one commit by the bot, and that is the corroborating signal",
        )
        self.assertIn(
            "parents",
            reachable,
            "and it must count parents: a two-parent commit is someone merging "
            "the base INTO the branch, where the merge base is still correct and "
            "the substitutions must not fire",
        )

    def test_a_rewritten_base_falls_back_to_the_bots_own_commit(self):
        """The substitute has to be named, or the gate fires on a stale base.

        Halting is the wrong response to a rewritten base: it stops the audit for
        a reason that is not true, and reads in the report exactly like a bump
        that reaches into source.
        """
        self.assertIn(
            "reads the bot's own commits",
            self.text,
            "the fallback diff for a rewritten base must be the bot's own commit",
        )

    def test_no_phase_reads_required_checks_from_the_rules_endpoint(self):
        """Readable without admin, which is exactly what makes it a trap.

        `/rules/branches/<b>` reports rulesets only. Classic branch protection is
        invisible to it, so an empty result manufactures a false "nothing
        enforced" finding on a repo that enforces plenty.
        """
        for number, _ in self.phases:
            self.assertNotIn(
                "/rules/branches",
                self.reachable(number),
                f"Phase {number} reads the rules endpoint, which cannot see "
                f"classic branch protection and returns [] on a protected branch",
            )


class TestEveryPhaseCarriesBothEcosystems(SkillHarness):
    """A phase written for one ecosystem silently assumes it for the other.

    The supported surface is `uv.lock` and GitHub Actions. Phases 1-6 all do
    ecosystem-specific work, and the failure mode is not that the actions method
    is wrong — it is that the phase reads as though only lockfiles exist, so the
    model either skips it or invents a method.

    "Not applicable" is itself an assertion, and one shipped false: three places
    in this repo stated that GitHub Actions has no vulnerability database. GHSA
    carries an `actions` ecosystem, and a Phase 3 that believed the claim skipped
    a real check. Hence a question per phase and a method per ecosystem, rather
    than a phase that applies to one and is marked N/A for the other.
    """

    WORKING_PHASES = (1, 2, 3, 4, 5, 6)

    def test_no_phase_is_written_for_only_one_ecosystem(self):
        bodies = dict(self.phases)
        for n in self.WORKING_PHASES:
            self.assertIn(
                "actions",
                bodies[n].lower(),
                f"Phase {n} does ecosystem-specific work but never mentions "
                f"actions, so it reads as though only lockfiles exist",
            )

    def test_phase_3_names_an_advisory_source_for_actions(self):
        """The claim that there is none was false, and skipped a real check."""
        self.assertIn(
            "ecosystem=actions",
            self.reachable(3),
            "Phase 3 must name the GHSA advisory source for actions",
        )

    def test_phase_3_records_the_osv_version_trap_for_actions(self):
        """The obvious port of the uv.lock query reports clean on a compromise.

        OSV carries the actions advisories but its entries have no usable version
        ranges, so a version-qualified query returns empty. Measured against
        tj-actions/changed-files: package-only returns 2, every version-qualified
        form returns 0 — including 0.0.0, which a working range check would match.
        """
        phase3 = dict(self.phases)[3].lower()
        self.assertIn(
            "tj-actions/changed-files",
            phase3,
            "Phase 3 must keep the measured case behind the OSV version trap; "
            "without it the warning reads as caution rather than a result",
        )


class TestEveryHandoffLands(SkillHarness):
    """A phase that points at a reference section which does not exist.

    The ecosystem method moved out of `SKILL.md` in 0.15.0, which buys back
    roughly a third of the tokens a run loads — and converts every one of those
    methods from *text the model already has* into *text the model must go and
    fetch*. That trade is only sound while the pointer resolves.

    The failure is quiet in the worst way: a phase reading "see
    `references/actions.md` § Phase 4" against a file with no Phase 4 section
    leaves the model with a question, a promise, and nothing to answer it with —
    and the likeliest recovery is improvising a method, which is the exact
    failure the ecosystem boundary exists to prevent.

    Both halves are asserted because they fail independently: renaming a section
    breaks the target, and dropping a mention breaks the pointer.
    """

    # Phases doing ecosystem-specific work. Phase 6 is ecosystem-independent by
    # construction and stays off the list.
    #
    # Phase 2 joined in 0.30.0. Its uv answer used to be nothing but the Phase 1
    # script's `latest` line, which is why it was exempt — but the scope half of
    # the phase is per-ecosystem and always was: a vendored crate is read out of
    # a wheel's SBOM, a moving major tag out of a `compare`. Both had a home in
    # `actions.md` and only one had one anywhere.
    # `pre-commit.md` joined in 0.38.0 (#109). Adding it here rather than writing
    # a second guard is the point of this list existing: the next ecosystem is
    # one string, and every phase is then checked in both directions for free.
    SPLIT_PHASES = (1, 2, 3, 4, 5)
    ECOSYSTEMS = ("uv-lock.md", "actions.md", "pre-commit.md")

    def test_every_split_phase_names_both_ecosystem_references(self):
        for number in self.SPLIT_PHASES:
            named = set(REFERENCE.findall(dict(self.phases)[number]))
            for ecosystem in self.ECOSYSTEMS:
                self.assertIn(
                    ecosystem,
                    named,
                    f"Phase {number} does ecosystem-specific work and never hands "
                    f"off to {ecosystem}, so that ecosystem's method is unreachable "
                    f"from the phase that needs it",
                )

    def test_every_named_reference_has_the_section_it_is_pointed_at(self):
        for number in self.SPLIT_PHASES:
            landed = {name for name, _ in self._handoffs(number)}
            for ecosystem in self.ECOSYSTEMS:
                self.assertIn(
                    ecosystem,
                    landed,
                    f"Phase {number} points at {ecosystem} but that file has no "
                    f"`## Phase {number}` section to land in",
                )

    def test_the_retired_reference_is_named_nowhere(self):
        """`ecosystems.md` was split, not kept. A stale pointer reads as content."""
        for doc in [SKILL, *sorted((PLUGIN / "references").glob("*.md"))]:
            self.assertNotIn(
                "ecosystems.md",
                doc.read_text(encoding="utf-8"),
                f"{doc.name} still points at the retired ecosystems.md",
            )


class TestTheMergeBaseSurvivesThePRHavingLanded(SkillHarness):
    """`$BASE_SHA` collapses onto `$HEAD_SHA` the moment the PR merges.

    A merged PR's head is an ancestor of the default branch, so the merge base of
    the two is the head itself. Nothing raises: Phase 1's scope diff comes back
    empty, Phase 4's `base-<N>` worktree is the PR's own tree — reinstating the
    defect 0.6.0 exists to prevent — and Phase 6 cross-checks the head against
    itself, which labels every red check pre-existing.

    Measured on `cli/cli`'s merged bumps #14147, #14091, #13981 and #14049:
    `git merge-base trunk pr-<N>` returns the head for all four, and the scope
    diff is 0 files where GitHub reports 4, 2, 3 and 2. Taken from `baseRefOid`
    it is those four numbers, and on open PR #14148 both forms return the same
    commit — so the correction is a no-op wherever the old form worked.

    Auditing a merged PR is supported, not an edge case: Phase 6 has a row for
    it, the ecosystem references have a paragraph, and CONTRIBUTING's gate asks for
    one before every method change.
    """

    def test_the_base_commit_comes_from_the_pr_rather_than_the_local_branch(self):
        reachable = self.reachable(0)
        self.assertIn(
            "merge_base_commit",
            reachable,
            "Phase 0 must take the base commit from GitHub's compare endpoint — "
            "it is right whether or not the PR has landed, where a merge base "
            "against $DEFAULT is the PR's own head once it has. Asserted on the "
            "field, not on a name that also appears as a display label.",
        )
        self.assertNotRegex(
            reachable,
            r"git merge-base",
            "no local merge base at all: the form that collapses is only "
            "distinguishable from the form that does not by which ref is on the "
            "left, which is exactly the distinction that shipped wrong",
        )


class TestTheActionsScopeGateKeysOnTheLine(SkillHarness):
    """Phase 1's gate said "a single workflow file". Bumps are not.

    An action is pinned in every workflow that uses it, so an ordinary bump
    rewrites all of them, and a grouped bump rewrites several actions at once.
    Measured on `cli/cli`, all three merged: #14091 two files, #13981 three,
    #14147 four — and every changed line across them is a `uses:` line or its
    trailing version comment.

    A gate phrased as a file count refuses the ordinary case and stops the audit
    before Phase 4, and its report reads exactly like a bump reaching into
    source. The invariant is the kind of line, which holds at any file count.
    """

    def test_the_gate_names_the_kind_of_line_rather_than_a_file_count(self):
        self.assertIn(
            "uses:",
            dict(self.phases)[1],
            "Phase 1's gate must express the actions scope as the lines the diff "
            "may touch; a count of files refuses every multi-workflow bump",
        )


class TestCurrencySeparatesLagFromAHold(SkillHarness):
    """Dependabot now withholds a new release for three days, by default.

    Phase 2's test for lag was the publish timestamp: a version published before
    the PR opened is one the bot had not seen yet. Since 2026-07-14 that
    inference is false by default — version updates wait until a release is three
    days old, no `cooldown:` block required, and nothing in the PR says so.
    Security *updates* are exempt from the wait; a version update whose changelog
    carries a privately disclosed fix is not, and that is the case Phase 2 exists
    for.

    Measured on `cli/cli` #13996, opened 2026-07-28T14:06Z proposing
    `gh-aw-actions/setup-cli` 0.83.2 -> 0.83.3, under `cooldown: default-days: 3`:
    upstream 0.83.4 had been published 2026-07-27T09:07Z, 29 hours earlier, and
    the bot proposed it itself two days later in #14018. Read as lag, that gap
    buys a follow-up branch that hand-overrides the hold and lands the release
    the bot is deliberately waiting on.
    """

    def test_phase_2_knows_a_gap_can_be_a_configured_hold(self):
        self.assertIn(
            "cooldown",
            dict(self.phases)[2].lower(),
            "Phase 2 must rule out the cooldown before calling a gap lag; the "
            "publish timestamp stopped separating the two on 2026-07-14",
        )


class TestARedCheckIsAttributedBeforeItCarriesTheVerdict(SkillHarness):
    """Phase 6 reported conclusions and never asked whether the bump caused them.

    Observed on `BIRSAx2/mdcat` #6: `test (ubuntu-latest)` red beside two green
    siblings, which reads as a bump breaking one platform. It was a rustdoc
    intra-doc-link error under `#[deny(warnings)]`, failing identically on the
    base. A Hold driven by that row would have been correct by accident and
    unfalsifiable — every cell true, the causal claim never established.

    The same family as the rewritten base and the hand-joined required list: a
    row that is individually accurate and collectively misleading. It is also the
    direction that costs least to be wrong in, so it draws the least scrutiny — a
    false Hold looks conservative.
    """

    def test_the_comparison_point_is_the_commit_the_bot_branched_from(self):
        """`$BASE_SHA` is the wrong input, and the live run is what proved it.

        The first version of this asserted Phase 6 read `$BASE_SHA`. Run against
        the PR the finding came from, that is wrong in the direction the whole
        section exists to prevent. `mdcat` #6 carries a *human* commit under the
        bot's, so its four candidate comparison points disagree: the bot's parent
        is `failure` (pre-existing, the answer), the merge base has no such check
        at all, and the base branch's tip is `success` — which would have
        produced the false Hold.

        `pr-<N>^` is `$BASE_SHA` for a genuine one-commit bot PR, so this costs
        nothing in the ordinary case and is right in the case that is not.

        Asserted on what Phase 6 *hands* the comparison, not on the string
        appearing somewhere reachable. Mutation-checked and needed: `ci_state.py`
        spells `pr-<N>^` in the basis text it prints, so a phase that derived the
        parent wrongly and described it correctly passed the looser form. The
        same trap as the `underivable` guard, one artifact along.
        """
        shell = self.shell[6]
        self.assertRegex(
            shell,
            r"pr-<N>\^",
            "Phase 6 must derive the bot's own parent; the merge base attributes "
            "to the bump whatever happened on the branch beneath it",
        )
        self.assertNotRegex(
            shell,
            r"--parent\s+\"?\$BASE_SHA",
            "the merge base is the cross-check, never the comparison point — that "
            "substitution is defect #25, and it produced a false Hold on the one "
            "PR it had been run against",
        )

    def test_the_base_query_reads_check_runs_not_the_workflow_list(self):
        """`gh run list --json name` answers a different question.

        It returns the *workflow* name — one row reading `CI` — while the rollup
        contexts Phase 6 reads are job names like `test (ubuntu-latest)`. Matching
        one against the other yields nothing for every matrix job, and an empty
        result reads as "no run at the base", which marks it underivable. So the
        obvious query fails in precisely the direction this section exists to
        correct. Measured on a repo whose five contexts are `Test (Python 3.11)`
        through `Lint & type-check`: `gh run list --json name` returns a single
        `CI`; `commits/<sha>/check-runs` returns all five by context name.
        """
        self.assertIn(
            "check-runs",
            self.reachable(6),
            "the base conclusions must come from the endpoint keyed by check name",
        )
        self.assertNotRegex(
            self.reachable(6),
            r"gh run list[^\n]*\$BASE_SHA",
            "gh run list reports workflow names, so a per-check match against it is "
            "empty for every matrix job",
        )

    def test_a_base_with_no_run_is_underivable_rather_than_attributable(self):
        """Phase 0's third state, in the phase most able to lose it.

        The base may predate the workflow, or its run may have aged out. Both are
        "could not check", and collapsing them into "not pre-existing" hands the
        red row back to the bump by default.

        Asserted on the phrase rather than on "underivable" alone: that word was
        already in Phase 6 for `mergeStateStatus: UNKNOWN`, so the looser check
        passed against the prose that had this defect.
        """
        phase6 = dict(self.phases)[6].lower()
        self.assertIn(
            "no run at the base",
            phase6,
            "Phase 6 must name the case where the base has no run to compare against",
        )
        self.assertIn("underivable", phase6, "and give it Phase 0's third state")


class TestTheAttributableLabelIsHedgedLikeTheOthers(SkillHarness):
    """The only label that produces a Hold said the least about its evidence.

    #25 gave Phase 6 the base comparison and three labels. `PRE-EXISTING` ships
    with a caveat, `underivable` gets a paragraph, and `ATTRIBUTABLE` was a bare
    assertion. Observed on `fpga-board-sim` #332, `actions/checkout` 7.0.0 ->
    7.0.1: `Board-data drift` red at the head, green at `pr-332^`, every cell
    true — and the failing job re-syncs generated board sources from **other
    people's repositories** through the API and requires a zero diff. The cause
    was an upstream ref moving, fixed in that repo's own #335 and #336.

    `pr-332^` is from 2026-07-23T20:07:40Z and the head from
    2026-07-27T13:09:25Z: **3d 17h**. `PRE-EXISTING` survives that gap — if the
    check was already red, the bump is exonerated regardless of what else moved.
    `ATTRIBUTABLE` does not: green-then-red across 3d 17h is consistent with the
    bump, with an upstream change, with a runner image roll, or with a flake, and
    the comparison distinguishes none of them. The two labels are not equally
    strong evidence and were presented as though they were.

    This is #25's own argument pointed the other way, and no Hold fired only
    because `Board-data drift` is not a required check. Had the repo marked it
    required, Phase 7's table would have Held a security backport released across
    six majors inside 34 minutes, on an upstream board-data change. The guard was
    the audited repo's branch-protection configuration, not the procedure.
    """

    def _attribution_row(self) -> str:
        for table in tables(dict(self.phases)[6]):
            for row in table:
                if "**attributable**" in row.lower():
                    return row
        self.fail("Phase 6 has no attributable row")

    def test_the_row_does_not_read_as_a_licence_to_hold(self):
        row = self._attribution_row().lower()
        self.assertIn(
            "both commits",
            row,
            "the pre-existing row already tells the reader what it must not do; "
            "the attributable row is the one that can carry a Hold and said "
            "least — it has to name the read that would settle causation",
        )

    def test_the_interval_the_comparison_spans_reaches_the_reader(self):
        """Minutes apart on a one-commit bot PR is a strong claim; most of a week
        is not. Both print the same sentence without it."""
        self.assertIn(
            "interval",
            dict(self.phases)[6].lower(),
            "Phase 6 must say that the interval qualifies the claim",
        )
        self.assertIn(
            "CONSISTENT WITH",
            self.reachable(6),
            "and the script has to print the hedge, or it lives only where the "
            "reader of the output never sees it",
        )

    def test_phase_7s_hold_row_does_not_assert_causation_by_itself(self):
        """The row that turns an attributable red into a bare **Hold**.

        Selected on the *verdict* cell and not on the word "attributable"
        anywhere in the row, and checked for every match rather than the first.
        The looser version took whichever attributable row came first in the
        table and stopped, so a later row inserted above it -- the stale-base
        pair, whose whole content is "do not report this as attributable" --
        satisfied the guard on behalf of the row it was written for.
        """
        found = 0
        for table in tables(dict(self.phases)[7]):
            for row in table:
                cells = [c.strip().lower() for c in row.split("|")]
                if len(cells) < 3 or "attributable" not in cells[1]:
                    continue
                if not cells[2].startswith("**hold**"):
                    continue
                found += 1
                self.assertIn(
                    "both commits",
                    row.lower(),
                    "an evidence table saying a check is red — true — while "
                    "implying a cause it never established is the same "
                    "family as the rewritten base and the hand-joined "
                    "required list, and this is the row that acts on it",
                )
        self.assertTrue(found, "Phase 7 has no verdict row for an attributable red check")


class TestPhase5SaysWhatItActuallyExercised(SkillHarness):
    """`--locked` checks every fork; the install materialises one of them.

    `uv sync --locked` asserts the whole lockfile is consistent with the
    manifest, across every `resolution-markers` fork, and Phase 1 verifies every
    fork's artifacts **of the packages it audits** — which is the changed set,
    not the lockfile. The install then covers only the resolution matching the
    interpreter present — so a green row on 3.14 says nothing about whether the
    3.11 fork's artifacts fetch or install, and nothing in the report
    distinguished the two.

    The unqualified version of that sentence stood here until 0.32.0 and was the
    same claim the reference made; #88 is what it cost.

    Phase 5 already insists the row name *which install* ran. The same rule was
    not applied to the interpreter, where it matters more.
    """

    def test_the_interpreter_is_read_from_the_synced_environment(self):
        """The auditor's own `python3` need not be the one uv chose.

        This guard used to pin `uv run python -V`, and that form is unsafe:
        measured 2026-09-19, `uv run` syncs first -- installing the project
        editable, which runs the PR's build backend -- and the block carried no
        `$MAY_EXECUTE` gate. `--no-sync` instead builds an empty `.venv` and
        reports its Python. The environment's own interpreter can do neither.
        """
        runs = self.reachable(5)
        self.assertIn(
            ".venv/bin/python -V",
            runs,
            "Phase 5 must record the interpreter that produced the row, from inside "
            "the environment rather than from the shell that ran the audit",
        )
        self.assertNotIn(
            "uv run python -V",
            runs,
            "`uv run` syncs before it runs, so asking it which environment was built "
            "builds one -- executing the project's build backend",
        )

    def test_the_failing_forms_are_named_only_where_they_are_measured_failing(self):
        """0.45.0 fixed the block and left three sites recommending the same form.

        The guard above reads what Phase 5 *executes*. A sentence in `SKILL.md`,
        the qualifier table in `uv-lock.md` and the forked-package advice
        `audit.py` prints are none of those, so all three went on saying
        `uv run python -V` after the release that measured it building the
        environment it asks about. Found by replaying `fpga-board-sim` #437
        against 0.45.0 (round twenty-two).

        So this reads every shipped file whole, printed strings and prose
        included: each failing form may appear only in the row of the table that
        records it failing. Whitespace is flattened first because `SKILL.md` is
        hard-wrapped, and a phrase split across a line break is invisible to a
        line-by-line match.
        """
        where_measured = {
            "uv run python -V": "| `uv run python -V` | **builds one**",
            "uv run --no-sync python -V": "| `uv run --no-sync python -V` | creates an **empty**",
        }
        offenders = []
        for path in sorted(PLUGIN.rglob("*")):
            if path.suffix not in {".md", ".py"}:
                continue
            flat = re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))
            for form, row in where_measured.items():
                extra = flat.count(form) - flat.count(row)
                if extra > 0:
                    offenders.append(f"{path.relative_to(PLUGIN)}: {form} x{extra}")
        self.assertEqual(
            offenders,
            [],
            "a form measured to fail is recommended somewhere other than the table that says so",
        )

    def test_the_package_list_is_pinned_to_that_environment(self):
        """With no `.venv`, a bare `uv pip list` exits 0 listing uv's own managed
        Python -- a different environment, reported as this one."""
        self.assertIn("uv pip list --python .venv/bin/python", self.reachable(5))

    def test_the_forks_that_were_only_verified_are_named(self):
        phase5 = self.material(5).lower()
        self.assertIn(
            "resolution-markers",
            phase5,
            "Phase 5 must say that a lockfile can fork, or the single install reads "
            "as covering every pin",
        )
        self.assertIn(
            "only verified",
            phase5,
            "the asymmetry is the finding: every fork verified, one installed. "
            "Naming the mechanism without it still leaves the row overstating",
        )

    def test_the_quoted_script_output_is_what_the_script_prints(self):
        """The prose points the reader at a line `audit.py` emits.

        A cross-artifact check, in the same family as "every path the prose names
        must exist": reword the script and the quotation goes stale, sending the
        reader to look for a line that is no longer there.

        The quotation is *read out of the prose* rather than written here as a
        third copy. Hardcoding it meant the literal lived in two places and this
        test passed by agreeing with itself; derived, a reworded script fails
        until the reference is brought along, which is the coupling it exists for.
        """
        # Fenced blocks first: ``` pairs off against the inline spans and drags
        # the scan out of alignment, which reads as "the prose stopped quoting
        # it". The quotation has to be in prose anyway — a heading named inside
        # a bash block is not the reader being told where to look.
        phase5 = re.sub(r"```.*?```", "", self.material(5), flags=re.DOTALL)
        # Whitespace-collapsed on both sides: the quotation wraps across a line
        # in the Markdown, and a guard that a reflow can break is one that gets
        # deleted rather than fixed.
        quoted = [
            " ".join(q.split())
            for q in re.findall(r"`([^`]+)`", phase5)
            if q.lstrip().startswith("forked packages")
        ]
        self.assertEqual(
            len(quoted), 1, "Phase 5 should quote audit.py's fork heading exactly once"
        )
        script = " ".join((PLUGIN / "scripts/audit.py").read_text(encoding="utf-8").split())
        self.assertIn(
            quoted[0],
            script,
            "Phase 5 quotes a line audit.py no longer prints",
        )

    def test_the_prose_names_both_groups_the_script_prints(self):
        """The fork list is lockfile-wide and split; the prose must carry both.

        Widening the list without the split is what produced the defect it fixes:
        an unaudited fork printed beside audited ones, and a report that called
        it "verified by Phase 1". The heading a reader has to *not* misread is
        the unaudited one, so that is the one held here.
        """
        script = (PLUGIN / "scripts/audit.py").read_text(encoding="utf-8")
        self.assertIn("NOT audited by this run", script)
        self.assertIn(
            "NOT audited by this run",
            self.material(5),
            "Phase 5 must name the group heading whose rows it forbids calling verified",
        )

    def test_an_unaudited_fork_is_not_described_as_verified(self):
        """The reference modelled the exact wrong sentence.

        `audit.py` only ever audits the changed set, so "the 3.11 fork of
        `rpds-py` was verified but not installed" — about a package no bump
        touched — asserts a check that never ran. It was the example row, and a
        real #365 report reproduced it almost verbatim.
        """
        phase5 = self.flat(5)
        self.assertNotIn(
            "fork of `rpds-py` was verified",
            phase5,
            "the example sentence claims Phase 1 verified an unchanged package",
        )
        self.assertIn(
            "neither audited nor installed",
            phase5,
            "the worked example must model the unaudited-fork wording, not the verified one",
        )


class TestPhase5SalvagesARefusedNoBuild(SkillHarness):
    """A refused `--no-build` has one documented answer, not two improvised ones.

    `uv sync --locked --no-build --no-install-project` fails when a *dependency*
    ships only an sdist, and the reference described that as an accepted loss.
    Two consecutive replays of `fpga-board-sim` #365 then handled the same
    refusal differently: round 10 fell back to a plain `uv sync --locked` and
    dropped the wheels claim entirely, round 11 improvised `--no-build-package`
    for 36 of 38 packages. Both are defensible readings, which is the defect —
    Phase 5's own text says "'Frozen install passed' is not the same claim in
    the two cases", so this row must not be non-deterministic across runs.

    Held structurally, per the 0.31.0 lesson: a guard that only asks whether the
    phase *mentions* `--no-build-package` passes against a sentence that never
    elicits the call. The block has to build the exclusion and run the sync.
    """

    def _salvage_block(self) -> str:
        for _, section in self._handoffs(5):
            for block in bash_blocks(section):
                if "--no-build-package" in block:
                    return block
        self.fail("Phase 5 documents no block that runs the narrowed --no-build")

    def test_the_salvage_is_a_whole_invocation_not_a_flag_to_mention(self):
        block = self._salvage_block()
        self.assertIn("uv sync --locked", block, "the salvage has to reach an actual sync")
        self.assertIn(
            "uv.lock",
            block,
            "the exclusion list is derived from the lockfile; a hand-written list is "
            "the improvisation this replaces",
        )

    def test_the_salvage_excludes_the_wheeled_packages_not_the_offender(self):
        """The inverse is the easy mistake and it is a no-op.

        `--no-build-package <offender>` refuses the build that was already
        failing. The recipe has to name every package that *has* a wheel, so the
        offenders are the only source builds left.

        The documented snippet is **run**, against a lockfile with a known
        sdist-only package, rather than matched for substrings. Inverting the
        condition to `not p.get("wheels")` leaves every substring in place — a
        pattern-matching guard cannot tell this recipe from the one that does
        nothing, which is the distinction the whole issue is about.
        """
        match = re.search(r"<<'PY'\n(.*?)\nPY\n", self._salvage_block(), re.DOTALL)
        if match is None:
            self.fail("the salvage derives its list with an embedded PY heredoc")
        snippet = match.group(1)

        # Every `source` kind uv 0.12.7 was observed to emit, so the local/remote
        # split is falsifiable here rather than asserted: `url` carries wheels and
        # must be excluded, `directory` and `editable` must not be.
        lock = """
[[package]]
name = "wheeled-one"
version = "1.0"
source = { registry = "https://pypi.org/simple" }
wheels = [{ url = "https://x/w1-1.0-py3-none-any.whl", hash = "sha256:aa", size = 1 }]

[[package]]
name = "sdist-only"
version = "2.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://x/s-2.0.tar.gz", hash = "sha256:bb", size = 1 }

[[package]]
name = "url-wheeled"
version = "3.0"
source = { url = "https://x/u-3.0-py3-none-any.whl" }
wheels = [{ url = "https://x/u-3.0-py3-none-any.whl", hash = "sha256:cc", size = 1 }]

[[package]]
name = "git-built"
version = "4.0"
source = { git = "https://example.invalid/g" }

[[package]]
name = "path-dep"
version = "5.0"
source = { directory = "vendor/path-dep" }
wheels = [{ url = "https://x/p-5.0-py3-none-any.whl", hash = "sha256:dd", size = 1 }]

[[package]]
name = "half-forked"
version = "6.0"
source = { registry = "https://pypi.org/simple" }
resolution-markers = ["python_full_version >= '3.11'"]
wheels = [{ url = "https://x/h-6.0-py3-none-any.whl", hash = "sha256:ee", size = 1 }]

[[package]]
name = "half-forked"
version = "0.9"
source = { registry = "https://pypi.org/simple" }
resolution-markers = ["python_full_version < '3.11'"]
sdist = { url = "https://x/h-0.9.tar.gz", hash = "sha256:ff", size = 1 }

[[package]]
name = "the-project"
version = "0.1.0"
source = { editable = "." }
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "uv.lock"
            path.write_text(lock, encoding="utf-8")
            done = subprocess.run(
                [sys.executable, "-", str(path)],
                input=snippet,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(done.returncode, 0, done.stderr)
        total, *wheeled = done.stdout.split()
        self.assertEqual(
            wheeled,
            ["wheeled-one", "url-wheeled"],
            "the exclusion list is every REMOTE package that has wheels. `sdist-only` "
            "and `git-built` are the concessions; `half-forked` has a fork with no "
            "wheel so uv must build it; `path-dep` and `the-project` are local and "
            "must never be excluded, whatever they carry",
        )
        self.assertEqual(
            total,
            "5",
            "the denominator counts PACKAGES, not lockfile blocks: five remote "
            "packages across six blocks, because `half-forked` is forked. Counting "
            "blocks inflates the row and passes the duplicate to "
            "--no-build-package twice",
        )

    def test_the_boundary_is_stated_with_the_recipe(self):
        """The narrowing proves less than a true `--no-build`, and a row that
        does not say so overstates in the direction this phase exists to stop."""
        material = self.material(5)
        self.assertIn(
            "fails fast",
            material,
            "uv names one refused package per run, so the reader needs to know it may "
            "have to re-run rather than concluding the set is complete",
        )
        self.assertRegex(
            material,
            r"[Pp]roves less than a true `--no-build`",
            "the conceded package's build code did run; the report must not read as "
            "'no third-party build code ran'",
        )


class TestTheScopeGateIsAboutTheBumpNotTheBranch(SkillHarness):
    """Phase 1 gated on the union of every commit above the base.

    A bot PR's branch is not always all bot. On `fpga-board-sim` #334 a
    maintainer landed `style: reformat docs for ruff 0.16's markdown code-fence
    formatting` on the bot's own branch so a required check would pass again —
    correct, and necessary. Phase 0 read the authorship of all three commits
    above the base and printed `HUMAN` against two of them; Phase 1 consumed
    none of that, took its diff from the merge base, saw eight files, and Held.

    An output derived early and then dropped — the inverse of the
    forward-reference defect this suite was built for.

    The cost is not only the verdict. The gate stops the audit **before Phase
    4**, and Phase 4 was the phase that would have measured that bump: ruff
    0.15.22 -> 0.16.0, this plugin's founding Phase 4 observation, occurring for
    real. The base worktree was built and the measurement was available.
    """

    def test_phase_1_gates_on_the_bots_own_commits(self):
        """Moved from the shell to the prose in 0.29.0, with the rule itself.

        The block used to iterate `$BOT_COMMITS` and the reader judged the file
        list; `discover.py` derives both now, so what `SKILL.md` still owes the
        reader is *which diff the gate was taken from* — the claim the report
        makes. `test_discover.py` holds the mechanism.
        """
        self.assertIn(
            "$BOT_COMMITS",
            dict(self.phases)[1],
            "the gate's invariant is 'did the bump reach past the manifest and "
            "lockfile', not 'did this branch' — and only the bot's commits are "
            "the bump",
        )
        self.assertIn(
            "$SCOPE_GATE",
            self.shell[1],
            "and the phase has to read the derived answer, or the gate is stated "
            "and never consulted",
        )

    def test_the_human_half_reaches_phase_1_too(self):
        """Reporting it is the other half of the fix: a maintainer commit on the
        branch is a real thing a reader needs before merging. Suppressing it
        would trade a false Hold for a silent omission."""
        self.assertIn(
            "$HUMAN_COMMITS",
            self.shell[1],
            "the split has two halves and dropping the second one reports less than the union did",
        )

    def test_an_underivable_split_falls_back_rather_than_passing_empty(self):
        """`for c in $BOT_COMMITS` over an empty string iterates zero times, so
        the file list is empty and the gate passes **trivially**. That is worse
        than the false Hold it replaces: a gate that reports clean rather than
        erroring, on the one phase whose entire job is to refuse."""
        phase1 = dict(self.phases)[1].lower()
        self.assertIn(
            "underivable",
            phase1,
            "Phase 0's third state applies to the split too; an unset list is not an empty one",
        )
        self.assertIn(
            "$base_sha..pr-<n>",
            phase1,
            "and the fallback has to name the whole-diff gate it falls back to",
        )


class TestTheRepoConfigIsReadAtARef(SkillHarness):
    """Phase 0 read the repo's gate list out of whatever was checked out.

    Every other Phase 0 output is pinned to the PR, and the lockfile reads in
    `references/uv-lock.md` do it properly — `git show "pr-<N>:uv.lock"`. The gate
    read was the one that did not, and it ran in the user's working tree, so the
    gate list came from whatever branch happened to be there.

    Measured on `fpga-board-sim` #359: `ci.yml` at the checkout listed
    `uv run actionlint`, which arrived in that repo's #362, three PRs later. Run
    in the PR's worktree it exits 2 — `Failed to spawn: actionlint` — and reads as
    a Phase 5 gate failure on a gate the PR never had. Exit 2 is the status this
    procedure is most careful about everywhere else: "could not run", never "ran
    and found something". Here the procedure manufactured one.

    Auditing a merged PR makes the divergence certain — the checkout is ahead of
    every merged PR by construction, and every replay CONTRIBUTING's gate asks for
    is one. It is not only a replay problem: the same gap opens on an open PR
    whenever another branch is checked out, or the default branch has moved since
    the bot branched.
    """

    # Files whose *content the audit interprets*: the gates it reproduces, and
    # the bot config that decides whether a currency gap is lag or a hold.
    INTERPRETED = ("workflows/", ".pre-commit-config", "dependabot.yml", "renovate.json")
    # The property is **being pinned**, not which plumbing does the pinning.
    # `git show` reads a file at a ref, `git ls-tree` lists a directory at one —
    # both in `<ref>:<path>` form — and `git diff <ref>...<ref> -- <path>` names
    # two refs and reads neither working tree. 0.36.0 added one of each while
    # deriving the workflow list, and a `show`-only pattern called both
    # working-tree reads.
    # `git grep <pattern> "<ref>" -- <pathspec>` is the fourth form, added in
    # 0.51.0 with Phase 6's install-step scan: it takes the ref *after* the
    # pattern rather than joined to the path by a colon, so the three patterns
    # above called a pinned read a working-tree one. The `[^"\n]*` is what
    # crosses the single-quoted pattern, and it cannot cross the ref's own quote
    # — so a `git grep` with no ref still fails, which is the point.
    AT_A_REF = re.compile(
        r'git (?:show|ls-tree[^"\n]*) "(?:pr-<N>|\$\{?BASE_SHA\}?|\$\{?DEFAULT\}?):'
        r'|git diff[^"\n]*"\$\{?BASE_SHA\}?\.{2,3}pr-<N>"'
        r'|git grep[^"\n]*"(?:pr-<N>|\$\{?BASE_SHA\}?|\$\{?DEFAULT\}?)"'
    )

    def test_phase_0_reads_the_gate_list_at_a_ref(self):
        self.assertRegex(
            self.shell[0],
            re.compile(r'git show "(?:pr-<N>|\$\{?BASE_SHA\}?):[^"]*(?:workflows|pre-commit)'),
            "Phase 0 must read the repo's own gates from a ref. Read from the "
            "checkout, the gate list is whatever happens to be there — and a gate "
            "the PR never had exits 2, which reads as a Phase 5 failure",
        )

    def test_no_phase_reads_an_interpreted_config_out_of_the_working_tree(self):
        """The negative half: `cat`, `grep` and friends read the checkout.

        Asserted per line rather than per phase, because the defect was one line
        sitting beside several that got it right.
        """
        for number, code in sorted(self.shell.items()):
            for line in code.splitlines():
                if not any(path in line for path in self.INTERPRETED):
                    continue
                self.assertRegex(
                    line,
                    self.AT_A_REF,
                    f"Phase {number} reads a file the audit interprets without "
                    f"pinning it to a ref, so it reports on the checkout rather "
                    f"than on the PR: {line.strip()}",
                )

    def test_both_sides_of_the_bump_get_their_own_gate_list(self):
        """Phase 4 and Phase 5 run gates in *different* trees.

        One list run in both manufactures the exit 2 above in whichever tree did
        not have that gate. And a gate present on one side of the bump and not
        the other is itself a finding — quiet in both directions, since a gate
        the PR *adds* never runs at all, which is the direction that matters
        because a tooling bump can legitimately add its own.
        """
        shell = self.shell[0]
        for ref, tree in (("pr-<N>", "Phase 5 reproduces"), (r"\$BASE_SHA", "Phase 4 measures")):
            self.assertRegex(
                shell,
                rf'git show "{ref}:[^"]*workflows',
                f"Phase 0 must read the gates at the ref of the tree {tree} in; "
                f"one list serves both trees only until they differ, and the "
                f"difference is itself the finding",
            )


class TestPhase4MeasuresTheRightTree(SkillHarness):
    """Measuring on the PR's tree hides the finding whenever it is real.

    A PR that already contains the fixup — someone reformatted to make CI pass —
    has a tree the new version is already happy with, so the run reports no
    difference. Observed on a real ruff 0.15.22 -> 0.16.0 bump: six Markdown
    files on the merge base, nothing on the PR's tree, and the six were exactly
    what the maintainer had hand-reformatted onto the branch.

    Prose-only, like the four before it, and the worst of them: the others
    stalled or made noise, this one returns a confident "no change".
    """

    def test_the_gate_diff_invocation_uses_the_base_worktree(self):
        phase4 = dict(self.phases)[4]
        self.assertIn(
            "$SCRATCH/base-<N>",
            phase4,
            "Phase 4 must measure on the merge base, where the change is still visible",
        )

    def test_phase_0_creates_the_base_worktree(self):
        self.assertIn("$SCRATCH/base-<N>", self.shell[0])


class TestPhase4DoesNotReadItsOwnResidueAsAFinding(SkillHarness):
    """The gate writes into the tree Phase 4 is measuring it in.

    0.30.0 dropped `--no-project` for a gate that imports the project, which is
    what makes this live: a type checker or a test suite leaves caches and data
    files behind, and the phase compares the tree before and after.

    The intuition is that the cache directories are the hazard, and measurement
    says they are the one shape that never was. `.mypy_cache/`, `.ruff_cache/`
    and `.pytest_cache/` each carry a `.gitignore` of `*` the tool writes
    itself; any other untracked directory is collapsed to `dir/` by
    `git status --porcelain` and then dropped, because a directory has no
    content to hash. What does reach the comparison is a *file* -- and a real
    `coverage 7.6.1 -> 7.13.0` bump reports `~ .coverage`, *both act, different
    result*, which is the destructive-fix vocabulary spent on coverage's own
    data file.

    So the guard is that the reference gives a neutralisation in the command
    rather than a `.gitignore` audit: the two runs have to be treated alike for
    the comparison to mean anything, and only the command reaches both.
    `tests/test_gate_diff.py` pins the mechanics this prose describes.
    """

    def test_the_neutralisation_is_something_the_run_carries(self):
        material = self.material(4)
        for token in ("PYTHONDONTWRITEBYTECODE", "COVERAGE_FILE"):
            self.assertIn(
                token,
                material,
                f"{token} is how a run stops writing residue into the measured "
                "tree; a check on the repo's .gitignore reaches neither run",
            )

    def test_the_residue_that_actually_reaches_the_comparison_is_named(self):
        material = self.material(4)
        self.assertIn(
            ".coverage",
            material,
            "the file-shaped residue is the row that fires by default",
        )
        self.assertIn(
            "status.showUntrackedFiles",
            material,
            "and the repo config that un-collapses the directory row is the "
            "only thing that makes the rest of it visible",
        )


class TestPhase4CallsTheScriptForEveryGate(SkillHarness):
    """A `--run` fragment does not elicit the call it is a fragment of.

    Measured, not reasoned: the round-10 replay of `fpga-board-sim` #365 took
    ruff and rumdl through `gate_diff.py` and compared **mypy** -- the
    project-importing gate the `--no-project` exception exists for -- with a bare
    `cd` into the worktree and two `uv run` calls. Every other code block in
    Phase 4 is a whole `python3 "$G" --tree ...` invocation; that one was a lone
    `--run` line, and it read as advice about a flag rather than a call to make.

    The bypass costs more than the flag. It loses `require_clean_worktree`, loses
    the `reset --hard` between runs -- so run two inherits run one -- and loses
    the tree snapshot the phase exists to take. It also silently voided 0.30.1,
    whose neutralisation is a `--run` fragment and so reaches nothing when no
    `--run` is built: that fix shipped green, mutation-checked, and inert.

    So the guard is structural rather than textual. A prose assertion that the
    phase *says* to use the script would have passed against the text that did
    not elicit it -- 298 tests did. This asks that every block teaching a gate
    invocation actually contains one.
    """

    def _phase4_blocks(self) -> list[tuple[str, str]]:
        found: list[tuple[str, str]] = []
        for path in (SKILL, PLUGIN / "references/uv-lock.md"):
            for number, body in phases(path.read_text(encoding="utf-8")):
                if number == 4:
                    found.extend((path.name, code) for code in bash_blocks(body))
        return found

    def _blocks_containing(self, token: str) -> list[tuple[str, str]]:
        hits = [(name, code) for name, code in self._phase4_blocks() if token in code]
        self.assertTrue(hits, f"Phase 4 no longer carries a block containing {token!r}")
        return hits

    def test_every_gate_example_is_a_whole_invocation(self):
        """A block that pins a version under test must also make the call."""
        for token in ("--with mypy", "--with pytest", "--with ruff"):
            for name, code in self._blocks_containing(token):
                self.assertIn(
                    "gate_diff.py",
                    code,
                    f"{name}: the {token} example is a fragment. #85 measured that a bare "
                    "--run line is compared by hand instead, losing the clean-tree guard, "
                    "the reset between runs, and the tree snapshot",
                )
                self.assertIn("--tree", code, f"{name}: {token} example names no tree")

    def test_the_residue_neutralisation_reaches_a_call(self):
        """0.30.1's fix was inert precisely because it sat in a fragment."""
        for name, code in self._blocks_containing("PYTHONDONTWRITEBYTECODE"):
            self.assertIn(
                "gate_diff.py",
                code,
                f"{name}: the neutralisation only takes effect on a --run the script is "
                "handed; in a fragment it is text",
            )


class TestEverythingTheProseNamesExists(SkillHarness):
    """A renamed script breaks every phase that invokes it, silently."""

    def _docs(self):
        yield SKILL
        yield from sorted((PLUGIN / "references").glob("*.md"))

    def test_every_plugin_root_path_exists(self):
        for doc in self._docs():
            for rel in PLUGIN_PATH.findall(doc.read_text(encoding="utf-8")):
                self.assertTrue(
                    (ROOT / rel).exists(),
                    f"{doc.name} names ${{CLAUDE_PLUGIN_ROOT}}/{rel}, which does not exist",
                )

    def test_every_referenced_document_exists(self):
        for doc in self._docs():
            for name in REFERENCE.findall(doc.read_text(encoding="utf-8")):
                self.assertTrue(
                    (PLUGIN / "references" / name).exists(),
                    f"{doc.name} names references/{name}, which does not exist",
                )

    def test_the_phases_are_numbered_0_to_8_in_order(self):
        numbered = [n for n, _ in self.phases if n >= 0]
        self.assertEqual(numbered, list(range(9)), "a phase is missing, duplicated, or reordered")


class TestExecutionIsDisclosed(SkillHarness):
    """The audit runs code from the PR it audits, and once said so nowhere.

    That was a non-issue on repos whose dependencies the maintainer already ran,
    and becomes the plugin's largest unstated risk the moment it is pointed at an
    arbitrary repository's fork PR. The disclosure is prose, so it is exactly the
    kind of thing a later edit can quietly drop.
    """

    def test_the_executing_phases_are_labelled(self):
        for number in (4, 5):
            self.assertIn(
                "Executes code from the PR",
                dict(self.phases)[number],
                f"Phase {number} runs PR-controlled code and must say so in its header",
            )

    def test_the_read_only_mode_is_documented(self):
        self.assertIn("--no-execute", self.text, "the read-only mode is undocumented")

    def test_phase_1_stops_rather_than_continuing(self):
        """Running the cheap read-only checks first is worth something only if
        they are allowed to refuse."""
        self.assertIn("stop before Phase 4", dict(self.phases)[1])


class TestCleanupRunsOnEveryPath(SkillHarness):
    """The cleanup lived in Phase 5, which the correct path never reaches.

    Phase 0 registers two worktrees and a `pr-<N>` branch in the **user's** repo.
    Phase 1's gate stops the audit before Phase 4 whenever the diff reaches past
    the lockfile, and `--no-execute` skips Phases 4 and 5 outright — so on both
    of those paths the tidy-up was documented somewhere the audit had already
    stopped. One set of litter per PR audited, and the gated path is the one an
    auditor is *most* likely to take on a PR worth auditing.

    The prose admitted it: "The branch outlives an audit that stopped before
    Phase 5, too", written directly above the block that never ran.

    Phase 7 is the only phase every audit reaches — a Phase 1 stop still writes
    a report, because "stopping here is not a failed audit".
    """

    # The mechanism, wherever it lives. Phase 7 was three git commands until
    # 0.35.0 and is `cleanup.py` from then on. A guard keyed only to the commands
    # went green on a Phase 7 that no longer contained them — the retirement
    # `reachable()`'s own docstring warns about, arrived at for real rather than
    # hypothetically, and caught by this suite on the commit that mechanised it.
    CLEANUP = re.compile(r"git worktree remove|git branch -D|cleanup\.py")

    def test_the_cleanup_is_not_in_a_phase_that_can_be_skipped(self):
        for number in (4, 5):
            self.assertNotRegex(
                self.shell[number],
                self.CLEANUP,
                f"Phase {number} executes PR code, so --no-execute and Phase 1's gate "
                f"both skip it; cleanup placed there never runs on the paths that "
                f"most need it",
            )

    def test_the_cleanup_is_in_the_phase_every_audit_reaches(self):
        self.assertRegex(
            self.reachable(7),
            self.CLEANUP,
            "Phase 7 is the only phase reached on every path, including the Phase 1 "
            "gate stop; the cleanup belongs there",
        )

    def test_every_artifact_phase_0_creates_is_removed(self):
        """Removing the worktrees and leaving the branch still accumulates.

        Read through `reachable`, because the names moved into `cleanup.py`'s
        `WORKTREES` when Phase 7 was mechanised. `_code_only` strips docstrings and
        comments, so the script's own explanation of the tuple cannot satisfy this
        — only the tuple can. `tip-<N>` is in the list now: Phase 0 creates it when
        the base was rewritten, and the prose used to ask the reader to add a line
        for it, which is the kind of instruction that gets skipped.

        Matched quote-agnostically: `_code_only` normalises source through
        `ast.unparse`, so a double-quoted argv in the script arrives here
        single-quoted and a literal match silently fails.
        """
        material = self.reachable(7)
        for artifact in ("pr-{n}", "base-{n}", "tip-{n}"):
            self.assertIn(artifact, material, f"{artifact} is created in Phase 0 and never removed")
        self.assertRegex(
            material,
            r"""['"]branch['"],\s*['"]-D['"]""",
            "the fetched ref outlives the worktrees",
        )

    def test_the_cleanup_exit_code_is_read_not_chained(self):
        """`cleanup.py … && next` turns a finding into a swallowed error.

        Exit 1 means residue was found and the worktree was still removed. It is
        the same shape as Phase 5's `cmd | tail && next` trap, one phase over, and
        the same shape as `gate_diff.py`'s 1-is-a-finding contract — so the phase
        that consumes it has to say which of 0, 1 and 2 it is looking at.
        """
        phase7 = dict(self.phases)[7]
        self.assertIn(
            "do not chain on it",
            phase7,
            "Phase 7 must tell the reader that exit 1 is a finding, not a failure",
        )
        self.assertNotRegex(
            self.shell[7],
            r"cleanup\.py[^\n]*&&",
            "chaining on cleanup.py hides the residue exit",
        )

    def test_phase_5_says_its_gates_may_dirty_the_tree(self):
        """Otherwise the run tidies up and destroys the finding before Phase 7.

        Phase 4 restores `base-<N>` after every gate run; nothing restores
        `pr-<N>`, deliberately. A run that reads the dirt as its own mess and
        `git checkout .`s it has thrown away the strongest row Phase 5 produces.
        """
        self.assertIn(
            "do not tidy it yourself",
            dict(self.phases)[5],
            "Phase 5 must say the fix-mode residue is expected and is Phase 7's to report",
        )


class TestTheRequiredContextListIsNotSilentlyTruncated(SkillHarness):
    """`contexts(first:100)` returns a page and says nothing about the rest.

    A repo reporting more than a hundred contexts hands back the first hundred,
    so a required check at position 101 is simply absent — which is
    indistinguishable from a check that passed, and is the same shape as the
    hand-joined required list `isRequired` was introduced to replace. The
    connection carries `totalCount`, so the truncation is detectable rather than
    inherent; not reading it is what makes it silent.

    Written from the query rather than from a measurement: no repo to hand
    reports over 100 contexts. What is asserted is therefore the *detectability*
    — that the field is requested — not a behaviour observed in the wild.
    """

    def test_the_query_asks_how_many_contexts_there_are(self):
        self.assertIn(
            "totalCount",
            self.reachable(6),
            "without totalCount a truncated page is indistinguishable from a "
            "complete list, and the missing contexts read as passing",
        )

    def test_the_prose_gives_truncation_phase_0s_third_state(self):
        """Asserted on the table that reads `totalCount`, not on the bare word.

        Mutation-checked and caught: `underivable` was already in Phase 6 for
        `mergeStateStatus: UNKNOWN`, so a phase-wide search for it passed against
        the prose that had this defect. The same trap as
        `test_a_base_with_no_run_is_underivable_rather_than_attributable`, which
        records it one guard earlier. A word that is already present cannot
        discriminate; the row that carries the meaning can.
        """
        for table in tables(dict(self.phases)[6]):
            if any("totalCount" in row for row in table):
                self.assertTrue(
                    any("underivable" in row.lower() for row in table),
                    "a context list truncated and not paged is not established, and "
                    "must not be reported as the complete required set",
                )
                return
        self.fail("Phase 6 has no table reading totalCount")


class TestExecutionRequiresARepoYouControl(SkillHarness):
    """Phase 1's gate does not defend against the case Phase 5 executes.

    The gate catches a lockfile edited after it was written honestly. It cannot
    catch a malicious *release*: Phase 1 compares the lockfile against what the
    registry serves today, so when the attacker published the artifact the record
    and the lockfile agree, and agreement is the entire test.

    So the classification, not the gate, is what has to carry "should this run at
    all". It already switched on `isCrossRepository` and a non-bot author. The
    third condition is permission: a repo you cannot merge into is one whose PR
    you had no plan to run, and the comparison to "CI would run it anyway" stops
    holding — CI runs it in a fresh container with a scoped token, this runs it on
    a workstation with the auditor's credentials in the environment.
    """

    def _classification_table(self) -> list[str]:
        for table in tables(dict(self.phases)[0]):
            if any("isCrossRepository" in row for row in table):
                return table
        self.fail("Phase 0 has no PR-classification table")

    def test_the_classification_switches_on_permission_too(self):
        table = self._classification_table()
        self.assertTrue(
            any("push" in row for row in table),
            "the classification decides whether Phases 4 and 5 may run and never "
            "asked whether this is a repo you control",
        )

    def test_the_execute_warning_says_the_gate_cannot_see_a_bad_release(self):
        """The preamble claimed Phases 1-3 "would catch a bad dependency"."""
        preamble = dict(self.phases)[-1].lower()
        self.assertIn(
            "does not catch a malicious release",
            preamble,
            "the ordering argument must scope itself, or it reads as a guarantee "
            "against the case that actually reaches Phase 5",
        )


class TestTheVerdictIsDerivedRatherThanJudged(SkillHarness):
    """Phase 7 named three verdicts and never said which evidence produces which.

    Every phase above it is rigorous about the three-state discipline, and then
    the mapping from findings to recommendation was left entirely implicit — so
    two audits with identical evidence could reach different verdicts and neither
    report would show why. The cases the three one-line definitions did not cover
    are exactly the ones the procedure worked hardest to establish:

      - a red required check labelled **pre-existing**, which Phase 6 says
        explicitly "must not produce a Hold on this bump" while the PR still
        cannot merge;
      - a Phase 4 difference that is real and *absorbed* by the PR, which is a
        finding and not an obstacle;
      - `mergeStateStatus: BLOCKED` with every check green;
      - an underivable input, tracked per row and dropped at the verdict.

    Confidence was worse: `report-template.md` asked for high/medium/low and
    nothing anywhere defined it, which makes the report's most visible field the
    one least connected to its evidence.
    """

    def _phase7(self) -> str:
        return dict(self.phases)[7]

    def test_the_three_verdicts_have_a_derivation_not_just_definitions(self):
        phase7 = self._phase7()
        self.assertIn(
            "precedence",
            phase7.lower(),
            "phases are expected to disagree — Phase 2's changelog against Phase 3's "
            "scanner is the designed case — so the order they resolve in has to be "
            "stated rather than improvised per audit",
        )

    def test_a_pre_existing_red_does_not_carry_the_verdict(self):
        """Phase 6 establishes the label; Phase 7 has to act on it."""
        phase7 = self._phase7().lower()
        self.assertIn("pre-existing", phase7, "the label Phase 6 derives is unused in Phase 7")
        self.assertRegex(
            phase7,
            r"not a hold on this bump",
            "a pre-existing red is a real finding about the repo and not a verdict "
            "about the bump; collapsing them produces the false Hold Phase 6 exists "
            "to prevent, one phase later",
        )

    def test_a_gap_inside_the_cooldown_earns_no_follow_up(self):
        """The inversion: recommending one hand-lands the held release."""
        phase7 = self._phase7().lower()
        self.assertIn(
            "cooldown",
            phase7,
            "Phase 2 separates a hold from lag; the verdict table has to consume "
            "that distinction or the separation buys nothing",
        )

    def test_confidence_is_defined_somewhere_the_writer_will_read(self):
        phase7 = self._phase7().lower()
        self.assertIn("confidence", phase7)
        self.assertIn(
            "underivable",
            phase7,
            "confidence must be a function of what could not be derived, or it is a "
            "feel — and the report's most visible field is then its least falsifiable",
        )

    def test_the_report_template_carries_the_same_confidence_rule(self):
        """The template is what gets copied; a rule only in SKILL.md drifts."""
        template = (PLUGIN / "references/report-template.md").read_text(encoding="utf-8").lower()
        self.assertIn("confidence is derived", template)
        for level in ("high", "medium", "low"):
            self.assertIn(level, template)

    def _confidence(self) -> str:
        """Phase 7's `### Confidence` subsection, whitespace flattened."""
        body = self._phase7()
        start = body.index("### Confidence")
        end = body.find("\n### ", start + 1)
        return " ".join(body[start : end if end > 0 else None].split()).lower()

    def test_confidence_takes_the_lowest_row_that_applies(self):
        """#190. Four #438 replays split two low and two medium on one open question,
        which fit the `--no-execute` row and the decisive-underivable row at once,
        and nothing said which wins."""
        self.assertIn("take the lowest row that applies", self._confidence())

    def test_decisive_is_defined_where_confidence_is(self):
        """With the lowest row winning, "decisive" decides between medium and low,
        so it cannot be left to the reader: #451's SBOM-less mypy and librt wheels
        came out medium under one reading and could be argued low under another."""
        confidence = self._confidence()
        self.assertIn("is **decisive** when a finding in hand turns on it", confidence)
        self.assertIn("no sbom", confidence)

    def test_the_template_states_confidence_in_the_tables_terms(self):
        """#197 row 7. The template said **medium** *"when something underivable sits
        outside the verdict's path"*, and `SKILL.md` that such a row *"does not lower
        confidence"*: a restatement that drifted from its table. Its terms are now
        the table's own, and these are the words that carry the rule."""
        template = " ".join(
            (PLUGIN / "references/report-template.md").read_text(encoding="utf-8").split()
        ).lower()
        for term in ("the lowest row that applies", "verdict-bearing", "none is decisive"):
            self.assertIn(term, template)
        self.assertNotIn("outside the verdict's path", template)


class TestSecurityEvidenceOutranksTheCooldown(SkillHarness):
    """Phase 2's prose and Phase 7's table disagreed about Phase 2's own case.

    Phase 2: "A gap inside the cooldown window does not earn a follow-up branch.
    [...] What outranks the hold is what this phase reads for next: a `Security`
    entry or a destructive-fix bug in the gap."

    Phase 7, read top-down taking the first row that matches: the security row
    was gated on `and the gap is outside the cooldown`, so it could not match,
    and the fall-through landed on "a gap exists **inside** the cooldown window →
    Merge as-is. Do *not* offer a follow-up" — the opposite of the prose.

    Measured on `fpga-board-sim` #355: `rumdl` 0.2.49 carries a `Security`
    section — config `extends` values expanded from the environment before
    resolution, so naming the resolved path printed environment variable values
    into the build log. Privately reported, no CVE, no GHSA; `audit.py` reported
    "no known vulnerabilities across 37 packages", correctly. The changelog is
    the only place it exists, which is the whole reason Phase 2 reads changelogs.
    0.2.49 published 17 hours before the PR opened — inside the three-day
    cooldown, so the bot was right to hold, and the gap still contained a
    security fix.

    Two more gaps in the same rows. **Destructive-fix bugs had no row at all**,
    though Phase 2 ranks them equal: `fpga-board-sim` #359, `rumdl` 0.2.53 fixing
    `md084: stop deleting line endings as invisible characters` and `md038: stop
    deleting a line when trimming a multi-line code span`, in a repo whose
    pre-commit config runs `rumdl check --fix` on every commit touching Markdown.
    And **the recommendation turned on when you ran the audit**: replayed once
    0.2.49 is thirteen days old the gap is outside the cooldown, row 3 matches,
    and the same evidence produces the opposite verdict. Phase 7's own stated
    reason for having a table is that leaving the function implicit is how two
    audits with the same evidence reach different recommendations.
    """

    def _verdict_table(self) -> list[str]:
        for table in tables(dict(self.phases)[7]):
            if any("Verdict" in row for row in table):
                return table
        self.fail("Phase 7 has no verdict table")

    def _security_rows(self) -> list[tuple[int, str]]:
        """Rows that positively *read* security-shaped evidence in the gap.

        Matched on the evidence named rather than on the word "security", which
        also appears in the row for a gap containing **nothing** security-shaped
        — and that row is legitimately conditioned on the cooldown.
        """
        return [
            (i, row)
            for i, row in enumerate(self._verdict_table())
            if "`security` entry" in row.lower() or "destructive-fix" in row.lower()
        ]

    def _cooldown_row(self) -> int:
        for i, row in enumerate(self._verdict_table()):
            low = row.lower()
            if "inside" in low and "cooldown" in low:
                return i
        self.fail("Phase 7 has no row for a gap inside the cooldown")

    def test_the_evidence_is_read_whatever_the_cooldown_says(self):
        """The cooldown decides Hold-vs-follow-up, never whether to look."""
        rows = self._security_rows()
        self.assertTrue(rows, "no row reads a Security entry in the gap")
        self.assertLess(
            min(i for i, _ in rows),
            self._cooldown_row(),
            "a security-shaped row below the cooldown row is unreachable: the "
            "table is first-match, and every gap inside the window stops there",
        )
        for _, row in rows:
            self.assertNotIn(
                "outside the cooldown",
                row.lower(),
                "gating the *reading* of a Security entry on the cooldown routes "
                "Phase 2's founding case to 'do not follow up' — the cooldown "
                "exempts Dependabot's security updates, not a version update "
                "whose changelog carries a privately disclosed fix",
            )

    def test_a_destructive_fix_bug_reaches_the_table_at_all(self):
        """Phase 2 ranks them equal to `Security` entries. Phase 7 never
        mentioned them, so the only evidence class this procedure discovers that
        no security feed carries had no verdict rule."""
        self.assertIn(
            "destructive",
            " ".join(self._verdict_table()).lower(),
            "a data-loss bug in a write mode the repo runs automatically is "
            "Phase 2's second reading target and had no row",
        )

    def test_the_row_decides_on_exposure_rather_than_on_the_clock(self):
        """ "if the repo exercises the affected path" was doing real work in both
        measured cases and sat in the prose, where no verdict reads it: #355's
        leak path is inert (the repo configures rumdl inline, with no `extends`
        anywhere), #359's `--fix` write mode is live on every Markdown commit.
        Same shape of finding, two urgencies, and the distinction is a grep the
        phase already knows how to do."""
        rows = " ".join(row for _, row in self._security_rows()).lower()
        self.assertIn(
            "affected path",
            rows,
            "the verdict has to turn on whether this repo is exposed; taking it "
            "from the calendar makes the same evidence produce opposite "
            "recommendations on different days",
        )


class TestAHoldOutranksAFollowUp(SkillHarness):
    """#207. The table is first-match, and three follow-up rows sat above the Holds.

    Until 0.20.0 every Hold row came first. `f192a1e` (#42) replaced the row *"A
    `Security` entry in the gap, and the gap is outside the cooldown -> Hold"* in
    place with three rows, two of which merge, and `a393e4b` (#196) put *"An
    advisory fixed above this PR -> Merge as-is, then follow up"* beside them. A row
    whose verdict changed kept the place of the verdict it had.

    `fpga-board-sim` #489 failed its rumdl gate (64 MD076 findings in 10 files, the
    required Lint check red and green on the base) while its gap carried pyyaml
    6.0.5's CVE and an advisory rumdl 0.4.2 fixes. Read top-down, the table said
    merge as-is, then follow up, and `vendored.py` printed the same. The run held
    only by arguing past both, from the verdict definitions.

    So the guard is the order, not the rows: no row carries a stronger verdict than
    a row above it. A reporting row (*not a Hold*) continues the read and has no
    rank, which is why the absorbed-change and `BLOCKED` rows became reporting rows
    rather than merge-as-is rows above the follow-ups, where first match dropped a
    follow-up's target.
    """

    RANKS = ("merge as-is", "follow-up", "hold")

    @staticmethod
    def _kind(verdict: str) -> str | None:
        """The verdict cell's rank, read off its leading bold; None for a reporting row."""
        cell = verdict.lower()
        if cell.startswith("**not a hold"):
            return None
        if cell.startswith("**hold"):
            return "hold"
        if cell.startswith("**merge as-is, then follow up"):
            return "follow-up"
        if cell.startswith("**merge as-is"):
            return "merge as-is"
        raise AssertionError(f"a verdict cell this guard cannot rank: {verdict!r}")

    def _ranked(self) -> list[tuple[str, str]]:
        """(rank, evidence) for every ranked row, top to bottom."""
        for rows in tables(dict(self.phases)[7]):
            if rows and "evidence" in rows[0].lower() and "verdict" in rows[0].lower():
                ranked = []
                for row in rows[2:]:
                    cells = [c.strip() for c in row.strip().strip("|").split("|")]
                    kind = self._kind(cells[-1])
                    if kind:
                        ranked.append((kind, cells[0]))
                return ranked
        self.fail("Phase 7 has no `| Evidence | Verdict |` table")

    def test_no_row_carries_a_stronger_verdict_than_a_row_above_it(self):
        for (upper, upper_evidence), (lower, evidence) in itertools.pairwise(self._ranked()):
            self.assertGreaterEqual(
                self.RANKS.index(upper),
                self.RANKS.index(lower),
                f"'{evidence}' says {lower}, below '{upper_evidence}', which says {upper}. "
                f"The table is first-match, so the {upper} is reached first wherever both "
                f"match: #489 failed its gate and read merge as-is, then follow up (#207)",
            )

    def test_every_rank_is_still_in_the_table(self):
        """An ordering over rows that no longer include a Hold passes vacuously."""
        self.assertEqual({kind for kind, _ in self._ranked()}, set(self.RANKS))


class TestFrontmatter(SkillHarness):
    """0.1.9 shipped `tools:`, which is not a field and withheld nothing.

    The worst shape for a safety property: visible, documented, and absent.
    """

    def _frontmatter(self) -> dict[str, str]:
        # Stdlib only — no yaml. The frontmatter here is flat `key: value`.
        block = self.text.split("---", 2)[1]
        return {
            key.strip(): value.strip()
            for key, _, value in (line.partition(":") for line in block.splitlines())
            if key.strip() and not key.startswith(" ")
        }

    def test_the_field_that_withholds_is_the_one_that_works(self):
        front = self._frontmatter()
        self.assertIn("disallowed-tools", front, "the field that removes tools is gone")
        for tool in ("Edit", "Write", "NotebookEdit"):
            self.assertIn(tool, front["disallowed-tools"])

    def test_the_inert_field_has_not_come_back(self):
        self.assertNotIn(
            "tools",
            {k for k in self._frontmatter() if k == "tools"},
            "`tools:` is not a skill frontmatter field; it reads like a control and is not one",
        )

    def test_the_name_matches_the_directory(self):
        self.assertEqual(self._frontmatter()["name"], PLUGIN.name)


class TestTheAuditHandsBackItsOwnDeviations(SkillHarness):
    """The report asserted "I followed the procedure" by silence, and was wrong.

    On 2026-08-19 `fpga-board-sim` #363 ran to a complete, well-formed report
    under 0.22.1 while `SKILL.md` had never loaded at all: `commands/` shadowed
    the skill at the same `<plugin>:<name>` address, so the procedure was
    unloadable and `disallowed-tools` never applied (#48, 0.23.0). Every evidence
    row in that report was true. What produced them was not this procedure.

    The shadowing is fixed. The part that is not is that the audit **routed
    around it silently**. Two commands from that session's transcript, neither of
    which appears anywhere in this file:

        export CLAUDE_PLUGIN_ROOT=/home/rick/.claude/plugins/cache/.../0.22.1
        cd .../skills/dependabot-audit && cat SKILL.md

    The first invents a variable the prose assumes is supplied; the second
    fetches by hand the procedure that should have been handed over. The report
    mentioned neither, and Phase 8 as written could not have asked for them — its
    scope was a landmine in the *audited* repo or a portable trap in an ecosystem,
    and a defect in the plugin's own machinery is neither.

    **These two cases are the assertions below, and that is deliberate.** They
    come from the transcript, not from the clause written to answer it — a guard
    derived from its own fix can only ever agree with it, which is how a Phase 6
    guard in 0.10.0 asserted the property that *was* the defect. A clause that
    asked only for surprising commands would still miss the `cat`; one that asked
    only about plugin files would still miss the `export`.

    What this cannot check is whether the model *does* it. That is behavioral,
    belongs in `claude plugin eval` (#32, still refused on this account), and
    until then rests on the replay in CONTRIBUTING: run an audit, ask for the
    deviation list, and check it against the transcript's actual `Bash` calls.
    """

    def _deviation_section(self) -> str:
        """The Phase 8 subsection that asks for deviations, not all of Phase 8.

        Anchored to the subsection so "these words appear somewhere in Phase 8"
        cannot satisfy the guards: the landmine hand-back above it already talks
        about evidence, handing back, and not creating files.
        """
        phase8 = dict(self.phases)[8]
        parts = re.split(r"^### ", phase8, flags=re.MULTILINE)
        for part in parts:
            if re.search(r"deviat", part, re.IGNORECASE):
                return part
        self.fail("Phase 8 has no subsection asking for deviations from the procedure")

    def test_it_asks_for_commands_the_procedure_did_not_specify(self):
        """The `export` half: a command run to fill a gap in the prose."""
        self.assertRegex(
            self._deviation_section(),
            re.compile(
                r"command.{0,120}(did not specify|this file does not)", re.IGNORECASE | re.DOTALL
            ),
            "a deviation list that does not ask for unspecified commands misses the "
            "invented CLAUDE_PLUGIN_ROOT export, which is half the #363 evidence",
        )

    def test_it_asks_for_plugin_files_read_instead_of_invoked(self):
        """The `cat SKILL.md` half: the procedure fetched by hand."""
        self.assertRegex(
            self._deviation_section(),
            re.compile(r"read directly|read by hand|rather than invoked", re.IGNORECASE),
            "asking only for surprising commands still reads as satisfied by an audit "
            "that quietly cat'd the procedure it was supposed to be handed",
        )

    def test_each_deviation_is_classified_rather_than_only_listed(self):
        """A list without the verdict column is a diary, not a hand-back.

        `plugin defect` is the class that reached the report in #363 and the one
        Phase 7 pairs with; `correct` has to be available or the clause reads as
        an instruction not to improvise, which would be the wrong lesson.
        """
        section = self._deviation_section().lower()
        for label in ("plugin defect", "prose gap", "correct"):
            self.assertIn(
                label,
                section,
                f"a deviation classified as neither {label!r} nor anything else is "
                f"handed back with its meaning left to the reader",
            )

    def test_the_deviation_list_is_handed_back_rather_than_filed(self):
        """Same contract as the landmine above: this skill does not write.

        `disallowed-tools` withholds Edit, Write and NotebookEdit, and the
        landmine hand-back is careful to say the invoking session owns the
        decision. A clause that told the audit to open an issue would ask for a
        capability the frontmatter removes.
        """
        self.assertRegex(
            self._deviation_section(),
            re.compile(r"print|hand (it|them|the list) back", re.IGNORECASE),
            "the deviation list has no home unless the phase says where it goes",
        )

    def test_phase_7_puts_a_plugin_defect_in_the_report(self):
        """Phase 8 is the maintainer's; the PR's reader needs one line of it.

        Without this the split loses the case that motivated it: an audit that
        worked around a defect in its own tooling produced every row in that
        table, and the reader of the report cannot tell that run from an
        unremarkable one.
        """
        phase7 = dict(self.phases)[7]
        self.assertRegex(
            phase7,
            re.compile(r"improvis|deviat|work(ed)? around", re.IGNORECASE),
            "Phase 7 writes the report and never mentions that the run may not have "
            "followed the procedure; compliance stays implied, which is the defect",
        )

    def test_the_report_template_carries_the_same_disclosure(self):
        """Phase 7 telling the writer something the shape has no room for is how
        the verdict table and Phase 2's prose drifted apart in 0.10.0."""
        template = (PLUGIN / "references/report-template.md").read_text(encoding="utf-8").lower()
        self.assertRegex(
            template,
            re.compile(r"improvis|deviat|work(ed)? around", re.IGNORECASE),
            "the report shape has nowhere to say the audit improvised, so Phase 7's "
            "instruction lands on a template that does not ask for it",
        )


class TestTheTagRecipeSurvivesAPrefixMatch(SkillHarness):
    """`git/refs/tags/<tag>` is *get all references in a namespace*, and it crashed.

    Found by the #50 deviation clause on its first replay against the shipped
    text, and reproduced by hand afterwards (#54). Measured 2026-08-21:

        actions/checkout    v5     -> object, commit fbc6f399  (three siblings share the prefix)
        actions/checkout    v5.1   -> array(1): refs/tags/v5.1.0
        astral-sh/setup-uv  v10    -> array(2): refs/tags/v10.0.0, refs/tags/v10.0.1
        astral-sh/setup-uv  v999   -> 404 Not Found, exit 1

    The rule the four measurements give: an exact ref returns an **object even
    when siblings share the prefix**; with no exact ref the endpoint returns the
    **array** of everything matching; with nothing matching at all, a **404**.
    `.object.type` against the array is a jq type error — `expected an object but
    got: array` — at exit 1.

    Phase 2 asks *does a moving major tag exist* with names like `v1`, `v4`,
    `v10`, which are prefixes of the point releases beneath them, so the recipe
    failed on the question it exists to answer and worked only on the exact tags
    Phase 1 already had from the pin comment.

    **The array is the answer, which is why a crash is the wrong shape.** It
    enumerates the refs that do exist and thereby settles that no `v10` does. The
    recipe died exactly when it held the data, and `expected an object but got:
    array` reads like an API fault rather than "no such tag" — so an auditor may
    treat it as transient, retry, get the same error, and report as underivable a
    question that is fully derivable. Same shape as CONTRIBUTING's
    `branches/<b>/protection` table: a confident-looking error about the wrong
    thing.

    **The singular `git/ref/tags/<tag>` does not crash and is worse.** Measured
    the same day, it answers a bare `404` to both `v5.1` and `v999` — collapsing
    "no such tag, and here is what does exist" into "nothing here", which is the
    half Phase 2 needs. Not crashing is not the same as answering.

    The assertions below come from those four measurements rather than from the
    recipe written to satisfy them: the fourth exists because "a moving major tag
    returns an array" is the natural reading of the fix and is **false**, and
    believing it inverts the answer for every action that does publish one.
    """

    def _tag_recipe(self) -> str:
        """The actions.md § Phase 1 bash that asks where a tag points.

        Anchored to the block, not the phase: Phase 1 hands off to two ecosystem
        files and carries its own shell, and "the word array appears somewhere in
        Phase 1" would be satisfied by any of it.
        """
        for name, section in self._handoffs(1):
            if name != "actions.md":
                continue
            for block in bash_blocks(section):
                if "git/refs/tags" in block:
                    return block
        self.fail("actions.md § Phase 1 has no bash block asking where a tag points")

    def _outcome_table(self) -> list[str]:
        """The actions.md § Phase 1 table with a row per outcome of that query.

        Anchored the same way. Phase 1 already carries a two-row table about the
        pin, and a guard reading "some table in this phase" would score against
        it.
        """
        for name, section in self._handoffs(1):
            if name != "actions.md":
                continue
            for table in tables(section):
                joined = "\n".join(table).lower()
                if "array" in joined and "404" in joined:
                    return table
        self.fail("actions.md § Phase 1 has no table separating the tag query's outcomes")

    def test_the_recipe_branches_on_the_array(self):
        """The defect itself: `.object.type` against an array is a type error."""
        self.assertIn(
            "array",
            self._tag_recipe(),
            "the tag query returns an array whenever the name is a prefix rather than "
            "a ref, which is the case Phase 2 asks about; a recipe that does not "
            "branch on the type dies at exit 1 on the ordinary question",
        )

    def test_the_query_has_three_outcomes_not_two(self):
        """Object, array and 404 — and the middle one is the common case."""
        rows = [row for row in self._outcome_table() if set(row) - set("|- :")]
        self.assertGreaterEqual(
            len(rows) - 1,
            3,
            "the tag query has three outcomes; a table with two lets the reader "
            "collapse the array into the 404 and read a prefix match as absence",
        )

    def test_the_array_is_a_negative_answer_rather_than_a_failure(self):
        """`expected an object but got: array` reads like an API fault. It is not.

        Written from the failure mode rather than from the recipe: an auditor who
        reads the array as an error retries it, and reports underivable a
        currency question the array had already answered.
        """
        self.assertRegex(
            self.material(1),
            re.compile(
                r"array.{0,600}(no such tag|does not exist|no .{0,20}ref)",
                re.IGNORECASE | re.DOTALL,
            ),
            "the array has to be named as the negative answer to *does this tag "
            "exist*; left as a crash or an error it reads as a failed call",
        )

    def test_a_shared_prefix_does_not_mean_the_tag_is_missing(self):
        """`actions/checkout@v5` has three siblings under it and still returns the object.

        Without this measurement the fix's own reading — array means no such tag —
        generalises to "a moving major tag returns an array", which is false and
        inverts the answer on every action that publishes one.
        """
        table = "\n".join(self._outcome_table()).lower()
        self.assertIn(
            "exact",
            table,
            "the outcome table must say the exact ref wins even when other refs "
            "share the prefix, or the array row reads as covering the moving major "
            "tag it is the negative answer about",
        )


class TestTheScratchDirectorySurvivesTheNextCall(SkillHarness):
    """Phase 0 wrote its handoff to a directory the next call could not name.

    The line was `SCRATCH=${SCRATCH:-$(mktemp -d)}`, commented "any directory
    OUTSIDE the repo" — which says what the directory must *be* and never that it
    must be the *same one* next time. Everything downstream depends on the second
    property: `$SCRATCH/phase0.env` is written by one call and sourced by another,
    and both worktrees are addressed across calls.

    Measured against this harness on 2026-08-21, two separate `Bash` calls:

        call 1  export PROBE_VAR=...   pid 3634427   cd .../skills
        call 2  PROBE_VAR=<UNSET>      pid 3634720   pwd=.../skills

    Environment variables and shell functions do **not** cross the boundary — each
    call is a new shell process. So `${SCRATCH:-...}` finds `SCRATCH` unset every
    time and `mktemp -d` hands back a different directory, after which
    `. "$SCRATCH/phase0.env"` sources a path that does not exist and `$BASE_SHA`,
    `$HEAD_SHA`, `$BOT_COMMITS` and `$DEFAULT` are all empty downstream. Run as
    the two calls above:

        new form: SCRATCH=/tmp/dbaudit-<owner>-<name>-<N> in both -> sourced OK
        old form: /tmp/tmp.wqlEPyTVGA in call 2 -> phase0.env absent, outputs empty

    **The working directory does cross it, and is still not a way out.** `pwd`
    persisted into call 2 above — but a call that ends outside the project has its
    cwd *reset* (measured: `cd /tmp` came back to the project root), and `$SCRATCH`
    is required to be outside the repo. So no ambient state reaches the next call,
    and the only thing that can is a path every call can **recompute** from inputs
    it already has.

    Found by 0.24.0's deviation clause during the #51 replays and classified by
    the run as a prose gap (#55): two of three rounds hit it and repaired it
    unprompted, one by pinning `export SCRATCH=/tmp/tmp.5tGlKz9N3s` after the
    fact and re-sourcing at the top of every later call. Both reached correct
    results, which is the point — the workaround that works is the one nobody
    reports.
    """

    def _scratch_assignment(self) -> str:
        """The line in Phase 0's shell that sets `SCRATCH`.

        Anchored to the assignment, not the phase: `$SCRATCH` is used all over
        Phase 0, and "the phase mentions mktemp somewhere" would be satisfied by
        the paragraph that discusses it.
        """
        for line in self.shell[0].splitlines():
            if re.match(r"\s*SCRATCH=", line):
                return line
        self.fail("Phase 0 has no line assigning SCRATCH")

    def test_the_scratch_directory_does_not_change_between_calls(self):
        """`mktemp -d` is a new directory per call, and the handoff is per audit."""
        self.assertNotIn(
            "mktemp",
            self._scratch_assignment(),
            "Phase 0 assigns SCRATCH from mktemp, which hands back a different "
            "directory on every Bash call; the next call then sources a phase0.env "
            "that is not there and every Phase 0 output is empty downstream",
        )

    def test_the_scratch_path_is_derived_rather_than_remembered(self):
        """No ambient state survives, so the path has to be recomputable.

        From the measurement rather than from the fix: env vars die, functions
        die, and cwd is reset the moment a call ends outside the project. What is
        left is deriving the name from inputs every call already has.
        """
        self.assertRegex(
            self._scratch_assignment(),
            re.compile(r"\$\{?REPO|\$\{?OWNER|<N>"),
            "SCRATCH must be derived from the repo and the PR number so any call "
            "can recompute it; a value that has to be carried is a value that is "
            "lost at the next call boundary",
        )

    def _scratch_rule(self) -> str:
        """Every paragraph of Phase 0 that says what the scratch directory must be.

        Anchored to paragraphs naming it. The first version of this guard scanned
        all of Phase 0 and went green on the *caching* paragraph — "persist the
        answers to these ... Deriving costs one call" — which is about not caching
        a profile and has nothing to do with where the handoff is written. A guard
        that matches anything anywhere stops discriminating.
        """
        chunks = [
            chunk
            for chunk in re.split(r"\n\s*\n", self.material(0))
            if re.search(r"scratch", chunk, re.IGNORECASE)
        ]
        if not chunks:
            self.fail("Phase 0 says nothing about the scratch directory")
        return "\n\n".join(chunks)

    def test_the_rule_says_stable_and_not_merely_outside_the_repo(self):
        """The old comment gave one of the two properties, and not the load-bearing one."""
        self.assertRegex(
            self._scratch_rule(),
            re.compile(
                r"(stable|same directory|same place|survive|recompute)",
                re.IGNORECASE,
            ),
            "the scratch rule states only that the directory sits outside the repo; "
            "the property phase0.env and both worktrees actually depend on is that "
            "the next call resolves it to the same place",
        )


def _emitted_by_discover() -> set[str]:
    """The variable names `discover.py --shell` writes, read from its source.

    Static rather than executed: the suite is offline and stdlib-only, and the
    script needs `gh`. The emitter is located by the **header it prints** rather
    than by its function name, so renaming the function cannot silently empty
    this set — which would make every guard below pass by matching nothing.
    """
    src = (PLUGIN / "scripts/discover.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.FunctionDef):
            continue
        body = ast.unparse(node)
        if "Phase 0 outputs. Sourced, not transcribed." not in body:
            continue
        # `("DEFAULT", ...)` and `{"BOT_COMMITS": ...}` are bare constants;
        # `f"BRANCH_POINT={...}"` puts the name straight against an `=`.
        names = {
            c.value
            for c in ast.walk(node)
            if isinstance(c, ast.Constant)
            and isinstance(c.value, str)
            and re.fullmatch(r"[A-Z][A-Z0-9_]*", c.value)
        }
        return names | set(re.findall(r"\b([A-Z_][A-Z0-9_]*)=", body))
    raise AssertionError("discover.py has no function printing the Phase 0 shell header")


class TestPhase0PromisesOnlyWhatItProduces(SkillHarness):
    """Phase 6 declared a requirement the handoff has never carried.

    Its contract line read:

        *Requires from Phase 0: `$HEAD_SHA`, `$BASE_SHA`, `$OWNER`, `$NAME`, `$PERMS`.*

    and the Phase 0 outputs table listed `$PERMS` under a heading saying *every
    later phase consumes these and nothing else*. `discover.py --shell` does not
    write it. Measured against a real `phase0.env` from `fpga-board-sim` #363:

        DEFAULT HEAD_SHA BASE_REF BASE_SHA OWNER NAME BRANCH_POINT
        MAY_EXECUTE BOT_COMMITS HUMAN_COMMITS

    Ten names, no `PERMS`. The script prints `$PERMS` in its **human-readable
    report** and writes only the derived `MAY_EXECUTE` to the shell output, so a
    phase that sourced the handoff and read `$PERMS` would get the empty string.

    Nothing broke, which is why it survived: no shell block reads `$PERMS`, so
    the empty value never reached a command, and the forward-reference guard —
    which scans shell, not prose — was right to stay quiet. The contract was
    still false, and a requires-line is exactly the sentence someone trusts when
    adding a step that branches on permissions.

    **Phase 6 does not want it anyway**, which is what settles the direction of
    the fix. Phase 0 says the required-checks question "moved to Phase 6, which
    asks it per-PR in a form readable at `pull`" — the whole point of that design
    is that Phase 6 needs no permission tier at all. `$PERMS` in its requires-line
    contradicted the phase it was attached to.

    Guarded as a class rather than as the instance, per the issue that filed it:
    a name in a requires-line, or a row in the outputs table, must be something
    Phase 0 actually produces — from the script's emitter or from its own shell.
    """

    # `Requires:` as well as `Requires from Phase 0:`. Phase 2 used the shorter
    # form and named its input in prose — `the PR's ``createdAt`` from Phase 0` —
    # so it slipped this guard on punctuation, twice over: the phrase did not
    # match, and the name was neither `$`-prefixed nor upper-case.
    REQUIRES = re.compile(r"\*Requires(?: from Phase 0)?:(.*)", re.IGNORECASE)
    # A bare backticked identifier in a requires-line: the shape `createdAt` had.
    BARE = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)`")

    def _produced(self) -> set[str]:
        """What a later phase can actually receive: the emitter, plus Phase 0's shell.

        The second half is not padding — `$SCRATCH` is assigned by Phase 0
        directly and never passes through `discover.py`, so a guard reading only
        the emitter would call the most-used output of all a broken promise.
        """
        # Comment lines stripped, and that is load-bearing rather than tidy.
        # Phase 0 documents the whole handoff in a bash fence of `#   NAME=<...>`
        # lines, so an un-stripped scan lets a requires-line be satisfied by the
        # very key list it is meant to be checked against. Caught by mutation:
        # deleting `CREATED_AT` from the emitter left every guard green, because
        # the comment describing it was still there. Same failure `_code_only`
        # exists for one file over — a rule must not be satisfiable by a comment
        # claiming it.
        executable = "\n".join(
            line for line in self.shell[0].splitlines() if not line.lstrip().startswith("#")
        )
        return _emitted_by_discover() | set(ASSIGNED.findall(executable))

    def test_every_requires_line_names_something_phase_0_produces(self):
        produced = self._produced()
        seen = 0
        for number, body in self.phases:
            for line in body.splitlines():
                found = self.REQUIRES.search(line)
                if not found:
                    continue
                seen += 1
                for name in re.findall(r"\$([A-Z_][A-Z0-9_]*)", found.group(1)):
                    self.assertIn(
                        name,
                        produced,
                        f"Phase {number} requires ${name} from Phase 0, which neither "
                        f"discover.py --shell writes nor Phase 0's shell assigns; a phase "
                        f"sourcing the handoff and reading it gets the empty string",
                    )
        self.assertGreater(seen, 0, "no phase states what it requires from Phase 0")

    def test_no_requires_line_names_an_input_in_prose_instead_of_as_a_variable(self):
        """The convention is the shell name, because that is what has to exist.

        Phase 2's line read *"the PR's `createdAt` from Phase 0"*. `discover.py`
        renders `createdAt` in its human-readable report and the emitter never
        wrote it, so the input crossed by being on screen. Naming the variable is
        what puts a requires-line under the guard above at all.
        """
        for number, body in self.phases:
            for line in body.splitlines():
                found = self.REQUIRES.search(line)
                if not found:
                    continue
                for name in self.BARE.findall(found.group(1)):
                    self.fail(
                        f"Phase {number} requires `{name}`, named as prose rather than "
                        f"as the variable the handoff carries. A name without a `$` is "
                        f"one no guard can check and no block can source"
                    )

    def test_the_outputs_table_lists_only_real_outputs(self):
        """The table says later phases consume these *and nothing else*."""
        produced = self._produced()
        rows = re.findall(r"^\|\s*`\$([A-Z_][A-Z0-9_]*)`", dict(self.phases)[0], re.MULTILINE)
        self.assertTrue(rows, "Phase 0 has no outputs table")
        for name in rows:
            self.assertIn(
                name,
                produced,
                f"the Phase 0 outputs table promises ${name}, which nothing in Phase 0 "
                f"writes into the handoff; the table is what later phases are told they "
                f"may consume",
            )


class TestTheCratesAWheelShipsAreRead(SkillHarness):
    """#171. A dependency bump inside a compiled wheel reached the changelog read in
    0.56.0 and stopped there: the pointer to the SBOM method was not followed, and
    ruff 0.16.9's salsa fix (RUSTSEC-2026-0308), which its notes never name, was
    reported as *"nothing security-shaped"*. So the read runs in Phase 3's own block,
    in both ecosystems that install a Python package, rather than behind a pointer.
    """

    def _phase3(self, reference: str) -> str:
        return dict(phases((PLUGIN / "references" / reference).read_text(encoding="utf-8")))[3]

    def test_the_lockfile_block_runs_it_beside_the_auditor(self):
        blocks = "\n".join(bash_blocks(self._phase3("uv-lock.md")))
        self.assertIn('vendored.py" \\\n  --ref "pr-<N>" --base "$BASE_SHA"', blocks)
        self.assertIn('echo "pipaudit exit: $?"', blocks, "two commands, two statuses")

    def test_the_hook_block_runs_it_for_the_package_the_hook_installs(self):
        blocks = "\n".join(bash_blocks(self._phase3("pre-commit.md")))
        self.assertIn("vendored.py", blocks)
        self.assertIn("--package <pkg> --current", blocks)

    def test_the_changelog_pointer_names_the_script(self):
        """The soft pointer was the defect; the note now names the command."""
        source = (PLUGIN / "scripts/changelog.py").read_text(encoding="utf-8")
        self.assertIn("vendored.py in Phase 3 reads whether a wheel ships it", source)


class TestPhase4ReadsTheActionsInterfaceNotOnlyItsNotes(SkillHarness):
    """The release notes understated the change, and the method had no second source.

    `references/actions.md` § Phase 4 said: read the notes for every version in
    the gap, then grep this repo's workflows for what they name. An action cannot
    be run locally at two versions, so reading is the method rather than the
    shortcut — which makes it load-bearing that what is read is complete.

    It is not. Measured on `fpga-board-sim` #363, `astral-sh/setup-uv`
    9.0.0 → 10.0.1, where v10.0.0 disables the cache under `enable-cache: auto`:

        release notes      3 conditions — pull_request_target, workflow_run, release
        action.yml         5 — "GitHub-hosted runners except for release, tag push,
                               pull_request_target, and workflow_run"
        src/utils/inputs.ts 5 — isTagPush checked FIRST, its own branch, its own
                               log line, then the three-event `||` chain

    The word *tag* does not appear anywhere in the notes body. The notes were
    written from the second `if` and missed the first.

    **Two things the diff shows that no reading of the notes does.** `default:
    "auto"` is **unchanged** across the bump — what changed is what `auto` means,
    so a check asking "did a default flip?" correctly answers no while the
    behaviour changed underneath it. And the only place the fourth condition
    surfaced at all was **description prose**, which is why a description-only
    diff is a finding rather than a clean bill.

    **The trigger is not an event name, which is why the grep row missed it.**
    Tag push is `eventName === "push"` *and* `GITHUB_REF` starting `refs/tags/`.
    Grepping a workflow for `pull_request_target:` and `workflow_run:` finds
    nothing; grepping for `push:` matches nearly every workflow ever written.
    Neither answers the question. The check is `push:` carrying a `tags:` key.

    On #363 the verdict was "inert here" and was right — that repo triggers on
    `push: branches: [main]` and `pull_request:` only. It was right by luck: the
    same procedure on a repo with `push: tags:` reports inert about a change that
    is live. Per CONTRIBUTING's fifth row, a defect on a path no reachable PR
    exercises survives the replay gate, and this one did until the notes were
    checked against the source.
    """

    def _phase4(self) -> str:
        for name, section in self._handoffs(4):
            if name == "actions.md":
                return section
        self.fail("Phase 4 does not hand off to actions.md")

    def test_the_interface_is_read_at_both_pins(self):
        """`action.yml` ships in the action's own repo, so it is readable at any pin."""
        self.assertIn(
            "action.yml",
            self._phase4(),
            "Phase 4 for actions reads only the release notes, which are prose written "
            "by the releaser; action.yml is the interface the runner actually loads and "
            "it is fetchable at both SHAs",
        )

    def test_it_is_a_command_rather_than_an_instruction_to_look(self):
        """A phase that says 'check the interface' and hands over no query is a wish.
        The query is `actions.py`'s since 0.66.0, and it needs both ends of the bump."""
        block = next((b for b in bash_blocks(self._phase4()) if "actions.py" in b), "")
        self.assertIn('--ref "pr-<N>"', block, "Phase 4 for actions does not read the interface")
        self.assertIn('--base "$BASE_SHA"', block, "one pin alone shows no change")

    def test_the_lines_it_sends_the_reader_to_are_the_ones_the_script_prints(self):
        """#218. A tool that moved is judged by these, and by the loop its range goes to."""
        source = _code_only((PLUGIN / "scripts/actions.py").read_text(encoding="utf-8"))
        for quoted in ("row:", "changelog.py range:", "NOT OBSERVED"):
            with self.subTest(quoted=quoted):
                self.assertIn(f"`{quoted}`", self._phase4())
                self.assertIn(quoted, source)
        loop = dict(phases((PLUGIN / "references/uv-lock.md").read_text(encoding="utf-8")))[2]
        self.assertEqual(
            _run_changelog_loop(loop, '"astral-sh/uv 0.13.9 0.13.12"'),
            ["--repo-slug astral-sh/uv --from 0.13.9 --to 0.13.12"],
        )

    def test_a_description_only_diff_is_not_a_clean_bill(self):
        """`default: "auto"` never changed; the meaning of `auto` did.

        From the measurement rather than the fix: the fourth condition existed
        *only* in description prose, so a reader who treats description churn as
        cosmetic discards the one place the change was visible.
        """
        self.assertRegex(
            self._phase4(),
            re.compile(r"description", re.IGNORECASE),
            "the diff's description-only case has to be called out, or it reads as "
            "the clean result it looks like — which is how the fourth condition hid",
        )

    def test_an_environment_variable_is_not_answered_by_the_input_grep(self):
        """#162, from round thirty-four's `fpga-board-sim` #436: setup-uv v10.1.0,
        *"`no_proxy`/`NO_PROXY` now respected (previously ignored)"*.

        Row 2 greps for a workflow **input** — a YAML key at line start, in
        workflow files only. An environment variable is exported inside a `run:`
        block or set in some other file. Both forms run as written over a fixture
        carrying the variable in exactly those two places: the input grep reports
        nothing, which the row then read as the repo taking the new default.
        """
        lines = "\n".join(bash_blocks(self._phase4())).splitlines()
        as_input = next((ln for ln in lines if "<the input the notes named>" in ln), None)
        as_env = next((ln for ln in lines if "<the variable the notes named>" in ln), None)
        self.assertIsNotNone(as_input, "row 2's input grep is gone")
        self.assertIsNotNone(as_env, "an environment variable has no command of its own")
        assert as_input is not None and as_env is not None
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/ci.yml").write_text(
                "on: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - run: |\n          export NO_PROXY=internal.example\n"
                "          make test\n",
                encoding="utf-8",
            )
            (root / "ci").mkdir()
            (root / "ci/env.sh").write_text("no_proxy=internal.example\n", encoding="utf-8")
            _commit_as_pr(root, 7)

            def run(line: str) -> subprocess.CompletedProcess[str]:
                for placeholder in (
                    "<the input the notes named>",
                    "<the variable the notes named>",
                ):
                    line = line.replace(placeholder, "NO_PROXY")
                return subprocess.run(
                    ["bash", "-c", line.replace("<N>", "7")],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    check=False,
                )

            self.assertEqual(run(as_input).returncode, 1, "the fixture must defeat the input grep")
            found = run(as_env)
            self.assertEqual(found.returncode, 0, found.stderr)
            self.assertIn("ci.yml", found.stdout)
            self.assertIn("env.sh", found.stdout)

    def test_an_environment_variables_silence_waits_on_the_runners(self):
        """The same issue's second half. A runner's own environment and the repo's
        settings are where no grep reaches, so no hit is `inert here` only beside
        row 3's `runs-on` inventory showing every runner GitHub-hosted, and
        `underivable` otherwise. The sentence after the block read every empty
        result as inert, which this one is not."""
        row = next(
            (
                line
                for line in self._phase4().splitlines()
                if line.startswith("|") and "environment variable" in line
            ),
            "",
        )
        self.assertTrue(row, "the grep table has no row for an environment variable")
        self.assertIn("underivable", row, "its no-hit answer is not `inert here` by itself")
        self.assertIn("runs-on", row, "and it is read together with the runner row")
        flat = re.sub(r"\s+", " ", self._phase4()).lower()
        self.assertRegex(
            flat,
            r"read an empty result as \*inert here\*[^.]*except[^.]*environment variable",
            "the blanket reading of an empty result has to carve this row out",
        )

    def test_row_1_reads_every_trigger_not_a_list_of_names(self):
        """#172. Row 1 was three event names and a `tags:` grep two lines deep:
        `merge_group` was in neither, and 17 of 36 tag-push workflows across 22
        repositories escaped the second -- a bare `push:` runs on every tag. The
        row now points at `runners.py`'s trigger list, which names every event,
        and the closed lists are gone from the block."""
        row = next(
            (
                line
                for line in self._phase4().splitlines()
                if line.startswith("|") and "trigger is newly restricted" in line
            ),
            "",
        )
        self.assertIn("runners.py", row, "Row 1 is not answered by the trigger list")
        self.assertIn(
            "every branch and tag", row, "a bare push is a tag push, and the row must say so"
        )
        self.assertIn("merge_group", row)
        blocks = "\n".join(bash_blocks(self._phase4()))
        self.assertNotRegex(
            blocks,
            r"git grep[^\n]*pull_request_target\|workflow_run",
            "a closed alternation of event names is back in Row 1's block",
        )


class TestTheCurrentPinIsReadInEveryWorkflowBySubpath(SkillHarness):
    """#167. `actions.md` § Phase 2 asked for *"the repo's current pin"* and
    supplied no command, and the #436 run improvised `git show
    origin/main:.github/workflows/ci.yml | grep setup-uv@` -- one workflow, with
    `git show`'s status piped away.

    The issue proposed `<owner>/<action>@`. Measured on cli/cli's `trunk` before
    writing anything in: it exits 1 for `github/codeql-action` and
    `github/gh-aw-actions`, which are pinned by subpath (`.../init@`,
    `.../setup@`) in 4 and 28 `uses:` lines, and that 1 reads as *not pinned*.
    `[/@]` finds them; anchoring on `uses:` drops two comments that mention the
    action. So the line is run here as written, over a fixture with a subpath
    action in two workflows, a comment naming it, and a quoted `uses:`.
    """

    def _phase2(self) -> str:
        return dict(phases((PLUGIN / "references/actions.md").read_text(encoding="utf-8")))[2]

    def test_phase_2_asks_currency_for_the_default_branch(self):
        block = next((b for b in bash_blocks(dict(self.phases)[2]) if "currency.py" in b), "")
        self.assertIn('--default "origin/$DEFAULT"', block, "the current pin is not asked for")
        self.assertIn(
            "`--default` line is **the repo's current pin**",
            re.sub(r"\s+", " ", self._phase2()),
            "actions.md no longer says where the current pin comes from",
        )

    def test_the_default_branchs_pins_are_found_in_every_workflow_by_subpath(self):
        """The fixture #167's `git grep` was run over, now run through
        `currency.workflow_pins`: a subpath action in two workflows, a comment
        naming it, and a quoted `uses:`."""
        import currency

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            flows = root / ".github/workflows"
            flows.mkdir(parents=True)
            a, b = "a" * 40, "b" * 40
            (flows / "codeql.yml").write_text(
                "jobs:\n  a:\n    steps:\n"
                f"      - uses: github/codeql-action/init@{a}  # v3.29.0\n"
                f"      - uses: github/codeql-action/analyze@{a}  # v3.29.0\n",
                encoding="utf-8",
            )
            (flows / "scorecard.yml").write_text(
                "jobs:\n  s:\n    permissions:\n"
                "      security-events: write  # for github/codeql-action/upload-sarif\n"
                f'    steps:\n      - uses: "github/codeql-action/upload-sarif@{b}"  # v3.28.0\n',
                encoding="utf-8",
            )
            _commit_as_pr(root, 1)
            _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
            here = os.getcwd()
            os.chdir(root)
            try:
                pins = currency.workflow_pins("origin/main")
            finally:
                os.chdir(here)
        self.assertEqual(set(pins), {"github/codeql-action"}, "the comment is not a pin")
        self.assertEqual(
            {currency.version_of(p) for p in pins["github/codeql-action"]},
            {"v3.29.0", "v3.28.0"},
            "both workflows, by subpath, and the quoted `uses:`",
        )


def _git(root: pathlib.Path, *args: str) -> None:
    """Commit-capable git in a fixture, whatever the user's own config signs with."""
    subprocess.run(
        [
            "git",
            "-c", "user.email=fixture@example.com",
            "-c", "user.name=fixture",
            "-c", "commit.gpgsign=false",
            *args,
        ],
        cwd=root,
        check=True,
        capture_output=True,
    )  # fmt: skip


def _commit_as_pr(root: pathlib.Path, number: int) -> None:
    """Commit the fixture's files and point `pr-<number>` at the result."""
    if not (root / ".git").exists():
        _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the PR's tree")
    _git(root, "branch", "-f", f"pr-{number}")


def _every_block() -> list[tuple[str, int, str]]:
    """(file, phase, code) for every bash block in the skill and its references.

    `SkillHarness.shell` concatenates a phase's blocks into one string, which is
    right for the ordering guards and wrong here: the question below is asked of
    each block *as a unit*, because a block is what a reader runs in one call.
    Two blocks joined would let Phase 0's own reload satisfy a later phase's.
    """
    found: list[tuple[str, int, str]] = []
    for path in (SKILL, PLUGIN / "references/uv-lock.md", PLUGIN / "references/actions.md"):
        for number, body in phases(path.read_text(encoding="utf-8")):
            found.extend((path.name, number, code) for code in bash_blocks(body))
    return found


def _run_changelog_loop(section: str, ranges: str) -> list[str]:
    """What a reference's changelog loop passes on, over the ranges `currency.py` prints.

    The block is run as written, with `gh` and changelog.py stubbed.
    """
    found = re.search(r"```bash\n((?:(?!```).)*?changelog\.py.*?)```", section, re.S)
    assert found, "the changelog.py block is gone"
    placeholder = "<currency.py's changelog.py ranges, adopted and gap>"
    assert placeholder in found.group(1), "the loop no longer reads currency.py's ranges"
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "bin").mkdir()
        (root / "bin/gh").write_text("#!/bin/sh\necho o/r\n", encoding="utf-8")
        (root / "bin/gh").chmod(0o755)
        (root / "scripts").mkdir()
        (root / "scripts/changelog.py").write_text(
            # An empty argument is what argparse refuses, as `"$4"` would pass one.
            "import sys\nsys.exit(2) if '' in sys.argv[1:] else "
            "print('ARGS', ' '.join(sys.argv[3:]))\n",
            encoding="utf-8",
        )
        scratch = root / "scratch"
        scratch.mkdir()
        (scratch / "phase0.env").write_text(f"SCRIPTS={root / 'scripts'}\n", encoding="utf-8")
        done = subprocess.run(
            ["bash", "-c", found.group(1).replace(placeholder, ranges)],
            capture_output=True,
            text=True,
            check=False,
            env={
                **os.environ,
                "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
                "SCRATCH": str(scratch),
            },
        )
    return [ln.removeprefix("ARGS ") for ln in done.stdout.splitlines() if ln.startswith("ARGS")]


class TestNoBlockReadsTheCheckoutYouAreIn(SkillHarness):
    """*Never audit the working tree* — Phase 0's rule, and six blocks broke it.

    Until 0.55.0, Phase 2's three scan blocks and the three tool-run blocks in
    `uv-lock.md` § Phase 2 read whatever directory the shell was in, which in a
    Claude Code session is the user's checkout: `git grep` and `git ls-files`
    with no tree named, `setext.py`, and a linter handed `.` or a file by a path
    the checkout resolved. The `fpga-board-sim` #438 audit moved into
    `$SCRATCH/pr-438` unprompted before both kinds of read and handed back only
    the `SKILL.md` half.

    Keyed on the crossing — a read of the repository's content through the
    current directory — rather than on the lines, so the next one is caught too.
    The first form of this guard was not: a tool run on `<a representative
    file>` reads that file and the tool's config through the current directory
    as surely as one pointed at `.`, and the #438 replay under 0.55.0's branch
    met two such blocks it did not list. Thirteen lines on the pre-0.55.0 corpus.

    **Where the tree must be on disk, the block runs in `$SCRATCH/pr-<N>`, and
    that worktree exists only where Phase 4 or 5 will run.** A read that can
    name a ref therefore names it — the same replay found `setext.py` moved into
    the worktree and left `underivable` under `--no-execute` — and a tool run,
    which cannot, exits 2 there, which is `underivable` and never `inert here`.
    """

    # Reads the audited repository's content — or, for a tool, its files and its
    # config — through the current directory.
    READS_CWD = re.compile(
        r"\bgit grep\b|\bgit ls-files\b|setext\.py|\bfind \.(?:\s|$)|\s\.(?:\s*$|\s*[|;&])"
        r"|\buv run --no-project --with\b"
    )
    # Names the tree it reads, so the directory it runs from does not matter.
    # `origin/$DEFAULT` is a ref too: `actions.md` § Phase 2 reads the default
    # branch's pins there (#167).
    TREE_NAMED = re.compile(r"pr-<N>|base-<N>|\$BASE_SHA|origin/\$DEFAULT")
    # Moves into a tree the audit owns before it reads — and stops if it cannot.
    # A bare `cd` that fails leaves the block in the checkout, reading it anyway.
    # This pins the rest of the block, because a `cd` moves the shell.
    PINNED = re.compile(r'\bcd "\$(?:SCRATCH/(?:pr|base)-<N>|F)"\s*\|\|\s*exit')
    # These move one command, not the shell, so they pin their own line and no
    # other. Until 0.56.0 they pinned the rest of the block too, and
    # `pre-commit.md`'s `git -C "$SCRATCH/pr-<N>" ls-files` excused a bare `cd`
    # and two `$(git ls-files '*.md')` reads two lines below it.
    LINE_PINNED = re.compile(r'--tree "\$SCRATCH|-C "\$SCRATCH')
    # A `cd` into a tree the audit owns, with no `|| exit` after it. Where the tree
    # is not there, the block carries on in the checkout — which is #165: Phase 3's
    # export ran in the user's checkout under `--no-execute` and exported its
    # lockfile. Keyed on the `cd` itself, not on what reads after it, so a new
    # command in such a block cannot slip past a list of reads.
    BARE_CD = re.compile(
        r'^[ \t]*cd "\$(?:SCRATCH/[^"]*|F)"(?![ \t]*\|\|[ \t]*exit)[ \t]*(?:#[^\n]*)?$', re.M
    )

    def _offenders(self, body: str) -> list[str]:
        """The lines of one block that read the current directory unpinned."""
        offenders: list[str] = []
        pinned = False
        for line in body.splitlines():
            code = "" if line.lstrip().startswith("#") else line.split("  #")[0]
            pinned = pinned or bool(self.PINNED.search(code))
            if pinned or self.LINE_PINNED.search(code) or not self.READS_CWD.search(code):
                continue
            if not self.TREE_NAMED.search(code):
                offenders.append(code.strip()[:100])
        return offenders

    def test_no_block_reads_the_checkout_you_are_in(self):
        offenders = []
        for path in [SKILL, *sorted((PLUGIN / "references").glob("*.md"))]:
            for lang, body in FENCE.findall(path.read_text(encoding="utf-8")):
                if lang in {"bash", "sh", "shell"}:
                    offenders += [f"{path.name}: {o}" for o in self._offenders(body)]
        self.assertEqual(
            offenders,
            [],
            "these read the directory the shell is in — the user's checkout — and not "
            'the PR: name the tree (`git grep … pr-<N> --`) or cd into "$SCRATCH/pr-<N>"',
        )

    def test_every_cd_into_a_tree_the_audit_owns_stops_if_it_cannot(self):
        offenders = []
        for path in [SKILL, *sorted((PLUGIN / "references").glob("*.md"))]:
            for lang, body in FENCE.findall(path.read_text(encoding="utf-8")):
                if lang in {"bash", "sh", "shell"}:
                    offenders += [
                        f"{path.name}: {m.group(0).strip()}" for m in self.BARE_CD.finditer(body)
                    ]
        self.assertEqual(
            offenders,
            [],
            "a `cd` into $SCRATCH that can fail and carry on: add `|| exit 2`, which makes "
            "the rows it feeds `underivable` where the tree is missing, never about the checkout",
        )

    def test_the_bare_cd_pattern_discriminates(self):
        """Anti-vacuity, on literals: the two shapes it must tell apart."""
        for bare in (
            'cd "$SCRATCH/pr-<N>"',
            '  cd "$SCRATCH/pr-<N>"   # the PR\'s tree',
            'cd "$F"',
        ):
            self.assertRegex(bare, self.BARE_CD, bare)
        for guarded in (
            'cd "$SCRATCH/pr-<N>" || exit 2',
            'cd "$SCRATCH/base-<N>" || exit 2   # its files',
            '( cd "$SCRATCH/base-<N>" && $PC run x --all-files )',
        ):
            self.assertNotRegex(guarded, self.BARE_CD, guarded)

    def test_a_per_command_directory_does_not_pin_the_block(self):
        """`git -C` moves one command. A bare `cd` after it, then a read of the
        current directory, is still a read of the checkout."""
        block = (
            'git -C "$SCRATCH/pr-<N>" ls-files | wc -l\n'
            'cd "$SCRATCH/pr-<N>"\n'
            "uvx tool@1.0 format --check $(git ls-files '*.md')\n"
        )
        self.assertEqual(
            self._offenders(block), ["uvx tool@1.0 format --check $(git ls-files '*.md')"]
        )
        # And the control: guarded, the same block reads the PR's tree.
        self.assertEqual(self._offenders(block.replace('pr-<N>"\n', 'pr-<N>" || exit 2\n', 2)), [])


class TestEveryConsumerReloadsTheHandoff(SkillHarness):
    """Phase 0's handoff was written once, sourced once, and read by seven blocks.

    `SKILL.md` states the measurement that makes this fatal, in its own Phase 0:

        Measured against this harness, two separate calls: an `export` in the
        first is **unset** in the second, shell functions likewise, and each call
        is a new shell process.

    Re-measured 2026-08-21 across two Bash calls in one session: `PROBE_VAR` set
    and exported in the first reads `<UNSET>` in the second, a function defined
    in the first is `not found`, and the pids differ.

    0.26.0 fixed `$SCRATCH`'s *derivation* so the next call could name the
    directory. The consequence — that the next call must then actually re-derive
    it and re-source the file — never reached the phases that consume it, so
    `. "$SCRATCH/phase0.env"` appeared exactly once in the plugin, inside the
    phase that writes it.

    Measured cost, running each consuming block in a fresh shell with nothing
    sourced: Phases 1 (uv.lock), 4, 6 and 7 fail loudly — `Permission denied`,
    two exit 2s, and exit 128 — while Phase 1's authorship gate **passes
    silently**, because `for c in $BOT_COMMITS` over an unset variable iterates
    zero times and the gate's file list is empty. `SKILL.md` names that outcome
    "the one outcome worse than a false Hold".
    """

    def _handoff_names(self) -> set[str]:
        """What the handoff carries: the emitter's names, plus `SCRATCH` itself.

        `SCRATCH` never passes through `discover.py` — Phase 0's shell assigns it
        — but it is lost across a call boundary exactly like the rest, and it is
        the one every other value is reached *through*.
        """
        return _emitted_by_discover() | {"SCRATCH"}

    def test_every_block_reading_a_handoff_value_reloads_it(self):
        names = self._handoff_names()
        for file, number, code in _every_block():
            # Only the block that *writes* the handoff is exempt, not the whole
            # phase. Phase 0's later blocks run in their own calls like any
            # other, and the exemption being phase-wide left the sharpest case
            # of all still open: `git show "$BASE_SHA:.github/workflows/ci.yml"`
            # with $BASE_SHA empty exits **0** and serves 17,623 bytes from the
            # index — the user's working tree — which is the exact failure
            # Phase 0's "read every one of them at a ref" rule exists to prevent.
            if "--handoff" in code:
                continue
            used = sorted(n for n in USED.findall(code) if n in names)
            if not used:
                continue
            self.assertIn(
                "phase0.env",
                code,
                f"{file} Phase {number} reads {used} in a block that never sources "
                f"the handoff. Shell state does not cross a Bash call, so every one "
                f"of those is the empty string when the block runs on its own",
            )

    def test_the_scratch_derivation_is_stated_identically_wherever_it_appears(self):
        """Seven copies of a formula is seven places for it to drift.

        The failure this guards is not hypothetical in shape: 0.26.0 changed the
        derivation once already, and a copy left on the old `mktemp` form would
        point a later phase at a directory the handoff is not in — which is the
        same silent-empty outcome, reached through a different door.
        """
        # The assignment alone, not the line it sits on: Phase 0 appends
        # `mkdir -p` to its copy and a later block has nothing to create.
        forms = {
            found for _, _, code in _every_block() for found in re.findall(r'SCRATCH="[^"]*"', code)
        }
        self.assertEqual(
            len(forms),
            1,
            f"the $SCRATCH derivation appears in {len(forms)} different forms; every "
            f"call has to resolve it to the same directory, so they must be one "
            f"string: {sorted(forms)}",
        )

    def test_a_declared_unset_fallback_is_implemented_where_the_block_gates(self):
        """The measured silent failure, stated as the document's own broken promise.

        `for c in $BOT_COMMITS` over an unset variable iterates zero times and the
        gate passes with an empty file list. `SKILL.md` already knows this and
        says what to do instead — *"Where `$BOT_COMMITS` is unset, gate on the
        whole `$BASE_SHA..pr-<N>` diff"* — but the fallback lived only in prose,
        so the runnable block did the silent thing.

        Keyed on the prose declaring a fallback rather than on a name: that is
        what separates `$BOT_COMMITS`, which gates, from `$HUMAN_COMMITS`, which
        is reported and where iterating zero times is the truthful answer. Any
        future output whose absence the prose promises to handle is covered.
        """
        loop = re.compile(r"for\s+\w+\s+in\s+\$\{?([A-Z_][A-Z0-9_]*)\}?")
        names = self._handoff_names()
        bodies = dict(self.phases)
        seen = 0
        for file, number, code in _every_block():
            if file != SKILL.name:
                continue
            for name in loop.findall(code):
                if name not in names:
                    continue
                # Does this phase promise to handle the value being unset?
                if not re.search(rf"\${name}[^\n]*is unset", bodies.get(number, "")):
                    continue
                seen += 1
                self.assertRegex(
                    code,
                    re.compile(rf"\$\{{{name}[+:-]|-z\s+\"?\${name}|-n\s+\"?\${name}"),
                    f"{file} Phase {number} promises a fallback for an unset ${name} "
                    f"and then iterates it anyway; unset it iterates zero times and "
                    f"the gate passes silently, which is worse than a false Hold",
                )
        if not seen:
            # From 0.29.0 nothing in SKILL.md hand-iterates a gating handoff
            # value — `discover.py` derives the gate and its fallback. The
            # per-loop check above still covers anything that comes back; this
            # is what stops the class becoming a silent no-op in the meantime.
            self.assertIn(
                "$SCOPE_GATE",
                dict(self.phases)[1],
                "nothing gates on a handoff list any more and Phase 1 does not read "
                "the derived gate either — the gate has gone missing rather than moved",
            )


class TestEveryEmittedOutputIsConsumedOrDeclaredInert(SkillHarness):
    """0.26.1 closed this class in one direction only.

    Its two guards run table-and-requires-line -> emitter: every name a phase
    *promises* must be one Phase 0 produces. Nothing ran the other way, and the
    drift was already bidirectional when it shipped — the changelog says so:

        the table promised `$PERMS` and `$SCRATCH` while the emitter writes ten
        names including `BASE_REF`, `BRANCH_POINT` and `MAY_EXECUTE`.

    `BASE_REF` was settled there deliberately — "Phase 0's own cross-check that
    no later phase consumes" — and that is a fine answer. `MAY_EXECUTE` was not
    in the same position. Phase 0's prose calls it *"the one bit later phases
    actually branch on"*, offered as the value that crosses in `$PERMS`'s place,
    and no phase branched on it: every occurrence in the plugin was the emit, the
    key-list comment, and two sentences explaining why it exists.

    So the completeness rule now runs both ways, with the exemption written down
    rather than inferred: an emitted name is consumed, or it is named as a
    diagnostic. That is what separates the two cases, and it is a decision
    someone has to make rather than an omission nobody notices.
    """

    DIAGNOSTIC = re.compile(r"Diagnostics? —[^\n]*", re.IGNORECASE)

    def _declared_inert(self) -> set[str]:
        line = self.DIAGNOSTIC.search(dict(self.phases)[0])
        return set(re.findall(r"`\$?([A-Z_][A-Z0-9_]*)`", line.group(0))) if line else set()

    def test_every_emitted_name_is_read_somewhere_or_declared_inert(self):
        inert = self._declared_inert()
        read = {n for _, _, code in _every_block() for n in USED.findall(code)}
        for name in sorted(_emitted_by_discover()):
            if name in inert:
                continue
            self.assertIn(
                name,
                read,
                f"discover.py --shell emits {name} and no block reads it. Either a "
                f"phase should branch on it or Phase 0 should name it a diagnostic, "
                f"the way BASE_REF is — an emitted value nobody reads and nobody "
                f"exempted is a promise that quietly went false",
            )

    def test_the_diagnostics_line_names_only_things_that_are_emitted(self):
        """The exemption must not drift into covering a name that no longer exists."""
        emitted = _emitted_by_discover()
        for name in sorted(self._declared_inert()):
            self.assertIn(
                name,
                emitted,
                f"Phase 0 exempts {name} as a diagnostic, but the emitter does not "
                f"write it; a stale exemption silently widens to whatever is added next",
            )


class TestTheExecutionGateIsReadWhereExecutionHappens(SkillHarness):
    """Phase 0 decided whether the PR may run, and the phases that run it never asked.

    `discover.py` derives the classification — a fork PR, a non-bot author, or an
    account without `push` — and reduces it to `MAY_EXECUTE`. The gate then lived
    only in Phase 0's own prose table, which tells the reader to *run
    `--no-execute`*, six phases before the phases that execute.

    Measured on this plugin's handoff: `MAY_EXECUTE=yes` crosses on every audit
    and nothing has ever read it.
    """

    def _executing(self) -> list[int]:
        return [n for n, body in self.phases if n > 0 and "Executes code from the PR" in body]

    def test_the_phases_that_execute_say_so_and_gate_on_it(self):
        found = self._executing()
        self.assertTrue(found, "no phase declares that it executes the PR's code")
        for number in found:
            self.assertIn(
                "MAY_EXECUTE",
                self.reachable(number),
                f"Phase {number} declares that it executes code from the PR and never "
                f"reads the bit Phase 0 derived to authorise it",
            )

    def test_the_gate_fails_closed_on_an_empty_value(self):
        """An unset handoff yields the empty string, not `no`.

        From the measurement rather than the fix: a block whose handoff never
        loaded sees `MAY_EXECUTE` unset, and `!= no` is true of the empty string.
        The test has to be *for* the authorising value, so anything that is not
        `yes` — including nothing at all — refuses.
        """
        seen = 0
        for file, number, code in _every_block():
            # Uses it, rather than merely naming it: Phase 0's key-list block
            # documents `MAY_EXECUTE=<yes|no>` and tests nothing.
            if not re.search(r"\$\{?MAY_EXECUTE", code):
                continue
            seen += 1
            self.assertRegex(
                code,
                re.compile(r"MAY_EXECUTE[^\n]*=\s*[\"']?yes"),
                f"{file} Phase {number} tests MAY_EXECUTE without testing for `yes`; "
                f"an unset handoff is the empty string, and a negative test passes it",
            )
        self.assertGreater(seen, 0, "no block gates on MAY_EXECUTE")


def _label_values(script: str, function: str, key: str) -> set[str]:
    """Every value one function can put in `key` — its label vocabulary.

    Read from the script's source rather than typed, for the reason the
    required-context guard is: a typed list is a second copy, and it drifts
    silently because the guard keeps passing against its own stale copy.

    Narrow on purpose. A first version collected every lower-case string
    constant in the function and came back with `compared`, `basis`, `login`
    and `sha` — dict keys and API field names — which would have demanded rows
    in Phase 7 for things that are not labels at all. Only two shapes carry a
    label: a `"key": value` entry, and an assignment to a variable of that name.
    Module-level constants (`UNDERIVABLE = "underivable"`) are resolved.
    """
    src = (PLUGIN / "scripts" / script).read_text(encoding="utf-8")
    tree = ast.parse(src)
    consts = {
        t.id: n.value.value
        for n in tree.body
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
        for t in n.targets
        if isinstance(t, ast.Name) and isinstance(n.value.value, str)
    }

    def literal(node: ast.AST) -> set[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return {node.value}
        if isinstance(node, ast.Name) and node.id in consts:
            return {consts[node.id]}
        if isinstance(node, ast.IfExp):
            return literal(node.body) | literal(node.orelse)
        return set()

    for node in ast.walk(tree):
        if not (isinstance(node, ast.FunctionDef) and node.name == function):
            continue
        found: set[str] = set()
        for inner in ast.walk(node):
            if isinstance(inner, ast.Dict):
                for k, v in zip(inner.keys, inner.values, strict=True):
                    if isinstance(k, ast.Constant) and k.value == key:
                        found |= literal(v)
            elif isinstance(inner, ast.Assign):
                names = [t.id for t in inner.targets if isinstance(t, ast.Name)]
                if key in names:
                    found |= literal(inner.value)
                for tgt in inner.targets:
                    if isinstance(tgt, ast.Tuple) and isinstance(inner.value, ast.Tuple):
                        for t, v in zip(tgt.elts, inner.value.elts, strict=False):
                            if isinstance(t, ast.Name) and t.id == key:
                                found |= literal(v)
        if not found:
            raise AssertionError(f"{script}:{function} sets no `{key}` this guard can read")
        return found
    raise AssertionError(f"{script} has no function {function}")


class TestEveryDerivedLabelLandsInTheVerdictTable(SkillHarness):
    """Phase 7's table is the reason two audits on the same evidence agree.

        Every row above is a finding; the verdict is a function of them, and
        leaving that function implicit is how two audits with the same evidence
        reach different recommendations.

    A label the mechanised phases can print and the table does not name falls
    through to the last row — *"Everything derived, nothing above matched →
    Merge as-is"* — and arrives there by exhaustion, which reads in the report
    exactly like arriving there because nothing was wrong.

    Three were in that state. `attributable` and `pre-existing` had rows;
    **`underivable` did not**, so a red *required* check whose cause could not be
    established fell through to `Merge as-is` on a PR that cannot merge. And
    `discover.py` reports `rewritten` and `suspect` as findings, with no row for
    either.

    The table already handles the fourth case of this shape explicitly —
    `$HUMAN_COMMITS` is "a **finding to report**, never a Hold" — which is the
    pattern: where a finding must not carry the verdict, the procedure says so
    rather than trusting the reader to reach the fall-through and read it right.
    """

    def _phase7(self) -> str:
        return dict(self.phases)[7].lower()

    def _verdict_rows(self) -> list[str]:
        """Rows of the table headed `| Evidence | Verdict |`, lower-cased.

        The whole phase is the wrong haystack, and mutation said so: deleting the
        `underivable` attribution row left the guard green, because the word also
        appears in the confidence table and in the `BRANCH_POINT` row two lines
        down. A label has to be found in a row that is *about* it.
        """
        for rows in tables(dict(self.phases)[7]):
            if rows and "verdict" in rows[0].lower() and "evidence" in rows[0].lower():
                return [r.lower() for r in rows[2:]]
        raise AssertionError("Phase 7 has no `| Evidence | Verdict |` table")

    def _assert_row(self, label: str, about: str, why: str) -> None:
        """A row naming both the label and what it is a label *of*."""
        self.assertTrue(
            any(label.lower() in r and about.lower() in r for r in self._verdict_rows()), why
        )

    def test_every_attribution_label_has_a_verdict_row(self):
        labels = _label_values("ci_state.py", "attribute", "label")
        self.assertIn("underivable", labels, "the three-state label set moved")
        for label in sorted(labels):
            self._assert_row(
                label,
                "check",
                f"ci_state.py can label a red context `{label}` and no verdict row "
                f"names that label against a check, so a red required check carrying "
                f"it falls through to Merge as-is",
            )

    def test_every_branch_point_finding_has_a_verdict_row(self):
        """`ok` is the no-finding case; the rest are what `analyse()` reports."""
        verdicts = _label_values("discover.py", "branch_point", "verdict") - {"ok"}
        self.assertEqual(
            verdicts,
            {"rewritten", "suspect", "underivable"},
            "branch_point's verdict vocabulary moved; the table has to move with it",
        )
        for verdict in sorted(verdicts):
            self._assert_row(
                verdict,
                "branch_point",
                f"discover.py reports `{verdict}` as a finding and no verdict row "
                f"names it against BRANCH_POINT; the reader reaches the fall-through",
            )

    def test_a_pin_that_is_not_a_sha_has_a_verdict_row(self):
        """The instance, and it is the one that costs most to leave out.

        `references/actions.md`: a tag or branch pin is "a **promise someone else
        can revoke**", and "a repo whose pins are not evidence". Without a row,
        *we verified the pin* and *this repo's pins are not evidence* produce the
        same verdict and the report has nothing that separates them.
        """
        self.assertRegex(
            self._phase7(),
            re.compile(r"not a 40-hex sha|not sha-pinned|tag or branch"),
            "actions.md makes a mutable pin a finding and the verdict table has no "
            "row for it, so it lands on Merge as-is by exhaustion",
        )

    @staticmethod
    def _advisory_labels() -> dict[str, dict[str, bool | None] | None]:
        """Every label `vendored.classify()` can print, and a placement that prints
        it alone (None if it only ever comes paired). Run, not read: the vocabulary
        is whatever the function returns over every placement a release ships the
        advisory in, since no other kind reaches the output. `current` is absent for
        a package the PR adds, `latest` where nothing is newer than the proposal.
        `underivable at ...` is one label, and the clause after it names a version."""
        found: dict[str, dict[str, bool | None] | None] = {}
        for keys in (
            ("current", "proposed", "latest"),
            ("current", "proposed"),
            ("proposed", "latest"),
            ("proposed",),
        ):
            for values in itertools.product((True, False, None), repeat=len(keys)):
                present: dict[str, bool | None] = dict(zip(keys, values, strict=True))
                if True not in present.values():
                    continue
                parts = [
                    p
                    for p in vendored.classify(present).split(", ")
                    if not p.startswith("and the latest")
                ]
                for part in parts:
                    label = part.split(" at the ")[0]
                    if len(parts) == 1 and found.get(label) is None:
                        found[label] = present
                    else:
                        found.setdefault(label, None)
        return found

    def test_every_place_an_advisory_can_stand_has_a_verdict_row(self):
        """#196. Row 2 held on "a vulnerability in a version being adopted", and
        `vendored.py` placed each advisory in states no row named. A standing one
        matched row 2, and both live audits that met one had to argue past it."""
        labels = self._advisory_labels()
        self.assertEqual(
            set(labels),
            {
                "introduced by this PR",
                "fixed by this PR",
                "fixed above this PR",
                "introduced above this PR",
                "standing",
                "underivable",
            },
            "classify()'s vocabulary moved; the table has to move with it",
        )
        for label in sorted(labels):
            self._assert_row(
                f"**{label}**",
                "advisory",
                f"vendored.py can place an advisory `{label}` and no verdict row names "
                f"that place, so it falls through to Merge as-is or matches a Hold",
            )

    def test_each_advisory_row_gives_the_verdict_the_script_prints(self):
        """The table and `vendored.verdict()` are one function written twice. The
        scripts print the second under every advisory, so the table must agree."""
        expected = {
            vendored.HOLD: "**hold.**",
            vendored.FOLLOW_UP: "**merge as-is, then follow up**",
            vendored.NOT_A_HOLD: "**not a hold on this bump.**",
        }
        for label, present in sorted(self._advisory_labels().items()):
            self.assertIsNotNone(present, f"`{label}` is never printed alone")
            verdict = vendored.selects(present or {})
            rows = [
                r for r in self._verdict_rows() if f"**{label.lower()}**" in r and "advisory" in r
            ]
            with self.subTest(label=label):
                self.assertEqual(len(rows), 1, f"`{label}` should be named by one row")
                cells = [c.strip() for c in rows[0].strip("|").split("|")]
                self.assertIn(
                    expected[verdict],
                    cells[-1],
                    f"the scripts print `{label}` -> {verdict}, and the table's row for it "
                    f"says otherwise: {cells[-1]}",
                )


class TestTheScopeGateChecksWhatProducesItsEvidence(SkillHarness):
    """The gate read its file list through a pipe, so a failing git passed it.

    A pipeline's exit status is its **last** stage. `sort` succeeds on empty
    input, so a `git` that fails yields an empty file list at exit 0 — and an
    empty file list is exactly what the gate reads as *nothing outside the
    manifest and lockfile*. Measured in a real clone:

        out=$(for c in deadbeefdeadbeef; do git show --name-only --format= "$c" \
              2>/dev/null; done | sort -u)
        pipeline exit=0  files=[]

    Both branches had it, the fallback added in 0.28.0 included — so that release
    put a second door on the room it had just locked. Hit by accident on a
    scratch clone where `pr-363` had been deleted: `fatal: ambiguous argument`,
    and exit 0.

    The plugin already states the rule, in Phase 5 and in `uv-lock.md` § Phase 5:
    *"Gate on exit codes. `cmd | tail && next` gates on `tail`, so a failing
    suite sails through."* Phase 1's gate is the highest-stakes command in the
    procedure — it is what stops the audit before Phases 4 and 5 execute the PR's
    code — and it was the one place the rule was not followed.
    """

    # A non-comment statement that runs git and pipes onward — the shape that
    # discards git's status, whether the pipe hangs off the command itself or off
    # the `done` of a loop containing it. Both were present.
    # A single `|`, never `||`: the logical-or is how the fixed form *checks*
    # the status, so a guard that counts it as a pipe fires on the fix.
    PIPED = re.compile(r"^(?!\s*#)[^\n]*\b(?:git|gh)\s[^\n]*(?<!\|)\|(?!\|)", re.MULTILINE)
    # Quoted spans come out first. `--jq '.[] | "\(.x)"'` is jq's pipe inside a
    # single-quoted argument, not a shell pipeline, and four blocks use it.
    # Four more depend on the same stripping for a different reason: a regex
    # alternation lives in quotes too, and `git grep -nE 'uv (sync|run|pip)|…'`
    # is not a pipeline either. Eight blocks in total, 11 spans — measured, and
    # worth stating because the stripping is what makes this guard usable and
    # also what made it blind (#155).
    QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"")

    def _gate_block(self) -> str:
        """The block that *uses* the split, not the one that documents it.

        `"BOT_COMMITS" in code` picked Phase 0's key-list fence — `#   BOT_COMMITS
        =<shas>` — where there is no git and no pipe, so the pipe guard passed
        against a comment. Requiring a `$` is what separates a use from a mention,
        the same discriminator the MAY_EXECUTE guard needs.
        """
        found = [c for _, _, c in _every_block() if re.search(r"\$\{?HUMAN_COMMITS", c)]
        self.assertTrue(found, "no block reads $HUMAN_COMMITS")
        self.assertEqual(len(found), 1, f"expected one gate block, found {len(found)}")
        return found[0]

    @classmethod
    def _pipelines(cls, code: str) -> list[str]:
        """Every git/gh pipeline in one block, quoted spans taken out first.

        Two passes, and each exists because the guard once went green without it.

        **Line continuations are joined.** `actions.md` writes the fetch as
        `gh api … \\` / `  | base64 -d > file` — two physical lines, one
        statement — and a per-line regex misses it, which is how the guard went
        green against the very instance it was widened for.

        **Quotes are then paired per line, not across the block.** A shell string
        does not span a newline anywhere in these files, and the join above has
        already merged the statements that legitimately continue. Paired across
        the whole block, an *unbalanced* apostrophe — the one in a comment's
        `Phase 0's` — opens a span that runs to the next quote anywhere below,
        and everything between is replaced before the matcher sees it. The guard
        then reports clean on text it never read.

        It takes both halves, which is why the shape survived review: an odd
        apostrophe above, and a quoted argument on the code line for the span to
        close on. Measured on the 0.52.0 text — the span opened at check 3's own
        `Phase 0's scope-gate invariant` and closed on the opening quote of
        `-- '.github/workflows/'` one line down, taking `CHANGED=$(git diff
        "$BASE_SHA...pr-<N>"` with it. What reached the matcher had no `git` in
        it at all. A comment with *two* apostrophes pairs on its own line and
        hides nothing, and a code line with no quote leaves the span unclosed and
        hides nothing either.

        The line it hid is a real instance of what this guard is for, in the file
        that documents the distinction. Mutation-check found it; no test did
        (#155).
        """
        joined = re.sub(r"\\\n\s*", " ", code)
        stripped = "\n".join(cls.QUOTED.sub("''", line) for line in joined.split("\n"))
        return cls.PIPED.findall(stripped)

    def test_no_block_reads_git_or_gh_output_through_a_pipe(self):
        """Class-wide, because the gate was one of three.

        Measured, each in a real clone:

            Phase 1 gate            exit 0, empty file list  -> "clean scope"
            Phase 6 trigger read    exit 0, empty output     -> "no PR trigger"
            actions.md Phase 4      two empty files, diff 0  -> "no interface change"

        Every one lands on the reassuring answer, which is what makes the class
        worth a guard rather than three fixes.
        """
        for file, number, code in _every_block():
            for hit in self._pipelines(code):
                self.fail(
                    f"{file} Phase {number} pipes git/gh output onward, so the "
                    f"pipeline reports the LAST stage's status and a failure "
                    f"yields empty output at exit 0: {hit.strip()[:70]}"
                )

    def test_the_guard_still_tells_a_quoted_pipe_from_a_shell_one(self):
        """Both directions, because widening a guard is how a guard stops
        discriminating — and because the scan above is silent by design.

        It passes when the corpus is clean, so it passes just as quietly when the
        matcher has been broken open. Nothing in this class asserted that the
        matcher can *fire* until 0.53.0; the block-level quote pairing it
        replaced was found by mutation rather than by a test, which is the same
        gap one level up.
        """
        for code, want, why in [
            (
                'git ls-tree --name-only "pr-1:.github/workflows/" | sort',
                1,
                "the plain shape: git piped onward, status discarded",
            ),
            (
                "gh api repos/o/r --jq '.[] | \"\\(.name)\"'",
                0,
                "jq's pipe inside a quoted argument is not a shell pipeline, "
                "and four shipped blocks depend on that",
            ),
            (
                "git grep -nE 'uv (sync|run|pip)|pre-commit' pr-1 -- '.github/'",
                0,
                "nor is a regex alternation, which four more blocks depend on "
                "and which no case here covered until 0.53.0",
            ),
            (
                "# reported rather than used to stop, per Phase 0's scope gate\n"
                'git ls-tree --name-only "pr-1:.github/workflows/" -- '
                "'.github/workflows/' | sort",
                1,
                "#155, the shipped shape verbatim: an unbalanced apostrophe in "
                "the comment above, a quoted argument on the code line for the "
                "span to close on, and the `git` token vanishes between them",
            ),
            (
                'gh api "repos/o/r/contents/action.yml" --jq .content \\\n  | base64 -d > out',
                1,
                "the join has to survive: one statement written as two lines",
            ),
            (
                'git rev-parse "pr-1" || { echo no >&2; exit 2; }',
                0,
                "`||` is how the fixed form checks the status, so a guard that "
                "counts it as a pipe fires on the fix",
            ),
        ]:
            with self.subTest(why=why):
                self.assertEqual(len(self._pipelines(code)), want, why)

    # `NAME=$(… git …)` and whatever follows the closing paren.
    CAPTURE = re.compile(r"([A-Z_]+)=\$\((?P<body>(?:[^()]|\([^()]*\))*)\)(?P<after>[^\n]*)")

    def test_every_capture_of_git_output_is_checked(self):
        """Capturing is not enough on its own; something has to act on it.

        Asserted per capture rather than once per block: the block opens with the
        handoff preamble, whose own `|| … exit 2` satisfied a block-wide search
        while the gate's two captures went unchecked. A guard that can be
        satisfied by a *different* line than the one it is about is the same
        failure as one satisfied by a comment.
        """
        block = self._gate_block()
        seen = 0
        for found in self.CAPTURE.finditer(block):
            if "git " not in found.group("body"):
                continue
            seen += 1
            tail = found.group("after") + block[found.end() : found.end() + 120]
            self.assertRegex(
                tail,
                re.compile(r"\|\|\s*(?:\\\n\s*)?\{[^}]*exit 2"),
                f"`{found.group(1)}` captures git output and nothing checks it. "
                f"Exit 2 is this plugin's `could not run`, and it is the honest "
                f"answer: no evidence is not evidence of nothing",
            )
        # One from 0.29.0: the bot half is `discover.py`'s and never reaches a
        # shell. The human half still is, and is still the shape that discards
        # git's status when written as a pipeline.
        self.assertGreaterEqual(seen, 1, "the reported half of the split is still captured")

    # `python3` is here for the redirect shape only: Phase 0 writes its handoff
    # with `python3 "$D" … --shell > phase0.env`, and that script exits 2 when it
    # could not run. A capture never runs a plugin script, so nothing else moves.
    RUNS = re.compile(r"(?<![\w-])(?:git|gh)\s")
    RUNS_REDIRECTED = re.compile(r"(?<![\w-])(?:git|gh|python3)\s")
    # `for f in $(git …)` — the same discarded status with no variable to name
    # it by, and `CAPTURE` cannot see it because there is no `NAME=` in front.
    FOR_SUB = re.compile(r"^(?!\s*#)\s*for\s+\w+\s+in\s+\$\((?P<body>[^)]*)\)", re.MULTILINE)
    # The third crossing. `NAME=$(git …)` and `for f in $(git …)` keep the output
    # in the shell; a redirect parks it in a file that a later line reads. All
    # three drop the status, and the class is the crossing rather than the
    # spelling — which is why 0.54.0 keys on it: #158 arrived as a redirect
    # precisely because the 0.53.0 guard read substitutions only.
    REDIRECT = re.compile(
        r"^(?!\s*#)(?P<stmt>[^\n]*?)\s>(?!>)\s*\"?(?P<dest>[^\s\">|;&]+)\"?(?P<after>[^\n]*)",
        re.MULTILINE,
    )

    def _acted_on(self, name: str, tail: str) -> str | None:
        """How this capture's status is acted on, or None if nothing does.

        Two forms, both already in the shipped blocks, and neither an allow-list
        entry: each has to attach to *this* capture — positionally for the first,
        by naming the variable for the second — for the reason the gate test
        above states. A guard a different line can satisfy is a guard a comment
        can satisfy.

        A third was written and dropped for never firing. `actions.md` captures
        `git grep` as `); RC=$?` because exit 1 there means *found nothing*,
        which is an answer rather than a failure — but the test that then reads
        `$RC` ends in `|| { … exit 2; }`, so the first form below already accepts
        both of its instances. A clause no input reaches is the vacuity this
        file's own anti-vacuity guards exist for.
        """
        # `|| { … exit N }`, with the line continuation allowed on either side of
        # the `||`. Phase 6's `MERGED=` writes it as `) \` / `  || { … exit 1; }`,
        # and a pattern allowing the break only *after* the `||` reads that as
        # unchecked — a defect in the guard rather than in the line.
        if re.search(r"(?:\\\s*)?\|\|\s*(?:\\\s*)?\{[^}]*exit\s+\d", tail):
            return "`|| { … exit N }`"
        # An explicit branch on whether the capture came back empty. Phase 0's
        # `HELD=` is this one, and its own comment says why: the pin assertion
        # further down is what decides, so empty here is an answer, not a failure.
        if re.search(r"\[\s*-[nz]\s+\"\$\{?" + re.escape(name) + r"\b", tail):
            return f"a `[ -n ]` / `[ -z ]` branch on `${name}`"
        return None

    def _redirect_checked(self, after: str, window: str) -> str | None:
        """A redirect's status has to be read on the redirect's **own** statement.

        `after` is the rest of that statement; `window` is what follows it. The
        distinction matters here and does not for a capture: two redirects in a
        row are two commands, so a search spanning both is satisfied by the
        second's `||` while the first goes unchecked. That is the "satisfied by
        a different line" failure the gate test above names, and the first draft
        of this guard had it — caught by mutating `uv-lock.md`'s pair, where
        reverting only the first line left the guard green (0.54.0).
        """
        if re.search(r"(?:\\\s*)?\|\|\s*(?:\\\s*)?\{[^}]*exit\s+\d", after):
            return "`|| { … exit N }` on the redirect's own statement"
        # `; RC=$?` and then a test on it. Dropped from `_acted_on` in 0.53.0 for
        # never firing — a capture's test on `$RC` ends in a `||` the first form
        # already accepts — and reinstated here, where it is the only form
        # available: Phase 0 writes its handoff with a script whose exit 1 means
        # *found something*, so a bare `||` would abort every audit with findings.
        if re.match(r"\s*;\s*RC=\$\?", after) and re.search(r'\[\s*"\$RC"', window):
            return "`; RC=$?` and a test on `$RC`"
        return None

    def _unread_captures(self, code: str) -> list[str]:
        """Every command substitution running git or gh whose status nothing reads.

        Two shapes, because the defect has two homes and only one of them has a
        variable to name it by. `NAME=$(git …)` is the shape the gate test above
        has always looked at; `for f in $(git …)` is the same discarded status
        with nowhere to put a check, and it iterates **zero times** on a read
        that failed — which is also what a tree with nothing to report looks like
        from outside the loop.
        """
        # The same continuation join the pipeline guard uses, with a marker left
        # behind: the break is meaningful here, because `) \` / `  || {` is a
        # form this has to read as checked.
        joined = re.sub(r"\\\n\s*", " \\ ", code)
        found = []
        for hit in self.REDIRECT.finditer(joined):
            if not self.RUNS_REDIRECTED.search(hit.group("stmt")):
                continue
            window = joined[hit.end() : hit.end() + 220]
            if self._redirect_checked(hit.group("after"), window) is None:
                found.append(f"{hit.group('stmt').strip()[:52]} > {hit.group('dest')}")
        for hit in self.FOR_SUB.finditer(joined):
            if self.RUNS.search(hit.group("body")):
                found.append(hit.group(0).strip())
        for hit in self.CAPTURE.finditer(joined):
            if not self.RUNS.search(hit.group("body")):
                continue
            name = hit.group(1)
            tail = hit.group("after") + joined[hit.end() : hit.end() + 200]
            if self._acted_on(name, tail) is None:
                found.append(f"{name}=$({hit.group('body').strip()[:60]})")
        return found

    def test_no_capture_of_git_output_goes_unread_anywhere(self):
        """The gate test above, asked of every block — and it found two things.

        `test_every_capture_of_git_output_is_checked` has been scoped to the one
        block since 0.29.0, and the class this file is about does not stop at
        that block's edge. Widening a check re-opens its noise floor, so this was
        prototyped over every bash block in the shipped files before it was
        written:

            captures running git or gh   48 assignments + 1 `for … in`
            not acted on                  3
            false positives               0

        The three were Phase 0's `REPO=$(gh repo view …)` — the derivation every
        later call rebuilds `$SCRATCH` from, and the only one with nothing
        downstream to catch it, because what catches the other forty-seven is the
        handoff this block has not written yet — and, both in `actions.md`
        § Phase 1, `for f in $(git ls-tree …)`, whose failure prints nothing at
        all, and `CHANGED=$(git diff … | grep … | grep …)`, which the pipeline
        guard above reaches from the other side.

        Two near-misses set the shape of `_acted_on`, and both are real forms
        rather than exemptions: Phase 6's `MERGED=` breaks the line *before* the
        `||`, and Phase 0's `HELD=` branches on emptiness on purpose — its own
        comment says why.
        """
        for file, number, code in _every_block():
            for hit in self._unread_captures(code):
                self.fail(
                    f"{file} Phase {number}: `{hit}` runs git or gh in a command "
                    f"substitution and nothing acts on the status. A substitution "
                    f"keeps the output and throws the status away, so a call that "
                    f"could not run comes back empty — and empty is what success "
                    f"looks like from here"
                )

    def test_the_capture_guard_fires_on_both_shapes_and_on_neither_fix(self):
        """Anti-vacuity, and the reason it is a separate test.

        The scan above passes when the corpus is clean, so it passes just as
        quietly when the matcher has stopped matching. Both lines below are
        verbatim from 0.52.0, where they shipped; both fixes below are verbatim
        from what replaced them.
        """
        for code, want, why in [
            (
                "REPO=$(gh repo view --json nameWithOwner --jq .nameWithOwner)\n"
                'SCRATCH="${SCRATCH:-${TMPDIR:-/tmp}/dbaudit-${REPO}-<N>}"',
                1,
                "0.52.0's Phase 0 bootstrap: nothing reads the status, and an "
                "empty $REPO moves the whole run's scratch directory",
            ),
            (
                "REPO=$(gh repo view --json nameWithOwner --jq .nameWithOwner) \\\n"
                '  || { echo "gh could not name this repo" >&2; exit 2; }',
                0,
                "and its fix",
            ),
            (
                'for f in $(git ls-tree --name-only "pr-1:.github/workflows/"); do\n'
                '  printf "%s" "$f"\ndone',
                1,
                "0.52.0's actions.md check 2: a failed list iterates zero times "
                "and prints nothing, which is also what clean looks like",
            ),
            (
                'WF=$(git ls-tree --name-only "pr-1:.github/workflows/") \\\n'
                '  || { echo "cannot list workflows" >&2; exit 2; }\n'
                'for f in $WF; do\n  printf "%s" "$f"\ndone',
                0,
                "and its fix — the list is captured, checked, then iterated",
            ),
            (
                'MERGED=$(git merge-tree --write-tree "origin/main" "pr-1") \\\n'
                '  || { echo "the merged tree conflicts" >&2; exit 1; }',
                0,
                "Phase 6 breaks the line before the `||`, and a pattern allowing "
                "the break only after it would read this as unchecked",
            ),
            (
                "HELD=$(git branch --list \"pr-1\" --format='%(worktreepath)')\n"
                'if [ -n "$HELD" ]; then echo held >&2; fi',
                0,
                "Phase 0 branches on emptiness on purpose: there, empty is the "
                "answer rather than the failure",
            ),
            (
                'HUMANS=$(for c in $HUMAN_COMMITS; do git show "$c"; done) \\\n'
                '  || { echo "cannot read a commit" >&2; exit 2; }',
                0,
                "a `for` inside a capture is the capture's shape, not the "
                "loop's — the guard must not count it twice",
            ),
            (
                'git show "pr-1:uv.lock" > "$SCRATCH/pr.uv.lock"',
                1,
                "the third crossing (#158): a redirect parks the output in a "
                "file and drops the status, and 0.53.0's guard read only "
                "substitutions",
            ),
            (
                'git show "pr-1:uv.lock" > "$S/a.lock"\n'
                'git show "b:uv.lock"    > "$S/b.lock" || { echo no >&2; exit 2; }',
                1,
                "and the check has to be on the redirect's OWN statement: this "
                "pair left the guard green in its first draft, because the "
                "second line's `||` answered for the first",
            ),
            (
                'python3 "$D" --shell > "$S/phase0.env"; RC=$?\n'
                '[ "$RC" -le 1 ] || { echo no >&2; exit 2; }',
                0,
                "`; RC=$?` is the only form available where exit 1 means found "
                "something — dead for captures, live here",
            ),
            (
                'git log --oneline >> "$S/audit.log"',
                0,
                "`>>` appends and is not this shape; the first draft parsed it "
                "as a redirect whose destination was `>`",
            ),
        ]:
            with self.subTest(why=why):
                self.assertEqual(len(self._unread_captures(code)), want, why)


class TestThePluginRootResolvesWhereItIsUsed(SkillHarness):
    """`references/uv-lock.md` named its scripts with a token nothing expands.

    Two measurements this repo already had, never put together:

    - `${CLAUDE_PLUGIN_ROOT}` is substituted into `SKILL.md`'s **text** at skill
      load (0.24.0, settled from a 62,674-character injection whose `D=` line
      reads as an absolute path against a file holding the token on disk).
    - `$CLAUDE_PLUGIN_ROOT` is **empty** in the Bash tool's environment, on
      marketplace install and `--plugin-dir` alike (#52, `ROOT=[]`).

    A reference file is never injected — the model reads it off disk — so the
    token arrives at the shell intact and the path collapses to
    `/skills/dependabot-audit/scripts/audit.py`. Two lines shipped that way from
    0.15.0, and `references/actions.md` happens to contain none, which is why
    three replay rounds on an actions bump never ran one.

    The old guards blessed it: `EXTERNAL` called the variable harness-supplied,
    and the path check asked only whether the *target file* exists. Both pass on
    a line that cannot execute.
    """

    def _docs(self):
        yield SKILL
        yield from sorted((PLUGIN / "references").glob("*.md"))

    def test_the_token_is_absent_from_every_file_the_harness_does_not_inject(self):
        for doc in sorted((PLUGIN / "references").glob("*.md")):
            found = PLUGIN_PATH.findall(doc.read_text(encoding="utf-8"))
            self.assertEqual(
                [],
                found,
                f"{doc.name} names ${{CLAUDE_PLUGIN_ROOT}}/{found[0] if found else ''}. "
                f"Only SKILL.md is substituted at skill load; a reference is read off "
                f"disk, so the token reaches the shell where the variable is empty and "
                f"the path resolves to /skills/... — use $SCRIPTS from the handoff",
            )

    def test_the_bootstrap_happens_once_and_in_phase_0(self):
        """One line may depend on the substitution, because one line has to."""
        whole = SKILL.read_text(encoding="utf-8")
        self.assertEqual(
            1,
            len(PLUGIN_PATH.findall(whole)),
            "SKILL.md should reach the plugin root exactly once — Phase 0's "
            "bootstrap. Every later use is a second dependency on a substitution "
            "that holds in one file and one file only",
        )
        self.assertTrue(
            PLUGIN_PATH.search(dict(self.phases)[0]),
            "the one bootstrap is not in Phase 0, so a phase that runs earlier "
            "than the derivation depends on it",
        )

    def test_every_script_reached_through_the_handoff_exists(self):
        for doc in self._docs():
            for name in SCRIPTS_PATH.findall(doc.read_text(encoding="utf-8")):
                self.assertTrue(
                    (PLUGIN / "scripts" / name).exists(),
                    f"{doc.name} runs $SCRIPTS/{name}, which is not in scripts/",
                )

    def test_the_scripts_directory_is_an_output_phase_0_actually_emits(self):
        self.assertIn(
            "SCRIPTS",
            _emitted_by_discover(),
            "the references name $SCRIPTS and discover.py --shell does not write "
            "it, so every one of them resolves to /audit.py",
        )

    def test_the_directory_is_derived_from_the_script_rather_than_written_down(self):
        """A literal path pins a version; `__file__` cannot name the wrong copy.

        0.23.0 recorded the hazard from the other direction — an invented
        `export CLAUDE_PLUGIN_ROOT=…/0.22.1` pins a release into a cache that
        keeps every older copy, and carried forward it audits with a stale plugin
        silently and successfully. The emitter closes it only while the value
        comes from the file doing the emitting.
        """
        src = (PLUGIN / "scripts/discover.py").read_text(encoding="utf-8")
        emitter = next(
            ast.unparse(node)
            for node in ast.walk(ast.parse(src))
            if isinstance(node, ast.FunctionDef)
            and "Phase 0 outputs. Sourced, not transcribed." in ast.unparse(node)
        )
        line = next(ln for ln in emitter.splitlines() if "SCRIPTS=" in ln)
        self.assertIn(
            "__file__",
            line,
            f"SCRIPTS is emitted as {line.strip()!r} rather than derived from the "
            f"script's own location; a written-down path is one that can name a "
            f"different version than the one running",
        )


class TestPhase5NamesTheGroupsTheInstallCovered(SkillHarness):
    """A frozen install can contain none of the packages under audit and pass.

    `uv sync --locked` installs `tool.uv.default-groups`, which defaults to
    `["dev"]`. Measured on uv 0.12.5 against a project with two groups:

        uv sync --locked                  dev package installed, other absent
        uv sync --locked --group lint     both installed

    So a bump into `lint`, `test`, `docs` — or into anything once
    `default-groups` is narrowed — is not installed, nothing fails, and Phase 5
    reports a green reproduction for an environment that never held the package
    the PR is about.

    The `fpga-board-sim` #365 hand-back proposed `--group dev` as the fix, on the
    reasoning that the plain form installs nothing under audit for a dev bump.
    The table above says otherwise: that repo declares its group as `dev` and no
    `[tool.uv]` at all, so the flag was a no-op and the bump *was* exercised. The
    defect is the row underneath, and a memorised flag does not close it — the
    environment has to be asked, which is what the phase already does for the
    interpreter and the forks.
    """

    def test_the_row_is_qualified_by_which_groups_it_covered(self):
        """Asserted against the qualifier table, not the phase body.

        A body-wide search for "group" passes on `--group`, on `default-groups`,
        and on the word appearing anywhere at all — mutation-checked and it did.
        The claim is narrower than that: the table listing what "reproduced"
        asserts past must carry a row for this, because that table is what a
        writer reads when composing the row.
        """
        qualifiers = [
            table
            for table in tables(self.material(5))
            if any("which install" in row.lower() for row in table)
        ]
        self.assertTrue(qualifiers, "Phase 5 has no table of what qualifies its row")
        rows = "\n".join(qualifiers[0]).lower()
        self.assertIn(
            "which groups",
            rows,
            "the qualifier table names which install, which interpreter and which "
            "forks. A bump outside the default groups is absent from the "
            "environment in the same way and with nothing to show for it, so it "
            "belongs in the same table rather than in prose beside it",
        )

    def test_the_sync_says_why_it_carries_no_group_and_which_sync_to_repeat(self):
        """#137. Three replays of #437 re-derived the design (plain sync, reconcile,
        re-sync), and one of them got it wrong. The flag was never missing; what
        was missing was any statement of why.

        "Re-sync with `--group`" also named no command. On the wheels-held path a
        plain re-sync drops the holds, and the row's "held N of M" then
        describes a sync that did not build the environment.
        """
        runs = self.reachable(5)
        self.assertIn(
            "# No --group here, by design: the reconcile below decides it",
            runs,
            "the strict sync block has to say that its missing --group is the design",
        )
        self.assertRegex(
            runs,
            r'uv sync --locked "\$\{ARGS\[@\]\}"\s+# a failed reconcile re-runs this with --group <name>',
            "and the wheels-held line has to say it is the one a failed reconcile re-runs",
        )
        self.assertIn(
            "re-run the sync that built this environment, with `--group <name>` appended",
            re.sub(r"\s+", " ", self.material(5)),
            "the reconcile has to name which sync to repeat, not only the flag",
        )

    def test_the_default_is_measured_rather_than_assumed_either_way(self):
        """Both wrong readings are live: that `dev` needs a flag, and that no group does."""
        phase5 = self.material(5)
        self.assertIn(
            "default-groups",
            phase5,
            "Phase 5 must name what the plain command actually installs. Without "
            "it, `--group dev` reads as necessary where it is a no-op and as "
            "sufficient where the group is called something else",
        )

    def test_the_installed_set_is_reconciled_against_the_packages_that_moved(self):
        """Phase 1 derived the set; the environment will say what it has.

        Not `uv pip list` on its own: § Phase 5 has printed the installed
        versions since 0.20.0, to answer *which interpreter*, and a guard
        asserting the command passes without the reconciliation ever being
        written. Mutation-checked, and it did — the same shape as the 0.24.0
        guard satisfied by a narrative quoting the string it looked for.

        What is new is where the filter comes from. A hand-typed list of names
        re-introduces the defect one layer up, because the names would be read
        off the PR title, which a grouped bump does not carry.
        """
        # Two lines since 0.45.0, not one: the list is captured and its status
        # checked before it is filtered, because piping it straight into grep
        # handed uv's failure to grep's "no match". Both halves are asserted so
        # neither can go on its own.
        runs = self.reachable(5)
        self.assertRegex(
            runs,
            r"LIST=\$\(uv pip list --python \.venv/bin/python",
            "the environment's package list has to be captured from this "
            "environment -- a bare `uv pip list` lists uv's own Python when there "
            "is no .venv, at exit 0",
        )
        self.assertRegex(
            runs,
            r'"\$LIST" \| grep -E [^\n]*Phase 1 named',
            "nothing checks the bumped packages against what was installed. That "
            "is the one test a wrong dependency group cannot pass, and the set to "
            "check against has to be the one Phase 1 derived",
        )


class TestPhase4DoesNotIsolateAGateThatNeedsTheProject(SkillHarness):
    """`--no-project` was written for ruff and applied to every gate.

    A type checker denied the project's dependencies degrades every expression
    from them to `Any` under `ignore_missing_imports`, and `warn_return_any` —
    implied by `strict = true` — then fires on code that is fine. `gate_diff.py`
    reports the difference faithfully; the difference is the environment.

    The repo this came from documents the trap in its own pre-commit config, as
    the reason its mypy hook is local rather than `mirrors-mypy`. Phase 4 walked
    into it anyway.

    Measured while fixing it, and not in the hand-back: `--no-project` is not
    isolation. With a `.venv` beside the working directory the `--with` overlay
    is layered on it and the project's dependencies are importable; with none
    they are absent. Same command, uv 0.12.5.
    """

    def test_the_flag_is_qualified_rather_than_given_for_every_gate(self):
        phase4 = self.material(4)
        self.assertIn(
            "--no-project",
            phase4,
            "Phase 4's recipe is built on the flag; the guard below is about "
            "whether the exception to it is stated",
        )
        self.assertRegex(
            phase4.lower(),
            r"--no-project[^.]{0,200}(wrong|right for)",
            "Phase 4 gives `--no-project` three times and never says which gates "
            "it is wrong for, so the recipe reads as universal",
        )

    def test_the_symptom_is_named_so_a_false_difference_is_recognisable(self):
        phase4 = self.material(4)
        self.assertIn(
            "warn_return_any",
            phase4,
            "the failure is a difference that looks real. Naming the mechanism is "
            "what lets a reader tell it from a behaviour change",
        )

    def test_the_flag_is_not_described_as_isolation_it_does_not_give(self):
        self.assertIn(
            ".venv",
            self.material(4),
            "`--no-project` layers on a `.venv` when it finds one, so what the "
            "flag means depends on a directory. A phase that runs three of these "
            "and compares them has to say so",
        )


class TestExposureIsEstablishedRatherThanAssumed(SkillHarness):
    """Phase 2 answered "is this repo in scope" with one grep over repo config.

    That works for a rule or a flag. Two ordinary cases fall outside it, and both
    return a confident `inert here` nobody established.

    **A changelog entry naming a dependency.** `rumdl` 0.2.60 ships
    `deps: update h2 to 0.4.16` under **Fixed**, with no `Security` heading —
    RUSTSEC-2026-0258. The crate is Rust inside a Python wheel, so `pip-audit`
    is clean under both `-s pypi` and `-s osv`, correctly, and the repo's config
    has never heard of `h2`. Reading the wheel's PEP 770 SBOM answers it:
    CycloneDX 1.5, 178 components, no `h2` — while `tokio` is there, so the
    document is the real shipped set. `Cargo.lock` says the opposite, because it
    carries `[dev-dependencies]` and `jsonschema` is one.

    **A rule the repo disables.** `rumdl` 0.2.59 fixed a destructive `MD013`
    autofix in a repo running `--fix` on every Markdown commit. `disable =
    ["MD013"]` is a claim about a file; `rumdl check README.md` clean against
    `--no-config` finding 32 is a claim about the tool.
    """

    def test_phase_2_says_the_grep_cannot_answer_a_vendored_dependency(self):
        self.assertRegex(
            self.material(2).lower(),
            r"grep[^.]{0,400}(cannot|only when)",
            "Phase 2 called the scope test `one grep`, which is false for an "
            "advisory against a dependency vendored out of another ecosystem — "
            "the case where every Python-side scanner is correctly clean",
        )

    def test_the_shipped_set_is_read_from_the_wheel_not_the_vendored_lockfile(self):
        phase2 = self.material(2)
        self.assertIn(
            "sboms/",
            phase2,
            "the shipped set is in the wheel's own SBOM; nothing else in reach "
            "distinguishes a vendored crate that is compiled in from one that is not",
        )
        self.assertIn(
            "dev-dependencies",
            phase2,
            "a reader who reaches for Cargo.lock instead finds the crate and calls "
            "it exposure — it records dev-dependencies, which are not in the binary",
        )

    def test_a_wheel_with_no_sbom_is_underivable_rather_than_clean(self):
        self.assertRegex(
            self.material(2).lower(),
            r"no sbom[^.]{0,200}underivable|underivable[^.]{0,200}sbom",
            "PEP 770 coverage is partial, so a missing SBOM says nothing about a "
            "missing crate. Collapsing it into `clean` builds the unverified "
            "verifier this plugin exists to argue against",
        )

    def test_a_disabled_rule_is_proven_by_running_the_tool_both_ways(self):
        """Since 0.61.0 the runs are `rulecheck.py`'s, so the flags are in the code
        `reachable(2)` follows into, and the prose names the script."""
        runs = self.reachable(2)
        for flag in ("--no-config", "--isolated"):
            self.assertIn(
                flag,
                runs,
                "an `inert here` resting on a config line is an assertion about the "
                "file while the verdict is about the tool — the same gap Phase 6 "
                "closed for a red check by attributing it",
            )
        self.assertIn("rulecheck.py", self.material(2))

    def test_the_second_run_names_the_rule_rather_than_only_dropping_the_config(self):
        """Dropping the config falls back to the tool's own defaults, which are
        not every rule.

        Where the config is an allow-list — `select = [...]`, which never enables
        the rule rather than disabling it — both runs go silent and `inert here`
        is written off two runs that tested nothing. Measured on ruff 0.16.7 and
        0.16.8 against a `select` carrying no `N`: `--isolated` passes on a file
        whose only fault is an `N802`, and `--isolated --select N802` reports it.
        Round twenty-four met it on #437, whose `select` has no `SIM`, and forced
        the rules on by hand (#139).
        """
        runs = self.reachable(2)
        for flag in ("--select", "--enable"):
            self.assertIn(
                flag,
                runs,
                f"the second run has to name the rule ({flag}); without it an "
                "allow-list config and a tool that never runs the rule are the "
                "same silence",
            )
        self.assertRegex(
            self.flat(2),
            r"underivable[^.]{0,40}a control did not fire",
            "and a control that never fired is `underivable` — the input never "
            "exercised the rule — rather than the `inert here` it reads as",
        )

    def test_the_scope_row_covers_the_config_that_never_enables_the_rule(self):
        """The row said *a rule this repo disables*, and an allow-list config
        disables nothing: it selects, and everything outside the selection is off
        without being named anywhere."""
        row = self._scope_table()[2]  # header, dependency, rule
        self.assertIn("never enables", row, "the row still covers only the disabling case")
        self.assertIn(
            "with that rule selected by name",
            row,
            "and its method has to name the rule in the second run",
        )
        self.assertIn("rulecheck.py", row, "and say what runs it")

    COUNTS: ClassVar[dict[str, int]] = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
    }

    def _scope_table(self) -> list[str]:
        for table in tables(dict(self.phases)[2]):
            if any("Why the config cannot answer it" in row for row in table):
                return [row for row in table if row.startswith("| ") and "---" not in row]
        self.fail("Phase 2 has no scope-test table")

    def test_the_counted_sentence_matches_the_table_it_counts(self):
        """CONTRIBUTING's own trap: *"The rule named two of the four until
        0.29.0."* A counted list stops covering what it was written for the
        moment a row is added, and the sentence keeps reading as complete.

        0.36.0 added the third row — an entry naming a **file type** or a
        **document shape** rather than a setting, where no config key exists to
        grep and "no config line matches" reads as `inert here`. Found by a run
        that improvised `git grep` over `*.md` and a count of `.rs` files.
        """
        rows = len(self._scope_table()) - 1  # the header is a row too
        found = re.search(
            r"\b(one|two|three|four|five|six) cases? fall outside", dict(self.phases)[2]
        )
        self.assertIsNotNone(found, "Phase 2 no longer counts the cases the grep cannot answer")
        assert found is not None
        self.assertEqual(
            self.COUNTS[found.group(1)],
            rows,
            f"the sentence says {found.group(1)} cases and the table has {rows} rows",
        )

    def test_the_third_case_greps_the_tree_rather_than_the_config(self):
        """The affected path is a file type and a document shape, so exposure is
        how many files carry it — and zero is a finding like any other."""
        phase2 = self.material(2)
        self.assertRegex(
            phase2,
            r"git grep -lE .*\*\.md.*\n.*git grep .*\*\.rs",
            "Phase 2 must give the content greps, not only say to grep content",
        )
        self.assertRegex(
            phase2,
            r"(?is)`1` is a real zero; `128` is `underivable`|exits `1` on\s*\n?no match and `128`",
            "and it must separate no-match from could-not-run, or the third row "
            "rebuilds the very confusion it was added to remove",
        )

    def test_the_third_case_does_not_pipe_the_count(self):
        """`git grep … | wc -l` prints 0 at exit 0 whether it matched nothing or
        could not run, which turns `underivable` into `inert here`. The class-wide
        pipe guard already forbids it; this says the prose warns about it too,
        because the reader is the one who will reach for `wc`."""
        self.assertIn(
            "do not pipe these into `wc`",
            dict(self.phases)[2],
            "the reader has to be told why the obvious shortening is wrong",
        )

    def test_the_shape_scan_is_read_as_a_superset(self):
        """Its regex matches every `---` thematic break and reads no `>` prefix.

        On `fpga-board-sim` #437 it listed 20 files, all of them plain `---`,
        while the shape at issue was in none. The sentence that followed it said
        *"Exposure is how many files carry the shape"*, so a run taking the block
        at its word reported 20 exposed files and an urgency that did not exist.
        Round twenty-two narrowed it by hand and said so in its hand-back.
        """
        phase2 = dict(self.phases)[2]
        self.assertIn(
            "its zero is conclusive, and its count is not",
            re.sub(r"\s+", " ", phase2),
            "a superset count read as exposure is a finding nobody measured",
        )
        self.assertRegex(
            self.material(2),
            r"git grep -lE '\^\[\[:blank:\]\]\*>",
            "and the narrowing to the quoted shape has to be a command, not advice",
        )

    def test_the_documented_scans_match_the_shapes_they_claim(self):
        """Runs the three regexes as written, through `git grep`, over every shape.

        0.46.0 called the first scan a superset whose zero is conclusive, but it
        was anchored at column 0, and of five fixtures it matched one. MD065's
        quoted shape and MD026's list-item shape, the two this passage names, were
        both invisible to it. A tree carrying only those scanned to zero, and the
        zero was called conclusive. Round twenty-four found it by needing its own
        grep for the list-item shape. Python's `re` cannot stand in here, because
        it has no `[[:blank:]]`, which is the point of the POSIX form.

        **`git grep`, not `grep`, because the engine is part of the claim.** This
        ran `grep -qE` until 0.48.0, and on a machine where `grep` is ugrep 7.8.4
        the CRLF shape below passes there and fails in `git grep`, which is what
        the block actually runs. Two of the shapes are 0.48.0 fixes: a single `-`
        is a setext underline in CommonMark, and a CRLF line ends on a `\\r` that
        `[[:blank:]]*$` does not match, so `git grep` listed no file at all in a
        CRLF repository.
        """
        found = re.findall(
            r"git grep -lE '([^']+)' pr-<N> -- '\*\.md';\s*echo \"(\w+) scan exit", self.material(2)
        )
        scans = {label: regex for regex, label in found}
        self.assertEqual(set(scans), {"shape", "quoted", "indented"}, "the scans Phase 2 documents")
        shapes = {
            "top": "---",
            "setext": "===",
            "list": "  ======",
            "tab": "\t---",
            "quote": "> ---",
            "nested": ">> ===",
            "list-quote": "   > ---",
            "one-dash": "-",
            "list-one-dash": "  -",
            "crlf": "---\r",
        }
        expected = {
            "shape": set(shapes),
            "quoted": {"quote", "nested", "list-quote"},
            "indented": {"list", "tab", "list-one-dash"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            for name, line in shapes.items():
                (root / f"{name}.md").write_bytes(f"Title\n{line}\n".encode())
            subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
            for label, regex in scans.items():
                done = subprocess.run(
                    ["git", "grep", "-lE", regex, "--", "*.md"],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertIn(done.returncode, (0, 1), f"git grep could not run the {label} scan")
                hits = {pathlib.Path(name).stem for name in done.stdout.split()}
                self.assertEqual(
                    hits, expected[label], f"the {label} scan matches the wrong shapes"
                )

    def test_the_type_scan_can_say_none(self):
        """A type scan that prints nothing at exit 0 cannot say *none*.

        `git ls-files '*.rs'` exits 0 on no match, so *there are `.rs` files* and
        *there are none* both arrived as `0` until round twenty-five noticed the
        empty output (#141). 0.55.0 moved the scan to `git grep` at `pr-<N>`, so
        it reads the PR's tree rather than the checkout, and exits like the scans
        beside it. Measured here in both directions, because the whole job of the
        form is its exit status.
        """
        line = next(
            (text for text in self.reachable(2).splitlines() if 'echo "type scan exit' in text),
            None,
        )
        self.assertIsNotNone(line, "Phase 2 no longer runs a type scan")
        assert line is not None
        command = line.split(";")[0].replace("<N>", "7")
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "README.md").write_text("# x\n", encoding="utf-8")
            _commit_as_pr(root, 7)
            none = subprocess.run(
                ["bash", "-c", command], cwd=root, capture_output=True, text=True, check=False
            )
            self.assertEqual(
                none.returncode,
                1,
                "the type scan must exit 1 where the PR's tree has no file of that type",
            )
            (root / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
            _commit_as_pr(root, 7)
            some = subprocess.run(
                ["bash", "-c", command], cwd=root, capture_output=True, text=True, check=False
            )
            self.assertEqual(some.returncode, 0, "and 0 where it has one")
            self.assertIn("lib.rs", some.stdout)

    def test_the_scans_read_the_pr_rather_than_the_checkout(self):
        """Run as written, from a checkout that is not the PR.

        Phase 0: *"Whatever branch the user happens to have checked out is not
        the PR."* Until 0.55.0 these five scans read it anyway. Measured on git
        2.55.0 with the checkout on a branch lacking the shapes the PR's tree
        carries: all of them exited `1` — the real zero this section calls
        conclusive — so an audit started from a feature branch reported
        `inert here` about a tree it never read.
        """
        lines = [
            line
            for block in bash_blocks(dict(self.phases)[2])
            for line in block.splitlines()
            if re.search(r'echo "(shape|type|quoted|indented|top-level) scan exit', line)
        ]
        self.assertEqual(len(lines), 5, "Phase 2's four git scans and setext.py, as documented")
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "docs").mkdir()
            (root / "docs/top.md").write_text("Title\n---\n", encoding="utf-8")
            (root / "docs/quote.md").write_text("> Title\n> ---\n", encoding="utf-8")
            (root / "docs/list.md").write_text("- item\n\n  Title\n  ---\n", encoding="utf-8")
            (root / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
            _commit_as_pr(root, 7)
            _git(root, "checkout", "-qb", "feature")
            _git(root, "rm", "-rq", "docs", "lib.rs")
            _git(root, "commit", "-qm", "the checkout, which is not the PR")
            env = {**os.environ, "SCRIPTS": str(PLUGIN / "scripts")}
            for line in lines:
                label = re.search(r'echo "([\w-]+) scan exit', line)
                assert label is not None
                done = subprocess.run(
                    ["bash", "-c", line.replace("<N>", "7")],
                    cwd=root,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertIn(
                    f"{label.group(1)} scan exit: 0",
                    done.stdout,
                    f"the {label.group(1)} scan read the checkout, not pr-7",
                )

    def test_the_config_grep_is_a_command_and_reads_the_pr(self):
        """*"Grep this repo's config for it"* named no command, and the one to
        hand reads the checkout — which Phase 0 says is not the PR, config
        included. Handed back by the `fpga-board-sim` #438 run as its own row."""
        self.assertRegex(
            self.flat(2),
            r"grep this repo's config for it[^`]{0,40}`git grep [^`]*pr-<n> --",
            "the config grep has to be a command, and one that reads the PR's tree",
        )

    def test_the_top_level_narrowing_reads_the_line_above(self):
        """`git grep` reads one line at a time, and the line above is the answer.

        An underline at column 0 is a heading under a paragraph line and a break
        under a blank one. On #437 all 187 lines were that shape, so the quoted
        and indented narrowings said nothing about any of them, and round
        twenty-five wrote its own awk (#141). A script can be tested; an awk
        improvised per run cannot.
        """
        phase2 = self.material(2)
        self.assertIn(
            "setext.py",
            phase2,
            "the narrowing git grep cannot make has to be a command, not advice",
        )
        self.assertRegex(
            self.flat(2),
            r"top-level scan exit",
            "and its exit status has to be read like the scans above it",
        )
        self.assertRegex(
            self.flat(2),
            r"two numbers about the same tree",
            "the scan's 20 files and this one's zero sit in the same section on the "
            "same tree; round twenty-six ran both and asked which was which",
        )

    def test_no_shell_grep_puts_a_tab_escape_in_a_bracket(self):
        """POSIX ERE reads `\\t` inside brackets as a backslash and a `t`.

        So `[ \\t]*` misses a trailing tab and matches `---t` — measured on git
        2.55.0 — and the shape scan shipped it until 0.46.0. Python's `re` would
        read it as a tab, which is why it looks right to anyone who writes Python.
        Scoped to `grep` in fenced shell blocks: prose may name the trap.
        """
        bracket_tab = re.compile(r"\[[^\]\n]*\\t[^\]\n]*\]")
        offenders = []
        for path in [SKILL, *sorted((PLUGIN / "references").glob("*.md"))]:
            for lang, body in FENCE.findall(path.read_text(encoding="utf-8")):
                if lang not in {"bash", "sh", "shell", ""}:
                    continue
                for line in body.splitlines():
                    if "grep" in line and bracket_tab.search(line):
                        offenders.append(f"{path.name}: {line.strip()[:80]}")
        self.assertEqual(offenders, [], "use [[:blank:]] for space-or-tab in a shell regex")


class TestPhase0ClearsAStaleWorktreeRegistration(SkillHarness):
    """`$SCRATCH` lives under `$TMPDIR`, so it disappears between audits.

    The worktrees go; their registrations in `.git/worktrees` do not. Git then
    refuses the **fetch** — `refusing to fetch into branch 'refs/heads/pr-<N>'
    checked out at '<a path that no longer exists>'` — and Phase 0 dies one
    command before either `worktree add`.

    That matters because the stale-worktree paragraph further down is keyed to
    `git worktree add` refusing, so the phase's own remedy is unreachable from
    the failure that actually fires. Measured on git 2.55.0: with the
    registration stale the fetch exits 128; `git worktree prune` first makes the
    fetch, and both adds, exit 0, and `prune` on clean state is a no-op.

    Ordering is the whole content of the fix, so the guard checks position and
    not merely presence — `prune` after the fetch would be green on a
    substring test and useless in the run.
    """

    def _phase0(self) -> str:
        return self.shell[0]

    def test_phase_0_prunes_before_it_fetches(self):
        shell = self._phase0()
        self.assertIn("git worktree prune", shell, "Phase 0 must clear stale registrations")
        prune = shell.index("git worktree prune")
        fetch = shell.index('git fetch origin "pull/')
        self.assertLess(
            prune,
            fetch,
            "prune must run BEFORE the fetch: the fetch is what a stale registration "
            "refuses, and pruning afterwards never runs",
        )

    def test_the_failure_it_answers_is_named(self):
        """A message naming a directory that is not there reads like a
        permissions or ref problem, and the reader has no reason to connect it
        to worktrees at all."""
        body = dict(self.phases)[0]
        self.assertIn(
            "refusing to fetch into branch",
            body,
            "Phase 0 must quote the error, or the remedy is unfindable from the symptom",
        )


class TestPhase2CanReachAChangelogAtAll(SkillHarness):
    """ "Read the changelog for every version in the gap" had no method.

    Nothing in the plugin said how to find the project's repo, how to name the
    release tag, or what to do when there is no release — so every run
    improvised, and a run that improvises "no changelog found" reports an
    absence of evidence as evidence of absence.

    Measured 2026-08-30 on the three tools in `fpga-board-sim` #365: `ruff`'s
    release tag is `0.16.4` (and `v0.16.4` is *release not found*), `rumdl`'s is
    `v0.2.58`, and `python/mypy` publishes **zero** releases while tagging
    `v2.3.1` — with a `CHANGELOG.md` that has no `2.3.1` section, because it
    writes entries per minor release. Only the commit range answers that one.
    """

    def _ladder(self) -> str:
        """What Phase 2 *runs* to find the repo and the tag, not what it says.

        This used to return the bash block whose heredoc re-implemented the
        resolution in six lines. 0.36.0 deleted that block: it was a second
        implementation of what `changelog.py` already did, and it carried the
        same `"github.com/" in url` substring test — so fixing the flaw in one
        copy would have left it live in the other. Re-anchored to `reachable`,
        which follows the script, rather than re-anchored to nothing.
        """
        # Asserted before the return, and on the *prose*: `reachable(2)` only
        # contains the script's code because the prose names it, so this gives
        # a deleted invocation its own message instead of four regex misses.
        self.assertIn(
            "changelog.py",
            "\n".join(block for _, section in self._handoffs(2) for block in bash_blocks(section)),
            "Phase 2 documents no way to find the project's repository",
        )
        return self.reachable(2)

    def test_the_tag_is_matched_against_the_release_list_not_constructed(self):
        """Guessing the prefix returns "release not found", which reads exactly
        like "this version has no notes"."""
        code = self._ladder()
        self.assertIn("tag_name", code, "the tag comes from the release list")
        self.assertRegex(
            code,
            r"for candidate in \(version, f'v\{version\}'\)",
            "both spellings must be matched against what the project actually "
            "published, rather than one of them assumed",
        )

    def test_the_repo_url_is_matched_on_its_host_not_by_substring(self):
        """`project_urls` is written by the package author, who is exactly the
        party this plugin exists to not trust.

        `"github.com/" in url` resolved `https://evil.invalid/github.com/a/b` to
        `a/b`, pointing the whole phase at a repository the package chooses —
        tidy notes, no unreconciled fixes, a clean currency row. It shipped in
        the prose from 0.33.0 and in this script's first cut, and CodeQL caught
        it as `py/incomplete-url-substring-sanitization`.
        """
        code = self._ladder()
        self.assertRegex(
            code,
            r"hostname not in \('github\.com', 'www\.github\.com'\)",
            "the host must be compared, never searched for",
        )
        self.assertNotRegex(
            code,
            r"'github\.com/' in url",
            "the substring test is the defect, not a second line of defence",
        )

    def test_a_failed_lookup_is_not_read_as_an_absent_release(self):
        """The same distinction Phase 0 draws for every derived output, at the
        point where the two look identical: an empty answer.

        The bash block used to carry this as a `|| { ...; exit 2; }` and a
        sentence. The script carries it as a type: `_gh` returns `None` on
        failure and `""` on a call that succeeded with no rows, and the release
        list goes through the wrapper that exits on `None`. Same property, and
        the guard follows it rather than following the sentence that described
        it -- `python/mypy` really does publish zero releases, so `""` here has
        to stay a real answer.
        """
        code = self._ladder()
        # DOTALL on both: these span a function body, and `assertRegex` compiles
        # a bare string with no flags.
        self.assertRegex(
            code,
            re.compile(r"def releases\(slug: str\).*?_gh_hard\(", re.DOTALL),
            "the release list must go through the wrapper that exits on failure",
        )
        self.assertRegex(
            code,
            re.compile(r"def _gh_hard\(.*?if out is None:\s+fail\(", re.DOTALL),
            "and that wrapper has to actually exit, not return an empty string",
        )

    def _uv_lock_phase2(self) -> str:
        """Just `uv-lock.md`'s Phase 2, never the whole of `material(2)`.

        `actions.md` § Phase 2 carries its own `compare` call for the tag-line
        question, so a guard reading every reference at once is satisfied by
        that one and says nothing about this ladder — the trap round 8 named:
        anchor a prose guard to the subsection it is about.
        """
        for name, section in self._handoffs(2):
            if name == "uv-lock.md":
                return section
        self.fail("Phase 2 no longer hands off to uv-lock.md")

    def _source_table(self) -> list[str]:
        """The table that says what the three sources are, not the section.

        Anchored here because the section discusses release notes in four places,
        so a guard scanning the whole of it stayed green when the table's own row
        was renamed — mutation-checked, and that is the only place a reader looks
        to learn what the three are.
        """
        for table in tables(self._uv_lock_phase2()):
            if any("runs out" in row for row in table):
                return table
        self.fail("uv-lock.md § Phase 2 has no source table")

    def test_all_three_sources_are_named_in_the_table(self):
        """The reader has to know what the three are, whoever fetches them."""
        rows = "\n".join(self._source_table())
        for source in ("release notes", "changelog", "commit range"):
            self.assertIn(source, rows, f"the source table no longer names {source}")

    def test_all_three_sources_are_actually_reached(self):
        """And the mechanism has to exist, not merely be described.

        Read from `reachable`, so mechanising the ladder into `changelog.py`
        moved the assertion rather than retiring it — which is what happened in
        0.36.0, and what this method's harness docstring says to expect.
        """
        code = self.reachable(2)
        for call in ("/releases", "/contents", "/compare/"):
            self.assertIn(call, code, f"nothing Phase 2 runs asks for {call}")

    def test_the_report_says_which_sources_answered(self):
        """ "No changelog" is not a finding; "the prose named one, the range
        carried five" is."""
        self.assertRegex(
            self._uv_lock_phase2(),
            r"[Rr]eport which sources? answered|which rung answered|[Ss]ay which rung",
            "Phase 2 must report which sources answered, as Phase 5 reports which install ran",
        )


class TestARungThatAnsweredCanStillBeIncomplete(SkillHarness):
    """#94. The ladder's stopping rule was *"did source N produce text?"*; the
    phase's question is *"what behavior changed across this range?"*

    Those diverge whenever a project generates release notes from a **subset** of
    its commits. Measured on `rumdl` v0.2.60…v0.2.62: rung 1 answers for both
    versions, rung 2 answers for both, and five `fix(…)` commits — two of them
    `stop …` entries in a tool the audited repo runs as `--fix` on every Markdown
    commit — never entered the audit. **Nothing failed**, which is why no exit
    status anywhere could reach it, and why this is worse than #91's absence.

    The guards below are on `uv-lock.md` § Phase 2 alone. `actions.md` § Phase 2
    carries its own `compare` call for the tag-line question, and a guard reading
    every reference at once is satisfied by that one while saying nothing about
    this.
    """

    def _section(self) -> str:
        for name, section in self._handoffs(2):
            if name == "uv-lock.md":
                return section
        self.fail("Phase 2 no longer hands off to uv-lock.md")

    def test_the_ladder_has_an_exit_that_is_incompleteness_and_not_absence(self):
        """Every exit condition used to be an absence — the project publishes
        none, the patch has no section, the tags are missing — so a source that
        returned real content ended the ladder. The reconciliation is the one
        with no exit condition, and the prose has to say so."""
        self.assertRegex(
            self._section(),
            r"(?is)\|[^|\n]*\bagainst each other\b[^|\n]*\|[^|\n]*\|[^|\n]*\bnever\b",
            "the source table needs a row for reconciling the three, whose "
            "'where it runs out' is never — otherwise every exit is an absence "
            "again and a source that answered ends the read",
        )

    def test_the_range_is_read_whatever_the_write_mode_judgement_says(self):
        """`--write-mode` escalates a finding; it must not gate the call that
        finds one. Gating the fetch asks the auditor to be right about write mode
        before it has the evidence, and a wrong guess restores the silence."""
        self.assertRegex(
            self._section(),
            r"(?is)changes nothing about what is looked for|"
            r"the range is fetched either way|never whether it is \*?looked for",
            "Phase 2 must say the compare range is read regardless of write mode",
        )

    def test_the_supplied_call_is_read_whole(self):
        """#178. The 0.58.0 replay of #438 wrote its own loop over four ranges and
        piped each call through `tail -25`, which cut the prose the script prints
        mid-output, on ruff 0.16.9, the range the print was for. So the block
        supplies the loop, and no command in it pipes the script's output."""
        found = re.search(r"```bash\n(?:(?!```).)*?changelog\.py.*?```", self._section(), re.S)
        self.assertIsNotNone(found, "the changelog.py block is gone")
        block = found.group(0) if found else ""
        self.assertRegex(block, r"(?m)^for r in ", "the block no longer supplies the loop")
        piped = [
            line
            for line in block.splitlines()
            if not line.lstrip().startswith("#") and re.search(r"(?<!\|)\|(?!\|)", line)
        ]
        self.assertEqual(piped, [], "a pipe cuts the scan and the prose")

    def test_the_loop_passes_a_gap_ranges_flag_on_and_no_other(self):
        """0.59.0. `currency.py` marks a gap range `--gap`, and changelog.py names the
        follow-up's target only when it gets the flag. The block is run as written,
        with `gh` and changelog.py stubbed, over the ranges line currency.py printed
        for `fpga-board-sim` #443."""
        calls = _run_changelog_loop(
            self._section(),
            '"ruff 0.16.8 0.16.9" "rumdl 0.2.75 0.2.76" "rumdl 0.2.76 0.2.78 --gap"',
        )
        self.assertEqual(
            calls,
            [
                "--package ruff --from 0.16.8 --to 0.16.9",
                "--package rumdl --from 0.2.75 --to 0.2.76",
                "--package rumdl --from 0.2.76 --to 0.2.78 --gap",
            ],
        )

    def test_the_loop_reads_a_package_and_a_repository(self) -> None:
        """`currency.py` prints one line for every ecosystem the PR moves, and names a hook
        repository that is its own tool by owner/name. These are the ranges it printed for
        a real three-ecosystem PR, on which `--package` asked PyPI for
        `pre-commit/pre-commit-hooks` and exited 2."""
        calls = _run_changelog_loop(
            self._section(),
            '"ruff 0.17.6 0.17.8" "rumdl 0.4.1 0.4.4" "pre-commit/pre-commit-hooks v5.0.0 v6.0.0" '
            '"PyCQA/isort 5.10.1 5.11.0 --gap"',
        )
        self.assertEqual(
            calls,
            [
                "--package ruff --from 0.17.6 --to 0.17.8",
                "--package rumdl --from 0.4.1 --to 0.4.4",
                "--repo-slug pre-commit/pre-commit-hooks --from v5.0.0 --to v6.0.0",
                "--repo-slug PyCQA/isort --from 5.10.1 --to 5.11.0 --gap",
            ],
        )

    def test_there_is_one_loop_and_every_reader_is_sent_to_it(self) -> None:
        """Two copies came apart: `pre-commit.md`'s took a repository and `uv-lock.md`'s did
        not, and a PR that moves both ecosystems was sent to each, over the same ranges."""
        blocks = [
            (path.name, block)
            for path in (SKILL, *sorted((PLUGIN / "references").glob("*.md")))
            for block in bash_blocks(path.read_text(encoding="utf-8"))
            if "changelog.py" in block
        ]
        self.assertEqual([name for name, _ in blocks], ["uv-lock.md"])
        self.assertIn("`references/uv-lock.md` § phase 2 has the changelog loop", self.flat(2))
        hook = (PLUGIN / "references/pre-commit.md").read_text(encoding="utf-8")
        self.assertIn("`uv-lock.md` § Phase 2 has the loop", " ".join(hook.split()))

    def test_the_write_mode_flag_is_documented_where_it_is_passed(self):
        self.assertIn("--write-mode", self.reachable(2))
        self.assertRegex(
            self._section(),
            r"--fix.*--write.*-i|--fix`, `--write` or `-i`",
            "the reader has to know which repo condition sets the flag",
        )

    def test_the_classifier_is_named_the_way_the_source_is(self):
        """A count of fixes means something different depending on who did the
        labelling, so the output says which ran. `python/mypy` v2.3.0…v2.3.1
        carries four fixes and no conventional commits; a filter keyed on `fix(`
        called it clean, which is this plugin's own failure class rebuilt inside
        the tool written to remove it."""
        self.assertRegex(
            self._section(),
            r"(?is)says which classifier ran|which classifier",
            "the prose must say that the script reports which classifier it used",
        )
        self.assertIn(
            "classifier",
            self.reachable(2),
            "and the script has to print it, or it lives only where the reader "
            "of the output never sees it",
        )

    def test_the_worked_example_is_the_bump_it_was_found_in(self):
        """Kept concrete and kept checkable: `integration/` holds the live half,
        and goes red when rumdl changes how it generates notes."""
        section = self._section()
        self.assertIn("v0.2.60…v0.2.62", section)
        self.assertRegex(
            section,
            r"18 commits.*five of them|five of them `fix",
            "the example has to carry the counts, or it is an anecdote",
        )

    def test_the_evidence_file_is_pointed_at_for_the_security_read(self):
        """No count substitutes for seeing a `Security` heading: a privately
        disclosed fix ships with no CVE and every scanner reports clean."""
        self.assertRegex(
            self._section(),
            r"(?is)`\$SCRATCH/changelog-.*`.*\n?.*Security",
            "Phase 2 must name the file it wrote and say to read it for Security",
        )


class TestARungThatAnsweredCanAlsoHaveBeenRewritten(SkillHarness):
    """#131. The ladder assumed rung 1 was fixed once the tag was cut. It is not.

    `rvben/rumdl` backfilled a `### Fixed` section into v0.2.61's release notes
    on 2026-09-05, ten days after publishing them — the exact version this
    repo's worked example is built on. `published_at` did not move. `.body` came
    back well-formed. `gh` exited 0. The only field that says so is `updated_at`,
    and until 0.44.0 the string `updated_at` appeared nowhere in this repository.

    The consequence is not a stale quote: **two audits of the same pin, months
    apart, can read different notes and reach different verdicts**, with nothing
    in either output saying the source changed underneath. Measured the same day
    on `actions/checkout`: 17 of the last 58 releases carry `updated_at >
    published_at`, 8 of them more than a day later.

    This is the same shape as #127's two: `headBranch` asked for and dropped from
    the `--jq`, and the contents API announcing its 1 MiB cutoff in `encoding`.
    **Key on the field that moves, not the payload field that stays well-formed.**
    """

    def _ladder(self) -> str:
        for name, section in self._handoffs(2):
            if name == "uv-lock.md":
                return section
        self.fail("Phase 2 no longer hands off to uv-lock.md")

    def test_the_generated_vs_handmaintained_split_is_stated_as_a_question(self):
        """The first draft of 0.44.0 claimed the asymmetry was *release body
        mutable, changelog at a tag not*, which reading the subject's own
        release procedure disproved. The second draft then over-corrected into
        *"neither prose rung is fixed"* — also wrong, because a hand-maintained
        changelog is appended to and its old sections are stable.

        What belongs in the procedure is the **question**, since the answer is a
        property of one project's tooling and is cheap to measure.
        """
        section = self._ladder()
        self.assertRegex(
            section,
            r"(?is)generated or hand-maintained",
            "Phase 2 must put this as a question about the project in hand, not "
            "as a fact about changelogs",
        )
        self.assertRegex(
            section,
            r"(?is)hand-maintained[\s\S]{0,60}appended to[\s\S]{0,80}stable across refs",
            "and must say what the other answer implies, or the reader applies "
            "the generated case everywhere",
        )

    def test_the_subjects_own_tooling_is_labelled_as_its_own(self):
        """`rumdl` is one project. Its `vership`/`extract-changelog.sh` pipeline
        is evidence that the question is worth asking, not a description of how
        releases work."""
        self.assertRegex(
            self._ladder(),
            r"(?is)`rumdl`'s release tooling is\s+`rumdl`'s, not a description of how projects release",
            "the worked example has to be scoped to its subject, or the next "
            "reader generalises one project's release script",
        )

    def test_the_prose_warns_that_the_two_prose_rungs_may_not_be_independent(self):
        """The ladder cross-checks rung 1 against rung 2. On the subject it was
        built from, rung 1 is *produced from* rung 2 by an awk slice, so
        agreement is the same text twice — measured byte-identical. Elsewhere
        they may be genuinely two sources, so the instruction is to check."""
        section = self._ladder()
        self.assertRegex(
            section,
            r"(?is)\*\*Check before treating them as\s+independent\*\*",
            "a reader who does not know the notes are generated from the "
            "changelog will read agreement as corroboration",
        )
        self.assertRegex(
            section,
            r"(?is)release notes by hand[\s\S]{0,140}genuinely two sources",
            "and the other answer has to be there too, or 'check' reads as "
            "'assume they are the same'",
        )

    def test_what_holds_regardless_is_stated_and_is_narrow(self):
        self.assertRegex(
            self._ladder(),
            r"(?is)rung 3 cannot be rewritten without rewriting\s+history",
            "the ladder's one un-rewritable source has to be named as such",
        )

    def test_the_prose_says_the_later_read_can_be_emptier(self):
        """Rotation and regeneration pull opposite ways. `astral-sh/ruff` moves
        old entries into `changelogs/`, so its root file at the default branch
        has *less* for an old version than the file at that version's tag. A
        reader told only about regeneration would treat the later read as
        strictly better."""
        section = self._ladder()
        self.assertRegex(
            section,
            r"(?is)later read is not automatically the better one",
            "the second read must not be presented as an upgrade",
        )
        self.assertRegex(
            section,
            r"(?is)rotates old\s+entries out",
            "and the measured counter-example has to be named",
        )

    def test_the_script_measures_rather_than_assuming_which_kind_it_faces(self):
        """The reason the two-ref read is unconditional: deciding the project's
        changelog style first would be a guess, and the check is silent when
        both refs agree."""
        section = self._ladder()
        self.assertRegex(
            section,
            r"(?is)the script measures instead of assuming",
            "Phase 2 has to say why the second read is unconditional",
        )
        self.assertRegex(
            section,
            r"(?is)hand-maintained\s+changelog that check is silent",
            "and that it costs nothing on the common case",
        )

    def test_the_example_records_that_it_moved_and_when(self):
        """A worked example that silently changed meaning is worse than a stale
        one — the counts still match, so nothing looks wrong."""
        section = self._ladder()
        self.assertIn("2026-09-05", section)
        self.assertIn("v0.2.66", section, "the release that regenerated the changelog")

    def test_the_script_reads_the_changelog_at_both_refs(self):
        """Naming the problem in prose is not reading the second ref."""
        code = self.reachable(2)
        self.assertIn("changelog_at(slug, None)", code)
        self.assertRegex(
            code,
            r"(?is)the section at the default branch DIFFERS",
            "and it has to say which version differed, or the second read is fetched and discarded",
        )
        self.assertRegex(
            code,
            r"(?is)both are in the evidence file",
            "and point at where the fuller text went, or the reader is told a difference "
            "exists with no way to see it",
        )

    def test_the_script_reads_the_field_that_moves(self):
        self.assertIn("updated_at", self.reachable(2))
        self.assertIn(
            "edited_since_published",
            self.reachable(2),
            "changelog.py has to compare the stamps, not merely fetch them",
        )

    def test_no_phase_lets_jq_decide_whether_a_body_was_edited(self):
        """`null > "2026-.."` is `false` in jq, so an API that stopped returning
        `updated_at` would read as *nothing was ever edited* — this repo's own
        failure class inside the check written to catch it.

        Both ecosystems, because they reach the answer differently and only one
        of them has somewhere to put a third state: `changelog.py` compares in
        Python and can return *unknown*, while `actions.md` is read by a human,
        so it prints the raw stamps and lets `null` be visible. Neither computes
        a boolean in the `--jq`. This guard caught the first draft of 0.44.0's
        own actions block, which did.
        """
        for number in (2, 4):
            with self.subTest(phase=number):
                self.assertNotRegex(
                    self.reachable(number),
                    r"\.updated_at\s*>\s*\.published_at",
                    "a boolean computed in the --jq cannot distinguish "
                    "'not edited' from 'the field is gone'",
                )
        code = self.reachable(2)
        self.assertRegex(code, r"published:\s*\.published_at")
        self.assertRegex(code, r"updated:\s*\.updated_at")

    def test_the_actions_notes_read_carries_both_stamps(self):
        """The other ecosystem. `actions.md` § Phase 4 calls reading the notes
        *the method rather than the shortcut*, so the mutability question lands
        hardest there — and until 0.44.0 no command in that file fetched a
        release body at all (#130)."""
        runs = self.reachable(4)
        self.assertIn("releases/tags/<tag>", runs, "Phase 4 must fetch the notes it sends you to")
        self.assertIn("updated_at", runs)
        self.assertIn("published_at", runs)

    def test_the_actions_prose_says_what_an_edit_costs_a_verdict(self):
        for name, section in self._handoffs(4):
            if name == "actions.md":
                self.assertRegex(
                    section,
                    r"(?is)can read different notes and reach different verdicts",
                    "naming the field is not enough — the reader needs the "
                    "consequence, or `edited=true` reads as trivia",
                )
                return
        self.fail("Phase 4 no longer hands off to actions.md")


class TestRungTwoReadsTheChangelogItFinds(SkillHarness):
    """#133. Three shapes that were fetched in full and parsed to nothing.

    `pre-commit/pre-commit` heads versions setext-style; `pytest-dev/pytest`'s
    root changelog is a 230-byte signpost; `python/mypy`'s `# comment` lines in
    code fences read as headings and cut sections short. Each reported *"no
    section"*, which reads as *"documented nothing"*.
    """

    def _ladder(self) -> str:
        for name, section in self._handoffs(2):
            if name == "uv-lock.md":
                return section
        self.fail("Phase 2 no longer hands off to uv-lock.md")

    def test_the_script_reads_both_heading_syntaxes_outside_code(self):
        code = self.reachable(2)
        self.assertIn("SETEXT_RULE", code, "setext headings are not recognised")
        self.assertIn("FENCE_OPEN", code, "code fences are not skipped")

    def test_the_script_follows_a_signpost_and_says_so(self):
        code = self.reachable(2)
        self.assertIn("_follow_pointer", code)
        self.assertIn(
            "via the pointer in", code, "a followed pointer has to be named in the output"
        )
        self.assertIn(
            "carries no version headings at all",
            code,
            "a signpost with nowhere to go must be reported as one, not as '0 sections'",
        )

    def test_the_prose_says_a_matched_name_is_not_always_a_changelog(self):
        self.assertRegex(
            self._ladder(),
            r"(?is)a matched name is not always a changelog",
        )

    def test_the_prose_names_both_heading_syntaxes(self):
        """Specific to the bullet, not the word: "setext" appears elsewhere in
        this section, and a guard on the bare word survived deleting the claim."""
        section = self._ladder()
        self.assertRegex(
            section, r"(?is)reads headings in both Markdown syntaxes, and outside code only"
        )
        self.assertRegex(
            section,
            r"(?is)`4\.6\.2 - 2026-08-10` over a rule of `=` \(setext\)",
            "the measured shape that parsed to nothing has to stay named",
        )
        self.assertRegex(section, r"(?is)`## Mypy 2\.0` came back as 34 of its 246\s+lines")

    def test_the_prose_says_finding_the_section_is_not_reconciling_against_it(self):
        """Measured: pytest stays at 21 of 21 unreconciled with its section read
        in full, because the matcher compares wording and a hand-written
        changelog paraphrases. The prose must not let the fix read as a verdict
        improvement."""
        section = self._ladder()
        self.assertRegex(
            section,
            r"(?is)finding the section is not the same as reconciling against it",
        )
        self.assertRegex(
            section,
            r"(?is)unreconciled count is a \*\*ceiling\*\*",
            "and the direction has to be right: the matcher misses paraphrases, "
            "so the unreconciled count overstates",
        )


class TestEveryBlockThatRunsTheCodeUnderAuditIsGated(unittest.TestCase):
    """The plugin's first safety control, and until 0.45.0 nothing tested it.

    `SKILL.md` opens *"This audit executes the code it audits"*, and Phases 4
    and 5 gate on `$MAY_EXECUTE` so a non-bot, cross-repository or pull-only PR
    never gets its code run. Mutation-checked 2026-09-19: deleting the gate from
    **any one** of the six execution blocks in `uv-lock.md` left every prose
    test green. The existing guards test *how* the gate is written and that it
    crosses the Phase 0 handoff -- not that the blocks carry it.

    And two did not. `uv-lock.md` § Phase 5 ran `uv run python -V` -- which syncs
    first, installing the project and running its build backend -- and a floor
    `uv sync`, both ungated. Round twenty-one's hand-written reproducer loop
    was ungated too, because nothing supplied it with one.

    **Prototyped before building**, per the #127 lesson: over every Phase 4 and 5
    block in `SKILL.md` and the references, the pattern below matches nine
    blocks, all nine genuinely executing, and flagged exactly the two defects.
    No exceptions needed, which is what makes this a gate rather than a list.

    `--no-execute` is *not* covered here and cannot be: that flag is the
    operator's and never reaches `$MAY_EXECUTE`. It is honoured by the phases it
    removes from the run, which is why no execution block may live outside 4 and
    5 -- see the second test.
    """

    GATE = '[ "${MAY_EXECUTE:-}" = yes ]'
    # The auditor's own `python3 -c` -- computing a date, querying PyPI -- is not
    # here; only an environment's interpreter runs the code under audit, so the
    # pattern is `/bin/python -c`. The first widening caught three of the former
    # as false positives and was narrowed on that count.
    #
    # `uv pip` and `python -c` belong here although they read like inspection.
    # Measured 2026-09-19: both start the environment's interpreter with `site`
    # enabled, which executes any `.pth` file an installed package ships --
    # `uv pip list --python .venv/bin/python` included. `python -V` does not; it
    # prints before `site` initialises, which is why Phase 5 reads the version
    # that way and still gates the block for the package list beside it.
    RUNS = re.compile(
        r"\buv (?:run|sync|pip)\b|gate_diff\.py|\bpre-commit (?:run|try-repo)\b"
        r"|\$PC (?:run|try-repo)\b|\bpytest\b|\buvx \S+@|\bnpm (?:ci|install)\b"
        r"|/bin/python3? -c\b|\brulecheck\.py\b"
    )
    # Ten, measured: the `uv run`/`sync`/gate blocks, and two Phase 5 blocks that
    # read the environment -- counted because `uv pip list` runs installed `.pth`
    # code. The second of those was ungated until the widening found it.
    FLOOR = 10
    # The one execution form allowed outside Phases 4 and 5: the tool at the
    # version the repo *already* runs, never the proposal, and never the project.
    # Until 0.61.0 that was `uv run --no-project --with <tool>==<locked>` in
    # `uv-lock.md` § Phase 2. Now it is `rulecheck.py`, which reads the pin from
    # `uv.lock` at `--base`, so the call has to pass the merge base there: given the
    # PR's ref, the PR would choose what runs. Read per command, continuations
    # joined, because the call spans three lines and `--base` is on the second.
    LOCKED_TOOL = re.compile(
        r'^\s*python3 "\$\{SCRIPTS:\?[^}]*\}/rulecheck\.py"\s.*--base "\$BASE_SHA"(?:\s|$)'
    )

    def _documents(self) -> list[tuple[str, str]]:
        docs = [("SKILL.md", SKILL.read_text(encoding="utf-8"))]
        for ref in sorted((PLUGIN / "references").glob("*.md")):
            docs.append((ref.name, ref.read_text(encoding="utf-8")))
        return docs

    def _executing_blocks(self, wanted: set[int]) -> Iterator[tuple[str, int, str]]:
        for name, text in self._documents():
            for number, section in phases(text):
                if number not in wanted:
                    continue
                for block in bash_blocks(section):
                    if self.RUNS.search(block):
                        yield name, number, block

    def test_every_executing_block_in_phases_4_and_5_opens_with_the_gate(self):
        seen = 0
        for name, number, block in self._executing_blocks({4, 5}):
            seen += 1
            with self.subTest(doc=name, phase=number, first=block.strip().splitlines()[0][:70]):
                self.assertIn(
                    self.GATE,
                    block,
                    "this block runs code under audit and does not test $MAY_EXECUTE "
                    "first -- a non-bot or cross-repository PR would have it run",
                )
        self.assertGreaterEqual(
            seen,
            self.FLOOR,
            f"checked only {seen} executing blocks; the pattern or the documents "
            f"changed, and a guard that matches nothing passes on nothing",
        )

    def test_no_phase_that_survives_no_execute_runs_the_code(self):
        """`--no-execute` defines the run as Phases 0-3 and 6-7. An execution
        block there would run under the flag that forbids it, whatever
        `$MAY_EXECUTE` says -- which is why round twenty-one's reproducer went
        into Phase 4 and not into Phase 7, where the replay proposed it."""
        allowed = 0
        for name, number, block in self._executing_blocks({0, 1, 2, 3, 6, 7, 8}):
            offending = [
                line
                for line in re.sub(r"\\\n\s*", " ", block).splitlines()
                if self.RUNS.search(line) and not self.LOCKED_TOOL.match(line)
            ]
            allowed += not offending
            with self.subTest(doc=name, phase=number):
                self.assertFalse(
                    offending,
                    f"{name} Phase {number} runs code outside Phases 4 and 5: "
                    f"{offending[:1]}. Move it there, or make it the locked tool "
                    f"with --no-project -- nothing else survives --no-execute.",
                )
        self.assertGreaterEqual(
            allowed,
            1,
            "the registered exception matched nothing -- if Phase 2's locked-tool "
            "run is gone, delete LOCKED_TOOL rather than keep an exemption for nothing",
        )

    def test_the_exception_does_not_stretch_to_the_proposal(self):
        """The exemption is for the version the repo already trusts. The same
        call with the PR's ref as `--base` reads the pin the PR chose."""
        call = 'python3 "${SCRIPTS:?not in the handoff}/rulecheck.py" --scratch "$SCRATCH"'
        for line in (
            f'{call} --ref "pr-<N>" --base "pr-<N>" --tool ruff --check X=f',
            f'{call} --ref "pr-<N>" --base "$HEAD_SHA" --tool ruff --check X=f',
            f'{call} --ref "pr-<N>" --base "$BASE_SHA_PR" --tool ruff --check X=f',
            "uv run --no-project --with ruff==<locked> ruff check x.py",
            "uv run ruff check x.py",
        ):
            with self.subTest(line=line):
                self.assertIsNone(self.LOCKED_TOOL.match(line))
        self.assertIsNotNone(
            self.LOCKED_TOOL.match(f'{call} --ref "pr-<N>" --base "$BASE_SHA" --tool ruff')
        )


class TestAFixAboveTheProposalIsMeasuredWhereCodeMayRun(SkillHarness):
    """Round twenty-one, 2026-09-19. Three rumdl `--fix` bugs fixed in 0.2.74,
    against a proposal of 0.2.72: *"fixed in 0.2.74"* says where a bug ends, not
    where it began, and where it began is the Hold question.

    Rounds twenty and twenty-one audited the same PR and improvised two
    different methods for it; the second ran the proposed version with no
    `$MAY_EXECUTE` gate. The replay proposed putting the method in Phase 7 --
    which runs under `--no-execute` -- so it lives in Phase 4 instead, and Phase 7
    only asks the question.

    0.60.0. Phase 7 said the underivable answer *"takes neither the Hold row nor
    the follow-up row by default"*, and 0.59.0 answered a #438 run that read that
    as no follow-up by adding *"the fixed version is the target either way"* beside
    it. A #438 replay on 0.60.0 paraphrased the first and dropped rumdl again,
    with `changelog.py --gap` printing the target. So the sentence is gone: the
    Hold row's input was never established, and the follow-up row is the verdict.
    The first replay of that text gave medium, saying the open question *"doesn't
    change the outcome"* because both rows end at one target, so the paragraph
    says the input could make it a Hold, and confidence is low.
    """

    def _uv_phase(self, number: int) -> str:
        for name, section in self._handoffs(number):
            if name == "uv-lock.md":
                return section
        self.fail(f"Phase {number} no longer hands off to uv-lock.md")

    def test_phase_7_asks_but_does_not_decide(self):
        phase7 = self.flat(7)
        self.assertIn("a fix released *after* the proposal", phase7)
        self.assertIn(
            "it is not decided here, because deciding it means running the code under audit",
            phase7,
            "Phase 7 runs under --no-execute; it may not be where the code runs",
        )
        self.assertIn(
            "the hold row's input was never established, so, unless another hold row "
            "matches, the verdict is the follow-up row's",
            phase7,
            "first match: with the Hold row's input unestablished, the follow-up row is "
            "next -- unless a Hold row above it matches, which #489's failed gate did (#207)",
        )
        self.assertIn(
            "and confidence is **low**: that input could make it a hold",
            phase7,
            "one target for both rows read as not decisive, and a #438 replay gave medium",
        )
        self.assertIn(
            "the fixed version is the target either way",
            phase7,
            "both rows end at the fixed version; a #438 replay under 0.59.0's first cut "
            "read 'neither row' as no follow-up at all",
        )
        self.assertNotRegex(
            phase7,
            r"neither the hold row nor the follow-up row|nor the follow-up row by default",
            "a #438 replay on 0.60.0 paraphrased this beside the target and dropped rumdl",
        )
        self.assertNotIn("differ only in whether this pr merges first", phase7)

    def test_the_cheap_route_comes_first(self):
        """pre-commit writes "Regressed in 4.6.1" under the entry itself."""
        self.assertRegex(self._uv_phase(4), r"(?is)\*\*First, check whether the fix says\.\*\*")

    def test_the_reproducer_runs_outside_the_repositorys_trees(self):
        """The input is synthetic and the question is about the tool; running it
        in `pr-<N>` or `base-<N>` would mix this repo's config into the answer."""
        self.assertIn('F="$SCRATCH/repro-<pkg>"', self.reachable(4))

    def test_the_reproducer_runs_only_the_rule_the_fix_names(self):
        """#136. With every default rule on, another rule's fix can rewrite the
        input first, all three versions agree, and the block reads that as "does
        not reproduce".

        Measured on rumdl's MD026 input: `--no-config --fix` gives `## Title` at
        0.2.72 and at 0.2.74, because MD003 converts the heading first. With
        `--enable MD026` the bug reproduces. So the isolation is a slot in the
        command rather than a caution beside it: a slot gets filled, and a
        sentence gets read past.
        """
        self.assertRegex(
            self.reachable(4),
            r'<tool> <write-mode args> <only-the-fixed-rule> "at-\$v\.<ext>"',
            "the reproducer's tool line has to carry the rule isolation as a slot",
        )
        self.assertRegex(
            self._uv_phase(4),
            r"(?is)\*\*That last reading holds only once the rule was\s+isolated\.\*\*",
            "and the reading of an all-agree result has to say it presumes isolation",
        )

    def test_the_exit_lines_are_read_before_the_diffs(self):
        """A run that failed leaves its file as the input, which reads as a
        version that changed nothing."""
        self.assertRegex(
            self._uv_phase(4),
            r"(?is)\*\*Read the three `exit:` lines before either `diff`\.\*\*",
        )

    def test_the_all_zero_note_has_four_causes(self):
        section = self._uv_phase(4)
        self.assertRegex(section, r'(?is)"no run changed any file" has four\s+causes')
        self.assertRegex(section, r"(?is)it scanned nothing at all")
        self.assertRegex(
            section,
            r"(?is)`ruff check --fix` ends `All checks passed!` at exit 0 whether it\s+checked 214 files or an empty directory",
            "the measured case where the tool's own last line cannot rule it out",
        )


class TestAPlaceholderForARepositoryPathIsDerived(SkillHarness):
    """#101. `git show "pr-<N>:.github/workflows/<ci>.yml"` never said how to
    learn `<ci>`, so every run invented a way to list the directory or guessed a
    filename — and the guess is quiet in the direction that matters. A repo whose
    workflow is `tests.yml` makes `ci.yml` exit non-zero and at least loud; a repo
    with **several** workflows has no single right answer, and picking one
    silently narrows the gate list that Phase 4 and Phase 5 both consume.

    The same gap appeared three times under two spellings — Phase 0's `<ci>`,
    Phase 6's `<changed>`, `actions.md` § Phase 5's `<changed>` — which is also
    why 0.36.0 made them one token: a reader who solves it in Phase 0 could not
    see that Phase 6 was asking the same question.

    **Narrow on purpose.** #101 also proposed the general form, that no
    placeholder anywhere is left underived. Measured across both references and
    `SKILL.md`, 37 placeholders appear in a fence and never in their phase's
    prose — `<owner>`, `<N>`, `<sha>` and the rest, all of them answered by
    Phase 0's outputs table or by context. A guard with 37 exceptions is a guard
    that gets weakened until it discriminates nothing, so this one is about the
    class that actually bit: a placeholder standing for a **path in the
    repository**, which cannot be answered from context because only the tree
    knows.
    """

    # `<tok>` sitting inside a repository path: `.github/workflows/<workflow>`,
    # `pr-<N>:<workflow>`, `--workflow <workflow>`. `<N>` is the audited PR and
    # comes from the argument, so it is never the token in question.
    PATH_TOKEN = re.compile(r"<(?!N>)([a-z][a-z0-9_-]*)>")
    # Something in the same block that asks the tree what is there.
    DERIVES = re.compile(r"git ls-tree --name-only|git diff --name-only|git ls-files")

    def _blocks_naming_a_workflow(self) -> list[tuple[str, int, str]]:
        """Every block that names a workflow, however it spells the path.

        `<workflow>` is in the selector because Phase 6 reads
        `git show "pr-<N>:<workflow>"` — the placeholder stands for the whole
        path there, so a selector keyed on `workflows/` skipped the block
        entirely and the derivation guard passed on a phase it never looked at.
        Mutation-checked by deleting Phase 6's derivation, which went green.
        """
        found = [
            (file, number, code)
            for file, number, code in _every_block()
            if "workflows/" in code or "--workflow " in code or "<workflow>" in code
        ]
        self.assertTrue(found, "no block reads a workflow any more")
        return found

    def test_every_block_that_names_a_workflow_derives_the_list_first(self):
        for file, number, code in self._blocks_naming_a_workflow():
            self.assertRegex(
                code,
                self.DERIVES,
                f"{file} Phase {number} names a workflow file without asking the "
                f"tree which workflows exist. A guessed name either fails loudly "
                f"or — worse — succeeds and narrows the gate list to one",
            )

    def test_the_placeholder_is_one_token_across_every_phase_that_asks(self):
        """Two spellings for one derivation is how the second one stops looking
        like the first."""
        tokens = set()
        for _, _, code in self._blocks_naming_a_workflow():
            tokens |= {t for t in self.PATH_TOKEN.findall(code) if "workflow" in t or t == "ci"}
        self.assertEqual(
            tokens,
            {"workflow"},
            "the workflow placeholder must be spelled the same everywhere it is "
            "asked for, or the same question reads as three different ones",
        )

    def test_phase_0_derives_the_list_at_both_refs(self):
        """A gate on only one side of the bump is itself a finding, and Phase 0
        already says to diff the two lists — which needs two lists."""
        block = next(
            code
            for _, number, code in self._blocks_naming_a_workflow()
            if number == 0 and "ls-tree" in code
        )
        # Asserted on the `ls-tree` line, not on the ref appearing anywhere: the
        # block also does `git show "$BASE_SHA:.github/workflows/<workflow>"`,
        # which satisfied a looser assertion while the base *listing* was gone —
        # so the guard passed on exactly the half-derived state it exists for.
        for ref in ("pr-<N>", r"\$BASE_SHA"):
            self.assertRegex(
                block,
                rf'git ls-tree --name-only "{ref}:\.github/workflows/"',
                f"Phase 0 does not list the workflows at {ref}, so it cannot diff "
                f"the two lists — and a gate on one side of the bump is a finding",
            )

    def test_the_derivation_is_loud_when_it_cannot_run(self):
        """`ls-tree` on a missing directory exits 128 and says so, rather than
        printing nothing at exit 0 — measured on git 2.55.0. The prose has to
        carry that, because "no workflows" and "could not read" are the two
        answers the gate list must not confuse."""
        self.assertRegex(
            self.material(0),
            r"(?is)ls-tree[^.]*?exits \*\*128\*\*|exits \*\*128\*\* and says so",
            "Phase 0 must say that a failed listing is loud, not empty",
        )


class TestNoExecutePhaseBuildsTheAuditedProject(SkillHarness):
    """`--no-execute` says Phases 0-3 and 6-7 are network reads. Two of them were not.

    Until 0.34.0 `references/uv-lock.md` § Phase 3 gave one command —
    `uv run --with pip-audit pip-audit --skip-editable` — and § Phase 2's config
    differential gave `uv run <tool> check`. `uv run` syncs the project before it
    runs anything, so both installed the audited tree editable and built any sdist
    in its resolution. Measured on uv 0.12.8 against a project whose `setup.py`
    writes a file when executed: plain `uv run` produces that file and a `.venv`;
    `uv run --no-project` produces neither, and `uv export` never materialises an
    environment at all.

    So the mode that exists for a PR you have no reason to trust ran that PR's
    build code — with no `MAY_EXECUTE` gate and no banner, both of which Phases 4
    and 5 carry.

    What this detects is narrower than "executes something": it is *builds or
    installs the audited project*. Phase 4 runs the repo's own gates and is
    supposed to, under `MAY_EXECUTE`; it stays clean here because it already
    spells every invocation `uv run --no-project`. The pattern is also the set of
    commands this plugin actually uses, not a proof that no other command builds
    a project — a phase in this set that gains a new tool has to be added to it,
    which is what the `--no-execute` paragraph now tells the reader.
    """

    NO_EXECUTE = (0, 1, 2, 3, 6, 7)

    # `uv run --no-project` supplies the tool from PyPI and never touches the
    # audited project, which is why Phase 2's differential and Phase 4's
    # gate_diff invocations are spelled that way. Bare `uv run` is the defect.
    EXECUTES = re.compile(
        r"\buv run\b(?!\s+--no-project\b)|\buv sync\b|\bpip install\b|\bpre-commit run\b"
    )

    @staticmethod
    def _uncommented(shell: str) -> str:
        """Drop whole-line `#` comments before matching.

        `reachable` strips comments out of *scripts* for exactly this reason, and
        bash fences need the same treatment: the first version of this guard fired
        on a comment in `uv-lock.md` § Phase 2 that warns against the very command
        it forbids — the failure the harness docstring above already names.

        Whole-line only. A trailing `#` can sit inside a quoted string (`--jq
        '"#\\(.number)"'`), and cutting there would corrupt the line rather than
        clean it. A trailing comment that names a build command is possible and
        would be missed; a whole-line explanation is what actually happens.
        """
        return "\n".join(line for line in shell.splitlines() if not line.lstrip().startswith("#"))

    def test_no_no_execute_phase_builds_the_audited_project(self):
        for number in self.NO_EXECUTE:
            code = self._uncommented(self.reachable(number, printed=False))
            hits = sorted(set(self.EXECUTES.findall(code)))
            self.assertEqual(
                hits,
                [],
                f"Phase {number} runs under --no-execute, which promises a network "
                f"read; {hits} builds and installs the audited tree",
            )

    def test_the_pattern_still_discriminates(self):
        """Anti-vacuity, pinned to literals rather than to the document.

        A pattern that matches nothing satisfies the guard above in silence. The
        strings below are the two forms that actually shipped and the three the
        fix replaced them with, so a refactor that stops matching fails here
        rather than going green on a Phase 3 that had regained `uv run`.
        """
        for bad in (
            "uv run --with pip-audit pip-audit --skip-editable",
            "uv run <tool> check --no-config <the same file>",
            "uv sync --locked --no-build --no-install-project",
        ):
            self.assertRegex(bad, self.EXECUTES, f"{bad!r} builds the project and must match")
        for ok in (
            "uv run --no-project --with ruff==<locked> ruff format .",
            "uv export --frozen --format requirements.txt --no-emit-project",
            'uvx pip-audit -r "$SCRATCH/pr-<N>-requirements.txt" --no-deps --disable-pip',
        ):
            self.assertNotRegex(ok, self.EXECUTES, f"{ok!r} does not touch the project")

    def test_the_pattern_still_finds_a_real_violation_in_the_document(self):
        """Phase 5 installs frozen and says so; if it stops matching, so has the pattern."""
        self.assertRegex(
            self._uncommented(self.reachable(5, printed=False)),
            self.EXECUTES,
            "Phase 5 is documented as the phase that installs the PR; a pattern that "
            "no longer matches it cannot be trusted over Phases 0-3",
        )

    def test_phase_3_names_the_tree_it_reads(self):
        """An unstated tree audits the pre-bump set and reports clean.

        Until 0.56.0 it named `$SCRATCH/pr-<N>` — a worktree that does not exist
        on three of the paths Phase 3 runs on, where the export fell through to the
        checkout (#165). It names the ref now, and `pipaudit.py` reads it there.
        """
        self.assertRegex(
            self.material(3),
            r'pipaudit\.py"?\s*\\?\s*--scratch "\$SCRATCH" --ref "pr-<N>" --base "\$BASE_SHA"',
            "Phase 3 must name the ref it audits; run in the user's checkout it "
            "reports on the pre-bump set, which is not the one under audit",
        )


class TestTheDeviationHandBackCarriesItsEvidence(SkillHarness):
    """A `plugin defect` row that never ran the command still reads as measured.

    The same claim arrived on 2026-08-30 and again on 2026-09-01, from two
    different audits: that Phase 7's `git worktree remove` fails because Phase 5's
    `uv sync` leaves a `.venv/`. Both stated a mechanism and neither ran the plain
    command. Both were wrong — `remove` gates on `git status --porcelain`, which
    omits *ignored* files, and uv writes a `.gitignore` containing `*` inside
    `.venv/`, so the plain form exits 0. The second row labelled *itself* unproven
    and was filed as a probable defect anyway.

    Consistency only, per this file's header: that Phase 8 carries the rule is
    checkable here. Whether a run follows it is behavioural, and belongs to the
    replay gate — which is where both instances above were actually caught.
    """

    def phase8(self) -> str:
        return dict(self.phases)[8]

    def test_unproven_is_one_of_the_classes(self):
        """Three classes leave an inferred cause nowhere to go but `plugin defect`."""
        body = self.phase8()
        for cls in ("plugin defect", "prose gap", "unproven", "correct"):
            self.assertIn(cls, body, f"the deviation classes must include {cls!r}")

    def test_a_plugin_defect_row_names_its_command_and_exit_status(self):
        self.assertRegex(
            self.phase8(),
            r"exit status",
            "a `plugin defect` row must name the command that failed and the exit "
            "status it returned, or it is asserting a cause it inferred",
        )

    def test_the_first_check_is_whether_it_happened(self):
        r"""Both halves, because an alternation is satisfied by either.

        The first draft of this guard was `did this happen\?|search this
        session's own history` and stayed green with the question deleted — the
        rule is the question *and* where to look for the answer, and a guard that
        accepts half of it does not hold the rule.
        """
        body = self.phase8()
        self.assertIn(
            "did this happen?",
            body,
            "the cheapest verification is whether the command was ever issued, not "
            "whether the mechanism is right",
        )
        self.assertIn(
            "search this session's own history",
            body,
            "the question needs the place to look, or it is advice rather than a check",
        )

    def test_an_unproven_row_is_verified_before_it_is_filed(self):
        self.assertRegex(
            self.phase8(),
            r"question, not a ticket",
            "an unproven row that reaches the issue tracker unverified is how the "
            "same wrong cause was filed twice",
        )


class TestTheBoundaryNamesWhichPhasesSurviveIt(SkillHarness):
    """An uncovered ecosystem left the reader to infer which phases still run.

    Phase 1 said "say so and stop. Do not improvise a procedure from the shape of
    the ones that are here", and fifteen lines later that the boundary report
    should carry "what Phase 0's classification and Phase 6's CI state
    established". That enumeration omitted Phases 2 and 3, which are also
    ecosystem-independent, so two runs taking opposite paths both looked
    compliant.

    Measured on a live `pre-commit` bump: the run ran currency and vulnerability
    checks, found the proposed version was the true latest of both the mirror and
    the tool it pins and that the advisory databases were empty at every version,
    and then had to spend a deviation row defending them as improvisation. The
    failure mode here is silence, so the guard asks that the passage commits --
    either way would fix it, and naming them is the way it was fixed.
    """

    def phase1(self) -> str:
        return self.material(1).lower()

    def test_the_boundary_names_phases_2_and_3(self):
        body = self.phase1()
        for token in ("phase 2", "phase 3"):
            self.assertIn(
                token,
                body,
                f"Phase 1's boundary passage never names {token}, so whether it runs "
                "for an uncovered ecosystem is left to each run to decide",
            )

    def test_the_boundary_says_what_admits_them(self):
        """A list without its reason is a list the next ecosystem cannot extend.

        The property is that neither phase certifies artifact integrity -- which
        is what separates them from the improvised Cargo verifier the warning is
        actually about. Without it the enumeration reads as an arbitrary pair.
        """
        self.assertRegex(
            self.phase1(),
            r"falsifiab",
            "the boundary lists which phases survive it but not the property that "
            "admits them, so it cannot be applied to a phase not on the list",
        )


class TestADefeatedExclusionIsReconciled(SkillHarness):
    """A gate rewrote files the repo's own config declared excluded.

    Measured on `ruff-pre-commit` v0.16.2 -> v0.16.5: the hook's `types_or` gained
    `markdown`, six Markdown fixtures were reformatted, and `extend-exclude` in
    the root manifest -- whose comment said it existed to prevent exactly that --
    did not stop it, because a manifest nested in the excluded directory is the
    nearest config for files beneath it. The report named the cause correctly and
    never reconciled it against the exclusion, which sends the reader to the
    wrong file: the remedy is at the hook layer, not in the pattern they would go
    and inspect.
    """

    def phase4(self) -> str:
        return self.material(4).lower()

    def test_phase_4_requires_the_exclusion_be_reconciled(self):
        self.assertRegex(
            self.phase4(),
            r"exclusion",
            "Phase 4 never mentions an exclusion being defeated, so a gate that "
            "rewrites excluded files reads as ordinary reformatting",
        )

    def test_the_reconciliation_is_a_measurement_not_a_judgement(self):
        """Two runs settle it; 'consider whether' would not.

        The first draft of this rule said to "establish why" and stopped there,
        which is the shape that produced the defect -- the run did establish a
        why, just not this one.
        """
        self.assertRegex(
            self.phase4(),
            r"shadow",
            "the rule names no mechanism, so it cannot distinguish a shadowed root "
            "config from a wrong pattern -- the two remedies are in different files",
        )

    def test_the_rule_survives_phase_4_being_skipped(self):
        """The bump that motivated it was an ecosystem that skips Phase 4.

        The contradiction arrived from a CI log instead, so a rule that only
        applies when Phase 4 runs would not have fired on the case it came from.
        """
        self.assertRegex(
            self.phase4(),
            r"--no-execute is not a reason to skip it|surface outside this phase",
            "the reconciliation is owed even where Phase 4 does not run; without "
            "that it misses the uncovered-ecosystem path it was written for",
        )


class TestACountAttributedToAFileClassIsDerived(SkillHarness):
    """A report split a gate's summary line and re-labelled half of it.

    `6 files reformatted, 23 files left unchanged` became "the other 23 markdown
    files", on a tree holding 14 `.py` and 15 `.md` -- so the unchanged 23 were 14
    Python and 9 Markdown. The conclusion it supported was right and the evidence
    offered for it was 2.5x larger than anything measured, in the one row a reader
    uses to size the blast radius.

    The template's existing rule -- every row is something you ran -- governs
    whether a row ran, not arithmetic performed inside one, which is why it
    passed against this.
    """

    def setUp(self):
        self.template = (PLUGIN / "references/report-template.md").read_text(encoding="utf-8")

    def test_the_template_forbids_an_underived_split(self):
        self.assertRegex(
            self.template.lower(),
            r"has to come from a command",
            "the template does not say a count attributed to a file class must be "
            "derived, so re-labelling a tool's summary line stays compliant",
        )

    def test_quoting_the_tool_unsplit_stays_allowed(self):
        """The rule has to be narrow or it forbids the good behaviour too.

        Most rows quote a tool's own output verbatim, which is exactly what the
        report shape wants. A rule that demanded every number be re-derived would
        make those rows non-compliant.
        """
        self.assertRegex(
            self.template.lower(),
            r"unsplit",
            "the rule must leave quoting the tool's own number available, or it "
            "reads as a demand to re-derive every count in the report",
        )


class TestTheWorktreeCarveOutNamesTheCondition(SkillHarness):
    """Phase 0 created two worktrees on paths that consume neither.

    The carve-out was right and its condition was wrong: it said *an actions
    bump*, when what makes the worktrees pointless is that **Phases 4 and 5 will
    not run** -- which is also true of an uncovered ecosystem, of a `pull` tier,
    of `--no-execute`, and of Phase 1 finding anything.

    Two live runs on 2026-09-03 hit the uncovered-ecosystem case, neither created
    the worktrees, and both wrote it up as a gap rather than acting on it -- the
    shape #102 records as the one that precedes a defect. Filed as #111.
    """

    def carve_out(self) -> str:
        return dict(self.phases)[0].lower()

    def test_the_rule_is_stated_as_a_condition_on_the_phases(self):
        self.assertRegex(
            self.carve_out(),
            r"only where phase 4 or phase 5 will run",
            "Phase 0 states the worktree carve-out as an ecosystem rather than as "
            "the property that makes it true, so every other path that skips both "
            "phases has to be reasoned out again by each run",
        )

    def test_the_uncovered_ecosystem_path_is_covered(self):
        """The case both deviations actually hit. A rule naming only actions
        leaves it to the run, and both runs got it right and said so, which is
        more maintainer attention than the fix costs."""
        rule = self.carve_out()
        start = rule.index("only where phase 4 or phase 5 will run")
        table = rule[start : start + 2000]
        self.assertIn(
            "does not cover",
            table,
            "the carve-out never names the uncovered-ecosystem path, which is the "
            "one this repo generates monthly and the one both deviations hit",
        )
        self.assertIn(
            "--no-execute",
            table,
            "nor the flag path, which the arguments section already defines as Phases 0-3 and 6-7",
        )

    def test_the_flag_is_not_confused_with_the_permission_tier(self):
        """`--no-execute` and `$MAY_EXECUTE` are different inputs and #111's own
        text conflated them. `discover.py` sets `MAY_EXECUTE` from the author,
        the cross-repository check and `push` -- it never sees the flag, so a
        rule that reads the flag out of the variable is reading a value nothing
        writes."""
        rule = self.carve_out()
        start = rule.index("only where phase 4 or phase 5 will run")
        self.assertRegex(
            rule[start : start + 2000],
            r"the flag is yours|`discover\.py` never sees it|never sees it",
            "the carve-out sources `--no-execute` from `$MAY_EXECUTE`, which "
            "`discover.py` does not derive from the flag",
        )

    def test_the_outputs_table_does_not_keep_the_narrow_exception(self):
        """The rule lives in two places -- the paragraph and the row that hands
        each worktree to a later phase -- and a reader following the table alone
        gets whichever one was not updated."""
        for table in tables(dict(self.phases)[0]):
            for row in table:
                if "$SCRATCH/pr-<N>" in row or "$SCRATCH/base-<N>" in row:
                    self.assertNotIn(
                        "actions bump",
                        row,
                        "the Phase 0 outputs row still carves out the ecosystem "
                        "rather than the condition, so the two statements of the "
                        "same rule disagree",
                    )


class TestARedCheckCanBeStaleBecauseTheBaseMoved(SkillHarness):
    """CI runs on `refs/pull/<N>/merge`, so the base can invalidate a result.

    A fix landing on the default branch makes every check on the PR describe a
    merge that no longer exists, and nothing on the PR re-triggers them.
    Attribution cannot see it -- it compares the head against `pr-<N>^` and both
    of those commits are unchanged -- so the row reads `attributable`, correctly,
    about a merge that has been superseded.

    Observed on this plugin's own #99: the fix merged to `main` as `09911c1` at
    2026-09-03T17:43:31Z while the red `Lint & type-check` had started
    2026-09-01T01:14:41Z, 2d 16h earlier. A report that stopped at Phase 6
    carried a substantive Hold on a PR whose only blocker had been repaired.
    Filed as #110.
    """

    def test_phase_6_names_the_trap(self):
        self.assertRegex(
            self.flat(6),
            r"base\*? moved|base.{0,20}moved",
            "Phase 6 never says a red check can be invalidated by the base, so a "
            "run reads the attribution as the whole answer",
        )

    def test_the_comparison_is_a_timestamp_and_the_prose_says_why(self):
        """The obvious signal is the merge ref, and it does not work: both
        `refs/pull/<N>/merge` and `potentialMergeCommit` are recomputed lazily
        and *querying* `mergeable` is what pokes them, so they name the current
        base while the results still do not. Without the reason recorded, the
        next reader reaches for the ref and measures nothing."""
        self.assertRegex(
            self.flat(6),
            r"recomputed lazily",
            "Phase 6 does not say why the merge ref is the wrong signal, so the "
            "obvious replacement for the timestamp reads as an improvement",
        )

    def test_the_detection_is_in_the_script_not_only_the_prose(self):
        """CONTRIBUTING: a trap a script refuses cannot be skipped, one in prose
        is silently skipped. The comparison needs no local git, so nothing about
        `ci_state.py` being network-only kept it out."""
        code = self.reachable(6)
        self.assertIn(
            "base_drift",
            code,
            "the staleness check lives only in prose, which is the weakest of the "
            "three levers and the one this repo shrank Phase 6 to get away from",
        )
        # Mutation-checked, and the results are worth recording because two of
        # them are negative. Deleting `base_drift` and replacing the call with a
        # constant leaves this green -- `render` still names the key, so the
        # string survives. Asserting the query fields instead (`committedDate`,
        # `startedAt`, `createdAt`) is no better: each occurs elsewhere in the
        # same reachable code, so deleting any one from the query passes too.
        #
        # What it does catch is the case it exists for: `ci_state.py` at its
        # pre-fix revision, prose written and script never touched. That is the
        # forward-reference class this whole file is about. **Whether the
        # mechanism still works is `test_ci_state.py`'s job** -- a constant in
        # place of the call fails six cases there -- and adding assertions here
        # that cannot fail would be coverage rather than a guard.

    def test_the_verdict_vocabulary_carries_the_distinction(self):
        """ "Red, and the base still explains it" and "red, but the base moved"
        are different recommendations: the first owes a cause, the second owes a
        commit and an action. Collapsing them is what Held #99."""
        body = self.flat(7)
        self.assertIn(
            "hold, pending a re-run",
            body,
            "Phase 7 lists no verdict for a stale red, so the only word available "
            "for one is Hold — which asserts a cause nothing established",
        )
        self.assertRegex(
            body,
            r"pending a re-run.{0,400}(wait|not a finding)",
            "the fourth verdict is listed without saying how it differs from a "
            "Hold, which is the whole reason it exists",
        )

    def test_reading_the_simulated_tree_is_separated_from_re_gating_it(self):
        """#110 proposed that the whole check works under `--no-execute` "for any
        gate that is itself read-only". Reading a tree is read-only; *running*
        the bumped tool against it is execution, which is what `$MAY_EXECUTE`
        gates. Recording the looser version would put a Phase 5 action inside a
        flag that exists to forbid it."""
        self.assertRegex(
            self.flat(6),
            r"re-running the repo's gate against it is not",
            "Phase 6 offers the merge simulation without separating the read from "
            "the re-gate, so a --no-execute run is invited to execute",
        )


class TestPreCommitIsACoveredEcosystem(SkillHarness):
    """Half of this repo's only live exercise landed on the refusal path.

    `.github/dependabot.yml` configures `github-actions` and `pre-commit` and says
    these PRs are "the only end-to-end exercise this plugin gets". One of the two
    was verified end to end; the other reached Phase 1's boundary every month and
    stopped, so the report was a procedural Hold on evidence that pointed the
    other way. #98's own report put it as "a Hold I would not defend on the
    merits, only on the procedure" -- and a gate that always says Hold is one the
    reader learns to discount.

    What made it worth covering rather than documenting is that a `rev:` bump has
    real checkable content, and #99 is the proof: `ruff-format`'s `types_or`
    gained `markdown`, the hook began rewriting every Markdown file in the repo,
    and `ruff` itself did not change in any way its changelog reports. Filed as
    #109.
    """

    def test_the_boundary_statement_names_all_three(self):
        """Stated in one sentence, in one place, and it is the sentence a run
        quotes when it refuses. Left at two, a `pre-commit` bump reads its own
        ecosystem in the list of what is *not* covered."""
        self.assertRegex(
            self.flat(1),
            r"covers `uv\.lock`, github actions and `pre-commit`, and nothing\s*else",
            "Phase 1's boundary sentence does not name pre-commit, so the phase "
            "that now has a method for it still says it has none",
        )

    # No guard here for "every phase names the reference, and the reference has
    # that section". `TestEveryEcosystemHandoffLands` already asserts both
    # directions for every entry in its `ECOSYSTEMS` list, and `pre-commit.md`
    # was added to that list rather than duplicated into a second check.

    def test_phase_2_says_to_query_the_package_and_not_the_rev(self):
        """The silent failure specific to this ecosystem. `v0.16.5` is not a PyPI
        version of anything, so a currency or advisory query built from the tag
        comes back empty -- and empty reads exactly like *current and clean*."""
        self.assertRegex(
            self.flat(2),
            r"not a pypi version of anything",
            "Phase 2 does not warn that a query built from the `rev:` returns an "
            "empty result that reads as a clean answer",
        )

    def test_the_stale_boundary_example_is_corrected(self):
        """Phase 1 illustrated the boundary rule with a `pre-commit` bump. Left
        alone it now contradicts the covered-ecosystem table four paragraphs
        above it, and a reader resolving that contradiction has to guess which
        half is current."""
        body = self.flat(1)
        self.assertRegex(
            body,
            r"no longer on this path|became a covered ecosystem",
            "Phase 1 still offers a `pre-commit` bump as its example of an "
            "uncovered ecosystem, which the same phase now says is covered",
        )

    def test_the_reference_is_reachable_and_names_its_script(self):
        code = self.reachable(1)
        self.assertIn(
            "precommit.py",
            code,
            "Phase 1 never invokes the verifier, so the ecosystem has a reference "
            "and no mechanism -- which is the shape the Cargo warning is about",
        )

    def test_phase_4_keeps_the_blast_radius_in_the_audited_tree(self):
        """The hook definition says what the hook now *selects*; it does not say
        how much of this repository that is. #104 was a count attributed to a
        class of file that came from splitting a tool's summary line, and this is
        the phase that tempts exactly that split."""
        self.assertRegex(
            self.flat(4),
            r"not how much of this (repo|tree)",
            "Phase 4 does not say the selection change has to be measured in the "
            "audited tree, so the hook's own field reads as the blast radius",
        )


class TestACountedListMatchesWhatFollowsIt(SkillHarness):
    """Phase 0's worktree rule said "Four paths run neither" above a five-row
    table, in the same edit that added the table.

    Caught by reading, after the guards for that change were written and
    mutation-checked -- because every one of them asserted what the rule *says*
    and none could count. A number stated beside the thing it counts is the
    cheapest kind of prose defect to make and the easiest to check
    mechanically, and this repo has the material to check it: the tables are
    already parsed.
    """

    WORDS: ClassVar[dict[str, int]] = {
        "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    }  # fmt: skip

    def test_the_worktree_carve_out_counts_its_own_table(self):
        body = dict(self.phases)[0]
        start = body.index("Create the worktrees only where")
        passage = body[start : start + 2400]
        stated = re.search(r"\b(two|three|four|five|six|seven|eight)\b paths", passage.lower())
        self.assertIsNotNone(stated, "the carve-out no longer states a count of paths")
        rows = next(t for t in tables(passage) if "Condition" in t[0])
        # minus the header and the `|---|` separator
        self.assertEqual(
            self.WORDS[stated.group(1)],  # type: ignore[union-attr]
            len(rows) - 2,
            f"the carve-out says {stated.group(1)} paths and its table has "  # type: ignore[union-attr]
            f"{len(rows) - 2} rows",
        )


class TestTheReferenceRunsAsWritten(SkillHarness):
    """The 0.38.0 `pre-commit` reference did not run as written.

    Found by the first live replay of `/dependabot-audit 99` against it, on
    2026-09-04. The audit reached the right verdict and handed back four
    deviations, every one of them a command the reference promised and did not
    supply -- or, once, promised and could not have supplied:

      Phase 2 said to hand the package and version to `audit.py`. It takes a
              lockfile positional and sniffs the content; handed a name it exits
              `cannot read <name>`. A false claim about this repo's own script.
      Phase 3 said "OSV and GHSA" with **no runnable command at all**, pointing
              at `uv.lock`'s method where the work is done by that same script.
      Phase 2 gave no PyPI query, so the cooldown subtraction had no publish time.
      Phases 4 and 5 called `pre-commit` bare. It is not on PATH here, and this
              repo's own `ci.yml` pip-installs it first.

    A reference that names a script which cannot take the input is the
    unverified-verifier failure pointed inward: the run improvises, and an
    improvised advisory query returns clean.
    """

    def ref(self) -> str:
        return (PLUGIN / "references/pre-commit.md").read_text(encoding="utf-8")

    def test_phase_2_does_not_send_a_package_to_the_lockfile_script(self):
        body = self.flat(2)
        self.assertNotRegex(
            body,
            r"hand the package and version to `scripts/audit\.py`",
            "Phase 2 still routes a bare package to `audit.py`, which requires a "
            "lockfile and exits naming the file it could not read",
        )
        self.assertRegex(
            body,
            r"audit\.py` does not apply here",
            "and it must say so, because the obvious reading of 'same as uv.lock' "
            "is that the lockfile script applies",
        )

    def test_phase_2_leaves_both_dates_to_the_script(self) -> None:
        """#195. The query it supplied printed PyPI's date for the tool, by the first
        file listed: neither the tag the bot waits on nor the file it reads. The tag
        list it named beside that carries no date at all."""
        section = next(sec for name, sec in self._handoffs(2) if name == "pre-commit.md")
        self.assertIn("`currency.py`, in `SKILL.md` § Phase 2, answers both", section)
        self.assertNotRegex(section, r"pypi\.org/pypi|repos/<o>/<n>/tags|upload_time")

    def test_a_rule_the_changelog_names_has_somewhere_to_go(self) -> None:
        """#213. On #206 `changelog.py` printed the rulecheck.py call, and this reference
        never mentioned the script, which could not run on a hook bump anyway."""
        section = next(sec for name, sec in self._handoffs(2) if name == "pre-commit.md")
        self.assertRegex(section, r"(?s)`uv-lock\.md` § Phase 2 .{0,240}`rulecheck\.py`\s+settles")
        self.assertIn("installs **at the base**", section)

    def test_phase_3_supplies_a_runnable_advisory_query(self):
        """It had none. `audit.py` does the OSV batch for `uv.lock` and cannot
        run here, so 'same as uv.lock' resolved to nothing executable."""
        section = next(sec for name, sec in self._handoffs(3) if name == "pre-commit.md")
        self.assertIn("api.osv.dev", section, "Phase 3 has no OSV query")
        self.assertIn("securityVulnerabilities", section, "Phase 3 has no GHSA query")

    def test_the_ghsa_query_is_unqualified_by_version(self):
        """A version-qualified GHSA query reads clean whether or not the package
        has advisories -- the reassuring direction, and silent."""
        section = next(sec for name, sec in self._handoffs(3) if name == "pre-commit.md")
        self.assertRegex(
            " ".join(section.split()).lower(),
            r"unqualified",
            "nothing warns that qualifying the GHSA query by version makes it "
            "answer clean regardless",
        )

    def test_pre_commit_is_not_assumed_to_be_on_path(self):
        """Measured: `command -v pre-commit` exits 1 here, and this repo's own
        `ci.yml` pip-installs it before use. Both executing phases call it."""
        for number in (4, 5):
            section = next(sec for name, sec in self._handoffs(number) if name == "pre-commit.md")
            self.assertNotRegex(
                section,
                r"^\s*\(?\s*cd [^\n]*&& pre-commit run|^\s*pre-commit run ",
                f"Phase {number} calls `pre-commit` bare, which does not run where "
                "it is not installed",
            )
            self.assertIn(
                "$PC",
                section,
                f"Phase {number} does not use the derived invocation",
            )

    def test_phase_4_supplies_the_with_and_without_config_pair(self):
        """`SKILL.md`'s Phase 4 requires two check-only runs to reconcile a
        defeated exclusion. The reference asked for the comparison and gave only
        the with-config half, which passes at both revs and says nothing."""
        section = next(sec for name, sec in self._handoffs(4) if name == "pre-commit.md")
        flat = " ".join(section.split()).lower()
        self.assertIn("without", flat, "Phase 4 never names the without-config run")
        self.assertRegex(
            flat,
            r"old and new tool versions agree",
            "the pair is present but its reading is not: two identical results "
            "are what establish that the *wrapper* changed and not the tool",
        )


class TestTheFetchIsAssertedAgainstThePin(SkillHarness):
    """A bot rebased 18 seconds after Phase 0 pinned the head.

    Measured on this plugin's own #99 during a live replay on 2026-09-04:
    `discover.py` ran at 23:08:39Z, Dependabot rebased at 23:08:57Z, and the
    next read returned a different head *and* a different base. Every row of a
    report written from the first read would have described a commit that was no
    longer the PR.

    It was caught by accident -- `git worktree add` printed an abbreviated SHA a
    reader noticed disagreed with `$HEAD_SHA`. The stale-worktree guard could not
    have caught it: that one fires when `worktree add` **refuses**, and here the
    path was free and the add succeeded at the wrong commit.
    """

    def test_phase_0_compares_the_fetched_ref_against_the_pin(self):
        self.assertRegex(
            self.reachable(0),
            r"FETCHED=\$\(git rev-parse",
            "Phase 0 fetches the PR ref and never checks it resolved to "
            "`$HEAD_SHA`, so a rebase between the two reads is silent",
        )

    def test_the_remedy_is_to_re_derive_phase_0_whole(self):
        """`$BASE_SHA` moves with the head on a rebase -- it did here, 515653a ->
        4820d14. Patching the pin alone leaves the base pre-rebase, which is the
        rewritten-base failure arriving by another route."""
        self.assertRegex(
            self.flat(0),
            r"re-run phase 0 whole, never just the pin",
            "Phase 0 does not say the whole derivation has to be repeated, so the "
            "cheap-looking fix is to patch $HEAD_SHA and keep a stale $BASE_SHA",
        )


import ci_state  # noqa: E402  (needs the sys.path insert above)
import vendored  # noqa: E402  (needs the sys.path insert above)
from discover import COVERED  # noqa: E402  (needs the sys.path insert above)


class TestTheMergeStateProseMatchesTheScript(unittest.TestCase):
    """SKILL.md's Phase 6 table and `ci_state.py`'s sets are the same claim twice.

    The table used to key on *not `BLOCKED`* — a two-state read of an eight-value
    enum, so `BEHIND` landed in the row reading "the repo enforces nothing". The
    script had the identical hole, and the two agreeing is what made it invisible:
    a reader checking the prose against the code found them consistent and wrong.

    These pin them to each other, wrap-insensitively. SKILL.md is hard-wrapped, so
    every phrase worth pinning straddles a newline and a literal substring test
    silently matches whichever fragment shares a line.
    """

    flat: ClassVar[str]

    @classmethod
    def setUpClass(cls):
        cls.flat = " ".join(SKILL.read_text(encoding="utf-8").split())

    def test_behind_has_its_own_row(self):
        self.assertIn(
            "| none | `BEHIND` |",
            self.flat,
            "the zero-required table must not fold BEHIND into a not-BLOCKED row",
        )

    def test_the_unenforced_row_names_its_values(self):
        """The defect was a negated row, not a wrong one: "not BLOCKED" is open
        at the top, so a value added later inherits the strongest claim in the
        table. Naming the three mergeable values closes it."""
        self.assertIn(
            "| none | `CLEAN`, `HAS_HOOKS`, `UNSTABLE` |",
            self.flat,
            "the 'enforces nothing' row must enumerate, never negate",
        )

    def test_the_table_and_the_script_classify_the_same_values(self):
        """The pin that actually costs something to break."""
        for value in sorted(ci_state.BLOCKING | ci_state.MERGEABLE):
            with self.subTest(value=value):
                self.assertIn(
                    f"`{value}`",
                    self.flat,
                    f"{value} is classified in ci_state.py and unmentioned in SKILL.md",
                )


class TestTheProcedureSurvivesASecondPR(unittest.TestCase):
    """Everything in SKILL.md is written for one PR, and the second one frays it.

    Observed in one session, on two Dependabot PRs merged independently:

    1. Merging the first moved the base under the second. The Phase 7 re-check
       compares `headRefOid`, which had not moved, so it passed — and `base_drift`
       is deliberately a qualifier rather than a finding, so nothing carried.
    2. The second report was written as prose where the first was a table,
       because `references/report-template.md` was read once and reconstructed
       from memory thereafter.

    Both are context loss *across* audits. The per-phase "nothing survives one
    call, re-derive `$SCRATCH`" discipline covers it *within* one and says nothing
    about the boundary between two.
    """

    flat: ClassVar[str]

    @classmethod
    def setUpClass(cls):
        cls.flat = " ".join(SKILL.read_text(encoding="utf-8").split())

    def test_the_head_recheck_says_the_base_moves_too(self):
        self.assertIn(
            "That moves the *base*, not the head",
            self.flat,
            "the head-SHA guard reads as the only staleness check, and it passes "
            "in the case a sibling merge creates",
        )

    def test_the_procedure_orders_audit_merge_audit(self):
        self.assertIn(
            "Not audit, audit, merge, merge",
            self.flat,
            "nothing tells the auditor that merging invalidates a pending verdict",
        )

    def test_the_template_must_be_reopened_per_report(self):
        """The pointer used to inline a section list complete enough to feel
        sufficient, which is what a second report is written from."""
        self.assertIn("**open it**, for every report", self.flat)
        self.assertIn("deliberately not a substitute", self.flat)

    def test_a_sibling_merge_is_named_as_the_cause_of_behind(self):
        self.assertIn("Land one bot PR and every sibling goes `BEHIND`", self.flat)


class TestPhase3ExportsTheSetTheRowClaims(SkillHarness):
    """The audited repo's own config decided what this phase audited.

    `uv export` without a group flag covers `tool.uv.default-groups`. Measured on
    uv 0.12.15 against a project with a `dev` and a `lint` group:

        [tool.uv] absent              runtime + dev
        default-groups = []           runtime only
        --all-groups                  every group, and exit 0 where there are none

    Observed on `fpga-board-sim` #437, which sets `default-groups = []`: the
    plain export carried 12 packages where `--all-groups` carries 38, and neither
    of the two packages the PR bumped. `pip-audit` then reported "No known
    vulnerabilities found" — true of a set that excluded the whole bump, at exit
    0 and well-formed, in the phase whose job is to not do that.

    Phase 5 already carries the reconcile for `uv sync`; Phase 3 ran the same
    narrowing config through a second command and carried none of it. So the
    guard is not "the flag is present" alone — a flag answers one config, and
    the next `default-groups` is not anticipated by any flag.

    Since 0.56.0 the command is `pipaudit.py`'s, so these read its source through
    `reachable(3)`, and `tests/test_pipaudit.py` holds the behaviour: the argv it
    runs, and a pre-bump export that must not read clean (#165).
    """

    def test_the_export_is_not_narrowed_by_the_audited_repos_config(self):
        """Anchored to the `uv export` line, not to the phase.

        A body-wide search for `--all-groups` passes on the paragraph explaining
        why it is needed — the prose-warns-about-itself failure `reachable`'s own
        docstring records, which is why this reads executable material and pins
        the flag to the command it has to be on.
        """
        code = self.reachable(3)
        self.assertIn("pipaudit.py", code, "Phase 3 no longer runs the script that owns the export")
        for flag in ("--all-groups", "--all-extras", "--no-config"):
            self.assertRegex(
                code,
                rf"EXPORT = \[[^\]]*'{flag}'",
                f"the export lost {flag}, so the audited repo's config — or an extra — "
                "decides what this row covers. `pip-audit` then reports clean about a "
                "set that can exclude the entire bump",
            )

    def test_the_export_is_reconciled_against_the_packages_that_moved(self):
        """The flag answers one config; the reconcile answers the class.

        Same shape as Phase 5's `uv pip list` guard and deliberately so: the set
        has to be the one Phase 1 derived, because a hand-typed list would be
        read off the PR title, which a grouped bump does not carry.
        """
        self.assertRegex(
            self.reachable(3),
            r"missing = \[\(n, v\) for n, v in new if v not in pins\.get\(n, set\(\)\)\]",
            "nothing checks the exported set against the versions the PR introduces. "
            "That is the one check a narrowed export cannot pass, and by version, "
            "not name: the name check it replaced passed on the pre-bump export",
        )

    def test_the_corroborating_half_is_scoped_against_the_lockfile_half(self):
        """The row shows two sources agreeing, and only one can be narrowed.

        `audit.py`'s OSV batch reads `uv.lock`, which is universal — a group
        excluded from every export is still pinned and still queried. So a
        narrowed export does not leave the row visibly half-empty; it leaves the
        two halves quietly about different sets while still reading as agreement.
        """
        flat = self.flat(3)
        self.assertIn(
            "the two halves cover different sets",
            flat,
            "Phase 3 pairs an OSV batch over the lockfile with a `pip-audit` over "
            "the export. Nothing says those are different sets when the export is "
            "narrowed, so the row reads as corroborated when it is not",
        )
        self.assertIn(
            "quote its coverage line in the row",
            flat,
            "the report has no instruction to state the scope it actually audited",
        )


class TestPhase2CanAnswerTheCurrencyQuestionItAsks(SkillHarness):
    """The phase made a check mandatory and supplied no command to take it.

    `actions.md` § Phase 2 measures that `astral-sh/setup-uv` discontinued its
    moving major tag at v8, concludes that above v7 "a newer patch **is** a gap",
    and then offers only the bare-major ref check and a `compare` for when the
    tag has moved. Neither lists releases. On `fpga-board-sim` #436 — a v10 bump,
    so squarely above the boundary — the row could only be filled by improvising,
    the run improvised it correctly, and reported "No improvisation" (#124).

    That is the half worth guarding here. The disclosure failure is a model
    adherence question and prose is exactly what did not work; a blank the
    procedure leaves is what makes the improvisation feel like ordinary work.
    """

    def test_currency_above_the_tag_line_has_a_command(self):
        """0.59.0 moved the list from `releases/latest`, which named the newest
        release and left the gap to the run, into `currency.py` (#187)."""
        self.assertRegex(
            self.reachable(2),
            r"currency\.py",
            "Phase 2 requires a newer-release check where the moving major tag is "
            "gone, and supplies no way to list releases. A required row with no "
            "command is filled by improvising or not at all",
        )

    def test_the_top_level_rule_carries_its_own_exception(self):
        """Supplying the command in the reference only half-fixes it.

        `SKILL.md` is always loaded and the references are fetched, so a run that
        reads "a newer patch is not a gap" as unconditional has no reason to open
        `actions.md` for this row at all. The exception has to be visible where
        the rule is stated, not only where the command lives.
        """
        self.assertIn(
            "where that tag still exists",
            self.flat(2),
            "Phase 2 states the moving-tag rule flatly. Publishers discontinue "
            "the tag — measured on `astral-sh/setup-uv` at v8 — and above that "
            "boundary the unqualified rule is false in the direction that reports "
            "a real gap as current",
        )

    def test_a_failed_currency_call_reads_as_underivable_rather_than_current(self):
        """404 means "no releases published", not "the pin is current".

        Measured on `git/git` and `torvalds/linux`: the endpoint 404s where a repo
        publishes no releases at all, and `gh` writes the error body to stdout.
        Since 0.59.0 `currency.py` makes the read and keys on `gh`'s status
        (`tests/test_currency.py`); the prose keeps the claim, so a reader of the
        pointer knows an empty answer is not a current pin.
        """
        self.assertIn(
            "is `underivable` there, never current",
            self.flat(2),
            "an action that only moves tags publishes no releases, so the list is "
            "empty on exactly the repos the check was added for. Silence there "
            "reads as confirmation",
        )


class TestAPhaseSuppliesTheMeasurementsItAsksFor(SkillHarness):
    """#127. The class `#124` and `#125` each fixed one instance of.

    A phase tells the reader to establish some fact and gives no command for it,
    so every run improvises one. That is quiet in the direction that matters:
    the improvisation is usually *fine*, occasionally wrong, and never reviewed.
    Round nineteen of the replay gate found **eight** more instances the week
    after two were fixed, one of them raised independently by both audits in the
    session — so what needs closing is the phase, not the row.

    It is not only noise. Given no command for "does this repo have a `uv.toml`",
    a run reached for `git ls-tree <ref> -- uv.toml`, which exits **0 printing
    nothing** on a missing path and cannot tell *absent* from *the lookup
    failed* — this procedure's defining distinction, improvised away inside the
    procedure that is built on it. It caught itself one command later with
    `git cat-file -e`. Nothing here would have caught it.

    **This is a registry, and that is deliberate.** The general rule — *a phase
    that says to measure something supplies a way* — was prototyped against the
    whole document before this class was written: matching imperative
    measurement verbs and requiring a fence within six lines returns about forty
    hits, of which roughly thirty-five are legitimate (instructions for reading
    output a command already produced, not for obtaining anything). A guard
    needing thirty-five exceptions is one that gets tuned until it discriminates
    nothing, which this file's own docstring is about. So the general half is
    `TestAFlagNamedInProseIsAFlagThePhaseRuns` below, which *is* mechanical and
    says plainly what it cannot reach; this half is the list, and its value is
    that the eight cannot silently go back.

    **Two more patterns were prototyped for 0.54.0 and rejected on the same
    ground**, after round thirty-three found three instances in one block that
    `tools/triage_unsupplied.py` cannot see — all three phrased as *results*
    rather than imperatives, which is the blind spot that tool's own docstring
    names. Measured over the shipped documents:

        a literal the prose says to match on, absent from every command   12 hits, 1 real
        a number qualifying a noun — a count quoted as evidence           28 hits, 1 real

    The second also missed one of its own two targets: *"18 changed lines"* puts
    a word between the number and the noun. Both score worse than the rule
    rejected above, so the class stays closed by **registry** — the three are in
    the list below — and by reading `triage_unsupplied.py`'s output once a
    sprint. Recorded because *cannot be a gate* and *cannot be useful* are
    different findings, and conflating them is what #130 cost.
    """

    # (phase, what the phase asks for, where to look, what must be there)
    #
    # `runs` reads `reachable()` — executable material only, so a sentence
    # *describing* the command cannot satisfy it. `says` reads `flat()`, and is
    # for the two requirements whose answer is a rule for reading evidence that
    # another phase already produced, where there is no new command to run.
    SUPPLIED: ClassVar[list[tuple[int, str, str, str]]] = [
        (
            6,
            "a `success` run only counts if its jobs actually ran",
            "runs",
            # `exercised.py` (0.57.0), which reads each run's jobs and their steps.
            r"actions/runs/\{run_id\}/jobs",
        ),
        (
            3,
            "the action repository's own archived/disabled/fork/transfer status",
            "runs",
            r"archived=\\\(\.archived\)",
        ),
        (
            3,
            "the export must not bury the pip-audit verdict under itself (#128)",
            "runs",
            # `pipaudit.py`'s argv (0.56.0), as `reachable()`'s AST round-trip renders it.
            r"EXPORT = \['export', '-q',",
        ),
        (
            5,
            "the merge date the actions run-history is read against",
            "runs",
            r"--json state,createdAt,mergedAt",
        ),
        (
            5,
            "the repo's own gates, which Phase 0 read but never extracted",
            "runs",
            r"git grep[^\n]*run:",
        ),
        (
            4,
            "the action's source, where the notes and the interface disagree",
            "runs",
            r"application/vnd\.github\.raw",
        ),
        (
            3,
            "advisories on the crates a compiled wheel ships (#171)",
            "runs",
            # `vendored.py` (0.57.0) reads each wheel's PEP 770 SBOM member.
            r"/sboms/",
        ),
        (
            4,
            "the triggers its own table's first row asks about (#172)",
            "runs",
            # `runners.py`'s trigger list (0.57.0), which replaced an alternation of
            # three event names and a `tags:` grep two lines deep.
            r"def triggers\(document",
        ),
        (
            4,
            "uv's provisioning chatter, which lands in the compared blob",
            "runs",
            r"uv run -q",
        ),
        (
            1,
            "every `uses:` is SHA-pinned, one of three structural checks (#130)",
            "runs",
            r"@\[0-9a-f\]\{40\}",
        ),
        (
            1,
            "what each workflow grants, and the default an absent block inherits",
            "runs",
            r"actions/permissions/workflow",
        ),
        (
            1,
            "that the diff added no step and changed no trigger",
            "runs",
            r"residue exit",
        ),
        (
            4,
            "the release notes it calls the method rather than the shortcut (#130)",
            "runs",
            r"releases/tags/<tag>",
        ),
        (
            4,
            "whether the notes it is quoting were rewritten after the tag (#131)",
            "runs",
            r"updated_at",
        ),
        (
            1,
            "the `uses:` count it quotes as its own measurement (#159)",
            "runs",
            r"uses: lines:",
        ),
        (
            1,
            "the changed-line count it quotes as its own measurement (#159)",
            "runs",
            r"changed lines:",
        ),
        (
            1,
            "a generated workflow, whose bot edit the next regeneration undoes (#159)",
            "runs",
            r"DO NOT EDIT",
        ),
        (
            7,
            "whether the bump moves INTO the problem or out of it",
            "says",
            "exclusive of the current pin",
        ),
        (
            7,
            "and the mechanical form of the same question",
            "says",
            # Until 0.60.0, "run `audit.py` against the base branch's lockfile as
            # well" and compare by hand. The scripts now place each advisory against
            # the base and print its row (#196); the table says what the label
            # means, which is also what a hand query has to ask both versions.
            "the proposal carries it and the current pin does not",
        ),
    ]

    def test_every_requirement_in_the_registry_has_its_command(self):
        for number, asks, where, pattern in self.SUPPLIED:
            with self.subTest(phase=number, asks=asks):
                if where == "runs":
                    self.assertRegex(
                        self.reachable(number),
                        pattern,
                        f"Phase {number} asks for {asks} and supplies no command "
                        f"for it. Every run then improvises one, and the "
                        f"improvisation is never reviewed — see #127",
                    )
                else:
                    self.assertIn(
                        pattern.lower(),
                        self.flat(number),
                        f"Phase {number} asks for {asks} and no longer says how "
                        f"to derive it — see #127",
                    )

    def test_the_registry_still_covers_both_ecosystems(self):
        """A registry that drifted onto one ecosystem would pass while the other
        regressed, which is the shape `TestEveryPhaseCarriesBothEcosystems`
        exists for one level up."""
        phases_covered = {number for number, _, _, _ in self.SUPPLIED}
        self.assertTrue(
            {3, 4, 5} <= phases_covered,
            "the registry no longer reaches the ecosystem-split phases",
        )

    def test_the_absent_check_is_cat_file_and_the_prose_says_why(self):
        """The near-miss, in the phase that sends the reader looking for a file.

        `git ls-tree <ref> -- <path>` exits 0 and prints nothing on a missing
        path; `git cat-file -e <ref>:<path>` exits 128. Measured on git 2.55.0,
        both directions.
        """
        self.assertIn("git cat-file -e", self.material(4))
        self.assertIn(
            "cannot tell *absent* from *the lookup failed*",
            self.material(4),
            "the reason the pathspec form is wrong has to travel with the table, "
            "or the next run reaches for it again",
        )

    def test_phase_0_scopes_its_exit_128_claim_to_the_form_that_has_it(self):
        """The sentence stated a property of `ls-tree` that belongs to the
        `<ref>:<path>` invocation. A run that improvises the pathspec form
        inherits a guarantee that does not hold there."""
        flat = self.flat(0)
        self.assertIn("in this form", flat)
        self.assertIn("exits **0 and prints nothing**".lower(), flat)


class TestAFlagNamedInProseIsAFlagThePhaseRuns(SkillHarness):
    """The mechanical half of #127, and it is narrower than the class.

    A long-form flag is only ever something you pass to a command, so a phase
    whose prose names one that appears nowhere in its executable material is
    either drifting from its own blocks or telling the reader to run something
    it never wrote down. Both are the #127 shape, and unlike the general rule
    this one is decidable: the token is in the shell or it is not.

    **What it cannot reach**, stated here rather than discovered later: a phase
    that supplies *no* flag at all. `references/uv-lock.md` § Phase 4 said to
    "warm the cache with a throwaway run, or strip what uv wrote before
    comparing" for two releases — a measurement with no command and no flag
    named, so there was nothing for this guard to catch. That instance is in the
    registry above, which is why both classes exist.

    `PROSE_ONLY` is the honest part. Every entry is a flag the prose discusses
    without running, and each carries the reason; adding one is a decision
    somebody makes on purpose rather than an omission nobody sees.
    """

    FLAG = re.compile(r"`(--[a-z][a-z0-9-]{2,})`")

    PROSE_ONLY: ClassVar[dict[str, str]] = {
        # This plugin's own argument, described in the phases it disables.
        "--no-execute": "an argument to the skill, not a command in any phase",
        # Addressed to the reader about what to do with the finished report.
        "--comment": "`gh pr comment`, offered at the `pull` tier — advice, not a step",
        # How a maintainer replays an unreleased build; documented, never run here.
        "--plugin-dir": "a replay mechanic for this repo's own gate, not an audit step",
        # Tool flags named while explaining what a gate does or could do.
        "--config": "named to explain which config a gate resolved, not invoked",
        "--fix": "the audited repo's gate may carry it; this procedure never adds it",
        "--isolated": "described as what pre-commit does to a hook environment",
        "--strict": "named as a pip-audit mode this phase deliberately does not use",
        "--skip-editable": "named in the pip-audit form Phase 3 rejects, with the reason",
        # Deliberately NOT added, with the measurement that says so — 0.43.0.
        "--no-cache": "measured unnecessary: ruff keys its cache by version and mypy "
        "stamps `version_id`, so run two cannot read run one's",
        # `--no-sync` and `--frozen` belong here by rights — they are the two flags
        # four replays added to the gates and 0.48.0 measured unnecessary — but the
        # loop's own comment names both, and a comment inside a block counts as
        # reachable, so an entry for either would be spent the day it was written.
    }

    def test_every_flag_a_phase_names_is_one_that_phase_runs(self):
        for number, _ in self.phases:
            if number < 0:
                continue
            runs = self.reachable(number)
            for flag in sorted(set(self.FLAG.findall(self.material(number)))):
                if flag in runs or flag in self.PROSE_ONLY:
                    continue
                self.fail(
                    f"Phase {number} names `{flag}` in its prose and never runs "
                    f"it. Supply the command, or add it to PROSE_ONLY with the "
                    f"reason it is discussed rather than executed — see #127"
                )

    def test_the_allowlist_has_no_entry_that_stopped_being_needed(self):
        """An allowlist nobody prunes is how a guard quietly stops applying.

        A flag that every phase now runs does not need an exception, and leaving
        it here would bless a future phase that names it without running it.
        """
        named_nowhere = []
        for flag in self.PROSE_ONLY:
            appears = any(flag in self.material(number) for number, _ in self.phases if number >= 0)
            unrun = any(
                flag in self.material(number) and flag not in self.reachable(number)
                for number, _ in self.phases
                if number >= 0
            )
            if appears and not unrun:
                named_nowhere.append(flag)
        self.assertEqual(
            [],
            named_nowhere,
            "every phase that names these now runs them too, so the exception is "
            "spent — drop it rather than leaving it to cover a future omission",
        )


class TestTheGatesRunInTheEnvironmentTheRowDescribes(SkillHarness):
    """#140, and the hazard the measurement for it turned up.

    Three of four #437 replays ran the gates as `uv run --no-sync <gate>` rather
    than CI's plain `uv run`, to avoid a re-sync the reference never described,
    and one of them handed back *"the skill doesn't say how to call the gates
    after the wheels-held sync"*. Measured on uv 0.12.17: there is nothing to
    avoid. `uv run` syncs inexactly, so it installs what the default groups lack
    and removes nothing, and all five of #437's gates left the package list, the
    `.venv`'s files, `uv.lock` and `git status` identical.

    The same measurement turned up something worse than a re-sync. `uv run` puts
    `.venv/bin` first on `PATH` and falls through to the rest of it, so a gate
    whose tool the environment lacks runs the machine's own copy and exits 0:
    with the `dev` group absent, `uv run ruff check .` ran ruff 0.16.8 out of
    `~/.local/bin` against a lockfile pinning 0.16.7, silently.
    """

    def test_phase_5_says_to_run_the_form_ci_runs(self):
        self.assertRegex(
            self.flat(5),
            r"run each gate as ci writes it",
            "three runs deviated here and each said the reference did not tell "
            "them which form to use; a deviation nobody documented recurs",
        )

    def test_the_claim_that_nothing_changes_carries_its_measurement(self):
        """*"Nothing changes"* is the kind of claim that rots silently, so the
        text names what was compared and what makes it change."""
        flat = self.flat(5)
        self.assertRegex(
            flat,
            r"inexact",
            "why it changes nothing is the reason it can be trusted to: an exact "
            "sync would remove the group the reconcile just added",
        )
        self.assertRegex(
            flat,
            r"installed[^.]{0,80}building|building[^.]{0,80}installed",
            "and the lines uv prints when it does change something are what the "
            "reader keys on, so they have to be named",
        )

    def test_the_gate_loop_runs_cis_form_and_checks_where_the_tool_came_from(self):
        """Runs the documented loop, with a stub `uv`, over a `.venv/bin`
        holding one of its two tools.

        The loop exists because four replays wrote four different ones — three
        with `--no-sync`, one with `--frozen` — so the guard has to fail if a
        flag creeps back into it, which reading the prose cannot do. The stub
        prints the arguments it was handed, and the loop's own `tail` puts them
        in stdout, so the assertion is on what `uv` was actually called with.
        """
        loop = re.search(r"^for g in .*?^done", self.reachable(5), re.M | re.S)
        self.assertIsNotNone(loop, "Phase 5 no longer supplies the loop that runs the gates")
        assert loop is not None
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".venv" / "bin").mkdir(parents=True)
            tool = root / ".venv" / "bin" / "present"
            tool.write_text("#!/bin/sh\n", encoding="utf-8")
            tool.chmod(0o755)
            stub = root / "stub"
            stub.mkdir()
            fake_uv = stub / "uv"
            fake_uv.write_text('#!/bin/sh\necho "uv called with: $*"\n', encoding="utf-8")
            fake_uv.chmod(0o755)
            script = loop.group(0).replace('"<gate 1>" "<gate 2>"', '"present ." "absent ."')
            done = subprocess.run(
                ["bash", "-c", script],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=False,
                env={**os.environ, "PATH": f"{stub}:{os.environ['PATH']}", "SCRATCH": tmp},
            )
        self.assertIn("present in the environment: 0", done.stdout)
        self.assertIn("absent in the environment: 1", done.stdout)
        self.assertIn(
            "uv called with: run present .",
            done.stdout,
            "the loop must run CI's own form: no --frozen, no --no-sync, no --with",
        )


if __name__ == "__main__":
    unittest.main()


class TestPhase7ReadsTheRecordRatherThanRecalling(SkillHarness):
    """#124's class, mechanised.

    Phase 7 has asked for a deviation list since 0.23.0 and has been answered
    wrongly twice: `fpga-board-sim` #363 produced a complete report while SKILL.md
    had never loaded, and round twenty-six wrote "No improvisation" over a
    transcript holding three. Both times the question was addressed to the model's
    memory of its own run, which is the one source that cannot be checked.
    """

    def test_the_phase_runs_the_verifier_rather_than_naming_it(self) -> None:
        """Named in prose is the #127 class; this asserts it is in a block."""
        self.assertIn(
            "verify_run.py",
            self.reachable(7),
            "Phase 7 asks what this audit improvised and supplies no command to "
            "answer it — the class #124/#125/#127 exist for",
        )

    def test_the_underivable_exit_is_not_readable_as_clean(self) -> None:
        flat = self.flat(7)
        self.assertIn("128", flat)
        self.assertTrue(
            "not a clean result" in flat,
            "Phase 7 must say what 128 means. A missing record is the hook not "
            "having run, which is the same silence as a clean one and the exact "
            "shape of `exit 0 is not a zero`",
        )

    def test_the_boundary_of_the_check_is_stated(self) -> None:
        """A clean exit covers four rules, not every command. Saying otherwise
        rebuilds the false assurance this phase just replaced."""
        flat = self.flat(7)
        self.assertIn("four rules", flat)
        self.assertIn("191 of 323", flat)

    def test_the_record_is_written_outside_the_audited_repository(self) -> None:
        self.assertIn("read-only", self.flat(7))
        self.assertIn("tmpdir", self.flat(7))

    def test_the_record_covers_two_tools_only_and_says_so(self) -> None:
        """`no finding` over a record that never saw the deviation is the same
        over-reassurance this phase exists to remove, one tool across."""
        flat = self.flat(7)
        self.assertIn("bash and read calls and nothing else", flat)
        self.assertIn("by construction rather than by measurement", flat)

    def test_the_record_holds_commands_not_their_output(self) -> None:
        """0.50.0, #148's half of the boundary. A `PreToolUse` hook fires before
        the call runs, so a named lint run being *in* the record says nothing
        about whether it fired — which is exactly the silence Phase 2's control
        exists to break. Leaving that unsaid invites the record to be read as
        proof of the one thing it cannot hold."""
        flat = self.flat(7)
        self.assertIn("never what it printed", flat)
        self.assertIn("pretooluse", flat)

    def test_a_note_is_distinguished_from_a_finding(self) -> None:
        self.assertIn("a `note` is not a defect", self.flat(7))


class TestPhase0SurvivesAWorktreeItAlreadyHas(SkillHarness):
    """#147, round twenty-nine. A live worktree for the same PR makes git refuse
    the fetch, and the two refspecs were in one command — so a refusal about
    `pr-<N>` silently cost Phase 6 the `origin/$DEFAULT` it needs.

    The stale-registration paragraph did not reach this: it is keyed to `prune`,
    which correctly leaves a live worktree alone.
    """

    def test_the_default_branch_is_fetched_on_its_own(self) -> None:
        """A fetch aborts whole, so sharing a command shares the failure."""
        block = self.reachable(0)
        self.assertIn('git fetch origin "$DEFAULT"', block)
        self.assertNotIn('git fetch origin "pull/<N>/head:pr-<N>" "$DEFAULT"', block)

    def test_a_live_worktree_is_probed_rather_than_inferred(self) -> None:
        block = self.reachable(0)
        self.assertIn("git branch --list", block)
        self.assertIn("%(worktreepath)", block)

    def test_the_probe_runs_after_prune(self) -> None:
        """Before `prune`, a stale registration answers the same as a live one."""
        block = self.reachable(0)
        self.assertLess(
            block.index("git worktree prune"),
            block.index("%(worktreepath)"),
            "probing before prune reads a swept worktree as live and skips a fetch "
            "that would have succeeded",
        )

    def test_reuse_is_covered_by_the_pin_assertion(self) -> None:
        """Skipping the fetch is only safe because the next thing that runs is the
        check that this branch is still the PR's head."""
        block = self.reachable(0)
        self.assertLess(block.index("%(worktreepath)"), block.index('[ "$FETCHED" = "$HEAD_SHA" ]'))

    def test_the_failure_message_names_the_recovery_that_works(self) -> None:
        """`re-run Phase 0` alone refuses again: the worktree has to go first."""
        self.assertIn("cleanup.py removes it", self.reachable(0))

    def test_the_two_causes_of_one_message_are_told_apart(self) -> None:
        flat = self.flat(0)
        self.assertIn("live, not stale", flat)
        self.assertIn("128", flat)


class TestPhase2ProvesTheInstrumentBeforeReadingItsSilence(SkillHarness):
    """#148 and #149, both improvised by round twenty-nine before they were here.

    Phase 2's `inert here` rests on a lint run that printed nothing. Two ordinary
    things produce that same nothing: a run that never fired, and a rule that was
    never on. Neither is visible in the exit code — and for rumdl, not in the exit
    code even when the rule name is wrong.

    Since 0.61.0 the runs are `rulecheck.py`'s (#181), which reads the PR at its
    ref so that `--no-execute` reaches them. What the prose carried as a table and
    four traps is now the script's, tested in `tests/test_rulecheck.py`; what stays
    here is the call, and what each exit means.
    """

    def test_the_control_is_a_command_not_an_instruction(self) -> None:
        """#127's class: a measurement whose failure mode is silence, asked for
        in prose with nothing to run. Since 0.61.0 the call takes the rule alone
        and the script finds the control: the tree, or the tool's own page. An
        input from the fix's own test was the cost the first replays declined."""
        runs = self.reachable(2)
        self.assertIn("--check <RULE> --check <RULE>", runs)
        self.assertIn("tool.examples(rule)", runs)

    def test_the_check_reads_the_pr_at_its_ref_and_the_pin_at_the_base(self) -> None:
        """The prose ran in `$SCRATCH/pr-<N>`, which exists only where Phase 4 or 5
        runs; and a pin read at the PR's ref would let the PR choose what runs."""
        self.assertRegex(
            self.material(2),
            r'rulecheck\.py"?\s*\\?\s*--scratch "\$SCRATCH" --ref "pr-<N>" --base "\$BASE_SHA"',
            "Phase 2 must name the ref it reads and the base whose pin it runs",
        )

    def test_a_silent_control_is_underivable_not_inert(self) -> None:
        flat = self.flat(2)
        self.assertIn("**exit 0** is `inert here`, earned: the rule fired", flat)
        self.assertIn("**exit 2** is `underivable`: a control did not fire", flat)

    # Each guard this class carried before 0.61.0, and the test that holds the
    # same property against the script now.
    RETIRED: ClassVar[dict[str, str]] = {
        "the default-state run names no rule": "TestTheReading."
        "test_this_config_not_running_it_is_inert_and_says_what_it_spares",
        "the third state is named": "TestTheReading.test_this_config_running_it_over_a_clean_tree_is_live",
        "silence at exit 0 is a real output": "TestTheControlMustFireFirst."
        "test_a_rule_the_pinned_version_lacks_is_refused_by_name",
        "the family prefix is no answer": "TestTheControlMustFireFirst."
        "test_a_silent_control_is_underivable_however_quiet_the_tree",
        "a silent control is the instrument": "TestTheControlMustFireFirst."
        "test_without_preview_the_same_rule_reads_as_a_silent_control",
        "the file count is the same run's": "TestTheFileCountIsTheToolsOwn."
        "test_the_count_and_the_tree_runs_read_the_same_config",
        "the control is not in the tree it scans": "TestSeveralRules."
        "test_the_tree_runs_never_see_the_control",
    }

    def test_what_moved_into_the_script_is_still_tested_there(self) -> None:
        """Read, not imported: `import test_rulecheck` resolves only where `tests/`
        is on the path, and an import error is an ERROR, which a mutation runner
        counting FAILs reads as the guard holding."""
        source = (ROOT / "tests" / "test_rulecheck.py").read_text(encoding="utf-8")
        held = {
            f"{node.name}.{item.name}"
            for node in ast.parse(source).body
            if isinstance(node, ast.ClassDef)
            for item in node.body
            if isinstance(item, ast.FunctionDef)
        }
        for claim, name in self.RETIRED.items():
            self.assertIn(name, held, f"{claim!r} left this file for {name}, which is gone")


class TestAScriptsProseIsNotReadAsItsCode(SkillHarness):
    """#146. `reachable()` is a phase's shell plus the source of every script it
    names, and until 0.51.0 that source included string literals — so a script
    that *explains* a command in its output read as a script that *runs* it.

    Adding `verify_run.py` to Phase 7 made the `--no-execute` guard report that
    the phase builds and installs the audited tree. `verify_run.py` imports no
    `subprocess` and executes nothing; the sentence it prints about the trap it
    detects contains the words. 0.49.0 reworded the sentence, which is bending
    prose around a blind spot; this fixes the reading instead.

    The obvious fix — strip every literal — would break the guard it protects,
    because `subprocess.run(["uv", "sync"])` carries its command in a literal
    too. So capability decides: a module that cannot execute cannot command.
    """

    def test_a_non_executing_script_carries_no_command(self) -> None:
        src = (PLUGIN / "scripts/verify_run.py").read_text(encoding="utf-8")
        self.assertFalse(_can_execute(ast.parse(src)))
        self.assertNotIn("uv run", _code_only(src))

    def test_the_guard_is_not_passing_because_the_prose_was_bent_again(self) -> None:
        """Anti-vacuity, and the reason this test exists at all.

        0.49.0 made the suite green by taking the words out of the script. If
        they go out again the fix above is untested and this stays green on
        nothing — so pin that the literal is really there to be misread.

        Asserted over the module's **string literals**, not its raw text: a
        docstring or a comment mentioning `uv run` is stripped before the guard
        ever sees it, so matching those would be the vacuity this test is for.
        """
        tree = ast.parse((PLUGIN / "scripts/verify_run.py").read_text(encoding="utf-8"))
        docstrings = {
            id(node.body[0].value)
            for node in ast.walk(tree)
            if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
            and node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
        }
        literals = [
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in docstrings
        ]
        self.assertTrue(
            any("uv run" in s for s in literals),
            "no string literal in verify_run.py spells a command any more, so the "
            "fix above is being tested against nothing — restore the wording "
            "rather than this assertion",
        )

    def test_an_executing_script_keeps_its_command(self) -> None:
        code = _code_only('import subprocess\nsubprocess.run(["uv", "sync"])\n')
        self.assertIn("uv", code)

    def test_a_bare_from_import_still_counts_as_capability(self) -> None:
        """`from subprocess import run` leaves the call spelled `run(...)`, with
        nothing dotted for a call-name match to find."""
        code = _code_only('from subprocess import run\nrun(["uv", "sync"])\n')
        self.assertIn("uv", code)

    def test_os_system_counts_without_importing_subprocess(self) -> None:
        code = _code_only('import os\nos.system("uv sync")\n')
        self.assertIn("uv sync", code)

    def test_importing_os_is_not_by_itself_capability(self) -> None:
        """`verify_run.py` imports `os` for `os.environ`. Treating that as
        capability would put every non-executing script back in scope and retire
        the fix."""
        self.assertFalse(_can_execute(ast.parse('import os\nx = os.environ.get("uv run")\n')))

    def test_every_script_that_shells_out_is_still_scanned(self) -> None:
        """Measured rather than assumed: seven of the nine scripts call
        `subprocess.run`, and all seven keep every literal they hold."""
        executing = [
            p.name
            for p in sorted((PLUGIN / "scripts").glob("*.py"))
            if _can_execute(ast.parse(p.read_text(encoding="utf-8")))
        ]
        self.assertNotIn("verify_run.py", executing)
        self.assertGreaterEqual(len(executing), 6, executing)


class TestTheGrepFormStillDiscriminates(SkillHarness):
    """0.51.0 widened `AT_A_REF` to accept `git grep <pattern> "<ref>"`. A
    widened pattern that accepts everything retires the guard it belongs to, so
    the unpinned form has to keep failing."""

    def test_a_grep_without_a_ref_is_still_a_working_tree_read(self) -> None:
        pat = TestTheRepoConfigIsReadAtARef.AT_A_REF
        self.assertNotRegex("git grep -nE 'uv sync' -- '.github/workflows/'", pat)
        self.assertNotRegex("grep -rn 'uv sync' .github/workflows/", pat)

    def test_the_pinned_form_is_accepted(self) -> None:
        pat = TestTheRepoConfigIsReadAtARef.AT_A_REF
        self.assertRegex("git grep -nE 'uv sync' \"pr-<N>\" -- '.github/workflows/'", pat)

    def test_the_ref_must_be_a_derived_one(self) -> None:
        """`"main"` is not a ref this audit derived, and reading at it is the
        same checkout-drift defect one spelling over."""
        pat = TestTheRepoConfigIsReadAtARef.AT_A_REF
        self.assertNotRegex("git grep -nE 'uv sync' \"main\" -- '.github/workflows/'", pat)


class TestPhase6AsksTheReachabilityQuestionThatFitsTheDiff(SkillHarness):
    """#144, then #176. Whether CI exercised the change is a question about runs.

    Phase 6 first asked one question -- *does a `pull_request` trigger the workflow
    the diff touched?* -- written for an actions bump, and a `uv.lock` bump touches
    no workflow, so read literally it manufactured *"green for reasons unrelated"*
    on every dependency bump (#144). The fix was a table of three cases and a
    loose install-step grep, still a prediction from triggers, and it never read a
    path filter: 25 of 52 `pull_request` triggers across 12 repositories carry one
    (#176). From 0.57.0 `exercised.py` reads the runs on the head commit, and the
    cases the table held are its unit tests (`tests/test_exercised.py`). What stays
    here is that the phase runs it, and says what its answer means.
    """

    def test_the_phase_runs_the_script_on_the_head_commit(self) -> None:
        runs = self.reachable(6)
        self.assertIn(
            'exercised.py" \\\n  --owner "$OWNER" --name "$NAME" --number <N> --head-sha "$HEAD_SHA"',
            runs,
        )
        self.assertRegex(runs, r"actions/runs\?head_sha=")

    def test_each_kind_of_change_has_its_own_rule(self) -> None:
        """#144: a lockfile is exercised by what installs it, a workflow by its step."""
        flat = self.flat(6)
        self.assertIn("for `uv.lock`", flat)
        self.assertIn("the bumped `uses:` for a workflow", flat)

    def test_the_prediction_it_replaced_is_named(self) -> None:
        flat = self.flat(6)
        self.assertIn("read the runs, not the triggers", flat)
        self.assertIn("`paths:`", flat)
        self.assertIn("`skipped` by its own `if:`", flat)

    def test_its_one_is_the_finding_and_says_what_follows(self) -> None:
        flat = self.flat(6)
        self.assertIn("that `1` is the finding", flat)
        self.assertIn("fall back to phase 5's run-history substitute", flat)


class TestTheOneSidedGateFindingHasACommand(SkillHarness):
    """#153, handed back by round thirty-one and classed `correct` by it.

    Phase 0 has said *"diff the two lists and report the difference"* since
    0.12.0 and supplied no command, which is #127's class. Three rounds spelled
    it three ways: round twenty-nine diffed the whole workflow file, round
    thirty-one diffed each side through `grep 'run:'`. Those answer different
    questions — the first calls a comment change a gate change, the second misses
    a `run: |` body and a `uses:` step entirely — and both reported no
    difference, so only one had asked a question that could have found one.
    """

    def test_the_diff_is_supplied_rather_than_named(self) -> None:
        runs = self.reachable(0)
        self.assertIn("workflow list diff exit", runs)
        self.assertIn("gate diff exit", runs)

    def test_the_differing_exit_is_named_as_the_finding(self) -> None:
        """`diff` exits 1 on a difference. Read as an error, the finding is lost
        exactly when there is one — the inversion Phase 2's scans warn about,
        arriving from the other side."""
        flat = self.flat(0)
        self.assertIn("here that is the finding rather", flat)

    def test_the_gate_reads_do_not_suppress_their_own_failure(self) -> None:
        """An unreadable side yields an empty stream, so `diff` reports every
        line as added at exit 1 — indistinguishable from the PR adding the whole
        file. Left visible, `git show` names which ref failed."""
        for line in self.reachable(0).splitlines():
            # Every process-substituted read, not only the line `diff` sits on:
            # these are two-line commands and the second side is on the second
            # line, which is exactly where a suppression would hide.
            if "<(git show" in line:
                self.assertNotIn(
                    "2>/dev/null",
                    line,
                    f"a suppressed read reads as 'the PR added all of it': {line.strip()}",
                )

    def test_the_other_gate_file_is_read_at_both_refs(self) -> None:
        """Until 0.52.0 `.pre-commit-config.yaml` was read at `pr-<N>` only, so a
        hook the PR adds had no base to be compared against and this whole
        finding class could not reach it."""
        lines = [ln.strip() for ln in self.reachable(0).splitlines()]
        # Standalone reads, in the derivation block. Asserting the string alone
        # was satisfied by the `diff <(...)` below, which is a different claim:
        # Phase 4 measures with the base's gate list and needs it derived, not
        # only compared.
        self.assertIn('git show "$BASE_SHA:.pre-commit-config.yaml"', lines)
        self.assertIn('git show "pr-<N>:.pre-commit-config.yaml"', lines)

    def test_the_content_diff_covers_only_names_in_both_lists(self) -> None:
        """Absence is the list diff's answer. Letting it arrive a second way,
        as an empty stream, is what makes a failed read look like a new file."""
        # The command, not the comment beside it. `reachable()` keeps comments,
        # so `comm -12` in the sentence explaining the loop satisfied the loose
        # form — "a rule must not be satisfiable by a comment claiming it".
        self.assertIn("for w in $(comm -12", self.reachable(0))

    def test_the_lists_are_captured_with_their_status_checked(self) -> None:
        """Piping `git ls-tree` into `sort` reports *sort's* status, so a failed
        read becomes an empty list at exit 0 — and an empty list silently skips
        the content diff rather than failing it. The suite caught this in the
        first draft of the block."""
        runs = self.reachable(0)
        captures = [ln for ln in runs.splitlines() if "_WF=$(git ls-tree" in ln]
        self.assertEqual(len(captures), 2, f"expected both refs captured: {captures}")
        for line in captures:
            self.assertNotIn(
                "|",
                line,
                f"piping the read reports the last stage's status, and an empty "
                f"list then skips the content diff instead of failing it: {line.strip()}",
            )
        self.assertEqual(runs.count("cannot list workflows at"), 2, "both reads need a check")

    def test_the_whole_file_choice_is_justified(self) -> None:
        flat = self.flat(0)
        self.assertIn("whole file, not a filter on", flat)


class TestABotsOwnRebaseIsNotSaidToSkipCI(SkillHarness):
    """#197 row 11. Phase 6 said *"A bot's own rebase does not re-trigger CI —
    push-recursion suppression on the bot's token"*, and told the reader to close
    and reopen the PR under their own auth. Measured on `fpga-board-sim` #451: the
    timeline has `head_ref_force_pushed` by `dependabot[bot]` at 2026-10-07T17:57:10Z,
    and run 37663065692 (`CI`, event `pull_request`) was created on the new head at
    17:57:15Z and succeeded. The suppression is GitHub's rule for pushes made with a
    workflow's own `GITHUB_TOKEN`, and Dependabot pushes as an app. The trap sent a
    read-only audit toward closing a PR to cure something that had not happened."""

    def test_phase_6_does_not_say_a_bot_rebase_skips_ci(self) -> None:
        flat = self.flat(6)
        self.assertNotIn("does not re-trigger ci", flat)
        self.assertNotIn("push-recursion", flat)


class TestAMovedHeadRestartsFromPhase0(SkillHarness):
    """#216. Phase 7 re-checks the head, and sent a moved one back to Phase 1.

    Phase 1 sources the old pin out of `phase0.env`, and nothing after Phase 0
    fetches the PR again, so the second pass audited the superseded commit and failed
    the same check. Phase 0 alone refuses as well while `pr-<N>` holds the old head: a
    worktree stops git fetching into it, and without one a rebase is not a
    fast-forward. An *Update branch* merge is one, so an actions bump gets past that
    way; `cleanup.py`, which removes the branch, is what clears all three.

    It is the ordinary case. Six of `fpga-board-sim`'s last ten merged bot PRs had
    their head move before they merged, five of them by an *Update branch* within a
    minute of another PR landing.
    """

    def _block(self, number: int, marker: str) -> str:
        """The one block of Phase N holding `marker`, whole, as a reader runs it."""
        hits = [b for b in bash_blocks(dict(self.phases)[number]) if marker in b]
        self.assertEqual(len(hits), 1, f"Phase {number}: {len(hits)} blocks hold {marker!r}")
        return hits[0]

    def test_the_documented_route_ends_and_the_old_one_does_not(self) -> None:
        """Run, not read: the shipped blocks, real git, and a `gh` that answers from
        the fixture's origin. `pin()` stands in for `discover.py --handoff`, which
        needs the network and does the same thing: reads the PR again, whole."""
        fetch = self._block(0, 'git fetch origin "pull/<N>/head:pr-<N>"')
        scope = self._block(1, 'echo "ecosystem: $ECOSYSTEM"')
        recheck = self._block(7, "--json headRefOid")
        cleanup = self._block(7, "/cleanup.py")
        # The last as `discover.py` writes it for a PR that moves both (#192).
        for ecosystem in ("uv.lock", "github-actions", '"uv.lock github-actions"'):
            with self.subTest(ecosystem=ecosystem), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                origin, work, user = root / "origin.git", root / "work", root / "user"
                scratch, stub = root / "scratch", root / "stub"
                for made in (work, scratch, stub):
                    made.mkdir()
                _git(root, "init", "-q", "--bare", "-b", "main", str(origin))
                _git(work, "init", "-q", "-b", "main")
                _git(work, "remote", "add", "origin", str(origin))

                def land(name: str, work: pathlib.Path = work) -> None:
                    """A commit on `main`, then the bot's own on top of it, forced."""
                    _git(work, "checkout", "-q", "-B", "main")
                    (work / name).write_text("base\n", encoding="utf-8")
                    _git(work, "add", "-A")
                    _git(work, "commit", "-qm", name)
                    _git(work, "push", "-q", "origin", "main")
                    _git(work, "checkout", "-q", "--detach")
                    (work / "pin").write_text("bumped\n", encoding="utf-8")
                    _git(work, "add", "-A")
                    _git(work, "commit", "-qm", "the bump")
                    _git(work, "push", "-qf", "origin", "HEAD:refs/pull/7/head")
                    _git(work, "checkout", "-q", "main")

                def rev(ref: str, origin: pathlib.Path = origin) -> str:
                    return subprocess.run(
                        ["git", "rev-parse", ref],
                        cwd=origin,
                        capture_output=True,
                        text=True,
                        check=True,
                    ).stdout.strip()

                def pin(scratch: pathlib.Path = scratch, ecosystem: str = ecosystem) -> None:
                    (scratch / "phase0.env").write_text(
                        f"HEAD_SHA={rev('refs/pull/7/head')}\nBASE_SHA={rev('main')}\n"
                        f"DEFAULT=main\nECOSYSTEM={ecosystem}\nSCOPE_GATE=clean\n"
                        f"HUMAN_COMMITS=\nSCRIPTS={PLUGIN / 'scripts'}\n",
                        encoding="utf-8",
                    )

                gh = stub / "gh"
                gh.write_text(
                    '#!/bin/sh\ncase "$1 $2" in\n"repo view") echo o/r ;;\n'
                    f'"pr view") git -C "{origin}" rev-parse refs/pull/7/head ;;\n'
                    '*) echo "unexpected: gh $*" >&2; exit 9 ;;\nesac\n',
                    encoding="utf-8",
                )
                gh.chmod(0o755)
                env = {
                    **os.environ,
                    "PATH": f"{stub}:{os.environ['PATH']}",
                    "SCRATCH": str(scratch),
                    "GIT_CONFIG_GLOBAL": os.devnull,
                }
                # An actions bump creates no worktree; the fetch stays on every path.
                kept = [
                    line
                    for line in fetch.splitlines()
                    if "uv.lock" in ecosystem or not line.startswith("git worktree add")
                ]

                def run(
                    block: str, user: pathlib.Path = user, env: dict[str, str] = env
                ) -> subprocess.CompletedProcess[str]:
                    return subprocess.run(
                        ["bash", "-c", block.replace("<N>", "7")],
                        cwd=user,
                        env=env,
                        capture_output=True,
                        text=True,
                        check=False,
                    )

                phase0 = "\n".join(kept)
                land("one")
                _git(root, "clone", "-q", str(origin), str(user))
                pin()
                first = run(phase0)
                self.assertEqual(first.returncode, 0, first.stderr)
                self.assertEqual(run(recheck).returncode, 0, "control: nothing has moved yet")

                land("two")
                self.assertEqual(run(recheck).returncode, 1, "the head moved")
                self.assertEqual(run(scope).returncode, 0)
                self.assertEqual(run(recheck).returncode, 1, "Phase 1 reads the old pin back")

                pin()
                refused = run(phase0)
                self.assertEqual(refused.returncode, 1, "pr-<N> still holds the old head")
                self.assertIn(
                    "run cleanup.py, then re-run Phase 0",
                    refused.stderr,
                    "the refusal has to name the step that clears it, with or without a worktree",
                )

                self.assertIn("cleanup exit: 0", run(cleanup).stdout)
                pin()
                again = run(phase0)
                self.assertEqual(again.returncode, 0, again.stderr)
                self.assertEqual(run(scope).returncode, 0)
                self.assertEqual(run(recheck).returncode, 0, "the documented route must end")

    def test_phase_7_names_that_route(self) -> None:
        self.assertIn("run `cleanup.py`, then re-run phase 0 whole", self.flat(7))

    def test_nothing_sends_a_rerun_to_a_later_phase(self) -> None:
        """Every copy. What a script prints is an instruction too, and `ci_state.py`
        held the second one, where a scan of the prose could not see it."""
        later = re.compile(r"re-?run[^.]{0,40}\bfrom phase [1-9]")
        paths = [SKILL, *(PLUGIN / "references").glob("*.md"), *(PLUGIN / "scripts").glob("*.py")]
        self.assertGreater(len(paths), 15, "the scan has stopped reaching the plugin's files")
        for path in paths:
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".py":
                said = [
                    n
                    for n in ast.walk(ast.parse(text))
                    if isinstance(n, ast.Constant) and isinstance(n.value, str)
                ]
                said.sort(key=lambda n: (n.lineno, n.col_offset))
                text = " ".join(str(n.value) for n in said)
            with self.subTest(path=path.name):
                self.assertIsNone(
                    later.search(" ".join(text.split()).lower()),
                    "only Phase 0 re-reads the pin, so a re-run that starts later repeats",
                )


class TestAPathspecReachesTheRoot(SkillHarness):
    """#194. `git diff ... -- '**/.pre-commit-config.yaml'` printed nothing, at exit 0.

    Without `:(glob)` git gives `**` no meaning beyond `*`, and the `/` after it is a
    literal one, so a file at the root never matches. The root is where pre-commit
    looks for its config, so the block that gives Phase 1 the hook repository and both
    revs came back empty on the ordinary repository, and said nothing about why.
    """

    def test_the_diff_shows_a_config_at_the_root_and_a_nested_one(self) -> None:
        """Run, not read: the shipped command, in a repository that has both."""
        section = next(sec for name, sec in self._handoffs(1) if name == "pre-commit.md")
        lines = [ln for b in bash_blocks(section) for ln in b.splitlines()]
        command = [ln for ln in lines if ln.startswith("git diff")]
        self.assertEqual(len(command), 1, "Phase 1 reads the revs out of one `git diff`")
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _git(root, "init", "-q", "-b", "main")
            configs = [root / ".pre-commit-config.yaml", root / "sub/.pre-commit-config.yaml"]
            for number, rev in enumerate(("v1.0.0", "v2.0.0")):
                for path in configs:
                    path.parent.mkdir(exist_ok=True)
                    path.write_text(f"repos:\n- repo: r\n  rev: {rev}\n", encoding="utf-8")
                _git(root, "add", "-A")
                _git(root, "commit", "-qm", rev)
                _git(root, "branch", ("base", "pr-7")[number])
            done = subprocess.run(
                ["bash", "-c", command[0].replace("<N>", "7")],
                cwd=root,
                env={**os.environ, "BASE_SHA": "base", "GIT_PAGER": "cat"},
                capture_output=True,
                text=True,
                check=True,
            )
        for shown in (".pre-commit-config.yaml", "sub/.pre-commit-config.yaml"):
            with self.subTest(config=shown):
                self.assertIn(f"+++ b/{shown}\n", done.stdout)

    def test_no_shipped_pathspec_starts_with_a_bare_double_star(self) -> None:
        """Every other one: a script's argv as much as a block."""
        bare = re.compile(r"""["']\*\*/""")
        self.assertRegex("-- '**/x'", bare, "control: the shape #194 shipped")
        self.assertNotRegex("-- ':(glob)**/x'", bare)
        shipped = [SKILL, *(PLUGIN / "references").glob("*.md"), *(PLUGIN / "scripts").glob("*.py")]
        self.assertGreater(len(shipped), 15, "the scan has stopped reaching the plugin's files")
        for path in shipped:
            with self.subTest(path=path.name):
                self.assertIsNone(bare.search(path.read_text(encoding="utf-8")))


class TestTheHandoffListAgreesWithTheOutputsTable(SkillHarness):
    """#216. Phase 0 names each output's values twice: in the comment saying what
    `phase0.env` defines, and in the outputs table. `discover.py` has returned
    `pre-commit` since 0.38.0, and the comment never listed it."""

    def _listed(self) -> dict[str, set[str]]:
        comment = re.findall(r"^#   ([A-Z_]+)=<([\w.|-]+)>", dict(self.phases)[0], re.M)
        return {name: set(values.split("|")) for name, values in comment if "|" in values}

    def test_both_name_the_same_values(self) -> None:
        listed = self._listed()
        self.assertGreaterEqual(len(listed), 4, f"the comment's shape moved: {sorted(listed)}")
        rows = dict(self.phases)[0].splitlines()
        for name, values in listed.items():
            with self.subTest(output=name):
                row = next((r for r in rows if r.startswith(f"| `${name}` |")), "")
                self.assertTrue(row, f"${name} has no row in the outputs table")
                cell = row.split("|")[2].split(" — ")[0]
                self.assertEqual(values, set(re.findall(r"`([^`]+)`", cell)))

    def test_the_ecosystems_are_the_ones_the_script_returns(self) -> None:
        """`test_discover.py` holds that `scope()` answers with these and no others."""
        self.assertEqual(
            self._listed()["ECOSYSTEM"], {*COVERED, "unsupported", "unknown", "underivable"}
        )


class TestEveryEcosystemAPullRequestMovesIsAudited(SkillHarness):
    """#192. Every per-ecosystem table was written for a PR that is one of its rows, and a
    Dependabot multi-ecosystem PR is two or three of them. The way that goes wrong is
    quiet: an audit that ran one row's method reads like one that ran them all."""

    def test_phase_0_says_the_value_can_be_several(self) -> None:
        phase0 = dict(self.phases)[0]
        comment = phase0.split("#   ECOSYSTEM=<", 1)[1].split("#   SCOPE_GATE=", 1)[0]
        row = next(r for r in phase0.splitlines() if r.startswith("| `$ECOSYSTEM` |"))
        for where, text in (("the handoff's comment", comment), ("the outputs table", row)):
            self.assertIn("several", text, f"{where} reads as one value")

    def test_the_actions_row_that_skips_the_worktrees_is_for_actions_alone(self) -> None:
        """Read as *contains `github-actions`*, it skips Phase 4 for the lockfile too."""
        rows = [r for r in dict(self.phases)[0].splitlines() if "`$ECOSYSTEM=github-actions`" in r]
        self.assertEqual(len(rows), 1, rows)
        self.assertRegex(rows[0], r"\balone\b")

    def test_phase_1_sends_the_reader_to_each_ones_method(self) -> None:
        self.assertRegex(self.flat(1), r"each (?:one|ecosystem) `\$ecosystem` names")
        self.assertRegex(self.flat(1), r"phases? 3, 4 and 5")

    def test_the_verdict_is_read_over_all_of_them_and_a_hold_says_which(self) -> None:
        verdicts = self.flat(7)
        self.assertRegex(verdicts, r"first\*\* row that matches[^.]*every ecosystem")
        hold = verdicts.split("- **hold** —", 1)[1].split("- **hold, pending", 1)[0]
        self.assertRegex(hold, r"several ecosystems[^.]*which one")

    def test_a_hold_says_to_close_the_pr_that_holds_up_its_group(self) -> None:
        """Measured in a throwaway repository, 2026-12-27, over three runs made while the
        group's PR was open. Dependabot files that PR under one ecosystem, and each job
        for that one put its update off to "a separate job", which put it off again. Not
        *every* update, as this said at first: the other ecosystems' came 24 minutes later
        in a second PR, after the watch had ended. Dependabot's tracker has both reported."""
        hold = self.flat(7).split("- **hold** —", 1)[1].split("- **hold, pending", 1)[0]
        self.assertRegex(hold, r"left open[^.]*hold up later updates to its group[^.]*close it")

    def test_the_command_a_hold_gives_takes_one_part_and_keeps_what_landed_since(self) -> None:
        """Run as written, where the base has moved. Its first draft was `git checkout
        pr-<N> -- <their files>`, which brings the whole old file back: tried on a real
        PR, it took out a CI step `main` had gained since the bot branched."""
        given = re.findall(r"`(git [^`]*<their files>[^`]*)`", dict(self.phases)[7])
        self.assertEqual(len(given), 1, given)
        command = given[0].replace("<N>", "7").replace("<their files>", "ci.yml")
        steps = ["uses: a@1", "with: x", "with: y", "with: z", "with: q", "run: one"]
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            workflow, lock = repo / "ci.yml", repo / "uv.lock"

            def commit(message: str, uses: str, pin: str, *more: str) -> str:
                workflow.write_text("\n".join([uses, *steps[1:], *more]) + "\n", encoding="utf-8")
                lock.write_text(f"{pin}\n", encoding="utf-8")
                _git(repo, "add", "-A")
                _git(repo, "commit", "-qm", message)
                return subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=repo, capture_output=True, text=True, check=True,
                ).stdout.strip()  # fmt: skip

            _git(repo, "init", "-q", "-b", "main")
            base = commit("base", "uses: a@1", "ruff 1")
            _git(repo, "checkout", "-q", "-b", "pr-7")
            commit("the bump", "uses: a@2", "ruff 2")
            _git(repo, "checkout", "-q", "main")
            commit("landed since", "uses: a@1", "ruff 1", "run: two")
            _git(repo, "checkout", "-q", "-b", "by-hand")
            done = subprocess.run(
                ["bash", "-o", "pipefail", "-c", command],
                cwd=repo, env={**os.environ, "BASE_SHA": base},
                capture_output=True, text=True, check=False,
            )  # fmt: skip
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(
                workflow.read_text(encoding="utf-8").splitlines(),
                ["uses: a@2", *steps[1:], "run: two"],
            )
            self.assertEqual(lock.read_text(encoding="utf-8"), "ruff 1\n", "the held part stays")

    def test_the_report_has_a_row_for_each_ones_method(self) -> None:
        template = (PLUGIN / "references/report-template.md").read_text(encoding="utf-8")
        said = re.search(r"[^.]*several ecosystems[^.]*\.", " ".join(template.split()))
        self.assertIsNotNone(said, "the template is written for one ecosystem")
        sentence = said.group(0) if said else ""
        self.assertIn("a row for each", sentence)
        for row in ("Provenance", "Vulnerabilities", "Behavior change", "Local reproduction"):
            self.assertIn(row, sentence)
