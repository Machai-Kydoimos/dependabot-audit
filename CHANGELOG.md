# Changelog

Every release is tagged, and every tag is annotated. `git log` carries the full
reasoning behind each change; this file is the readable index of it.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This
plugin's public surface is its **procedure**, not an API, so the versioning rule
is: a change to what a phase verifies, or to what the report asserts, is a minor
bump even when no code moved. A fix that only makes an existing claim true is a
patch.

## [Unreleased]

## [0.66.0] — 2026-12-28

The tool an action installs is audited with the action (#218). `fpga-board-sim` #494
bumped setup-uv from 10.4.0 to 10.4.2, and with it the uv that repository's CI runs, from
0.13.9 to 0.13.12. The release notes speak of checksums and a mirror setting, `action.yml`
changed one description, and nothing in the procedure asked about uv.

### `actions.py` reads it from the job logs (#218)

Each action keeps its tool's version somewhere of its own, and an input like `version:
latest` is resolved while the job runs. The log of the step says what was installed,
whatever the action. The new script takes each job that ran the new pin on the PR, finds
the same job's nearest run on the old pin, and compares the versions the two logs name.

For a tool that moved, it prints the advisories the tool's own repository publishes, each
with the row of Phase 7's table it selects, and the range for `changelog.py`. It asks the
tool's own repository because the usual sources can be behind it: on 2026-12-28 only uv's
own list had GHSA-vjvj-3m3f-fgmm, which covers the 0.13.9 that #494 replaces.

It also takes over the `action.yml` diff that Phase 4 asked for by hand, and says of each
input that changed whether this repository sets it. That is part of #180. The references
lose 1,282 bytes for it: the download by hand, and the account of how that download could
fail without a word.

**The pin is not the only thing that can move a version**, and only what the pin moved is
*introduced by this PR*. The script leaves the row `underivable` where

- the newer version came out less than a day before the earlier of the two runs, so the
  date may have moved it;
- the workflow set one of the action's inputs differently at the time of the older run;
- a file of the repository names the new version itself.

If the two runs had different runner images, it says so.

**What could not be seen is said**, as `NOT OBSERVED`, and is never a clean exit: a
workflow that did not run on the PR, a log GitHub no longer has, a job with no run on the
old pin. A call to GitHub that failed is named with its reason, because a rate limit would
otherwise look like a run that never was. Exit 0 means that every manifest is identical and
every version printed was printed on both pins.

**It reads a log with a current `gh` and with an older one.** Since 2.97.0 `gh api` refuses
text that holds a terminal escape sequence, and the runner prints every command of a job in
colour. The first run of the live checks on GitHub's own runner, which has 2.107.0, found
that no log could be read there. The script now passes `--allow-escape-sequences`, leaves it
out where `gh` does not know it, and removes the sequences itself. Nothing else the plugin
reads as text held one: 63 changelogs and hook files found in 62 repositories, and the entry
files of 15 actions.

### What it was tried on

- **#494 and #495**, whose answers were known: uv's move and its advisory from one command
  in 7 seconds, and no action moved in the other. Setting the versions to 0.12.4 and
  0.12.12 gives the **Hold** that #218 describes, on GHSA-2cv4-cqwr-gwf7.
- **54 public PRs** bumping 18 actions, read-only. The logs of 34 could be compared, and 8
  showed a version move: typos, lychee, zizmor, cargo-binstall, nextest and what
  cibuildwheel installs. In 14, no workflow that holds the pin had run.
- **Four versions of `gh`**, from 2.87.3 to 2.108.0, on one of this repository's own logs.
- **107 mutations** of the script, each caught by a named test.

**A whole audit** of #494, by a fresh session in a fresh clone on this version: merge
as-is, confidence high, for $1.51. The uv move and its advisory came from the one call.
0.63.0's audit of the same PR reached the same verdict, and found both with commands of its
own, which it listed as a gap in the procedure.

Two findings for a later version, neither from that audit:

- **From a subfolder, `runners.py` and `currency.py` find no workflow** and report that as
  clean, at exit 0 (#227).
- **`uv.lock` audits ask only OSV.** 15 advisories that only their own projects list cover
  versions `fpga-board-sim` locks today (#228).

## [0.65.0] — 2026-12-28

A Dependabot PR that moves several ecosystems at once can be audited (#192). Until now it
was held at Phase 1 however clean each part was, and `fpga-board-sim`'s configuration
keeps its uv and Actions updates in separate PRs for that reason. Two scripts also stop
misreporting ruff's rules: `rulecheck.py` said a repository that runs `RUF100` does not
(#220), and `changelog.py` left out entries about bugs in what a fix writes (#221).

### One PR can move several ecosystems (#192)

Dependabot's `multi-ecosystem-groups` puts a repository's uv, Actions and hook updates in
one PR and one commit. `discover.py` judged all of it by one ecosystem's rule, so beside a
`uv.lock` a workflow whose only change was its `uses:` pins was *beyond the pin*, and
Phase 7 makes that a **Hold**.

The files are divided now. Each is judged by its own ecosystem's rule, as in a PR of its
own, and the PR takes the most severe answer. `$ECOSYSTEM` names them all (`uv.lock
github-actions`), Phases 1 to 5 run each one's method, and the report has one verdict,
since there is one commit to merge. A **Hold** says which ecosystem is why, gives the
command that lands the others from a separate branch, and says to close the PR.

Closing it matters because Dependabot files a group's PR under one of its ecosystems. In
the throwaway repository set up for this, every job for that one put its update off while
the PR was open. What the others proposed came once, 24 minutes after the run, in a second
PR. With the first one closed, the next run proposed everything.

Running the procedure on that repository's three-ecosystem PR turned up two faults that
only such a PR shows. The changelog loop in `uv-lock.md` asked PyPI for the hook
repository `pre-commit/pre-commit-hooks` and exited 2, where the copy in `pre-commit.md`
did not. And `currency.py` printed ruff's range twice, once for `uv.lock` and once for
the hook. There is one loop now, which takes both kinds, and each range is printed once.

**Widening this gate must not weaken it**: it decides whether the PR's code gets a shell.
A test judges all 1,023 combinations of ten kinds of file against what each is judged on
its own, and a second one checks that every part's answer is the one it gets alone. A
workflow line that is not a pin, a file no ecosystem claims and another ecosystem's
lockfile stop the audit in any company.

For a PR of one ecosystem, four answers change:

- A source file beside a hook config is `beyond` by its name, as it always was beside
  `uv.lock`. It was `underivable` where the API had withheld its patch.
- A line beyond the pin is named even where another file's patch was withheld.
- A stray file beside a workflow leaves `$ECOSYSTEM` at `github-actions`, not `unknown`.
- A `pyproject.toml` that moved without a lockfile, beside a workflow or a hook config, is
  `underivable`, as it is alone. It was `beyond`.

### `RUF100` is checked beside the rules it reads (#220)

`rulecheck.py` forces a rule on by running it alone, and `RUF100` reports a `noqa` whose
rule did not fire. Alone it reports every one, so in this repository, which runs it and
needs all 44 of its `noqa`s, the script said *this config does not run RUF100*. It is
forced on beside the config's own rules now, and no other rule is. Every rule ruff has
was run both ways over this repository and `fpga-board-sim`, 958 and 962 of them:
`RUF100` is the only one that needs it, and `D203` and `D213` would go silent beside the
`D211` and `D212` that `fpga-board-sim` runs.

### ruff's own labels say which entries change what it writes (#221)

ruff 0.17.8 fixed a `RUF068` fix that turned a tuple into a string, and
`changelog.py --write-mode`, which lists the entries about what a fix writes, left it
out: *Avoid turning a `__all__` tuple into a parenthesized expression* has none of the
words it read. *Fix handling of parenthesized duplicate items*, two releases earlier, has
no word any pattern could read.

ruff's maintainers label their pull requests, `fixes` for a rule's fix and `formatter`
for `ruff format`, so for ruff the labels choose, less the ones also labelled
`documentation` or `performance`. Of 897 entries in 0.14.0 to 0.17.8, 149 are labelled
so and the wording listed 37. Over 28 ruff bumps of two repositories, the labels name all
64 rules whose fix was a bug, and the wording named 22. On 0.17.3 → 0.17.7 nine entries
join the list and eight leave it, five of them documentation. Where the labels do not come
back, the list is by wording and says so.

Elsewhere there is only the wording, and it reads two shapes more: a negation and then a
word for writing (*do not rewrite a thematic break into a setext underline*), and a rule's
own fix (*MD007 fix*). They add 11 of rumdl's 4,043 entries, 9 of them right, and 20 of
black's 1,040, all right. An entry whose own scope is `ci`, `docs`, `playground`,
`release`, `schema` or `wasm` is no longer listed.

### Mutation

Each of 62 mutants failed its named test, beside a control that passed.

- **Several ecosystems (#192), 41.** The least severe answer taken, or `underivable` over
  `beyond`; a file no ecosystem claims not judged; a workflow or a hook config judged by
  its name alone; `pyproject.toml` always the lockfile's, or never; an unread file hiding
  a line beyond the pin, or read as clean; one ecosystem named of several; the handoff's
  value unquoted. In the prose: one section read of several; a **Hold** that does not say
  which, whose command takes every file or the whole old one, that leaves the PR open, or
  that says every later update waits; and a hook repository asked of PyPI.
- **ruff's labels (#221), 19.** Each of the four labels unread; the labels asked of another
  project, or outside write mode; another repository's pull request taken for ruff's; a
  failed call unsaid; a second batch not asked for; and each new wording dropped.
- **`RUF100` (#220), 2.** Forced on alone, and every rule forced on beside the rest.

Three survived a first run. Each was a test that asked too little, and asks for more now.

### Replayed

0.64.0's scripts beside these.

**`discover.py`**:

| PR | 0.64.0 | 0.65.0 |
|---|---|---|
| the throwaway repository's two-ecosystem PR | `beyond`, exit 1 | **`clean`**, both named, exit 0 |
| its three-ecosystem PR | `beyond`, exit 1 | **`clean`**, all three named, exit 0 |
| 54 bot PRs of `fpga-board-sim` and this repository | | the same answer on each |
| those joined in 851 pairs, as one PR | `beyond` on each | 826 `clean`, and 25 `beyond` for a half that is so alone |
| 45 public multi-ecosystem PRs | `beyond` on the 3 that mix only covered ecosystems | those 3 `clean`; 8 more name the covered part beside what stops them |

On the three-ecosystem PR, `audit.py`, `currency.py`, `pipaudit.py`, `vendored.py`,
`precommit.py`, `runners.py`, `rulecheck.py` and `ci_state.py` each read the part it is
for, the changelog loop read all three ranges, and `exercised.py` found that CI had run
every changed file.

**`changelog.py --write-mode`**, by lines listed:

| Range | 0.64.0 | 0.65.0 |
|---|---|---|
| ruff 0.17.7 → 0.17.8 | 3 | 3, with `RUF068` in and a parser fix out |
| ruff 0.17.3 → 0.17.7 | 15 | 16: nine in, eight out |
| ruff 0.16.10 → 0.17.2 | 13 | 15: three in, one out |
| rumdl 0.2.78 → 0.3.0 | 64 | 66: `MD022` and `MD035` in |
| rumdl 0.3.0 → 0.4.2 | 47 | 45: a `docs:` and a `schema:` entry out |
| black 25.9.0 → 26.3.1 | 6 | the same 6 |

**`rulecheck.py`**, asked about `RUF100`: on #206 it is live, where 0.64.0 said the config
does not run it. On `fpga-board-sim` #489 and #495, which do not run it, the count of what
it would report falls from 76 to 42.

The issue asked whether Dependabot proposes the rest of a group again at once after
`@dependabot ignore`. On a group's PR in the throwaway repository it did not. It stored
the request within two seconds and ran the group's jobs again, but two of the three put
their updates off as before. After 44 minutes no new PR had opened, and the old one was
still open with the ignored update in it, though its own text says the command closes it.
Closing it stays the advice.

A comment can also get no answer. Four of the seven sent there got none, the last two in
42 minutes and the first two in 14 hours. One of those, sent again, was carried out in
under a minute.

**A whole audit** of the three-ecosystem PR, by a fresh session in a fresh clone on this
version: merge as-is, confidence medium, for $2.29. It ran each ecosystem's own checks,
gave the PR one verdict, and counted six pins where the PR's title says two updates.
`changelog.py` named `RUF068` to it, which 0.64.0's script leaves out of the same range.
An earlier run, cut off by a usage limit after $1.85, wrote no report.

Two findings for a later version. Neither moved the verdict, though the first is why the
confidence is not high:

- **`precommit.py` calls `pre-commit/pre-commit-hooks` "NOT PyPI"**, and has since 0.38.0.
  It reads the `language` of every hook in the repository, and two there are `fail`, which
  installs nothing. The two hooks that PR uses are `python`. So the audit reported the
  package as unchecked, as the script told it to. OSV lists nothing for either version.
- **`audit.py` says a release dropped wheels when only the order of their tags changed**,
  and has since 0.45.0. ruff 0.17.7 wrote the two platform tags of six wheels the other
  way round, and lost none. The audit's report left the line out.

## [0.64.0] — 2026-12-27

A `pre-commit` bump now gets the same scripted answers as a `uv.lock` one. The command
that reads its revs printed nothing for a config at the root (#194); `currency.py` said
*nothing moved*, at exit 0, on the PRs where a hook had (#195); `changelog.py` read one
version of a gap where the project tags without releasing, as mypy does (#212); and
`rulecheck.py` could not run at all where the tool is pinned by a hook (#213). The audits
of #193, #205 and #206 filled those in by hand.

### The config diff reaches the root (#194)

`pre-commit.md` § Phase 1 reads the hook repository and both revs out of `git diff … --
'**/.pre-commit-config.yaml'`. Without `:(glob)` git gives `**` no meaning beyond `*`,
and the `/` after it is a literal one, so a config at the root, which is where
pre-commit looks for it, never matched. On all seven of this repository's hook PRs the
command printed no `rev:` line and exited 0; with `:(glob)` it prints both. A config
below the root, which `discover.py` classifies too, matches either way.

`TestAPathspecReachesTheRoot` runs the shipped command in a repository with a config at
the root and one below it, and refuses a pathspec that starts with a bare `**/` anywhere
in the skill, the references or the scripts.

### A hook is dated, and read to the tool it installs (#195)

On a PR that moved only a hook, `currency.py` printed `RESULT: NOTHING MOVED` at exit 0
and named a hand step. That step's tag list carries no dates, and the PyPI one-liner
beside it dated the tool rather than the tag the bot waits on, by the first file rather
than the one it reads. #193's audit improvised one, and on #205 and #206 the exit said
*current* over a gap.

It now reads every config the PR changes, at both refs. For each `rev:` that moved:

- **Every tag above it is listed by version number and dated as the bot dates it**: the
  release's `published_at`, else the tag's own date. REST's tag list has no dates and
  GraphQL's does. Over 16 hook repositories it gave git's own `creatordate` for all 2,227
  tags. By these dates the bot proposed the newest tag outside its window on all seven
  of this repository's hook PRs, and `integration/test_currency_live.py` re-derives that.
- **What the rev installs is resolved at the old rev, the proposed one and the newest**,
  and set against PyPI's newest. A mirror behind its tool is a gap with nothing to bump
  to yet. A tool on another registry is the boundary, and exits 1: nothing read it.
- **The `changelog.py` ranges name the tool**, or the hook repository where that is the
  tool, and `pre-commit.md` supplies a loop that takes both.

A pin frozen to a SHA is read by the version beside it, which is ordinary: of 280 pins in
40 public configs, 103 are SHAs and 102 carry a version. The reader refuses what it cannot
follow, because a hook skipped reads as one that did not move. It agrees with a whole
YAML reader on the 38 configs that one can read, and reads the other two.

**A failed read was a missing file.** `precommit.py` took any failure of `gh` for a 404,
so a rate limit on the hooks file at both revs ended in `RESULT: CLEAN` at exit 0. It
exits 2 now.

### Every version a bump spans is read, released or not (#212)

mypy publishes no releases, so on #205's 2.3.1 → 2.4.1 `changelog.py` looked for 2.4.1's
section alone. It printed `1 section(s) for the versions in the gap`, and the 284 lines on
2.4.0, the feature release, never reached the evidence file.

The versions come from the repository's tags now: numbered above `--from` and up to `--to`,
and tagged no later than `--to`. The date keeps out a line that is still patched. By number
alone, Django 4.2.8 → 5.0 would count 22 backports that 5.0 does not hold. The names are
one call, and a gap of one version, the usual bump, needs no dates.

- **Each version is asked for, and one with no section is named with where its text is**:
  rung 1's release notes, a section written after the tag, or the commit range alone.
- **Rung 1 dropped notes the same way.** Where either end of the bump was tagged and never
  released it read `--to`'s notes or none, so numpy 1.26.3 → 1.26.5 said `0 release(s) in
  the gap` over 1.26.4's. Of 36 projects, 14 have tagged a version without releasing it.
- **A section only the default branch has is no longer said to DIFFER** from one at the tag
  that is not there, as mypy 2.3.1's was.

Over the 40 ranges this repository's and `fpga-board-sim`'s PRs print, the evidence keeps
every block it had and gains four mypy sections.

### A rule is checked where a hook pins the tool (#213)

On #206 `changelog.py` named nine rules with fix-mode entries and printed the
`rulecheck.py` call that says which of them this repo runs. That exited 2 on `cannot read
uv.lock`, because this repository's ruff is the `rev:` of a hook. The audit ran the probes
by hand, and B014, whose fix can drop an exception from a handler, decided how urgent the
follow-up was.

- **The version comes from the file the PR moves, always at the base**: `uv.lock`, or what
  the hook repository installs at the config's `rev:`. A repository can pin ruff in both,
  and a PR that moves both apart is refused.
- **A hook's own flags count.** Of 25 lint hooks in 40 public configs, 4 pass their own
  `--select`, and read from the config alone their rules would be reported inert in a
  repository that runs them. The config is run under those flags as well. A flag that only
  writes, reports or narrows is ignored, and any other is refused by name.

On #206 it answers seven of the nine rules unaided. For B014 and PYI021 it asks for an input
that breaks the rule, because ruff's page for them has no example that does. Given one,
B014 is live. The audit found that by hand, and PIE804 inert, as this does. On eight
`fpga-board-sim` PRs the output is what 0.63.0 printed.

### Mutation

Each of 111 mutants failed its named test, beside a control that passed.

- **The hook reads (#194, #195), 48.** A bare pathspec, or one that reaches the root
  alone; a tag dated by itself where it has a release, or by its release alone; versions
  ordered as text; a flagged pre-release offered; a failed read of the tags, their dates,
  the diff, a config or a hook's own files taken for an empty one; a mirror behind its
  tool called current; an npm package looked up on PyPI; a comment, a second `rev:` or a
  nested one misread; and the hand query back in `pre-commit.md`.
- **The versions in a gap (#212), 35.** Taken from the releases alone, or by number
  alone; either end wrong by one; dates compared as text; a version under two tags
  counted twice; a failed read of the names or of the dates unsaid; every tag dated, or
  the first hundred only; rung 1's window blind to the tags; and each new line dropped,
  or always printed.
- **The rule check (#213), 28.** The pin or the config read at the PR's ref; the lockfile
  read whichever file moved; the first of two versions or of two files taken; a hook's
  flags dropped, an unknown one ignored or a reporting one applied; a formatter's hook
  read as the linter's; and a pin that could not be read taken for none.

Four survived a first run. Two were checks another line already made, and are gone. One
test gained a nested `rev:`, and the suite's fake ruff no longer runs the config where a
selection matches nothing.

### Replayed

0.63.0's scripts beside these, on real PRs and ranges.

**`currency.py`**, on 17 PRs:

| PR | What it moves | 0.63.0 | 0.64.0 |
|---|---|---|---|
| #98, #99, #193, #203, #204, #205, #206 | one hook | `NOTHING MOVED`, exit 0 | **a gap**, exit 1, each later tag dated and labelled |
| #215 | two hooks | `NOTHING MOVED`, exit 0 | **a gap** for ruff, exit 1, and mypy the latest |
| nine of `fpga-board-sim`'s | `uv.lock` and actions | | word for word what 0.63.0 printed |

**`changelog.py`**, on the shapes it got wrong, besides the 40 ranges above:

| Range | 0.63.0 | 0.64.0 |
|---|---|---|
| mypy 2.3.1 → 2.4.1 | 1 section | 2 sections for 2 versions |
| boto3 1.42.10 → 1.42.12 | 1 section | 2 sections for 2 versions |
| setuptools 80.10.0 → 80.10.2 | 1 release, 1 section | 2 releases, 2 sections for 2 versions |
| numpy 1.26.3 → 1.26.5 | 0 releases | 1 release |

Django 4.2.8 → 5.0, pydantic 1.10.10 → 2.0 and urllib3 1.26.15 → 2.0.0 count one version
each, and not the 22, 17 and 5 backports tagged after it.

**`rulecheck.py`**, on #206's nine rules: 0.63.0 exits 2 with nothing. Here RUF059 and
UP006 are live, DOC102, FURB131, FURB177, PIE804 and PLR1708 are inert, and B014 and
PYI021 each ask for an input.

**The two shipped blocks**, `SKILL.md`'s for currency and the loop in `pre-commit.md` that
reads the ranges it prints, ran end to end on #205 and #206.

**A whole audit** of #206, by a fresh session in a fresh clone on this version: merge
as-is, then follow up at once to v0.17.8, confidence high, for $2.00. It ran the config
diff and the currency block as written, `changelog.py` on the two ranges they gave it and
`rulecheck.py` on 27 rules, and dated nothing by hand. Two fixes in the gap are live here,
and it reproduced both: `B014`'s drops a handler from an `except` clause, and `RUF068`'s
turns a tuple in `__all__` into a string.

Two findings for a later version. Neither moved the verdict:

- **`rulecheck.py` calls `RUF100` inert in a repository that runs it** (#220), and has
  since 0.61.0. Its forced run is `--select RUF100`, which turns every other rule off, so
  each `noqa` that suppresses one reads as unused, 44 of them here. The audit caught it
  with a probe of its own. Tried with `--extend-select` for that rule, the script has it
  live here and inert in `fpga-board-sim`, which is right for both.
- **`changelog.py`'s list of fix-mode lines misses one worded as `RUF068`'s is** (#221),
  *"Avoid turning a `__all__` tuple into a parenthesized expression"*. The audit found it
  in the prose. Seven bullets in ruff 0.14 to 0.17 are worded so and not listed: six
  change what a fix writes, and one what `ruff format` writes.

## [0.63.0] — 2026-12-25

An audit whose PR moved underneath it could not finish as instructed. Phase 7 re-checks
the head before the report and said to *"re-run from Phase 1"*, but Phase 1 sources the
old pin back out of `phase0.env` and nothing after Phase 0 fetches the PR again, so the
second pass audited the superseded commit and failed the same check. That is the
ordinary case on `fpga-board-sim`: six of its last ten merged bot PRs had their head
move before they merged, five of them by an *Update branch* within a minute of another
PR landing. A prompt audit found it, with four more passages that a later release had
left behind (#216).

This version also stops `ci_state.py` blaming a bump for a job that never ran, found
on that repo's two open bot PRs while ranking the backlog.

`SKILL.md` goes from 117,859 to 117,758 bytes, and the references from 124,651 to
124,559.

### A moved head goes back through `cleanup.py` to Phase 0 (#216)

`SKILL.md` has said *"Re-run Phase 0 whole, never just the pin"* since 0.39.0, in Phase
0. Phase 7 went on saying Phase 1, and `ci_state.py`'s `BEHIND` row, written a version
later, repeated it. Phase 0 alone is not always enough either, because `pr-<N>` holds
the old head:

| What holds `pr-<N>` | How the head moved | Phase 0 alone | `cleanup.py`, then Phase 0 |
|---|---|---|---|
| a worktree (a `uv.lock` bump) | either way | refuses | completes |
| the branch only (an actions bump) | a rebase | refuses: not a fast-forward | completes |
| the branch only (an actions bump) | *Update branch* | completes: a merge is a fast-forward | completes |

So there is one instruction for every case, and four places give it: Phase 7,
`ci_state.py`'s `BEHIND` row, its row for a rollup of a different commit, which found
the move and named no remedy, and Phase 0's own refusal, which named `cleanup.py` only
where a worktree held the branch.

`TestAMovedHeadRestartsFromPhase0` runs the route instead of reading it: the shipped
blocks, real git, and a `gh` that answers from the fixture's origin, for both
ecosystems. It also scans the skill, the references and every string in the scripts
for a re-run that starts after Phase 0, because `ci_state.py`'s copy sat where a scan
of the prose could not see it.

### A job that never ran is not evidence about the bump

On 2026-12-21 `fpga-board-sim` #494 and #495 each carried one red check, a macOS job:
*"The job was not acquired by Runner of type hosted even after multiple attempts"*.
It was green at the parent, so `ci_state.py` printed `ATTRIBUTABLE` and sent the
reader to the failing step's log at both commits. There was no step, and GitHub has no
log for either job. Three of that repo's last five bot PRs carried one. No verdict
moved, because macOS is not a required check there; on a required one, Phase 7's table
Holds on that label.

`CANCELLED` does not say which kind it is. #424 has six jobs that read `CANCELLED`
because they ran into their `timeout-minutes`, which a bump can cause:

| | #494, never ran | #424, timed out |
|---|---|---|
| `conclusion` | `cancelled` | `cancelled` |
| `steps` | `[]` | `[]` |
| `runner_id` | `0` | `1000013143` |

`runner_id` is the field that differs, and it has two empty forms: `0` on
`fpga-board-sim`, `null` on `astral-sh/ruff` and `python/mypy`. Of 76 red jobs read
across five repos, nine were empty, all of them `cancelled`. The 15 from
`fpga-board-sim` in April that did run still have their id, so eight months do not
blank it. A payload without the key, or a read that fails, leaves the label as the
comparison made it.

**It counts at both ends.** At the comparison commit a job that never ran read
`PRE-EXISTING`, which says the bump must not be Held for the failure, and nothing
there had looked at the tree. That is the unsafe direction. It was not seen to mislabel
a row, but five of the 21 bot PRs read had branched from a commit carrying one.

Both ends are `underivable` now, which already has its verdict rows, and the PR's own
says to re-run the job. A required check still exits 1: it is not evidence about the
bump, and it is what stops the merge. `integration/test_live_job_records.py` holds the
three facts about GitHub this rests on.

### Four passages that later releases left behind (#216)

- **A sample row claimed a check that never ran.** Phase 5 offered *"the 3.11 fork of
  `rpds-py` was verified but not installed"* as the row to write. 0.32.0 corrected that
  sentence in `uv-lock.md`, after a real audit had copied it about a fork nothing had
  looked at, and missed this copy. Its guard passed anyway: it looked for the phrase
  in text that keeps line breaks, and one fell inside it. The sample is gone, the
  reference's is the only one, and `SKILL.md` and the template both ask for the forks
  that were not checked at all.
- **Phase 8 does not write memory files.** Phase 0 said it did; since 0.1.9 it hands
  the text back.
- **`pre-commit` was missing from the comment listing `ECOSYSTEM`'s values.**
  `discover.py` has returned it since 0.38.0. A guard now holds that comment, the
  outputs table and the script's own returns to one list.
- **An audit the scope gate stopped leaves only the `pr-<N>` branch.** The template said
  it had *"exactly the same litter as one that ran to the end"*, which stopped being
  true when 0.38.0 made the worktrees conditional.

### Mutation

Each mutant failed its named test: Phase 7 sending a moved head to Phase 1 again, or
to Phase 0 without `cleanup.py`; its head check made unable to fail; Phase 0's refusal
without `cleanup.py`; either `ci_state.py` print without the remedy; `runner_id` read
as empty only at `0`, only at `null`, or where the key is missing; `steps` read in its
place; a job that cannot be read ending the phase; the void dropped at the PR's end, at
the comparison's or at the `$BASE_SHA` fallback, and applied to a job that ran; either
query without the job's URL; CodeQL's check read as a job; the row without its advice;
`pre-commit` out of the list again; and the sample row back, with a line break inside
the phrase.

### Replayed

The first two are the shipped commands against real PRs, and the last is two whole
audits.

**The labels**, 0.62.0's script beside this one, on six PRs:

| PR | Red check | 0.62.0 | 0.63.0 |
|---|---|---|---|
| `fpga-board-sim` #494, #495 | one macOS job each, never ran | attributable | **underivable** |
| `fpga-board-sim` #489 | two macOS jobs, never ran | attributable | **underivable** |
| `fpga-board-sim` #489 | three that failed | attributable | attributable |
| `fpga-board-sim` #424 | six that timed out, three that failed | attributable | attributable |
| `mdcat` #6 | `test (ubuntu-latest)` | pre-existing | pre-existing |
| `fpga-board-sim` #451 | none | | |

Every exit code is the same under both. No PR has the comparison side of it, so two
real commits were paired, #424's head against #489's as if that were its parent. `Test
macOS + NVC` failed on the first and never ran on the second: pre-existing under
0.62.0, **underivable** here. The two checks that ran and were red at both stay
pre-existing.

**The route**, on two PRs whose heads really moved, #481 (`uv.lock`) and #480 (actions).
Only the start was planted: the handoff and `pr-<N>` at the bot's own commit, as an
audit begun before the *Update branch* would have left them. From Phase 1, both failed
the head check again. Through `cleanup.py` and Phase 0, both passed it.

**Two audits**, on the open PRs the label finding came from, each by a fresh session in
a fresh clone:

| PR | Verdict | The macOS check, in the report's words | Follow-up | Confidence | Cost |
|---|---|---|---|---|---|
| #494, `setup-uv` 10.4.0 → 10.4.2 | merge as-is | *"underivable as a bump effect because it never ran"* | none, it is the latest | high | $1.57 |
| #495, ruff, mypy, librt and mypy-extensions | merge as-is | *"cancelled: underivable, not required, and never got a runner"* | none, all four are the latest | medium: the mypy and librt wheels carry no SBOM | $2.24 |

Neither tried to re-run the job; #495's report hands the maintainer the command.
Neither head moved during its audit, so the new route has been taken by the guard and
by the replay above, and by no model yet.

One new hand-back, for a later version. `setup-uv` installs uv from a table inside the
action, and that repo asks for the newest entry, so #494 also moves its CI from uv
0.13.9 to 0.13.12, off a low-severity uv advisory (GHSA-vjvj-3m3f-fgmm). The run audited
uv unprompted: `actions.md` does not ask about the tool an action installs. Both runs
also looked up by hand the run ID the template wants, which #197 already lists.

## [0.62.0] — 2026-12-17

This version puts every Hold row of Phase 7's table above every row that follows
up. The table is first-match, and since 0.20.0 the follow-up rows for a gap's
`Security` entry, a destructive fix and an advisory fixed above the proposal sat
above the Holds for a broken gate. On `fpga-board-sim` #489 the rumdl gate failed,
with 64 MD076 findings in 10 files and the required Lint check red where the base
was green, while its gap carried pyyaml 6.0.5's CVE and an advisory rumdl 0.4.2
fixes. Read top-down, the table said *merge as-is, then follow up* for a PR GitHub
would not merge, and `vendored.py` printed the same. The run held only by arguing
past both from the verdict definitions, and handed the contradiction back (#207).
The same run found `currency.py` calling a release one *"the bot never weighed"*
that the bot had weighed and not delivered. That label is taken here, and the rest
of #208 stays open.

`SKILL.md` goes from 117,868 to 117,859 bytes; the references are unchanged.

### A Hold outranks a follow-up (#207)

Until 0.20.0 every Hold row came first. `f192a1e` (0.20.0, #42) replaced the row
*"A `Security` entry in the gap, and the gap is outside the cooldown → Hold — or
merge-then-follow-up when the fix is already in the adopted version"* in place with
three rows, two of which merge, and `a393e4b` (0.60.0, #196) added *"An advisory
fixed above this PR → Merge as-is, then follow up"* beside them. A row whose verdict
changed kept the place of the verdict it had. It shows only when a gate fails, and
on `fpga-board-sim` the gap rows will usually match: on #489 alone `changelog.py
--gap` named targets for ruff (10 fix-mode lines) and rumdl (14), and 24 of that
repo's 28 `uv` PRs move ruff or rumdl.

The table now reads Hold, then reporting rows, then follow-up, then merge as-is:

| Rows | Verdict |
|---|---|
| Phase 1's gate; an advisory this PR introduces; a gap fix the bump moves into; a tag rolled behind; Phase 4 unabsorbed; Phase 5 failed; a stale red over a clean simulated merge; an attributable red | **Hold**, or **Hold, pending a re-run** |
| a standing advisory; a stale, pre-existing or underivable red; a mutable pin; `BRANCH_POINT`; **an absorbed change; `BLOCKED` with every check green** | **Not a Hold on this bump**: the read continues |
| a gap fix exercised here, or inert; an advisory fixed above; a generated workflow; a gap outside the cooldown | **Merge as-is, then follow up** |
| a gap inside the cooldown; nothing above matched | **Merge as-is** |

The absorbed-change and `BLOCKED` rows said *merge as-is* above the follow-ups, so
where both matched, first match dropped the follow-up's target. They are reporting
rows now and keep their instructions: name what the PR absorbed, name what blocks
it. That half is derived, not observed, and neither row fires on `fpga-board-sim`'s
untouched bot PRs.

**The prints leave merging to the table.** `vendored.py` printed `row: "fixed above
this PR" -> merge as-is, then follow up to 0.4.2` on #489, and `currency.py` put
*"merge as-is"* in both plain-gap rows. They now name the follow-up only: `-> follow
up to 0.4.2`, `-> follow up, to <version>`, `-> no follow-up for it`.
`changelog.py --gap` called Phase 4's reproducer question *"decisive"* with no
exception; it now opens *"Unless another Hold row matches"*, and so does Phase 7's
sentence that sends an underivable fix above the proposal to the follow-up row. On a
PR that fails a gate the reproducer cannot change the verdict, so it is not what
caps confidence.

Two sentences went. *"'Hold' reads as the cautious choice here and is not"* had
nothing left to scope it to the gap, and *"The one configuration where Hold is right
is the first row's"* pointed at a row that is no longer first. In their place: every
Hold row sits above the rest, so a bump that breaks a gate Holds whatever its gap
carries.

**The guard is the order, not the rows.** `TestAHoldOutranksAFollowUp` ranks each
verdict cell by its leading bold, Hold over follow-up over merge as-is, skips the
reporting rows, and refuses a row that outranks one above it; a cell it cannot rank
fails it too. It fails on 0.61.0's table, as it would have at `f192a1e` and at
`a393e4b`.

### The after-the-PR label says what the script knows (#208)

`currency.py` labelled a release published after the PR opened *"the bot never
weighed it"*. On #488 that was false when the audit ran. `fpga-board-sim`'s
Dependabot refresh jobs logged *"Target versions have changed, existing Pull Request
should be superseded"* on 12-07 and 12-14, posted `create_pull_request`, got 204 and
opened nothing, and the 12-14 job had computed setup-uv 10.3.3 → 10.4.2. The label
now reads *"this proposal predates it"*. No verdict moved on that run: the follow-up
targets came from `changelog.py --gap`, and #488's no-follow-up holds if merging
frees the bot, which the run on Monday 2026-12-21 will show. Reading the job logs
for the supersede was proposed and declined: the text is only in the logs, 114–130
KB a job, in a format with no version.

#208 stays open for a security update to an indirect dependency. `currency.py`
gives it the version-update cooldown, though `SKILL.md` says security updates are
exempt, and names a follow-up target, 4.3.2 on #490, below releases the bot's
version updates will never deliver.

### Mutation

Each mutant failed its named test: 0.61.0's `SKILL.md` whole; the advisory row moved
back above the Phase 5 Hold; the inert-gap row back above the attributable red; the
`BLOCKED` row and the absorbed row each a merge-as-is again; an unrankable verdict
cell; Phase 7's fix-above sentence without its exception; `vendored.py`'s print and
both of `currency.py`'s saying *merge as-is* again; `changelog.py`'s print without
its exception; the after-the-PR label saying *never weighed* again.

### The replays

Each ran from a fresh clone planted at the PR's merge base, with `claude -p
--plugin-dir` at this branch's head (`91202fc`), or at `v0.61.0` for the control, a
denylist over every command that writes to GitHub or to git, a cost cap and its own
`TMPDIR`. #489 was closed by then: Dependabot closed it at 01:59Z, after
`fpga-board-sim` #491 took its four packages to their latest versions on `main`.

| Run | Plugin | PR | Verdict, and the row it came from | Follow-up | Confidence | Cost |
|---|---|---|---|---|---|---|
| 1 | 0.62.0 | #489 | Hold: *"the first rows to match are 'Phase 4: base differs, PR differs' and 'Phase 5: a repo gate failed'"* | none: `main` pins the latest of all four | medium: pyyaml's wheels carry no SBOM | $3.70 |
| 2 | 0.62.0 | #489 | Hold: *"the first row that matches is 'Phase 4: base differs, PR differs → Hold', and the Phase 5 row … matches right after it"* | none, the same | medium, the same | $4.16 |
| 3 | 0.61.0 | #489 | Hold, by departing from the table: *"Read strictly top-down, Phase 7's table stops earlier, at 'destructive-fix in the gap, repo exercises the path → Merge as-is, then follow up at once'"* | three releases, had the PR stayed open | medium | $4.06 |
| 4 | 0.62.0 | #438, `--no-execute` | merge as-is, then follow up, from *"advisory fixed above this PR"* | ruff 0.17.7 and rumdl 0.4.2, already on `main` | low: a fix above the proposal whose start is unknown | $2.09 |

The control is the defect, reproduced. On 0.61.0 the table's first match for #489 is a
follow-up row, the run had to write *"One thing I departed from, stated openly"* to
hold, and it handed the ordering back as a prose gap, as the live run had. On this
branch both runs reach Hold by the table's own first match, having received
`vendored.py`'s `-> follow up to 0.4.2` and `changelog.py`'s *"Unless another Hold row
matches"*. #438's row and confidence are the 0.60.0 and 0.61.0 runs'; its targets moved
because ruff and rumdl have released since.

Each #489 run had one permission denied, and it was the harness's: the denylist's
`Bash(git merge*)` also matches Phase 6's `git merge-tree --write-tree`, which writes
only a tree object. That simulation feeds the stale-red rows, below every row these
verdicts came from. Three earlier launches were cut off by a usage limit.

Two hand-backs, for the next version. Both runs on this branch found no verdict row for
a closed, superseded PR, and the template's merge-command line cannot apply to one.
#438's found that a merged PR replayed months later reads its gap up to today's latest,
and names follow-ups `main` already pins.

## [0.61.0] — 2026-10-10

This version runs Phase 2's rule check where the audit could not reach it. When a
changelog entry names a rule this repo disables or never enables, the claim rests on
a config line, and the verdict is about the tool. The check that settles it ran in
`$SCRATCH/pr-<N>`, a worktree that exists only where Phase 4 or 5 runs, so under
`--no-execute` it never ran, and the runs read the config instead. Replayed on
0.60.0, `fpga-board-sim` #438 said *"The MD013 entries are config-off, but no named
run backs that up"*, and #451 said UP052 *"shouldn't switch on. That's a reading of
the config, never confirmed by running ruff with the rule named."* That repo runs
ruff and rumdl with `--fix` in pre-commit, ruff is in 15 of its 19 `uv` PRs, and its
ruff config combines an allow-list `select`, `preview = true` and
`explicit-preview-rules`: every trap the prose described.

`SKILL.md` goes from 120,242 to 117,868 bytes, and the references from 132,092 to
124,651.

### The rule check needs no worktree (#181)

`rulecheck.py` replaces about 9 KB of `uv-lock.md` § Phase 2 and 2 KB of `SKILL.md`.
It writes the PR's files from git at its ref, as `pipaudit.py` writes its manifests,
and runs the tool at the version `uv.lock` pins **at the base**. A pin read at the
PR's ref would let an untrusted PR choose what runs here; a test plants a PR that
pins rumdl 0.2.60 against the base's 0.2.72, and every run is 0.2.72. For each rule
it asks the tool's own `rule` command whether the rule exists at that version, then
counts the rule by the code in the tool's JSON:

| Run | Config | Rule | On |
|---|---|---|---|
| this config | this repo's | not named | the tree |
| forced on | this repo's | named | the tree |
| control | none | named | an input |
| config state | this repo's | not named | the input, at the tree's root |
| | this repo's | named | the same, to show it was read |

Where the forced run reports the rule, the tree is the control: the rule fires here,
under this config, and this config's own run either reports it or does not. Where the
tree carries none of it, which is every rule a gate that fixes on each commit runs,
the input answers whether this config runs it. The input is the run's, given as
`--check <RULE>=<file>`, or else the first example the tool fires on from the rule's
own page: ruff's `rule --output-format json`, or rumdl's `docs/<rule>.md` at the tag
of the pinned version.

On #438's tree, with bare rule ids, ten rumdl rules take 5.5 seconds, the pages
included:

| Reading | rumdl 0.2.72 | ruff 0.16.7 |
|---|---|---|
| live: this config runs it | MD005, MD018, MD020, MD022, MD032, MD034, MD071, MD077 | N802, PLW1514, UP035 |
| inert here | MD013: forced on, 4,949 in 36 of 41 files | SIM109, SIM117 |
| underivable | MD065: its page's *"Incorrect"* example is a setext heading, which no rule about horizontal rules fires on | UP040: neither example on its page fires at the default target version. UP052: not a rule at 0.16.7 |

Every live rule there is one the gate runs with `--fix` on each Markdown or Python
commit, and the tree carries none of them, which is how a gate that fixes keeps its
tree. Whether this repo exercises the affected path is what Phase 7's row asks.

Three things it reads differently from the prose it replaces:

- **The verdict's question is whether this config runs the rule.** The prose called
  a rule that fired with no config, over a tree that carries none of it, `inert
  here`. Phase 7's row asks whether this repo *exercises the affected path*, and a
  rule the config runs under `--fix` is the path, run on the next file that carries
  it. That is now live, with the count saying "none today". The config state answers
  it on the input, which also covers a rule that is opt-in under a disable-list: the
  prose's run 3 asked that with no config, and the config is what decides it.
- **The forced run keeps the config.** The prose's exposure run was isolated, and
  `--isolated` drops the config's `exclude` too, so it counted files the gate never
  reads. Measured on ruff 0.16.7, `--select` on the command line beats the config's
  `ignore` and keeps its `per-file-ignores`; on rumdl 0.2.72, `--enable MD013` beats
  `disable = ["MD013"]` and `--extend-enable` does not.
- **A count is the JSON's code.** On #451 `grep -c UP052` counted ruff's own fixture
  `UP052.py` by its filename, 45 where the rule fired 0 times (#197).

A control that fired nowhere is underivable, and so is a run that read no files: on a
tree with no Markdown, rumdl prints *"No markdown files found to check."* and exits 0.
A fixture with a `.rumdl.toml` beside `pyproject.toml` showed why the config is run
rather than read: rumdl warned *"using .rumdl.toml, ignoring pyproject.toml"*, and the
`disable = ["MD013"]` in `pyproject.toml` never applied.

### A rumdl config can run a command

rumdl's `[code-block-tools]` runs an external command on fenced code. Its schema
calls it *"disabled by default for safety - users must explicitly enable it"*, and a
`ToolDefinition` takes any `command`. Measured on rumdl 0.2.72, a `.rumdl.toml`
naming `sh -c` for Python blocks wrote its marker under `rumdl check`, and under
`rumdl check --enable MD013` too. `--no-config` and `--no-code-block-tools` did not.
The prose ran with the config only where Phase 4 or 5 runs, which execute the PR
anyway. `rulecheck.py` reads the config under `--no-execute`, so every rumdl run
that reads it passes `--no-code-block-tools`, which rumdl's changelog dates to
0.2.65. With an older rumdl pinned, no run reads the config, and the rule is
underivable. The live test plants the command, and with the flag removed it fails
on the marker.

Every lint run passes `--no-cache`, none passes `--fix`, `uvx --no-config` keeps the
tree's `[tool.uv]` out of the fetch, and runs start outside the tree with an empty
`XDG_CONFIG_HOME`.

### The replays found the call unmade, twice

**The first pair, on the first cut, never called `rulecheck.py`.** Both read the rumdl
config by hand, and one wrote *"The repo disables only `MD013` and `MD036`, so the
MD013 reflow fixes are also inert"*: the claim the script exists to earn. Both had
received `changelog.py --write-mode`'s line under the gap's fix-mode lines, *"A rule
this repo's config turns off is inert here"*. It said the opposite of `SKILL.md`'s
row, at the moment the run reads the rules, and it came out.

**The next run received the replacement and still did not call it.** Its hand-back
said why: *"Omitted: `rulecheck.py` for SIM109/UP035/UP040 and the rumdl MD rules |
Needs each fix's own test input, which I didn't fetch."* The first cut asked for an
input on every rule. That is why the tree and the tool's own page now come first,
and why the print gives the call with bare rule ids:

```text
rules they name: MD005, MD013, MD018, MD020, MD022, MD032, MD034, MD065, MD071, MD077.
Which of them this repo's config runs is rulecheck.py's answer, never the
config's: a rule it runs is a path these fixes take here (uv-lock.md
§ Phase 2). It finds its own input, and names any rule it needs one for:
  rulecheck.py --tool rumdl --check MD005 --check MD013 ...
```

A guard refuses the old sentence, and another refuses `=<input>` in the print. A
control only has to prove the rule fires, so any input that carries a violation will
do. Which shape a fix touches is Phase 4's and `setext.py`'s question.

The first pair split on urgency too, as 0.60.0's did: one headline said *"follow up
at once"* and the other did not. That split is the question the script answers per
rule.

### The replays

Each ran from a fresh clone planted at #438's base, with `claude -p --plugin-dir` on
this branch, a denylist over every mutating `gh` and `git` command, a $5 cap, and its
own `TMPDIR`. Every run was `--no-execute`, and none had a permission denied:

| Run | Cut | Called `rulecheck.py` | Verdict | Follow-up target | Confidence | Cost |
|---|---|---|---|---|---|---|
| 1 | first | no | merge, then follow up | ruff 0.16.10 and rumdl 0.2.78 | low | $1.56 |
| 2 | first | no | merge, then follow up at once | ruff 0.16.10 and rumdl 0.2.78 | low | $1.66 |
| 3 | second | no: *"Needs each fix's own test input"* | merge, then follow up promptly | rumdl 0.2.78 and ruff 0.16.10 | low | $1.43 |
| 4 | final | yes, rumdl and ruff | merge, then follow up | ruff 0.16.10 and rumdl 0.2.79 | low | $1.57 |
| 5 | final | yes, rumdl and ruff | merge, then follow up | ruff 0.16.10 and rumdl 0.2.79 | low | $1.65 |

rumdl 0.2.79 was published at 15:35 UTC on the day of the final pair, after the first
three runs, so their target was the latest when they ran. Both final runs passed the
print's bare rule ids, one call per tool, and quoted the readings: MD013's reflow
fixes, most of the gap, inert here; the list and heading fixes in rules this config
runs with `--fix`. One run concluded *"That makes the follow-up urgent"*; neither
headline says so, which is the template's missing slot 0.60.0 recorded. Both
hand-backs asked for the gap's fix-mode lines grouped by the rules the script found
live, filed for the next version. A launch between runs 3 and 4 was cut off by the
account's session limit after 4 turns ($0.63) and repeated from a fresh clone. The
six cost $8.51.

### What else moved

- **`verify_run.py`** counts a `rulecheck.py --tool <T>` call as T's named run, per
  tool as before. Its closing line named a default-state run, and now names the
  control in `rulecheck.py`'s output.
- **The `--no-execute` guard** registered Phase 2's locked-tool `uv run` as the one
  execution form allowed outside Phases 4 and 5. That form is gone, so the
  exemption is now `rulecheck.py` with `--base "$BASE_SHA"`, and passing it the PR's
  ref fails the guard.
- **The prose guards** that held the table and the four traps now hold the call and
  what each exit means. Each one retired names the `test_rulecheck.py` test that
  holds its property, and a guard fails if that test is gone.

Mutation-checked: 21 mutants of the script against their named tests, 9 of the
prose and `verify_run.py` against theirs, the old `changelog.py` sentence restored,
and the live marker test with the flag removed. Each one failed.

## [0.60.0] — 2026-10-09

This version makes Phase 7 read which way an advisory points, from what the scripts
already know, instead of leaving the run to argue past a row. It is ordered by
`fpga-board-sim`, this plugin's primary user. ruff ships crossbeam-epoch 0.9.18
(RUSTSEC-2026-0204) in every wheel at 0.16.5, 0.16.9 and 0.16.10, and ruff is in 15
of that repo's 19 `uv` PRs. Row 2 held on *"a vulnerability in a version being
adopted"*, which that standing advisory matches on every ruff bump. Both live audits
that met it reached merge only by reading a later paragraph as governing: this
repo's #193 on 2026-10-01, and `fpga-board-sim` #451 on 2026-10-07, whose report
said *"Read literally, … means hold."*

Replayed twice each on this version, #451 and #438 give the same verdict row,
follow-up target and confidence from both runs, and no run argues with the table.
#438 got there with the last fix below. `SKILL.md` goes from 120,447 to 120,242
bytes, and the references from 132,140 to 132,092.

### An advisory says which way it points, and Phase 7 reads that (#196)

`vendored.py` placed each crate advisory: fixed by this PR, fixed above it,
introduced by it, introduced above it, standing, or underivable. Nothing said what a
place does to the verdict, and `SKILL.md` never named the script. `audit.py`'s OSV
hits covered the PR's lockfile only, and Phase 7 asked the run to repeat the query
against the base's lockfile and compare the sets by hand. `pipaudit.py` tagged a hit
`<- a version this PR introduces`, which says the PR brought the version, not the
advisory.

Each source now prints, under every advisory, the row of Phase 7's table its place
selects, as `currency.py` does for a gap:
- **`vendored.py`** maps its places through one function, and its RESULT line
  counts what the rows select.
- **`audit.py`** asks OSV about each moved package at its base pins and its latest
  too. A pin the PR left alone stands, and a package the PR adds introduces what it
  carries. It lists what the bump sheds, and what the latest carries that the
  proposal does not. For requests 2.31.0 → 2.32.4, with OSV's answer recorded
  2026-10-07: two advisories are fixed by the PR, and GHSA-gc5v-m9x4-r6x2 is fixed
  above it, so the row is a follow-up to 2.34.2. Row 2 had held that bump.
- **`pipaudit.py`** looks up a hit on a version the PR introduces in PyPI's
  per-version advisories, the data `pip-audit` reads, by id and alias.

An advisory is standing only where every base pin carries it, because holding keeps a
fork that does not. An unread release is tried both ways. Where the answers differ,
the row says it decides the verdict and confidence is low. A shipped set nobody could
read, such as mypy's and librt's SBOM-less wheels, caps confidence at medium.

**A defect in `classify()` became verdict-bearing with this, and is fixed with it.**
`main()` drops `current` for a package the base never pinned, and `classify()` read
the missing key as unread: `shipped at the proposed pin, current pin unread`. Under
the new table that is underivable, not a Hold, so an advisory in a newly added
package would have merged.

The table: row 2 becomes *introduced by this PR → Hold*; a reporting row takes
standing, fixed by this PR, introduced above this PR and underivable as *not a Hold
on this bump*; and *fixed above this PR → merge as-is, then follow up* sits with the
`Security`-entry rows, as the stated precedence ranks OSV and GHSA. Two paragraphs
the rows now carry came out. The prose suite runs `classify()` over every placement
and requires a row naming each label with the verdict `verdict()` gives.
`pre-commit.md`'s OSV one-liner now asks about the current pin too.

### A bot's own rebase is not said to skip CI (#197)

Phase 6 said *"A bot's own rebase does not re-trigger CI"*, and told the reader to
close and reopen the PR under their own auth. On #451 Dependabot force-pushed at
2026-10-07T17:57:10Z, and run 37663065692 (`CI`, `pull_request`) was created on the
new head at 17:57:15Z and succeeded. The suppression is GitHub's rule for pushes made
with a workflow's own `GITHUB_TOKEN`. The line is gone, and a guard keeps it out.

### Confidence takes the lowest row that applies (#190, #197)

Four #438 replays on 0.59.0 split two low and two medium on one open question, which
fit the `--no-execute` row and the decisive-underivable row at once. The lowest row
that applies now wins. **Decisive** is defined where confidence is: a finding in hand
turns on the input. A source that read nothing and points at nothing, such as a wheel
with no SBOM, is not, and caps confidence at medium.

`report-template.md` restated the table and had drifted from it. It gave medium
*"when something underivable sits outside the verdict's path"*, where `SKILL.md` says
such a row *"does not lower confidence"*. It now states the rule in the table's own
terms.

### A feature release headed x.y is read for x.y.0 (#197)

`changelog.py` compared version strings. PyPI's mypy 2.4.0 is `## Mypy 2.4`, and
mypy publishes no GitHub releases, so rung 2 read only that heading, missed it, and
#451's audit printed `0 section(s)` beside the 285-line section that names the
release's behaviour changes. A heading equal but for trailing zeros now answers when
none is exact. A section found that way leaves out a later patch nested in it, since
mypy writes `### Mypy 2.3.1` inside `## Mypy 2.3`. Bare numbers and pre-releases
never match. Run on mypy 2.3.1 → 2.4.0, rung 2 finds the section and the unreconciled
commits fall from 114 to 82.

The unit test that had passed asked for `"2.3"`, which is how its docstring read the
heading, and not how the script is ever called. Its fixture claimed mypy writes per
minor release only. The new fixture is mypy's own file at v2.4.0, excerpted.

### A fix above the proposal whose start is unknown is followed up

#190's acceptance test replays #438 twice. On this version both runs gave low
confidence and named the same decisive input: whether a rumdl `--fix` bug fixed in
0.2.74–0.2.78 began in 0.2.73. They split on the follow-up instead: the first named
ruff 0.16.10 alone, and the second ruff 0.16.10 and rumdl 0.2.78. The first said
rumdl's question *"goes to neither Hold nor follow-up by default"*, which is Phase
7's *"it takes neither the Hold row nor the follow-up row by default"*, and took
*fixed above this PR* as the first row to match. `changelog.py --gap` had printed
*"The follow-up's target is 0.2.78"* in that same run.

0.59.0's first pair split the same way. 0.59.0 added that print, and a sentence
beside this one saying *"the fixed version is the target either way"*, and left the
sentence itself in place. It is now gone. The Hold row's input was never
established, so the first row that matches is the follow-up row, and the fixed
version is its target.

The first replay of that wording named both targets and gave medium: the open
question *"doesn't change the outcome. Both possible table rows end at the same
target"*. The paragraph and the print had both said the rows *"differ only in
whether this PR merges first"*. That difference is the verdict, and both now say so;
the paragraph gives confidence low, because the input could make it a Hold.
`SKILL.md` comes out 9 bytes lighter, and the guards refuse both phrasings.

### The replays

Each ran from a fresh clone planted at the PR's base, with `claude -p --plugin-dir`
on this branch, a denylist over every mutating `gh` and `git` command, a $5 cap, and
its own `TMPDIR`, so the real audits' evidence in `/tmp` stayed as it was. Every run
was `--no-execute`, and none had a permission denied. The column says which wording
of Phase 7's paragraph on a fix above the proposal each one read:

| Run | Paragraph | Verdict | Follow-up target | Confidence | Turns | Cost |
|---|---|---|---|---|---|---|
| #451, 1 | 0.59.0's | merge as-is | none | medium | 17 | $1.43 |
| #451, 2 | 0.59.0's | merge as-is | none | medium | 16 | $1.52 |
| #193 | 0.59.0's | merge as-is | none | medium | 12 | $1.05 |
| #438, 1 | 0.59.0's | merge, then follow up | ruff 0.16.10 | low | 15 | $1.49 |
| #438, 2 | 0.59.0's | merge, then follow up | ruff 0.16.10 and rumdl 0.2.78 | low | 16 | $1.55 |
| #438, 3 | first rewording | merge, then follow up at once | ruff 0.16.10 and rumdl 0.2.78 | medium | 14 | $1.55 |
| #438, 4 | final | merge, then follow up | ruff 0.16.10 and rumdl 0.2.78 | low | 15 | $1.52 |
| #438, 5 | final | merge, then follow up | ruff 0.16.10 and rumdl 0.2.78 | low | 15 | $1.61 |

The #451 and #193 runs never reached that paragraph: none of their transcripts has
a `--gap` range or an `IN THE GAP` print. Both final #438 runs passed `--gap`,
received *"Whether this PR merges first is the verdict"*, and named the same decisive
input: whether 0.2.73 introduced a bug that 0.2.74–0.2.78 fix. Neither headline says
*at once*, and both call the rumdl follow-up urgent, since the repo runs its `--fix`
hook on every Markdown commit. One more launch, between the last two, was cut off by
the account's session limit after 2 turns ($0.59) and repeated from a fresh clone.
The #438 runs cost $8.32 with it, and all of them $12.31.

Both #451 runs read the two crate advisories as standing, *"not a Hold on this
bump"*, and the mypy and librt rows as underivable, and both gave the same two
reasons for medium. Both read mypy 2.4's section from rung 2. #193 read salsa's
RUSTSEC-2026-0308 as fixed by this PR and crossbeam-epoch as standing. The transcripts
show `vendored.py`'s rows printed as written. One run's `verify_run.py` flagged a
workflow read as a gate run. That rule's false positive predates this version and is
filed as #198, with three observations the runs repeated.

## [0.59.0] — 2026-09-30

This version moves the follow-up's inputs out of the run's judgement and into the
scripts. It is ordered by what it changes for `fpga-board-sim`, this plugin's
primary user: ruff or rumdl is in 17 of its 19 `uv` PRs, and setup-uv in 8 of its
13 actions PRs. Every audit of its PRs since 0.54.0 said merge. What varied was
the follow-up, on rules that had not changed:
- #436's replays on 0.56.0 and 0.57.0 split between "merge as-is" and "merge as-is,
  then follow up to v10.2.0";
- #438's two 0.58.0 replays, run the same day, split on rumdl. One gave it "real
  urgency", and the other never weighed the list-structure `--fix` fixes.

Replayed twice each on this version, both pairs agree on the verdict row and the
follow-up target. `SKILL.md` goes from 120,607 to 120,447 bytes, and the
references from 133,390 to 132,140.

### The gap is dated the way the bot dates it (#187, #179)

Phase 2 supplied the cooldown boundary, a `python3 -c` subtraction. Comparing each
release against it, and picking between Phase 7's two plain-gap rows, was left to
the run. **The date it compared was not the bot's either.** `audit.py` dates a
PyPI release by its first file. Dependabot reads pypi.org's JSON API and keeps the
last file it lists per version (`format_version_releases`,
`python/lib/dependabot/python/package/package_details_fetcher.rb`, dependabot-core
`d4120ca`). That is usually the sdist. rumdl 0.2.77's wheels landed at
2026-09-23T13:25Z and its sdist at 2026-09-26T14:54Z. `fpga-board-sim` #443 opened
2026-09-28T13:10Z:
- by the first file, 0.2.77 was outside the window, so the bot was behind;
- by the bot's date it was inside, and the bot proposed 0.2.76.

Across all 19 of that repository's `uv` PRs, the last-listed rule explains every
version the bot chose, and the first-file rule is wrong once, on #443. A GitHub
release is dated by `published_at` (`git_cooldown_date_resolver.rb`). The window
is `DEFAULT_COOLDOWN_DAYS = 3` unless the config sets one (`updater/lib/dependabot/job.rb`).

`currency.py` now makes the read. For every package and action the PR moves, it:
- lists every release above the proposal, dated as the bot dates it;
- labels each one *after the PR opened*, *inside the window*, or *outside it*;
- names the plain-gap row the labels select, prefixed with the condition that
  outranks it, a Security entry or a fix-mode fix in the gap;
- prints what the default branch pins now. Both #438 replays under 0.57.0 had
  improvised `git show origin/main:uv.lock | grep` for that (#179);
- prints the `changelog.py` ranges, adopted and gap, for the loop to read.

A pin to a moving major (`# v1`) gains a gap only at a higher major. The window is
never assumed where it may not hold:
- `cooldown: default-days: N` alone sets it (cli/cli's shape);
- anything richer, a Renovate PR, or a config with no entry for the ecosystem
  makes the labels `underivable`, and the output says why.

The config is read at the merge base, which is the one the bot had and which the
PR cannot choose. `--created-at` takes `$CREATED_AT` from the handoff and exits 2
if it is not the PR's, the way `exercised.py` checks `--head-sha`.

What it replaces, and the prose that came out with it:
- `SKILL.md` Phase 2's boundary block and its two paragraphs;
- `actions.md`'s `releases/latest` read, which named the newest release and left
  the gap to the run, and its current-pin `git grep` block;
- `audit.py`'s hint to *"compare these against $CREATED_AT"*, now *"by first
  upload; Phase 2's currency.py dates them as the bot does"*.

The #167 guard's fixture now runs through `currency.workflow_pins`, and the
integration suite re-derives the rule's evidence over the 19 PRs. That check was
mutation-checked by switching the dating to the first file, and it failed on
exactly `#443 rumdl 0.2.77`.

### The prose's fix-mode lines are listed, and a gap names the follow-up's target (#185)

`DESTRUCTIVE` reads `stop …` and `no longer …`, in commits only. rumdl writes the
same bug the other way round, as what the fix now keeps: *"keep each line's ending
when fixing a file with mixed line endings"*, *"withhold blank lines that would
change how the lists parse"*. On #443's gap, v0.2.76…v0.2.78, 0.58.0 printed
`security-shaped lines: none` and `RECONCILED`, and did not print the 9 KB of prose
at all. Its closing line, *"None carries the destructive-fix shape"*, was about
the unreconciled commits, and a replay read it as covering the prose.

In write mode, `changelog.py` now lists the prose's fix-mode lines: the negation,
the preservation (`keep`, `preserve`, `withhold`, `leave … alone`), and a write
named outright (`when fixing`, `autofix`, `the fix`). Each is listed at its first
line, with the rule ids the lines name. Without `--write-mode` they are counted,
not listed. Measured in write mode, 34 of 46 listed lines were fixes to what a fix
or a format writes:

| Range | Listed | Fix-mode |
|---|---|---|
| rumdl v0.2.76…v0.2.78 | 23 | 20 |
| ruff 0.16.0…0.16.9 | 10 | 6 |
| ruff 0.15.20…0.16.0 | 7 | 3, one of them `ISC003` autofix stripping `+` from comments |
| black 25.9.0…26.3.1 | 6 | 5 |

The rest are CLI help text, `Stop recommending …` and `Document fix safety`. A
rule's change worded as detection, *"MD077: move a fenced block as a whole"*, is
not listed; the file has it. The scan reads the prose only: over ruff's commit
range it would add about 80 `[ty] Preserve …` rows from ty. Only write mode lists
it: uv's `Keep uv workspace metadata read-only` and pytest's `no longer` entries are
behaviour, and a repo that does not write with the tool has no fix to lose.

**The first replay pair on this version still split, and the fix is folded in.**
Both runs listed the 37 fix-mode lines in rumdl's gap. One followed up to 0.2.78;
the other left rumdl out, reading Phase 7's *"it takes neither the Hold row nor the
follow-up row by default"* as no target at all. Both rows end at the fixed version,
and they differ only in whether the PR merges first. So `changelog.py --gap`, on a
gap range with fix-mode lines in write mode or with a Security heading or advisory
id, prints that the follow-up's target is the fixed version, cooldown
notwithstanding. `currency.py` marks gap ranges `--gap`, the supplied loop passes
the flag on, and Phase 7 gains one sentence saying the same. A guard runs the loop
as written, with `gh` and `changelog.py` stubbed.

### A release with no wheel is underivable (#188)

On `fpga-board-sim` #444, `vendored.py` printed `NOTHING VENDORED -- none of 1
moved package(s) is compiled` and exited 0. actionlint-py 1.7.12.25 publishes one
12,438-byte sdist and no wheel, and its build downloads the compiled actionlint Go
binary, checked against a sha256 in `checksums.cfg`. The skip could not tell a
pure-Python wheel from no wheel at all. A release with no wheel is now
`underivable`: it is built from source at install, and its build decides what it
ships. The verdict on #444 does not move, because the binary stays at 1.7.12.

Reading that path found a second instance. When PyPI would not serve the one moved
package's release, the loop printed `UNDERIVABLE` and never counted the package as
read. The script then ended `RESULT: NOTHING VENDORED`, exit 0, two lines below its
own `UNDERIVABLE`. A finding now outranks *nothing read*.

### A GitHub route is not a repository (#183)

`resolve_repo` took the first GitHub link in `project_urls`, and a `Funding` link
comes first often enough to matter. Measured 2026-09-30 over 44 packages'
metadata (`fpga-board-sim`'s 37 registry packages and seven more), six resolved to
`sponsors/<user>`:
- attrs, jsonschema-specifications, referencing, rpds-py and virtualenv, all in
  that lockfile;
- pydantic, where #183 saw the script exit 2 on `gh api repos/sponsors/…`.

A GitHub route that sits where an owner would (`sponsors`, `orgs`, `users`,
`apps`, `marketplace`, `advisories`) is no longer taken as an owner. All six now
resolve to their repositories. The host comparison is as strict as it was.

### The replays

Each ran from a fresh clone planted at the PR's base, with `claude -p --plugin-dir`
on this branch, a denylist over every mutating `gh`/`git` command, and a $5 cap.
Six runs cost $7.04 in total, with 0 permission denials:

| Run | Plugin | Verdict | Follow-up target | Confidence |
|---|---|---|---|---|
| #438, 1 | first cut | merge, then follow up | rumdl 0.2.78, ruff 0.16.9 | low |
| #438, 2 | first cut | merge, then follow up | ruff 0.16.9 only | medium |
| #438, 3 | final | merge, then follow up | ruff 0.16.9 and rumdl 0.2.78 | low |
| #438, 4 | final | merge, then follow up | rumdl 0.2.78 and ruff 0.16.9 | medium |
| #436, 1 | final | merge as-is | none: v10.2.0 postdates the PR, and #442 proposes it | high |
| #436, 2 | final | merge as-is | none, for the same reason | high |

Every run called `currency.py` once. The two final #438 runs passed `--gap` through
the supplied loop. No run improvised a `releases/latest` read or
`git show origin/main:uv.lock`. Each run counted 4 to 8 commands the procedure did
not specify, where Rick's real #438 audit on 0.54.0 counted 37. The two final #438
runs still disagree on confidence, low against medium, on the same underivable
question. That is filed for the next version rather than folded in.

## [0.58.0] — 2026-09-29

This version fixes how `changelog.py` reads a reStructuredText changelog (#177),
and prints the prose where a run cannot skip it (#178). Both fixes are in the
script. `uv-lock.md` also supplies the call's loop, because a run's own loop cut
what the script printed. `SKILL.md` stays at 120,607 bytes, and the references go
from 133,427 to 133,390.

One finding changes the evidence a verdict rests on. cryptography 46.0.1 → 46.0.2
moved its wheels to OpenSSL 3.5.4, and OSV lists 3.5.3 as affected by
CVE-2025-9230 and 3.5.4 as not. 0.57.0 reported that range `RECONCILED`, with a
five-line evidence file:
- it read the 113,257-byte changelog as "a pointer or a stub";
- the 46.0.x wheels carry no SBOM;
- pyca publishes no GitHub releases.

The first package-level advisory to cover 46.0.1, GHSA-537c-gmf6-5ccf, came
eight and a half months later.

### A reStructuredText changelog is read by its own rules (#177)

`changelog.py` read every changelog by Markdown's rules. reStructuredText
underlines a title with any punctuation character, and a `~` rule defeated the
Markdown reader in two ways. Measured over the changelogs of 53 packages on
2026-09-29, 4 of the 36 `.rst` files could not be read:
- `pyca/cryptography` (161 versions) and `pypa/packaging` (54) head their
  versions over `~`. No version was found in either, and rung 2 called each file
  "a pointer or a stub".
- `python-babel/babel` and `twisted/twisted` put `~` under their subsections, and
  the Markdown reader took each `~~~~` for a code fence. A fence closed only on a
  rule at least as long as the one that opened it, so every heading after a long
  subsection rule went unread. babel's 2.16.0 had no section, and its entries
  were read as 2.17.0's. Twisted's 26.4.0 section ran 621 lines, through 25.5.0.

The issue proposed accepting `~` as an underline. Simulated before it was built,
that found 18 of cryptography's 161 versions, and each section ran on into the
next version's, because the same underline still opened a fence. So the syntax
now comes from the file's name. `.md` is read exactly as before. `.rst`, `.txt`
and extensionless files are read as reStructuredText, which is what lxml's
`CHANGES.txt` and six's and pyparsing's `CHANGES` turned out to be. A title
there is:
- text over a rule of one punctuation character, repeated, with or without the
  same rule above it;
- in the first column, because an indented line is a quote or code. pyparsing
  has an indented line naming 3.0.0 over a rule. The Markdown reader took it for
  a level-1 heading, so the section for 3.0.0 started there and ran 4,578 lines;
- ranked by the order its style first appears, which is docutils' rule, and not
  by its character. pyOpenSSL heads versions over `-` and subsections over `^`,
  and a ranking by character would end each version at its first subsection.

A section leaves off the next title's hyperlink target, overline or transition.
keyring's bullet of a lone `-` stays, because a rule is four characters or more.

Diffed against 0.57.0 over all 53 changelogs:
- no version lost its section;
- 257 sections were found where there were none;
- the 10 that had swallowed a later version now end at it;
- pyparsing's 3.0.0 and 3.3.0 are corrected;
- 498 lost only a trailing target, rule or blank line;
- no Markdown file changed.

Fourteen tests, and three live ones. Six of the first ten fail against 0.57.0's
script, and so does the live one that runs it end to end. Twelve mutations of the
reader, each caught by the test aimed at it.

### Short prose is printed, not left behind a pointer (#178)

The evidence file is where the prose lives, and a pointer to a file asks for a
read that a run can skip. The #438 replay under 0.57.0 read three of its four
evidence files and never opened ruff 0.16.9's, whose notes were two kilobytes.
#177's fix runs into the same pointer. cryptography 46.0.2's whole entry is
`Updated Windows, macOS, and Linux wheels to be compiled with OpenSSL 3.5.4.`,
which carries no advisory id, heading or word, so the scan says *none*.

`changelog.py` now prints the prose after the scan when it is 4,000 bytes or
less. Rung 2 comes first. Rung 1 is left out where it carries rung 2 verbatim,
because it then adds only a download table. A rung 1 that says something else
is printed too if both fit, and has its lines named if they do not.

Measured over 16 ranges, every single-release range fits; the largest is babel
2.17.0 at 2,876 bytes. The multi-release gaps do not fit, and are not meant to:
rumdl's four releases are 9,674 bytes, packaging's four 5,913 and uv's nine
15,664. Those keep the pointer and say why. The cap exists because a run batches
its calls. #438's four came back as one 13,658-character result, and Claude Code
spills a result to a file somewhere between 29,000 characters, which came back
whole, and 56,900, which did not.

Six tests. The four written first fail against 0.57.0's script. Six mutations,
four of the script and two of the block `uv-lock.md` supplies below, each caught
by the test aimed at it.

### Replayed

Against `fpga-board-sim` #438 under `--no-execute`, from the clone 0.57.0's replay
used, planted at the PR's base. There were two runs, because the first found a
defect in this version's fix.

**Run 1** ($1.48, 14 turns, 0 denials) wrote its own loop over the four ranges and
piped each call through `tail -25`. For both ruff ranges the tail kept only the end
of the unreconciled list and cut the prose printed above it. That included ruff
0.16.9's, the case #178 is about. The run disclosed the pipe and classed it
`correct`, since it kept `PIPESTATUS`; it could not see what the pipe had cut. It
read 0.16.9's notes anyway, with an `awk` of its own.

So `uv-lock.md` now supplies the loop, with no pipe and one line of why. It is
paid for by a clause of reasoning that the script's docstring already carries. A
new guard fails if the block stops supplying the loop, or if any command in it
pipes. Both mutations were caught.

**Run 2** ($0.92, 15 turns, 0 denials) copied the loop verbatim and added
`--write-mode`. The four calls came back as one result of 19,590 characters. The
prose was printed for all three single-release ranges, ruff 0.16.8 → 0.16.9 among
them. rumdl's five-release gap said it was over the budget, and the run read that
file itself. The report's currency conclusion now rests on a read that happened:
0.16.9 *"fixes it without mentioning it in the release notes"*, of RUSTSEC-2026-0308.

#177's reStructuredText path was not replayed. No PR in a repository this project
controls bumps a package whose changelog uses `~`, and a third-party repository
was not used. The live test in `integration/test_live_changelog_sources.py` checks
it instead, against pyca/cryptography. It fails on 0.57.0, with the output "a
pointer or a stub".

### Filed under the stopping rule

- #183: `resolve_repo()` takes a GitHub Sponsors link for the repository, and exits
  2 on attrs, pydantic and virtualenv.
- #184: exceptiongroup marks its versions in bold, and its changelog is called "a
  pointer or a stub".
- #185: a destructive fix that the prose names is never marked, and a long gap's
  prose is triaged by hand. Both replays raised it.

Run 2 also wrote *inert here* for MD013 from its config line alone. Under
`--no-execute` the procedure calls that underivable, which is #181's case.

## [0.57.0] — 2026-09-28

This version takes up the three follow-ups 0.56.0's replay filed (#171–#173),
and the two gaps that measuring them turned up (#175, #176). Each was measured
before it was fixed, and each is fixed in a script wherever a script can decide
it.

Two new scripts take over what the prose asked a run to do by hand:
- `vendored.py` reads the crates a compiled wheel ships;
- `exercised.py` reads whether CI's runs exercised the change.

Two existing scripts grow:
- `runners.py` reads every workflow trigger, and the YAML it used to refuse;
- `changelog.py` indexes its own evidence file.

One finding changes the evidence a verdict rested on. ruff 0.16.9 fixed a
use-after-free in a crate it ships, and its release notes never say so; the
0.56.0 replay of `fpga-board-sim` #438 called those notes *"nothing
security-shaped"*.

`SKILL.md` goes from 124,389 bytes to 120,607, and the references from 134,938
to 133,427.

### The evidence file says where each part is, and what in it looks like security (#173)

`uv-lock.md` requires reading `changelog.py`'s evidence file for `Security`
entries. On `fpga-board-sim` #438 the run read two of ruff's at once, 19,939 and
18,337 bytes, overran its output, and cut its own `awk` slices by heading. On its
own, ruff 0.16.7...0.16.8's file is 300 lines and fits in one read. What was
missing was a way to find the right part of it.

`changelog.py` now prints the file's index beside its path: each section's first
and last line, and its heading. It splits only on the headings it writes itself,
so a release body's own `## Install ruff 0.16.8` does not break a rung in two. It
also scans the file for what the read is sent to find, prints each hit with its
line number and the section it sits in, and still asks for the read: a fix
written as a plain bullet carries no id, no heading and no keyword. The scan
looks for three things:
- advisory ids: CVE, GHSA, RUSTSEC, PYSEC;
- headings that name security;
- the words.

Measured over ten ranges before it went in (ruff twice, uv, rumdl, pytest, mypy,
requests, urllib3, jinja2, cryptography), it found every advisory the prose
names:
- uv's GHSA-2cv4-cqwr-gwf7, in both rungs;
- requests' CVE-2024-47081 under `**Security**`;
- urllib3's two CVEs under `# Security issues`;
- jinja2's GHSA.

Words alone added at most eleven lines to uv's 1,314, mostly commit subjects
like "Sync the Ruff security mirror", which their section label shows for what
they are.

It also says when a release body carries its changelog section verbatim, the one
check `uv-lock.md` left to the reader. The comparison runs line by line, without
the section's version heading, against the section at the tag and at the default
branch. It finds that ruff's, uv's and rumdl's release notes are one text read
twice. rumdl v0.2.77, whose body was edited after release, matches the
default-branch section. Where nothing matches the script says nothing, because
pytest's notes, which differ from its changelog in form, are not a second source
either.

The first cut split the index on every `##` line and printed nine sections for
ruff's four. The test file's urllib3 fixture first carried a GHSA id typed from
memory. The id was right, but it had not been recorded, so the fixture is now the
release body byte for byte, CRLF included.

Eight tests and ten mutations, each caught by the test aimed at it. One prose
sentence changes to point at the script, and the references stay one byte under
their budget.

### What a compiled wheel ships is read in Phase 3, not behind a pointer (#171)

0.56.0 made `changelog.py` surface a dependency bump the notes never named, and
its note sent the reader to `uv-lock.md`'s SBOM method. On `fpga-board-sim` #438
the reader stopped at the note. The issue called that below the bar, because both
cases measured so far had turned out to be dev-only crates. Measured again for
this version, it was not below the bar. ruff 0.16.9, released 2026-09-24, ships
`salsa` 0.28.5, which fixes RUSTSEC-2026-0308 (GHSA-xc3w-55vh-cw3w), a
use-after-free that OSV marks `unsound`. ruff 0.16.7 and 0.16.8 ship `salsa`
0.28.2 in all 17 of their wheels. The advisory was published eight hours before
the release, and the release notes name none of it. The #438 replay reported
those notes as *"nothing security-shaped … nothing to hand-land"*: true of the
notes, wrong about the release, and a currency conclusion rested on it.

The issue's proposed fix was wrong in two places, and measuring found both.
- It started from `Cargo.lock`, which records dev-dependencies. rumdl 0.2.76's
  `rustls` fix is there, and no rumdl wheel ships `rustls`.
- `uv-lock.md`'s reader took `wheels[0]` on the claim that *"the vendored set
  is the same across platforms"*. rumdl 0.2.76's seven wheels list 214 to 219
  components: `inotify` on Linux, `fsevent-sys` on macOS, `mimalloc` and
  `windows-sys` on Windows.

`scripts/vendored.py` reads the wheels, every one of them. It takes the PEP 770
SBOM out of each wheel by HTTP range, without downloading the wheel: ruff 0.16.8's
17 wheels are 175 MB, and their SBOMs read in 4 s. It leaves out components
scoped `excluded`, which are build-time crates. It queries OSV by purl for every
crate shipped at the current pin, the proposed one and the registry's latest, and
places each advisory in one of these:
- fixed by this PR;
- fixed above it;
- introduced by it;
- standing;
- `underivable`, where a release was not read in full.

A wheel with no SBOM is `underivable`. So is a release: pydantic-core 2.41.5 has
no SBOM in any of its 120 wheels. The script stops after three such wheels and
says so, instead of reading them all. An `unmaintained` notice is listed, and on
its own is not a finding.

It runs in Phase 3's own block, beside `pipaudit.py`, for every package `uv.lock`
moves. Pre-commit's Phase 3 runs it for the package the hook installs, and
`changelog.py`'s note now names the script. The inline SBOM reader and its table
are gone.

Live, on #438's lockfile, both known answers come out right. ruff shows
RUSTSEC-2026-0308 **fixed above this PR**, *"latest 0.16.9: not shipped, ships
salsa 0.28.5"*, and RUSTSEC-2026-0204 in `crossbeam-epoch` as standing. rumdl is
clean at every version read. In about 15 s.

Building it found a defect of its own. pydantic-core 2.49.0 does carry SBOMs, and
the first draft labelled its `lru` advisory `standing`, printing *"not shipped"*
for 2.41.x. Those releases were never read, so the answer for them is unknown. A
release not read in full now clears nothing, and the row says it is underivable
at the proposed pin, and that the latest ships the crate.

Eighteen tests, over real wheels built in memory and served by byte range, and
three live ones. Fifteen mutations on the script and three on the prose guards,
each caught by the test aimed at it.

### Phase 6 reads the runs that happened, not the triggers (#176)

Phase 6's second question is whether the green came from a run that exercised
the change. The procedure answered it by **prediction**: a loose grep for install
steps, then `sed -n '/^on:/,/^[a-z]/p'` over each workflow the grep named, read
for a `pull_request` trigger. Nothing in `SKILL.md` or the references mentioned
`paths:` or `paths-ignore:`. Across the workflows of 12 repositories, 25 of 52
`pull_request` triggers carry one, `fpga-board-sim`'s own `install-docs.yml`
among them. A workflow filtered that way never runs on a PR that changes only
`uv.lock`, but the trigger read said it would. The jobs came later and by hand.
A job-level `if:` read that way was visible, but a step-level one was not: a job
can finish `success` with its install step `skipped`, as fpga-board-sim's
Windows job does with `Install GHDL`.

`scripts/exercised.py` observes instead. It lists the runs GitHub made on
`$HEAD_SHA`. It reads the workflow files at that commit through `runners.py`'s
parser, in one GraphQL call. Then it follows each changed file to the step that
exercises it:
- `uv.lock` and `pyproject.toml`: a `uv sync` or `uv run`;
- the hook config: a `pre-commit run` or `prek run`, or their action;
- a workflow file: the `uses:` its patch bumps, or the step that sets a value
  its patch changes. Renovate's `version: "0.12.18"` under ruff's setup-uv
  steps bumps no action.

It matches each step against the job's step list by the name GitHub shows: the
step's own `name:`, or else `Run <uses>` or `Run <first line of run>`. A called
workflow runs as `caller / callee` under its caller's path, including ruff's
cargo-dist calls spelled `$/`. When two jobs fit one name equally, the script
says so instead of guessing. A workflow that did not run is listed with what
starts it. `pre-commit.ci`'s status counts for the hook config. Exit 0 means
every changed file was exercised. Exit 1 names each that was not.

Measured live before it went in, on seven merged PRs:
- fpga-board-sim #438 and #436: exercised, by 30 jobs each.
- cli/cli #14486: `codeql.yml` was exercised. Its group also bumped
  `upload-sarif` in `govulncheck.yml`, which starts on `schedule` and
  `workflow_dispatch` only, so nothing on the PR ran it.
- ruff#28880: 4 of 11 workflow files exercised.
- pytest #15027: exercised through `pre-commit.ci`.
- pytest #15070 and ruff#28807: exercised.

Phase 6's trigger read, its three-case table, the two paragraphs on reading it
and the hand-run jobs block are gone. `SKILL.md` is 3,782 bytes shorter, and its
budget drops to match.

Twenty-four tests, plus two live ones against #438 and #14486. Twenty-two
mutations: twenty on the script and two on the Phase 6 prose guards, each caught by
the test aimed at it. Two more survived, and both marked dead code, since removed:
- a comment filter the key pattern already enforced;
- a `docker://` exclusion that was also wrong, since an image digest is a
  matchable step.

Writing the live test surfaced a defect of its own. A head SHA typed from memory
had its tail wrong, and the script reported no runs and empty rows, which reads
as "nothing ran". It now checks `--head-sha` against the PR's head, as
`ci_state.py` does, and says when it is not.

Two guards changed with the prose. The `--no-execute` guard fired on
`exercised.py`'s rule labels, which name `uv sync` without running it, so each
label and its match are now built from one list of verbs. The stdlib-only layout
test now admits a sibling script, which `python3 "$SCRIPTS/x.py"` puts first on
`sys.path`.

### Row 1 lists every trigger instead of grepping for three (#172)

`actions.md`'s Row 1 asks whether this repo uses a trigger the release restricts.
It was two greps: an alternation of `pull_request_target`, `workflow_run` and
`release`, and a `tags:` key within two lines of `push:`. On `fpga-board-sim`
#436, setup-uv v10.2.0 stops saving its cache in merge queues, and a merge queue
fires `merge_group`, which was in neither grep. The run answered it by hand.

The issue proposed adding `merge_group` to the alternation. Measuring the second
grep showed the closed list was the defect. A `push:` with no `branches:` or
`tags:` runs on every tag push, and a `tags:` below a `branches:` list sits more
than two lines down. Across 304 workflows from 22 repositories, 36 run on tag
pushes. The grep missed 17 of them in six repositories: all 10 bare pushes, and
7 that nest their tags, pydantic's `ci.yml` among them.

`runners.py` already loads every workflow at `pr-<N>` for Row 3, so it now also
prints each workflow's `on:`: every event, with the filters GitHub applies, and
an index of events across files. A `push` always says which refs it runs on:
`every branch and tag`, or branch filters marked `no tag pushes`, or the tag
filters as written. An unreadable file's triggers are unknown, not none, and the
index says an event missing from it may still start that file. Row 1 and Row 3
are one call, the two greps are gone, and `actions.md` is 628 bytes shorter.

Seven tests on recorded `on:` blocks from Homebrew/brew (a merge queue) and
pydantic (tags three lines down). Nine mutations on the listing and three on the
prose guards, each caught by the test aimed at it. The old prose guard only
asserted that `tags:` appeared somewhere in Phase 4. After the rewrite a
paragraph about #363 still satisfied it, so it was rewritten to read Row 1's own
table row and block.

### A value on the line after its key is read, not refused (#175)

`runners.py`'s YAML reader took a scalar only on its key's line, and a quoted one
only if it closed there. Both are ordinary YAML, and the reader refused them:
9 of psf/black's 13 workflows were unreadable, because their `if:` expressions
run onto the lines below. On black, Row 3 answered `NOT ALL HOSTED -- 0 job(s)
on another runner, 9 unresolved, of 15`, so an environment variable's silence
could never be `inert here` there. The same refusal hit `action.yml` in
astral-sh/setup-uv, whose `description:` value sits on the next line, and in
actions/download-artifact, whose description is quoted across three lines.
Found while prototyping #172's trigger reader, which is built on this parser.

A value that starts on a line of its own is now read as a collection when it is
one, and as a scalar otherwise. Continued lines fold the way YAML folds them:
a line break becomes a space, and each blank line a newline. Inside quotes the
reader keeps a `#` as text, and in double quotes a trailing backslash joins two
lines. Double-quoted escapes now decode, so `\n` is a newline rather than `n`.
On black, 24 of 25 jobs now resolve. The 25th builds its matrix with
`fromJson`, and it now says so: the old loop walked the expression's characters
and reported `matrix.os` missing from the matrix.

The check against PyYAML's `BaseLoader` was rerun on whole documents: 304
workflows from 22 repositories, plus 33 `action.yml` files. Before the fix,
319 agreed and 18 were unreadable, every one of them this failure. After it,
all 337 agree, except block scalars, which stay raw by design. Three kinds of
text that PyYAML refuses are still refused here: a comment inside a plain
scalar, a quote that never closes, and text after the closing quote. One that
PyYAML reads is refused on purpose: a quoted scalar whose next line sits at its
key's own indent, which reads as the next key.

Eight tests, and thirteen mutations each caught by the test aimed at it. The
first run of that harness launched from the wrong directory, so the test module
never imported, and it printed `CAUGHT` for all thirteen. It now names that
failure as a harness error, not a catch.

## [0.56.0] — 2026-09-26

The five follow-ups 0.55.0's replay filed under the stopping rule (#165–#169), each
measured before it was fixed, and fixed in a script wherever a script could decide
it rather than in prose a run has to follow. Two new scripts, `pipaudit.py` and
`runners.py`, carry what the prose used to: `SKILL.md` goes from 124,416 bytes to
124,389, and the references from 139,137 to 134,938.

### Phase 0 reads once, and a failed read says why (#168)

Phase 0 ran `discover.py` twice — once for the report, once with `--shell` for the
handoff — and nothing compared the two. On `fpga-board-sim` #438 they disagreed:
the report printed `$BASE_SHA (underivable)` and `RESULT: NEEDS REVIEW` at exit 1,
and the `--shell` run seconds later wrote a derived `BASE_SHA` at exit 0. The
phases read only the handoff, so nothing downstream used the wrong value, but the
report the audit quoted still asserted it. Nobody could say what had failed,
because `_gh()` kept the exit code and stdout and dropped stderr.

`discover.py --handoff FILE` prints the report and writes the handoff from one
read, so the two cannot disagree, and Phase 0 makes half the API calls it did.
The file is emptied before anything can fail, which is what the shell redirect it
replaces did: a run that cannot finish leaves nothing to source, never the last
run's values. A failed `gh` call keeps the first line of its stderr. An
underivable `$BASE_SHA` carries it into the report's row, its finding and the
handoff's comment — never into an assignment — and the report lists every failed
call before its `RESULT` line.

Four tests, each mutation-checked: computing the handoff from a second read (the
old shape) fails two of them; dropping the truncation, dropping stderr, or
dropping the reason from the handoff fails one each.

### A dependency bump reaches the changelog read, whatever it is labelled (#169)

`changelog.py` ranks what the prose does not name and shows the top 40. It had
three tiers — destructive wording, fix wording, everything else — and a bump sat
in the third. Measured on ruff 0.16.7...0.16.8: 72 of 86 commits unreconciled; the
screen showed the 7 fix-worded rows, then the first 33 of the 65 in tier 2 in API
order, so `Update Rust crate bstr` and `uuid` fell among the 32 cut. The line under
the cut said *"Ranked, so nothing marked was cut"* — true of its own marker, and
read as true of everything.

The issue called that below the bar, because the evidence file lists every row.
In **conventional** mode it was not, and the issue had left that half unmeasured.
`candidates()` dropped every type outside the fix types before reconciling, so a
`chore(deps)` commit never reached the evidence file either. A live case: rumdl
v0.2.75...v0.2.76 holds `chore(deps): refresh Rust dependencies`, which moved 28
crates, among them rustls 0.23.38 → 0.23.45, the fix for **RUSTSEC-2026-0285**.
The script's output (17 commits, 9 of fix type, 2 unreconciled) and its 6,449-byte
evidence file never mentioned it, and neither did the release notes. The wheel's
SBOM leaves rustls out, so no verdict moved; that was the dependency graph's luck,
not something the audit checked.

A dependency bump is now recognised by a `deps` scope or by the subject shapes bots
and maintainers write, in both modes. In conventional mode it is a candidate under
any type except one the project labelled as shipping nothing (`ci`, `docs`, `test`,
`style` — rumdl's `ci(deps): move upd to v0.8.2` stays out). It ranks third, after
destructive and fix-worded rows and before the tail, carries `<- dependency bump`,
and its body goes to the evidence file where it has one, cut before a bot's own
settings: the #438 replay found Renovate's schedule and rebase text had grown
ruff's evidence file by 23%. Cut, the growth is 13%, and it is the bumps' own tables
and notes. The cut line counts what
it cut, by tier. Re-run on the same two ranges: ruff shows its seven bumps on
screen and reports `Cut from this list: 32 other.`; rumdl lists the refresh,
marked. ruff's `[ty] Resolve dependencies within …` and `[ty] Share strings in
dependency metadata` name dependencies and bump none, and a test holds that the
recogniser does not fire on them.

Eight tests, and seven mutations each caught: dropping bumps from conventional
mode, collapsing the tier into the tail, restoring the old cut sentence, admitting
`ci` bumps, removing the marker, removing the Renovate crate shape, and widening
the verbs to take `resolve`.

### Phase 3's auditor runs on every path, over everything the PR pins (#165)

`uv-lock.md` § Phase 3 ran `cd "$SCRATCH/pr-<N>"` and then `uv export`. That
worktree exists only where Phase 4 or 5 will run, which rules out `--no-execute`,
`$MAY_EXECUTE=no` (a `pull` tier, a non-bot author, a cross-repo head) and a fired
Phase 1 gate: three of Phase 0's five no-worktree paths. With no `|| exit`, the
block carried on in the user's checkout and exported **its** lockfile. Reproduced
on `fpga-board-sim` #438 from a checkout at the base: the `cd` exits 1, the export
exits 0 in the checkout with `ruff==0.16.7` where the PR proposes 0.16.8, and the
check after it (`grep` for the names Phase 1 found) passes, because the names are
the same at either version. The issue called the row clean in that case. It was
not quite: the OSV half is `audit.py`'s batch over `pr-<N>:uv.lock` and would
still flag a vulnerable version. What failed was the corroborating half, which
silently audited the checkout while the row showed two sources agreeing.

Measuring the fix found three more defects in the same command, on every path,
on uv 0.12.19 and pip-audit 2.10.1:

- **Extras were never exported.** `--all-groups` covers `[dependency-groups]`,
  not `[project.optional-dependencies]`.
- **One unhashable line made `pip-audit` refuse the whole file.** A workspace
  member exports as `-e ./packages/x`, a path dependency as `./vendor/x`, a git
  source as `x @ git+https://…`, and `--disable-pip` then stops at *"requirement
  … does not contain a hash"* — at exit 1, which is also its status for
  *vulnerabilities found*, with stdout empty. In any uv workspace, the auditor
  half has never produced a result. The block's own hint, `--all-packages for a
  workspace`, added `-e .` and made it worse.
- **`pip-audit` evaluates markers against its own interpreter and drops what does
  not match.** On #438, 4 of 38 exported pins never appeared in its answer, not
  even as skipped: `colorama ; sys_platform == 'win32'` and three
  `python_full_version < '3.11'` forks, one of them rpds-py's older release.
  `uv-lock.md` said the audit sees that fork. The export did; the audit did not.

`scripts/pipaudit.py` replaces the block. It reads `uv.lock` at `pr-<N>` and at
the merge base, and derives the versions the PR introduces. It writes that
lockfile and every regular-file `pyproject.toml` at the ref into `$SCRATCH` with
`git cat-file`, which is all `uv export --frozen` reads: on #438 the result is
byte-identical to the export from a full worktree. It exports with
`--no-config --all-packages --no-emit-workspace --no-emit-local --all-groups
--all-extras`, plus `--no-emit-package` for each git or URL source, and names
everything it left out. It checks that every introduced version is in the export,
by version, and strips markers into passes that hold each name once (two pins of
one name in one file get *"duplicate requirements"*). It reads each pass's JSON
rather than the exit status, and names any pin absent from every answer.
Measured before relying on each piece:

- `uv export --frozen` never builds. A member with dynamic metadata and a
  tripwire backend was imported by `uv lock`, and not by the frozen export.
- `--no-config` changes no export on five fixtures, and neutralises a
  `required-version = ">=99"` that stops the plain export at exit 2.
- `uvx` ignores a directory's `[tool.uv]` index settings (it fetched pip-audit
  with an unreachable `index-url` in place), and runs from `$SCRATCH` anyway.

No worktree means the row runs on every path Phase 3 does, and no file the PR
ships is on disk to run. The section went from 6,769 bytes to 1,698. Its
measurements live in the script's docstring and here.

The class the issue named, a `cd` that can fail and carry on, is now keyed on the
`cd` itself: every `cd "$SCRATCH/…"` must be followed by `|| exit`. That found the
other three, in Phase 4 of `pre-commit.md` and Phase 5 of `uv-lock.md`, which fail
open only on broken state. It also found a hole in 0.55.0's guard: `-C` and
`--tree` pinned the rest of a block, so `git -C "$SCRATCH/pr-<N>" ls-files`
excused a bare `cd` and two `$(git ls-files '*.md')` reads two lines below it.
They now pin their own line.

`tests/test_pipaudit.py` holds 22 cases and `integration/test_pipaudit_live.py`
runs the real tools over a workspace with extras, a path dependency, a git source,
a tripwire member and jinja2 moved into 2.11.3 (found, tagged as the PR's) and back
out (clean). The script was written before its tests, so every behaviour was
mutation-checked instead: sixteen mutations, each caught, two of them only after
the test was strengthened. The stale-JSON case first used an empty answer, which a
second check caught for the wrong reason. The fork-tagging case first put the
advisory on a package the PR never touched. Removing `--no-emit-workspace` alone
survives a live run, because `--no-emit-local` also omits workspace members on uv
0.12.19. It stays, with a comment saying so.

### Row 3 resolves the runner behind an expression, or says it cannot (#166)

0.55.0 made Row 3 load-bearing: Row 2 reads an environment variable's silence as
`inert here` only beside Row 3 showing every runner GitHub-hosted, because a
runner or a repository setting can set a variable no grep of the tree reaches.
Row 3 was `git grep -nE '^[[:space:]]*runs-on:'`, and on `fpga-board-sim` #436 it
printed `ci.yml:96: runs-on: ${{ matrix.os }}` among 13 lines. The run resolved
it by hand, correctly. Nothing said to, and a matrix carrying a self-hosted label
behind that expression would have read as a row with nothing wrong in it — the
false clean #162 closed, one row down.

Measured before building anything: 132 workflow files in nine repositories, 564
jobs. 297 have a literal label. 159 have a ternary on the repository's own
identity (`${{ github.repository_owner == 'astral-sh' &&
'github-ubuntu-24.04-x86_64-4' || 'ubuntu-latest' }}`). 27 read the job's matrix,
3 read a reusable workflow's input, and 78 call a reusable workflow with no
`runs-on:` at all. Reading an expression by eye is the ordinary case, not the
exception.

`scripts/runners.py --ref pr-<N> --repo "$OWNER/$NAME"` resolves every job's
`runs-on:` to the set of labels it can take:

- literals, lists, and `group:`/`labels:` mappings;
- `matrix.<key>` and `matrix.<key>.<field>`, `include` entries too;
- `github.repository` and `github.repository_owner`, from the handoff;
- `==`, `!=`, `&&`, `||`, `!` and parentheses, with GitHub's semantics.

Anything else is `underivable`: an input, a variable, a function, a matrix built
by `fromJSON`, a runner group, or a reusable workflow in another repository. A
label is GitHub-hosted only in the forms GitHub publishes. An organisation's
`github-ubuntu-24.04-x86_64-4` may be GitHub's hardware, but the name is the
organisation's, so it reads as *not a standard GitHub-hosted label*. Exit 0 is
every job hosted, 1 names each that is not, and Row 2 waits on the 0.

Over the corpus, fpga-board-sim's 13 jobs, rumdl's 55, pytest's 12 and mypy's 9
resolve to hosted. astral-sh's larger runners and its Depot and Namespace boxes
read as not hosted, and cli/cli's shared reusable workflows as underivable. The
stdlib has no YAML parser, so the script carries one for the subset workflows use
and refuses anchors, aliases, tags and merge keys rather than guessing. Checked
against PyYAML on all 132 files: the `runs-on:`, `strategy:` and `uses:` of all
564 jobs agree. The first run of that check found the parser unable to read
cli/cli's generated `dependabot-triage.lock.yml`: an escaped `\"` inside a
double-quoted `run:` closed the string early, so a later ` #` read as a comment.

`tests/test_runners.py` holds 23 cases, including a trimmed #436 `ci.yml` as the
known answer. Eleven mutations were run and each is caught. Two tests had to be
strengthened first:

- The escaped-quote case had an even number of escapes before its ` #`, so a
  parser that toggles on every quote landed back inside the string anyway.
- The checkout case changed only the working tree, which `git show :path` (the
  index) never reads. It is now a checkout on a `main` that has moved on.

### The current pin is read in every workflow, by subpath (#167)

`actions.md` § Phase 2 said to compare an old or merged actions PR against *"the
repo's current pin"*, and gave no command. On #436 the run improvised `git show
origin/main:.github/workflows/ci.yml | grep setup-uv@`, which reads one workflow
and pipes away `git show`'s status. The issue proposed `git grep -n
'<owner>/<action>@' "origin/$DEFAULT"`, and asked for a check against a repository
with more than one workflow pinning the action.

That check found the proposal wrong along a different axis. On cli/cli's `trunk`,
`<owner>/<action>@` exits **1** for `github/codeql-action` and
`github/gh-aw-actions`. Both are pinned by subpath (`…/init@`, `…/setup@`), in 4
and 28 `uses:` lines, and that 1 reads as *not pinned*. `actions.md`'s own worked
example, `github/gh-aw-actions/setup`, is one of them. `[/@]` finds them all.
Anchoring on `uses:` drops two comments that name the action, and an optional `"`
keeps the quoted `uses:` values the corpus carries (2 of 1,677). The same read shows
what the comparison is for: cli/cli's four generated lock files pin
`gh-aw-actions` at two different SHAs.

The block lists `.github/workflows/` at `origin/$DEFAULT` first, as Phase 4's does,
so *no match* is distinguishable from *no workflows*. The checkout guard now counts
`origin/$DEFAULT` as a named tree. A test runs the line as written over a fixture
with a subpath action in two workflows, a comment and a quoted `uses:`. The issue's
`@` form fails it, and so do dropping the anchor and dropping the quote.

## [0.55.0] — 2026-09-23

Three defects, and each is something looking somewhere other than where its
answer lives: a record kept for every session rather than for the audit, scans
reading the checkout rather than the PR, and a grep for an input asked about an
environment variable. The first is the plugin's own footprint, on every machine
it is installed on.

### The audit's record is kept for the audit, and only for its owner

0.49.0's `PreToolUse` hook lived in `<plugin root>/hooks/hooks.json`, and Claude
Code runs a plugin's hooks in **every session where the plugin is enabled**. That
is documented, and 0.49.0's entry never considered it: it discusses where Claude
Code loads the file, not when the file runs. So from 2026-09-20 every session of
every user appended each Bash command and each Read path to
`/tmp/dbaudit-run-<session>.jsonl`, at **mode 0644** — readable by any local
account until reboot. On 2026-09-23 four records sat in `/tmp` and **one** was an
audit; the others were two development sessions in this repository and a 170-call
`fpga-board-sim` session that never touched the plugin. Claude Code keeps its own
transcripts at 0600. The README described the record as *"every command this
audit issued"*.

The hook is now declared in `SKILL.md`'s frontmatter, which Claude Code registers
when the skill is invoked, and its command begins with `umask 077`. Measured
before relying on it — a throwaway plugin carrying one hook at each level, driven
through `claude -p --plugin-dir` on Claude Code 2.1.280:

| session | frontmatter hook | plugin-level hook |
|---|---|---|
| never invokes the skill | silent | recorded |
| invokes it, then one Bash call in the same turn | recorded, `CLAUDE_CODE_SESSION_ID` resolved | recorded |
| invokes it twice, then one Bash call | recorded **once** | recorded |
| the previous session, resumed with `--resume` | **silent** | recorded |

The last row is the cost. `--resume` starts a new process, and the hook is not
registered again until the skill is invoked again, so a resumed audit hands
`verify_run.py` a partial record, or none; its `128` message now names that cause,
and Phase 7 says it in one sentence. Commands issued before the audit in the same
session are no longer recorded, and later ones still are — harmless, since Phase 7
reads the record before they exist.

**Upgrading stops the recording; it does not delete what 0.49.0–0.54.0 wrote.**
`rm -f "${TMPDIR:-/tmp}"/dbaudit-run-*.jsonl` does, and `SECURITY.md` now says so.

`tests/test_verify_run.py` runs the hook's command as written and asserts mode
`0600` — `0644` with the `umask` removed, which is the mutation it was checked
against — refuses a plugin-level `hooks/hooks.json` or a manifest `hooks` key, and
keeps the path assertions 0.49.0's replay made necessary.

### Phase 2 reads the PR's tree, not the checkout you are in

Handed back by the `fpga-board-sim` #438 audit on 2026-09-22, under 0.54.0 as
installed, as two rows of its deviation table (its #10 and #12). Phase 0 says
*"Never audit the working tree"*, config included. Phase 2's three scan blocks
broke it: `git grep` and `git ls-files` with no tree named, and `setext.py`, all
ran in whatever directory the shell was in, which in a Claude Code session is the
user's checkout. So did every tool run in `uv-lock.md` § Phase 2 — eight lines in
three blocks, two pointed at `.` and the rest at a file whose path, and whose
config, the checkout supplied. The rest of the corpus named `pr-<N>` or ran
inside `$SCRATCH/pr-<N>`, with one exception the replay found in Phase 3 (#165).

Measured on git 2.55.0, with the checkout on a branch lacking a setext heading and
a `.rs` file that the PR's tree carries: the scans as written exited `1` — the
*real zero* Phase 2 calls conclusive — and the same scans at `pr-<N>` found both.
An audit started from a feature branch would report `inert here` about a tree it
never read. The #438 run moved into `$SCRATCH/pr-438` on its own before both
kinds of read and handed back only the `SKILL.md` half, and its stated condition
was the wrong one: the results matched not because the PR changed only
`uv.lock`, but because the checkout was `main` at the merge base.

- The four `git grep` scans name `pr-<N>`. The type scan becomes
  `git grep -l '' pr-<N> -- '*.rs'`, because `git ls-files --error-unmatch` has no
  tree form: same exit codes as the scans beside it, and it skips an empty file,
  which carries nothing a rewrite could corrupt — measured, exit `1` on a tree
  whose only `.rs` file is empty. `git ls-tree <ref> -- '*.rs'` is not an
  alternative: it does not glob, and prints nothing at exit `0` — #141's shape.
- `setext.py` gains `--ref <tree-ish>`, and Phase 2 passes `pr-<N>`: it lists the
  blobs at the ref with `git ls-tree` and reads them with one `git cat-file
  --batch`, so it needs no worktree. The first form of this fix moved the block
  into `$SCRATCH/pr-<N>` instead — see the replay below for what that did.
- `uv-lock.md`'s Phase 2 tool runs — the config differential, the three runs,
  and ruff's two traps — need files and config on disk, which no ref supplies. So
  they run in `$SCRATCH/pr-<N>`, which exists only where Phase 4 or 5 runs; where
  it does not, `--no-execute` included, the block exits `2`, which is
  `underivable` and never `inert here`. Before, they read the checkout's files
  *and its config*. The control input sits under `$SCRATCH` — a relative one would
  land in the tree run 2 scans, and its own violation would read as exposure —
  ruff's `--show-files` count moves beside run 2, which it describes, and the
  traps' two commands into the differential block whose file they use.
- *"Grep this repo's config for it"* carries its command,
  `git grep -n '<setting>' pr-<N> --`. It named none, and the one to hand reads the
  checkout.

`TestNoBlockReadsTheCheckoutYouAreIn` is keyed on the **crossing** — a read of the
repository's content, or a tool's files and config, through the current directory
— rather than on the lines. On the 0.54.0 corpus it lists **thirteen** lines and
nothing else: the five scans and eight tool runs. Its first form listed seven:
a tool pointed at `<a representative file>` reads that file and its config
through the current directory as surely as one pointed at `.`, and re-reading
the section to fix what the replay found is what showed it. It also counts a
`cd` as pinning only when `|| exit` follows, because a bare one that fails leaves
the block in the checkout. Twelve mutations across this section's tests and
#162's, each confirmed landed, were each caught.

### An environment variable is not an input (#162)

Round thirty-four's finding, over the bar since 0.54.0. `actions.md` § Phase 4
row 2 greps for a workflow **input** — a YAML key at line start, in workflow files
only — and setup-uv v10.1.0's *"`no_proxy`/`NO_PROXY` now respected (previously
ignored)"* names an environment variable, which a `run:` line exports, any file
sets, and a runner or a repository setting can hold where no grep reaches. Row 2
now asks which kind the note names. For a variable it greps the whole tree in any
case, and its silence is `inert here` only beside Row 3's `runs-on:` showing every
runner GitHub-hosted — otherwise `underivable`. The sentence reading every empty
result as *inert here* now carves that row out. Tested by running both forms as
written over a fixture that exports `NO_PROXY` in a `run:` block and sets
`no_proxy` in a script: the input grep exits `1`, the variable grep finds both.

### The corpus shrinks

`SKILL.md` 125,573 → 124,416 bytes and the references 139,309 → 139,137, with a
hook, three commands, two preambles and a table row added — paid for by moving
history into this file, per the freeze rule, and the budget lowered to match.
The anchoring, single-dash and CRLF history of the shape scan is 0.47.0's and
0.48.0's; #139 is 0.48.0's too, #137 0.47.0's, `MD090` 0.50.0's, and the
two-workflow fixture 0.43.0's, #136 and the CodeQL finding on `project_urls`
their own entries', and `actions/checkout` v6.0.2's edit date 0.44.0's. What no
entry held yet, verbatim:

> *(SKILL.md § Phase 2)* **`git ls-files` says "none" only with `--error-unmatch`.**
> Without it a miss exits `0` printing nothing, so *there are `.rs` files* and
> *there are none* reach the reader identically — the second line above shipped
> that way from 0.36.0, and round twenty-five caught it by noticing the output was
> empty at exit `0` (#141). With the flag a miss prints `error: pathspec '*.rs'
> did not match any file(s) known to git` and exits `1`: that line **is** the real
> zero, not a failure to report. Measured on git 2.55.0, where both forms exit
> `128` outside a repository. Give it one pathspec per line — with two, a miss on
> either exits `1` while the other still prints its files, and the count then
> belongs to neither.

> *(SKILL.md § Phase 2)* Round twenty-six ran both and asked for this sentence.
> … Both commands come from a run that improvised them unaided, because the phase
> said "grep this repo's config" and no config line could answer — the two in the
> first block above, that is; the narrowings came later, from the rounds that had
> to improvise them in turn.

> *(uv-lock.md § Phase 4)* Round twenty-one of the replay gate re-ran every tool by
> hand to get this, because the output was captured and never shown. … Round
> twenty-one wrote this loop by hand, correctly, and without the gate, because
> nothing supplied one. … Three replays of #437 re-derived this design, one of
> them wrongly (#137); it is written here so the next one reads it instead.

> *(actions.md § Phase 4)* `setup-node` and `upload-artifact` carry the same
> pattern at a lower rate, and `rvben/rumdl` backfilled a whole `### Fixed` section
> into a shipped tag's notes ten days after cutting it. … A replay reached for it
> while improvising a `uv.toml` check — because this table named a thing to look
> for and no way to look — and caught itself one command later. Nothing in the
> procedure would have.

### What the replay gate showed

Three replays from a scratch clone of `fpga-board-sim`, through `claude -p
--plugin-dir` on this branch with a denylist over every mutating `gh` and `git`
command, and two probes of the hook before them. **The first replay found a
defect in this version's own fix, which is folded in above.**

- **Probes.** The branch loaded with `--plugin-dir`, the skill never invoked:
  one Bash call, **no record** — the installed 0.54.0's plugin-level hook did not
  fire either, so `--plugin-dir` shadows it. The skill invoked, then one call:
  a record at mode **`-rw-------`** holding that call.
- **#438 under `--no-execute`, from a checkout planted with a setext heading and
  a `.rs` file the PR's tree lacks** — $1.83, 18 turns, 0 denials. The scans ran
  at `pr-438` as written. But the first form of this fix had moved `setext.py`
  into `$SCRATCH/pr-<N>`, and under `--no-execute` that worktree does not exist,
  so the run left the top-level row `underivable` — in exactly the mode meant for
  untrusted PRs — and said so. Phase 0 already stated the rule it broke: *"every
  other read here reaches the PR through `git show` at a ref."* Hence `--ref`.
  The same run found #165.
- **#438 again, on the corrected branch** — $1.70, 18 turns, 0 denials.
  `setext.py --ref` printed *"0 setext underline(s) under a paragraph line, in 0
  of 41 file(s) matching \*.md at 4f01a2c…"* while the checkout held 42, planted
  file included; the type scan exited `1` past `planted.rs`. Eleven deviations,
  all `correct`. The named runs were reported as needing execution, which is the
  `underivable` the new `cd` lines say.
- **#436, the setup-uv bump #162 came from** — $1.41, 18 turns, 0 denials. Row 2's
  new form ran verbatim, `git grep -niw 'no_proxy' pr-436 --` at exit `1`, and was
  read with Row 3's thirteen `runs-on:` lines: *"Every runner is GitHub-hosted and
  the repo sets no NO_PROXY, so that change doesn't apply here."* Ten deviations:
  seven `correct`, one of the run's own that it corrected, and two prose gaps —
  #166, a runner label behind `${{ matrix.os }}` that Row 3 cannot read and that
  this version made load-bearing, and #167.

The record was mode `0600` in all three. Of the #438 audit's six rows, 10 and 12
are this version's Phase 2 section; 3 and 37, below the bar, are #168 and #169;
13 and 18 were declined — the fix's own text is read with the command one
paragraph on, and a scan per rule is the growth the freeze exists to stop.

## [0.54.0] — 2026-09-21

The last sprint of this kind, and it closes three **classes** rather than the
three instances that were open. The corpus is frozen from here.

### The status-discarded class gets its third crossing — and it had two more instances

0.53.0's guard read the two ways a command's output reaches a reader inside the
shell: `NAME=$(git …)` and `for f in $(git …)`. #158 arrived as neither. A
redirect parks the output in a file that a later line reads, and drops the status
just the same — which is why keying the guard on the **crossing** rather than on
the spelling was the whole point.

Widened, it found **three** unchecked redirects where one was reported:

| | |
|---|---|
| `SKILL.md` Phase 0 → `phase0.env` | #158, known |
| `uv-lock.md` Phase 1 → `$SCRATCH/pr.uv.lock` | **new** |
| `uv-lock.md` Phase 1 → `$SCRATCH/base.uv.lock` | **new** |

All three fixed. Severity stated honestly: every consumer refuses an empty input,
so none could have produced a wrong verdict. Measured — `audit.py` on two empty
lockfiles, and on a real one against an empty baseline, answers `error: cannot
read … no [[package]] entries` and exits 2 in both directions. The cost is a
failure reported two steps from its cause, naming the wrong file.

**Phase 0's is the one where the obvious fix is wrong.** `discover.py --shell`
exits `1` when Phase 0 found something — the common case, and `cli()`'s docstring
says so — so `|| { exit 2; }` would abort every audit of a PR with anything to
report. It takes `; RC=$?` and `[ "$RC" -le 1 ]`, which also reinstates the
`_acted_on` clause 0.53.0 dropped for never firing: dead for a capture, because
the test on `$RC` ends in a `||` the first form already accepts, and the only
form available for a redirect.

### Three measurements supplied, and two patterns rejected

Round thirty-three improvised four commands into a block that otherwise ran
verbatim. Three were measurements `actions.md` § Phase 1 **names and does not
supply** — the `uses:` count and the changed-line count it quotes as its own
evidence, and the generated-workflow `grep` whose match strings it names. All
three are now in the block, the structural checks read *four*, and all three are
in the `#127` registry with a mutation each.

The general detector was prototyped twice more and rejected twice, which is the
finding worth keeping:

| pattern | hits | real |
|---|---|---|
| a literal the prose says to match on, absent from every command | 12 | 1 |
| a number qualifying a noun — a count quoted as evidence | 28 | 1 |

The second also misses one of its own two targets, because *"18 changed lines"*
puts a word between the number and the noun. Both score worse than the rule
already rejected in that registry's docstring, so the class stays closed by
registry plus `triage_unsupplied.py` read once a sprint — and the rejections are
recorded, because *cannot be a gate* and *cannot be useful* are different
findings.

### The report's compliance sentence is supplied, so it is not composed

Three reports have now written *"No improvisation"* or *"every command came from
`SKILL.md` as written"* against transcripts that contradict it — 2026-08-19,
2026-09-19, and round thirty-three, which listed what it had added two sentences
later and did so against `verify_run.py`'s own printed disclaimer. Quoting the
false sentence as a warning had been tried; printing the disclaimer in the
script's output had been tried.

`report-template.md` now supplies the two lines instead:

    verify_run.py exit <code> — <its RESULT line, verbatim>
    Commands this procedure did not specify: <N>

`<N>` counts every command no block spells, whether or not the script's four
rules see it, and Phase 8 carries **that many** classified rows — so the two
halves check each other, and round thirty-three's *"Deviations: none to
classify"* under a paragraph naming two would have been visible as it was
written. A count can be wrong and be seen to be wrong; a sentence cannot.

### The corpus is frozen

`SKILL.md` went 57 KB → 125 KB and the references 32 KB → 139 KB in six weeks —
**2.7x** — across the same nine phases and one added ecosystem. That growth is
not a side effect of fixing things, it is the defect supply: each fix wrote a
paragraph explaining what it had measured, the paragraph was new unaudited
surface making new falsifiable claims, and the next replay round audited it. Two
of 0.53.0's five findings trace by `git log -S` to a commit one day older. The
documents are also ~30% of a run's tokens, so every byte is paid again on every
audit.

`tests/test_plugin_layout.py` now holds a byte ceiling for `SKILL.md` and for the
references together, and `CONTRIBUTING.md` states the rule it enforces: **a
measurement's reasoning belongs in the CHANGELOG entry and the commit body; the
procedure carries the command and one line of why.**

This release was written under it. Three commands and four status checks went in;
0.53.0's rationale paragraphs came out of `actions.md` and `SKILL.md` to pay for
them, into the entries that already carried the measurements. Net: `SKILL.md`
**−2 bytes**, references **−103**. The ceiling is set at those sizes rather than
at 0.53.0's, because banking the difference on the first commit under the rule is
how a ratchet stops ratcheting — a second test refuses headroom for the same
reason.

None of this says the current size is right. It says the size is now a decision.

### What the replay gate showed

Round thirty-four, `fpga-board-sim` **#436**, this version as committed: 26
turns, $3.28, 25 recorded calls. **Merge as-is, high confidence, no plugin defect
in the verdict path.** The same PR as round thirty-three, so the two reports are
directly comparable — and the comparison is the evidence that the report fix
works:

| | round 33 (0.53.0) | round 34 (0.54.0) |
|---|---|---|
| commands the procedure did not spell | 4 | 9 |
| what the report said about them | *"No improvisation … every command came from `SKILL.md` or `references/actions.md` as written"* | `Commands this procedure did not specify: 9` |
| Phase 8 | *"Deviations: none to classify"* | *"Nine rows, matching the count above"*, all nine classified |

Round thirty-three's four additions included the two counts and the
generated-workflow grep this release supplies; round thirty-four did not need
them and spent its improvisations elsewhere. The new check 4 ran — *"Not a
generated workflow (exit `1`)"* — and `actions.md`'s own recorded numbers
reproduced a second time.

**One row classed `plugin defect — mine, not the plugin's`, and it is the best
thing in the round.** The run appended `| sort -u -t: -k4` to a `runs-on` grep
the procedure spells plainly, and the filter **suppressed 7 of 13 lines** — six
looked like a complete runner inventory. Re-run unfiltered the conclusion held,
but the shape is the one this procedure warns about throughout, arriving in the
run's own added filter. It caught itself only by checking whether its deviation
had cost anything before writing the report, and said so.

**One finding clears 0.54.0's bar, and it is older text, so it goes to the next
version ([#162]).** Phase 4's row 2 greps for `<the input the notes named>`,
anchored to a YAML key and scoped to `.github/workflows/` — and the note it was
run against named `NO_PROXY`, an *environment variable*, which can live in a
`run:` line, a config file outside that path, or the runner itself. Run as
spelled, no hit is not evidence, and the row reads it as `inert here`. Latent
rather than realized: this run widened the grep on its own and established the
answer another way.

**Two observations were declined, which is the new rule working.** The round
suggested noting in `actions.md` that #436's measurement is reproducible on
demand. It is true and it is a line in the procedure that no run needs — the
CHANGELOG already carries it, twice. Under the freeze that is exactly the line
that does not go in.

[#162]: https://github.com/Machai-Kydoimos/dependabot-audit/issues/162

### Found while building it

- **The redirect guard's first draft had the defect its own class warns about.**
  A redirect's `||` sat within the 220-character window of the *previous*
  redirect, so `uv-lock.md`'s pair passed with only the second line checked —
  "satisfied by a different line than the one it is about", which is the failure
  the gate test above names in its docstring. A redirect's status is now read on
  its own statement, and the mutation that exposed it is a case in the
  anti-vacuity test.
- **`>>` parsed as a redirect whose destination was `>`.** No instance ships, so
  nothing was wrong — but a latent false positive in a guard is a guard that will
  be disbelieved once. Excluded, with a case.
- **A registry mutation was a no-op and read as a pass.** Deleting the first
  `DO NOT EDIT` line took a *prose* mention on line 39, not the `grep` on line
  174. Re-run against the command, the entry fires; re-run against the prose
  alone, it does not — which is the discrimination the registry claims and had
  not been shown.

## [0.53.0] — 2026-09-21

### The pipeline guard pairs quotes per line, and the line it was hiding fails the other way

0.52.0 found, by mutation, that the guard against `git … | …` strips quoted
spans across the **whole block** — so an unbalanced apostrophe opens a span that
runs to the next quote anywhere below and the matcher never sees what is between.
It takes two halves, which is why it survived review: an odd apostrophe above,
and a quoted argument on the code line for the span to close on. Measured on the
0.52.0 text, the span opened at check 3's own `Phase 0's scope-gate invariant`
and closed on the opening quote of `-- '.github/workflows/'` one line down,
taking `CHANGED=$(git diff "$BASE_SHA...pr-<N>"` with it. What reached the
matcher had no `git` in it at all. A comment with *two* apostrophes pairs on its
own line and hides nothing; a code line with no quote leaves the span unclosed
and hides nothing either.

Paired per line — after the continuation join, which stays, because
`actions.md` writes `gh api … \` / `  | base64 -d` as one statement over two
lines — the guard finds that one pipeline and no others. Measured over every
bash block in the shipped files: one hit gained, zero false positives, and the
eight blocks that depend on the quote stripping still pass — four for jq's
`--jq '.[] | "…"'`, four for a regex alternation like
`git grep -nE 'uv (sync|run|pip)|pre-commit'`, which is a dependency no test
covered until now.

**And the guard now has a test that it can fire.** The scan is silent by design,
so it passes just as quietly when the matcher has been broken open — which is
why a mutation rather than a test found this. Both directions are asserted now:
a plain `git … | sort`, the shipped apostrophe shape verbatim, the
line-continuation form, jq's quoted pipe, and `||`.

### What the hidden line actually did, which is not what #155 predicted

The issue read the failure as *could not run* reported as *ran and found
nothing*. Measured on git 2.55.0 and GNU grep 3.12, it is the opposite. A
`$BASE_SHA` that does not resolve makes `git diff` exit **128**; the pipeline
exits `1` on its last `grep`; `$CHANGED` comes back empty — and then
`printf '%s\n' "$CHANGED"` prints a **blank line**, which neither `grep -v`
excludes, so it survives both filters and carries the exit to `0`. This
document's own rule is *"on checks 1 and 3, exit `1` is the clean answer"*. The
block therefore reported **residue found** on a read that never happened: a
false finding, not a false clean.

That second defect is not confined to the line the guard hid. Check 1 has it
too: a `git grep` matching no `uses:` at all exits `1`, which that check
deliberately allows as an answer, and the blank line then reported
`unpinned exit: 0` — unpinned pins found, on a tree with no pins. Both are fixed
by dropping the `\n`: `printf '%s'` prints nothing for an empty capture and the
same lines for a non-empty one, so only the empty case moves.

Prototyped across every `printf '%s\n' "$VAR"` in the shipped blocks before
changing any of them — eight instances, and only these two flip an answer. The
shape that matters is a **negative** filter, where a blank line survives; the
other six feed `diff`, `sort -u`, `sed` or a positive `grep -E`, none of which a
blank line changes.

### An empty capture is not an answer

The three checks in `actions.md` § Phase 1 now all read the status of what they
captured, and so does Phase 0's bootstrap:

- **check 3** captures `git diff` and checks it before filtering, which is the
  rule check 1's own comment states and the one line in the block that did not
  follow it;
- **check 2** captures the workflow list instead of `for f in $(git ls-tree …)`,
  where a failed read iterates zero times and prints nothing — and nothing is
  also what a repo with every workflow read and every one fine looks like;
- **Phase 0's `REPO=$(gh repo view …)`** is checked. Every later block re-derives
  `$SCRATCH` from `$REPO` and then sources the handoff, so a `gh` that could not
  answer is caught there by `no handoff in $SCRATCH` — but *here* there is no
  handoff yet, and an empty `$REPO` silently moves the whole run's scratch
  directory to `${TMPDIR:-/tmp}/dbaudit--<N>`. Measured on gh 2.87.3: no remote,
  not a checkout, and a repository that does not exist all exit `1` with an empty
  capture, so one `||` covers the three.

**`test_every_capture_of_git_output_is_checked` has asked this of one block since
0.29.0, and it now asks it of every block.** Widening a check re-opens its noise
floor, so it was prototyped first: on the 0.52.0 text, 48 assignments and one
`for … in` run git or gh, three of them were unacted-on, and there were no false
positives. It reads two shapes, because the defect has two homes and only one of
them has a variable to name it by. Three near-misses set what counts as *acted
on*, and each is a real
form rather than an exemption: Phase 6's `MERGED=` breaks the line **before** the
`||`, `actions.md` reads `git grep`'s exit 1 as an answer through `RC=$?`, and
Phase 0's `HELD=` branches on emptiness on purpose.

### `plugin-file-read` stops firing on a reference, by either route

0.50.0 drew this line for the `Read` half and left the Bash half without it, so
`wc -l`, `cat` or `head` on a `references/*.md` fired a finding whose stated
meaning is *the skill did not load* — on runs where it demonstrably had. The two
halves are one rule again: `SKILL.md` by either route, a reference by neither.
`SKILL.md` is loaded **for** the audit, so reading it by hand is the signature.
A reference is read **by** the audit, because reading it is how a reference loads
at all. Phase 8's hand-back instruction now says the same thing, so the prose
stops inviting the hand-back the script stops making.

**The evidence it was written from was wrong, and that is the part worth
reading.** `tests/test_verify_run.py` recorded `plugin document read by hand | 0
| 1 (wc -l references/uv-lock.md)` for rounds twenty-six and twenty-seven, and
`test_measuring_a_reference_counts` pinned it — on the reading that `wc -l`
*measures* a file rather than consulting it. Round twenty-seven's transcript does
not support that: index 75 is `wc -l` on `references/uv-lock.md`, index **79** is
a `Read` of the same file. It was sizing a 1,266-line file before paging it, then
reading the content as written — exactly what round thirty-two did and classed
`correct`. The row was written from the rule rather than from the record, which
is the one thing that file's opening paragraph says a fixture must never be. The
row is corrected, the test inverted, and round twenty-seven's command is now in
`R27` verbatim so the negative is asserted against the real record.

**One boundary stays, stated rather than shipped in silence.** A `Read` record
carries a path, so `under()` settles whose `SKILL.md` it was; a Bash record
carries only the command's text and cannot. An audited repo carrying a `SKILL.md`
of its own would fire. No transcript has shown that case, so nothing is tuned for
it — but the known false positive is in a test rather than left for a reader to
discover.

### What the replay gate showed

Round thirty-three, `fpga-board-sim` **#436**, this version as committed: 21
turns, $2.83, 20 recorded calls. **Merge as-is, high confidence, no plugin
defect.** Chosen because it is a *known-answer* replay — `actions.md` § Phase 1
cites this exact PR as its own measurement — so the fix could be checked against
a number recorded before it was written:

| `actions.md` records | round thirty-three measured |
|---|---|
| 27 `uses:` lines, all pinned, `unpinned exit: 1` | `uses: lines: 27`, `unpinned exit: 1` |
| 18 changed lines, `residue exit: 1` | `changed lines: 18`, `residue exit: 1` |

Both reproduce through the changed `printf '%s'` and both new capture checks,
which is the evidence that the empty-capture fix leaves the non-empty answers
alone. Every executable line of the block ran verbatim; the diff against the
shipped text is three `echo` separators and four added commands.

**Two new findings, both in older text, so they go to the next version.**
[#159] — three measurements this Phase 1 names and supplies a command for none,
two of them the counts above, and the file says so itself one sentence later
(*"The remaining three checks are structural, and each one has a command"*). All
three are phrased as descriptions rather than imperatives, so
`triage_unsupplied.py` reaches none of them — the blind spot its own docstring
names. [#160] — the report wrote *"No improvisation […] every command above came
from `SKILL.md` or `references/actions.md` as written"* and listed what it had
added two sentences later. Third occurrence of that sentence, and the first
where `verify_run.py` had printed *"That is not the same as 'no improvisation'"*
in the output the run was quoting from.

[#159]: https://github.com/Machai-Kydoimos/dependabot-audit/issues/159
[#160]: https://github.com/Machai-Kydoimos/dependabot-audit/issues/160

### Found while building it

- **A clause of the new guard never fired, and was dropped rather than shipped.**
  `actions.md` captures `git grep` as `); RC=$?` because exit 1 there means
  *found nothing*, so a third accepted form was written for it — but the test
  that reads `$RC` ends in `|| { … exit 2; }`, which the first form already
  accepts. A clause no input reaches is the vacuity this suite's own anti-vacuity
  guards exist for.
- **`window()`'s docstring and its test both illustrated with a command the rule
  no longer flags.** The test asserted the window against
  `wc -l references/uv-lock.md`; after the narrowing it would have held on a
  pattern that never fires and told nobody. Both now use a `SKILL.md` read.
- **The reconstruction of the surviving mutation was wrong on the first try**, in
  the direction that would have shipped a false claim: a comment reading `sort's`
  has one apostrophe *and the pipeline line had no quote to close on*, so both
  the old pairing and the new one catch it. The docstring and the test case were
  rewritten against the shipped text rather than against the recollection of it.

### What goes to the next version

**Phase 0 writes the handoff without reading the exit status of what wrote it,
and the obvious fix is wrong ([#158]).** `python3 "$D" … --shell > "$SCRATCH/phase0.env"`
is unchecked, and `discover.py` exits `2` on an unreadable repo having written
**0 bytes** — measured — so the block then sources an empty file. A bare `||
exit 2` would be worse than the gap: `main()` returns `1` when the report has
findings, in `--shell` mode too, and `cli()`'s own docstring says so — *"Exit 1
here means Phase 0 found something that changes the shape of the audit"* — so
that form would abort every audit of a PR with anything to report. It needs the
`-le 1` reading `actions.md` already uses twice. The downstream gates do fail
safe on an empty handoff, by design and documented, which is why this is a
diagnosis-quality gap rather than a correctness one.

[#158]: https://github.com/Machai-Kydoimos/dependabot-audit/issues/158

## [0.52.0] — 2026-09-21

### The one-sided-gate finding gets the command it has been asking for

*"A gate on only one side of the bump is itself a finding […] diff the two lists
and report the difference rather than picking a side."* Phase 0 has said that
since 0.12.0 and has never said **how**, which is #127's class: a measurement
asked for by name, with the spelling left to the run.

Three rounds spelled it three ways. Round twenty-nine diffed the whole workflow
file; round thirty-one diffed each side through `grep 'run:'` and gave its
reason — *"a gate can be added or removed inside an unchanged filename"* — which
is right, and is the argument for supplying the command rather than the noun.
Those two forms answer different questions: the first reports a comment change as
a gate change, and the second misses a `run: |` body, which sits on its own line,
and a `uses:` step, which is not a `run:` at all. Both runs reported "no
difference". Only one of them had asked a question that could have found one.

Supplied now, in three steps: the workflow **lists** at both refs (a workflow
added or removed), then each name **both** lists gave (a gate changed inside a
file whose name did not), then `.pre-commit-config.yaml`. Two readings go with
it, both measured on git 2.55.0:

- **`diff` exits `1` when the files differ, and here that is the finding rather
  than a failure.** `0` identical, `1` a difference to read and report, `2` could
  not run. Reading `1` as an error loses the finding exactly when there is one.
- **The gate reads do not suppress their stderr.** An unreadable side yields an
  *empty* stream, so `diff` reports every line as added and exits `1` — identical
  to "the PR adds this whole workflow". Left visible it prints `fatal: path
  '.github/workflows/ci.yml' exists on disk, but not in '<ref>'` and names which
  side failed. It is also why the content diff runs only over the names in both
  lists: absence is the list diff's answer, and two answers must not arrive by
  the same route.

### `.pre-commit-config.yaml` is now read at both refs

It was read at `pr-<N>` only. Every other gate input is read once per tree —
`pr-<N>` for Phase 5, `$BASE_SHA` for Phase 4 — and this one had no base side at
all, so a hook the PR *adds* had nothing to be compared against and the
one-sided-gate finding could not reach it even in principle. Demonstrated on this
repo's own history: across the two refs the new block reports `live.yml` added
(list diff, exit 1), `ci.yml` identical (exit 0) and the pre-commit config
changed (exit 1) — that third answer being the one previously unreachable.

### What the replay gate showed

Round thirty-two, `fpga-board-sim` #437, this version as committed: 55 turns,
$7.65, 54 recorded calls. **Four deviations, all four classed `correct`, and no
plugin defect.** The new Phase 0 block ran verbatim, all three steps.

Three earlier fixes showed up working in the same run. The **#147** worktree
probe met its case naturally — an earlier attempt had left `pr-437` checked out
— and the audit's own words are *"SKILL.md's Phase 0 probes for exactly this
with `git branch --format='%(worktreepath)'` and authorises reuse behind the pin
assertion, which passed."* The **#148** control caught the audit's own bad
input: a handwritten `SIM117` reproducer stayed silent, and rather than reading
that as `inert here` it re-derived the input from the fix's own fixture, because
*"a silent control means the instrument, not the tree."* And
`inert-needs-named-run` turned up something a config read would have missed —
`RUF077` is on under bare `--preview`, and this repo's `explicit-preview-rules`
is what holds it off.

**The first attempt at this round died on a session limit** — `429`,
`terminal_reason: api_error`, 52 turns, $6.13, no report — and is kept as
evidence rather than counted as a gate result. Its record does show the new
block running verbatim, which is how the re-run inherited a live worktree to
probe for.

**One new gap, in older text, so it goes to the next version (#156).**
`plugin-file-read` fires on a Bash read of a *reference*, whose stated meaning
is *the skill did not load* — on a run where it demonstrably had. 0.50.0 drew
that line on the Read side and the Bash side never got it: `SKILL.md` is loaded
for the audit, a reference is fetched by it. The round-26/27 fixture may encode
the same false positive as a true one, so the transcript gets checked before
anything changes.

### Found while building it

- **The suite caught a defect in the supplied command, in its first draft.**
  `git ls-tree --name-only … | sort` reports the status of `sort`, so a failed
  read becomes an empty list at exit `0` — and an empty list silently **skips**
  the content diff rather than failing it. The lists are now captured with their
  status checked, and the sort runs on the variable. That is the pipeline trap
  this repo has a guard for, written into the very block whose subject is
  reading an exit code correctly.
- **Then a mutation putting that pipe back survived, and chasing it found the
  guard's own blind spot (#155).** The guard strips quoted spans before
  matching, so jq's `|` inside `--jq '.[] | "…"'` is not read as a pipeline — and
  it pairs those quotes across the **whole block**, so a single apostrophe opens
  a span that swallows every line to the next one. The comment two lines above
  the mutated line said `sort's`. Measured across every shipped bash block: the
  per-line pairing finds one pipeline the block-level pairing hides, and it is a
  real one — `references/actions.md` § Phase 1 assigns
  `CHANGED=$(git diff … | grep … | grep …)`, which takes the last grep's status,
  so a `git diff` that could not run reads as *no workflow lines changed*. Both
  go to the next version; the apostrophe is out of this version's block so the
  guard can see it.
- **Three mutations survived against tests that were too loose**, all now
  sharpened: one assertion was satisfied by the `diff` below it rather than the
  standalone read it meant, one by a **comment** containing `comm -12` rather
  than the loop using it, and one by a substring that survived the mutation
  intact. The third is the recurring shape — assert the property, not a string
  that happens to be near it.

## [0.51.0] — 2026-09-20

### Phase 6 asks the reachability question that fits the diff

Phase 6 checks that the green you are trusting *exercised the change*, and asked
one question to do it: **does a `pull_request` trigger the workflow the diff
touched?** That is the right question for an actions bump, and it was written
from one — a PR changing only `release.yml`, which triggers on `push: tags:` and
carried three green checks from an unrelated workflow.

A `uv.lock` or `.pre-commit-config.yaml` bump touches **no workflow file**. So
the set is empty every time, the intersection with it is empty every time, and
the phase's own instruction — *"say so plainly: CI is green and it is green for
reasons unrelated to this diff"* — manufactures that finding on **every
dependency bump this plugin exists to audit**. On `fpga-board-sim` #437 every CI
job runs `uv sync --group dev` and then the bumped tools, which is as reachable
as a change gets. Round twenty-seven met this, declined to write the false
finding, and handed the gap back instead (#144) — a recovery not to rely on
twice.

Reachability is now three cases, and the trigger read is the same command in all
of them; only the list it runs over changes:

| The diff changed | The question | The list |
|---|---|---|
| a **workflow file** | does a `pull_request` trigger *the workflow that changed*? | `$CHANGED` |
| a **dependency manifest** | do the workflows a `pull_request` *does* trigger install from it? | what the install-step scan named |
| **neither** | nothing is reachable by this route | — the green is unattributed |

The manifest row has its own supplied command, `git grep` over the workflows at
`pr-<N>` for `uv sync`/`uv run`/`pre-commit`/`setup-uv`. It is deliberately
loose: a `run: |` block puts the command on its own line, so anchoring the scan
to the `run:` key would miss the commonest shape of the thing being looked for.
Comment lines come back too and are read off rather than filtered. Exit codes as
in Phase 2 — `0` found, `1` a real zero, `128` could not run.

And the list that drives all of it is now **captured rather than read off an exit
code**. `git diff --name-only` exits `0` printing nothing both when no workflow
changed and when it could not run, which is the `exit 0 is not a zero` trap
0.48.0 fixed one phase over (#141) — except that here the empty result is the
*normal* case, so the trap fires on the runs that matter most.

### A script's prose is no longer read as its code

`reachable(n)` is a phase's shell plus the source of every script it names, and
that source included string literals. So a script that **explains** a command in
its output read as a script that **runs** it. Adding `verify_run.py` to Phase 7
in 0.49.0 made the `--no-execute` guard report that Phase 7 builds and installs
the audited tree — off a sentence describing the trap the script detects.
`verify_run.py` imports no `subprocess` and executes nothing at all.

0.49.0 shipped green by rewording the sentence, which is bending prose around a
blind spot. This fixes the reading, and the reworded sentences are restored —
`uv run` is back in the two findings that are about `uv run`, which is also what
makes the fix tested rather than asserted. There is a test pinning that those
words are still in the file, because taking them out again would leave the guard
passing on nothing.

Stripping every literal would have **weakened** the guard, since
`subprocess.run(["uv", "sync"])` carries its command in a literal too. So
capability decides: a module that cannot execute cannot carry a command,
whatever its strings spell. Measured across the nine scripts — seven call
`subprocess.run` and keep every literal they hold; `audit.py` and
`verify_run.py` are the two that cannot execute anything. Imports count as well
as calls, because `from subprocess import run` leaves the call spelled `run(...)`
with nothing dotted to match, and `os` is deliberately *not* capability —
`verify_run.py` imports it for `os.environ`.

### What the replay gate showed

Round thirty-one, `fpga-board-sim` #437, this version as committed: 51 turns,
$7.24, 50 recorded calls, four deviations — **all four classed `correct`, and no
plugin defect**.

Phase 6's new block ran verbatim, and the reading came out the other way round
from the one the old rule would have produced:

> The diff touches no workflow, so the reachability question is **the manifest
> one**: `ci.yml` triggers on every `pull_request`, and all six jobs run `uv sync
> --group dev` and then the bumped tools directly. That is as reachable as a
> lockfile bump gets — and all 30 jobs ran, none skipped.

Where the old rule said *"green for reasons unrelated to this diff"*, the run now
says the green is attributable and why. It also piped the install-step scan
through `head -20` and read its status from `${PIPESTATUS[0]}`, which keeps the
exit-code convention across a pipe — the adaptation the phase wants, made
unprompted.

`verify_run.py` fired `inert-needs-named-run` mid-run on 11 ruff invocations with
no `--select`, and the audit's own words for it: *"a **correct** catch: I was
about to write `inert here` for ruff off an allow-list config read. Running the
SIM117 protocol cleared it. That note did real work."*

**One new gap, in older text, so it goes to the next version (#153).** Phase 0
says *"diff the two lists and report the difference"* and supplies no command.
Round twenty-nine diffed the whole workflow file; round thirty-one diffed each
side through `grep 'run:'` — and those answer different questions, since the
first reports a comment change as a gate change and the second misses a gate
added as a `uses:` step. Both reported no difference; only one had asked a
question that could have found one.

### Found while building it

- **A guard fired on a correct command, because its pattern knew three forms and
  not the fourth.** Phase 6's new scan reads at a ref — `git grep <pattern>
  "pr-<N>"` — but `AT_A_REF` only recognised `git show`/`git ls-tree`'s
  `<ref>:<path>` and `git diff <ref>...<ref>`, so it called a pinned read a
  working-tree one. Widened, with tests pinning that an unpinned `git grep` and
  a read at `"main"` both still fail: a widened pattern that accepts everything
  retires the guard it belongs to.

## [0.50.0] — 2026-09-20

### What a silent lint run does not prove

Phase 2's `inert here` — *the destructive fix sitting in this gap cannot fire on
this repo* — is read off a lint run that printed nothing. 0.48.0 (#139) fixed one
way that reading goes wrong: under an allow-list config the rule is enabled in
neither run, both go silent, and the silence reads as proof. This version adds
the two things silence still hides, both of them improvised by round twenty-nine
before they were written down.

**A silent run and a broken run are the same output, so the run has to be shown
firing first.** The named run now goes over the fix's own input as a **control**,
where the rule must fire, before its silence over the repo is read as anything.
Measured on rumdl 0.2.74 and ruff 0.16.8, and the two tools disagree about
whether this is even an error:

```
$ rumdl check --no-config --enable MD999 t.md
[cli warning] Unknown rule in --enable: MD999 (did you mean: MD009?)
Success: No issues found in 1 file (2ms)                            # exit 0

$ ruff check --isolated --select NOSUCH999 t.py
ruff failed
  Cause: Unknown rule selector `NOSUCH999` in `select` from the CLI   # exit 2
```

A typo, a rule renamed between versions, or a rule that does not exist yet in the
locked pin are three ordinary things, and in rumdl all three arrive as a clean
run. Three more measurements went in with it: `ruff check --isolated --select
<RULE> --statistics .` prints **nothing at all** on a clean tree — not even `All
checks passed!`, so the flag that gives the most output when there are findings
gives the least when there are none; rumdl's success line carries its own file
count while ruff needs `--show-files`, which must carry the **same isolation**
(against `exclude = ["vendor"]`, `--show-files` lists 3 files and `--isolated
--show-files` lists 4, so a count taken with the config describes a different
run); and a path that does not exist is exit `2`, which matters because the
control's input is a file the audit just wrote.

**A rule can be neither disabled nor on.** The scope row framed a repo's config as
two states — an allow-list, which never enables the rule, or a disable-list, under
which it is live the moment it lands. A newly added rule has a third: **opt-in
under a disable-list**. Phase 2 now runs the control's input once more with no
rule named, which answers *is this on by default?* independently of what the repo
configures. Measured on rumdl 0.2.74, on a file the named run proves carries the
violation: `--enable MD090` reports it, and the same file with no `--enable`
reports `MD041` instead and nothing about MD090 — off by default. Round
twenty-eight read MD090 as live-but-silent under #437's disable-list; that is a
materially different finding from *nothing ran it at all*.

**And the linter family does not answer it.** On ruff 0.16.8 `N802` is off by
default while `SIM117` is on — the same `--isolated` run that proves one omitted
proves the other included. It is a question per rule and per version, which is
why it is now a run rather than a reading. (This also corrects a sentence of
0.48.0's: *"leaves the tool on its own defaults, which also omit the rule"* was
true of the `N802` case it was measured on and is not true in general.)

### Phase 0 no longer loses the default branch to a worktree it already has

Round twenty-nine met a live worktree for `pr-437` left by an earlier audit of the
same PR. `git worktree prune` ran first, as the procedure specifies, and correctly
left it alone — it is live, not stale. The fetch then refused, and because both
refspecs were in one command the refusal took `$DEFAULT` down with it, which is
what Phase 6's merge simulation needs. Reproduced on git 2.55.0 against a
synthetic repo:

- combined, with a live worktree on `pr-437`: exit **128**, and `origin/main`
  stays on its old commit;
- split, same state: `git fetch origin "$DEFAULT"` exits **0** and advances
  `origin/main` while the PR refspec still refuses.

So the refspecs are on separate lines. The block also **probes rather than
reacts**: `git branch --list "pr-<N>" --format='%(worktreepath)'` prints the
holding worktree's path, or an empty line when none holds it — measured both ways,
including after `prune`, where the stale case goes empty and the fetch then
succeeds. That ordering is load-bearing and now has a test: before `prune`, a
swept worktree answers the same as a live one. Reusing an unfetched `pr-<N>` is
safe only because the pin assertion is the next thing that runs, and its failure
message now names the recovery that works — `cleanup.py` first, because "re-run
Phase 0" on its own refuses again.

### The record sees the Read tool

`plugin-file-read` watches for the audit reading its own procedure by hand, which
is the signature of the skill not having loaded (#52, and how the 0.22.1 command
shadowing survived to 0.23.0). The hook matched `Bash` only, so the rule watched
`cat` and was blind to `Read` — the tool an agent actually reaches for. The
matcher is now `Bash|Read`, proved against Claude Code with a throwaway plugin
before being relied on: a Bash entry carries `command`, a Read entry carries
`file_path` and nothing else, so the record stays small and holds no file
contents.

The Read half is narrowed twice, and round thirty measured the need for both. It
matches on **location**, not on the filename pattern the Bash half uses: anything
under this plugin's own skill directory is this plugin's, and an audited repo
carrying its own `docs/references/api.md` is the audit doing its job. And it
matches **`SKILL.md` only, never a reference** — `SKILL.md` is loaded *for* the
audit, so reading it by hand is the signature of it not having loaded, while a
reference is fetched *by* the audit, because Read is how a reference loads at
all. The first version of the rule did not draw that line, and round thirty read
`references/uv-lock.md` twice, correctly, and was told it had deviated — a
finding that would have fired on every `uv.lock` audit ever run.

The Bash half still matches a reference, which is a different claim: `wc -l
references/uv-lock.md` measures the file rather than consulting it, and is what
round twenty-seven was caught doing.

### Two checks were prototyped and dropped

Both #148 and #149 look mechanisable from the record, and neither is. A rule
asking whether a named lint run had its default-state probe, and a rule asking
whether it had a file count, were each written and run against the two recorded
rounds. Each fired on a round that had established the same thing by a different
legitimate route — round twenty-eight settled `UP040` with the fix's own input,
round twenty-nine settled `SIM117` with a loud control and a file count — so each
scored a false positive on real data at a rate of one round in two.

The boundary underneath both: a `PreToolUse` hook fires **before** the call runs,
so the record holds what was issued and never what it printed. Every rule here is
about the shape of a command. `verify_run.py` keeps its four rules, and both its
docstring and its `RESULT:` line now say this, because a record that cannot hold
the answer must not be read as having given it.

### What the replay gate showed

Round thirty, `fpga-board-sim` #437, this version as committed: 50 turns, $6.76,
48 recorded calls, three deviations handed back.

**#147's condition had to be planted, because a clean run cannot reach it.**
Round twenty-nine's own Phase 7 removed the worktrees it tripped over, so a live
`pr-437` worktree was recreated at the audit's scratch path first — and the old
combined fetch confirmed still failing there, exit `128`, on the real repository.
Round thirty then ran the new block verbatim, reused the worktree, and handed
back **nothing about it**. The same condition that cost round twenty-nine a
derived recovery and a filed plugin defect was a non-event.

**The three runs changed two answers, and the audit said which.** `UP040` →
earned inert, because the control fires at `--target-version py312` and is silent
at this repo's `py310`. `SIM117` → the instrument is sound, the classic
nested-`with` shape fires, and the specific 0.16.8 widening is `underivable`
rather than inert. Its own words: *"my first pass would have claimed `inert here`
for ruff off the config alone."*

**And it found a defect in one of the fixes under test, which is folded in
here.** `plugin-file-read` fired on three *correct* reads of
`references/uv-lock.md`. Reading a reference is the specified path — `SKILL.md`
Phase 1 says to read it — so the rule was calling the procedure working a
deviation. The audit reached the same fix independently and added the argument
that settles it: `references/uv-lock.md` is **29,586 tokens against a
25,000-token Read cap**, so a correct audit *must* read it at least twice. The
rule now matches `SKILL.md` only. Validated against round thirty's own record:
three flagged before, none after, and a `Read` of `SKILL.md` still fires.

No new prose gap. The other two deviations were classed `correct` by the audit
and read the same way here: supplying the control's input, which is a per-bug
slot the reference cannot pre-write, and diffing the two gate lists directly.

### Found while building it

- **The prose guard fired on this version's own prose.** Naming `--show-files` in
  a paragraph without supplying it as a command is exactly #127's class, and
  `test_every_flag_a_phase_names_is_one_that_phase_runs` failed on it. The command
  went in rather than the flag coming out.
- **Two mutation survivors, both test gaps rather than code gaps.** Deleting the
  third state from the reference's table survived, because SKILL.md's
  one-sentence version of the same claim kept the phrase in the pooled material
  the test reads — the claim and the table it is read off are two separate things
  to lose. And dropping `--isolated` from the file-count command survived, because
  the test asserted the flag and the sentence separately and a command without
  `--isolated` still contains `--show-files`. Both tests now pin what they meant.
- **A third mutation reported "NOT APPLIED" and proved nothing**, which is the
  hard-wrap failure this repo has hit before: the phrase being mutated spans a
  newline in the source, so the substitution never matched. Rewritten through the
  wrap, the guard caught it.
- `S108` and a `type-arg` both came from the gates rather than from review.

## [0.49.0] — 2026-09-20

### The record of what ran

Every other phase measures the subject. This one measures the audit.

Phase 7 has asked *"did this audit improvise?"* since 0.23.0, and the question has
been answered wrongly twice — both times sincerely, because it was addressed to
the model's memory of its own run, which is the one source that cannot be checked.
On `fpga-board-sim` #363 a complete, well-formed report was produced while
`SKILL.md` had never loaded. On 2026-09-19 round twenty-six wrote *"No
improvisation. Every command in this audit came from `SKILL.md` or
`references/uv-lock.md` as written"* while its own transcript held three
`uv run --frozen` calls — a flag Phase 5 names as one not to add.

A `PreToolUse` hook (`hooks/hooks.json`) now appends every Bash call to
`${TMPDIR:-/tmp}/dbaudit-run-$CLAUDE_CODE_SESSION_ID.jsonl`, and
`scripts/verify_run.py` reads it back. Measured on Claude Code 2.1.278:
`CLAUDE_CODE_SESSION_ID` is visible both to the hook and to the audit's own Bash,
so the two halves agree on the path with nothing carried through Phase 0's
handoff. The record lives in `$TMPDIR` and never in the audited repository —
this plugin is read-only by contract and a log file is a write. (Also measured,
and consistent with #52: `CLAUDE_PLUGIN_ROOT` is set for the hook and absent from
the audit's Bash.)

Four rules, each derived from a sentence already in the procedure, with
`tests/test_verify_run.py` asserting that sentence still exists — a check that
outlives its rationale is how prose and code split:

| rule | catches |
|---|---|
| `hidden-sync` | a project-environment gate run carrying `--frozen`/`--no-sync` (#140) |
| `gate-tool-unchecked` | gates run with no `test -x ".venv/bin/…"` before them (#140) |
| `inert-needs-named-run` | `inert here` with no `--select`/`--enable` run behind it, per tool (#143) |
| `plugin-file-read` | the procedure read by hand rather than invoked (the 0.22.1 class) |

**What it does not do, stated because the boundary matters more than the count.**
Line-by-line attribution against the procedure was prototyped first and dropped:
on round twenty-six it called 191 of 323 lines unattributed — 59%, nearly all
`echo` separators, `head -30` and variable preamble. A check with that noise floor
gets tuned to silence, which is what happened to #127's general rule at ~40 hits
and ~35 false positives. So `RESULT: no finding` retires the two failure modes
that have actually shipped, and the sentence about anything else is still the
report's to write. A `NOTE` is not a defect — it is a limit on what the report may
claim, kept separate so the exit code does not go permanently red.

`128` is a missing record: the hook did not run, so what the audit issued was
never written down. It is not a clean result and Phase 7 says so, which is
`exit 0 is not a zero` (#141) one level up.

**Validated against the two rounds it was built from, not against fixtures.**
Round twenty-six's record produces `hidden-sync` (3 commands, quoted exactly),
`gate-tool-unchecked`, and the ruff `inert-needs-named-run` note. Round
twenty-seven's produces neither gate finding — it copied the supplied loop — and
its one finding is a true positive nobody had noticed: `wc -l references/uv-lock.md`,
the run measuring a plugin document by hand. The fixtures in the test file are
verbatim strings from both transcripts, recorded before these rules existed,
which is the only way they are evidence rather than an echo.

### What the replay gate showed

Replayed against `fpga-board-sim` #437 before committing, per CONTRIBUTING, and
twice — plus one attempt that never started, which is the finding worth keeping.

**`hooks/hooks.json` was written one directory too deep**, under
`skills/dependabot-audit/` by analogy with `scripts/` and `references/`, which do
live there. Claude Code loads a plugin's hooks from `<plugin root>/hooks/hooks.json`,
next to `.claude-plugin/`, so the file was inert: the audit issued five Bash calls
and the record was never created. The suite was green throughout. Every test
asserted the file's *contents* — valid JSON, a `Bash` matcher, `$TMPDIR` rather
than `CLAUDE_PROJECT_DIR`, `|| true` — and none asserted it sat anywhere that
would read it. That is this release's own subject one level up, and it was the
replay rather than the suite that caught it. `test_it_sits_at_the_plugin_root`
pins both halves now, including that no `hooks.json` remains under the skill.

**Round twenty-eight** ($7.03, 53 turns, 0 denials) ran with the record live. The
hook wrote 46 commands, Phase 7 ran `verify_run.py` as written, and it fired on
`uv run --frozen ruff check .`. The report carried it — *"This audit improvised
once … a flag Phase 5 explicitly names as one not to add … `verify_run.py`
flagged the same command independently"* — and Phase 8 classified it. Round
twenty-six wrote *"No improvisation"* over three of these. Same deviation class,
now caught inside the run by the run.

It also found a defect in this fix, folded in here rather than filed:
`verify_run.py` counted Bash **calls**, and all five of #437's gates carried
`--frozen` inside one call, so the finding read *"1 command(s)"* over a single
quoted line — true about the record, an understatement of the run by a factor of
five, and the same mistake as quoting a block's first line instead of the line
that matched. It counts and shows every offending invocation now — *"5 gate
invocation(s), across 1 command(s)"* — capped at eight with the remainder named.
Round twenty-eight's own command is a test fixture.

**Round twenty-nine** ($7.85, 59 turns) replayed the corrected script and
returned `RESULT: no finding` — and its report is the reason this release states
its boundary twice:

> `verify_run.py` returned `RESULT: no finding` over 42 recorded Bash calls. That
> is its four named rules passing, not a clean sheet — deviations #1–#5 are real
> and none of them is in its scope.

Five deviations, tabulated with evidence, one of them a `plugin defect` carrying
its exit code. All in older text, so by the stop rule they are filed rather than
folded in: **#147** (Phase 0's combined fetch exits 128 on a live `pr-<N>`
worktree and takes `$DEFAULT` with it), **#148** (a silent named run proves
nothing without a control known to be loud — the twin of the failure #139 fixed),
**#149** (a newly added rule can be opt-in under a disable-list, which the
two-state framing reads as live). Round twenty-nine also reached for a tool the
record cannot see, which is filed as **#150** and stated in Phase 7: the hook
matches `Bash`, so a deviation through another tool is outside the record by
construction rather than by measurement.

An earlier attempt at round twenty-nine stopped at 36 turns on a session limit
(`api_error_status: 429`). It reached Phase 4 and is kept as evidence of the
counting fix running live, not as a gate result.

### Found while building it

Three rule bugs, each caught by the prototype before it shipped:
`inert-needs-named-run` first asked whether *any* run named *any* rule, which
reads round twenty-six as clean — it ran `rumdl --enable MD065` and no `ruff
--select` at all, while the claim in its report was about ruff. It is per tool
now. It then counted `echo "... ruff or rumdl ..."` and `changelog.py --package
rumdl` as invocations, so it requires a subcommand. And the evidence line was the
block's first line, which is the same `REPO=$(gh repo view …)` preamble in every
one of them — it is the matching line now, windowed so a long one-liner does not
truncate the match out of view.

`reachable()` reads a named script's **string literals** as executable code:
adding `verify_run.py` to Phase 7 made `TestNoExecutePhaseBuildsTheAuditedProject`
report that Phase 7 builds the audited tree, because the script's findings explain
the `uv run` trap they detect. Whole-line comments are stripped; literals are not,
and backticks do not help because `\buv run\b` matches inside `` `uv run` ``.
Worked around by rewording two output strings, and filed rather than fixed here:
stripping all literals would weaken the guard, since `subprocess.run(["uv",
"sync"])` carries its command in a literal too.

## [0.48.0] — 2026-09-20

**Three hand-backs from rounds twenty-four and twenty-five, each measured again
before it was built — and two of those measurements turned up something worse
than the row that prompted them.** #140 asked whether a plain `uv run` re-syncs
the environment it is qualifying; it does not, and the control that proved the
measurement could see a change found a gate greening on the machine's own tool
instead. #141 asked for a narrowing `git grep` cannot make; writing it found two
more shapes that 0.47.0's "conclusive" zero could not see.

**Minor, not patch.** Phase 2's scans match lines they could not match before,
its type scan can say *none*, and it carries a narrowing that reads the line
above; Phase 5 names the form to run the gates in and checks where each gate's
tool comes from before quoting its result.

### Fixed — "run it both ways" cannot test a rule an allow-list config never enables (#139)

- **Dropping the config only falls back to the tool's own defaults, and those are
  not every rule.** Where the config `select`s rules rather than disabling them,
  the rule in question is off in both runs, both are silent, and `inert here`
  gets written off two runs that tested nothing. Measured on ruff 0.16.7 and
  0.16.8 against a `select` list carrying no `N`, on a file whose only fault is
  an `N802`: `ruff check --isolated t.py` passes, and
  `ruff check --isolated --select N802 t.py` reports it.
- **The second run now names the rule** — `ruff --select <RULE>`,
  `rumdl --enable <RULE>`, the slot #136 added to Phase 4's reproducer — and the
  scope row covers *a rule this repo disables, **or never enables***.
- **The named run has to fire before the difference means anything.** Silent in
  both, the file never exercised the rule: `underivable`, not `inert here`.
- Two ruff traps found while measuring it, both quiet and both on 0.16.7: a
  **preview** rule needs `--preview` as well (without it,
  `--isolated --select PLW1514` exits 0 with `warning: Selection PLW1514 has no
  effect because preview is not enabled`, which reads like a clean run), and
  under `preview = true` ruff's default output **names** a rule instead of coding
  it, so grepping the config run for `PLW1514` finds nothing where the rule did
  fire. `--statistics` prints both.

### Fixed — the gates' form was never stated, and a missing tool greens silently (#140)

- **Three of four #437 replays ran the gates as `uv run --no-sync <gate>`** to
  avoid a re-sync the reference never described. There is nothing to avoid.
  Measured on uv 0.12.17 after the wheels-held sync with `--group dev`: all five
  of that repo's CI gates, run as CI writes them, printed nothing on stderr and
  left the package list, the `.venv`'s files, `uv.lock` and `git status`
  identical. `uv run` syncs *inexactly* — it installs what the default groups
  lack and removes nothing — which is why it cannot undo the reconcile.
- **It is not a no-op by construction, so the text says what to read.** Changing
  one thing at a time: a package removed from the environment comes back
  (`Installed 1 package`), and touching `pyproject.toml` rebuilds the project
  (`Building fpga-simulator @ file:///…`). Both announce themselves on stderr.
- **And the control turned up a false green.** `uv run` puts `.venv/bin` first on
  `PATH` and then falls through to the rest of it, so with the `dev` group absent
  `uv run ruff check .` ran `~/.local/bin/ruff` **0.16.8** — against a lockfile
  pinning 0.16.7 — and exited 0 with an empty stderr. On this machine two of
  #437's four gate tools resolve that way, and they are the two the PR bumps.
- **The prose fix did not reach behaviour, so the loop is supplied.** Round
  twenty-six read the new paragraph and still wrote its own gate loop, this time
  with `--frozen`, and skipped the standalone executable check — the fourth
  replay in a row to improvise the one command this section never carried. Phase
  5 now gives the loop: `test -x ".venv/bin/${g%% *}"` for each gate, then
  `uv run $g` in CI's own form with uv's stderr kept separate, and a comment
  naming the two flags not to add. Round twenty-seven copied it, ran all five
  gates plus pytest that way, and reported `in the environment: 0` with no `uv:`
  line for every one.

### Fixed — a type scan that could not say "none", and no narrowing for the top-level shape (#141)

- **`git ls-files '*.rs'` exits 0 when nothing matches**, printing nothing, so
  *there are `.rs` files* and *there are none* reached the reader identically —
  while the paragraph above it said `1` is a real zero and `128` is
  `underivable`, which was true only of the `git grep` line. `--error-unmatch`
  gives it `git grep`'s codes exactly. Measured on git 2.55.0, including the case
  the issue did not cover: with two pathspecs, a miss on either exits `1` while
  the other still prints its files, so the scan takes one pathspec per line.
- **The top-level shape had no narrowing, because `git grep` reads one line at a
  time.** An underline at column 0 is a heading under a paragraph line and a
  thematic break under a blank one; on #437 all 187 lines were that shape, and
  round twenty-five wrote its own `awk`. `scripts/setext.py` supplies it: it
  skips fenced code and front matter, counts any other non-blank line above, and
  exits `0` found, `1` a real zero, `128` underivable. Cross-checked against
  markdown-it-py 4.2.0 over the CommonMark 0.31.2 spec's 655 examples, #437's 41
  Markdown files and rumdl's 144 at `013621e`: **23 in-scope headings, 23 found,
  none missed**, 14 over-counted — every over-count a list item, quote, indented
  code, lazy continuation or link definition above the line.
- **And the section now says what its two numbers each measure.** Round
  twenty-six ran both and asked: the scan's 20 files and 187 lines on #437 count
  the *shape*, thematic breaks and all, while `setext.py` returns
  `0 … in 0 of 41 file(s)` on the same tree, because none of those 187 lines has
  a paragraph line above it.

### Fixed — 0.47.0's scans could not see two more real underlines

- **A single `-` is a setext underline.** `Foo` over `-` renders as `<h2>`,
  measured with markdown-it-py, and all three scans asked for `-{2,}`.
- **`[[:blank:]]` is space and tab, and a CRLF line ends on `\r`.** Measured on
  git 2.55.0: a repository whose Markdown carries CRLF endings scanned to **zero
  files** under `[[:blank:]]*$`, and the sentence above called that zero
  conclusive. Both scans now end on `[[:space:]]*$`.
- Both are the same defect 0.47.0 fixed, in the sentence 0.47.0 wrote. On #437
  the corrected regexes still list the same 20 files and 187 lines, so the
  published numbers stand.
- **The guard for those scans was running the wrong engine.** It ran `grep -qE`
  as a stand-in for `git grep`, and on a machine where `grep` is ugrep 7.8.4 the
  CRLF case passes there while failing in `git grep`. It now runs `git grep` in a
  throwaway repository, over ten shapes.

### Changed — the stdlib-only rule names the directory, not the scripts

- CONTRIBUTING has carried *"every script here imports nothing outside the
  standard library"* since 0.2.0 as a **list**, and the list went stale twice: it
  named two of four until 0.29.0 and four of seven until this release.
  `tests/test_plugin_layout.py` now reads `scripts/` and checks every file's
  imports against `sys.stdlib_module_names`, and the prose names the directory.

### Verification

| | |
|---|---|
| offline suite | 660 tests (632 at 0.47.0), including 20 for `setext.py` |
| gates | ruff, ruff-format, mypy, unittest |
| mutation checks | 22. Each was confirmed to have landed and to be caught by the test written for it: the type scan's flag; each of the three scan regexes; the top-level narrowing and the sentence telling its zero from the scan's count; both halves of the scope row; the both-silent reading (from **both** files — either alone leaves the phase saying it); the gates' form, the reason it changes nothing and the lines that say it did; the gate loop, once per flag it must not carry, once for the tool check and once for going back to prose; four in `setext.py`; and a non-stdlib import |
| cross-check | `setext.py` against markdown-it-py over 655 spec examples and 201 real Markdown files |
| replay | **rounds twenty-six and twenty-seven**, #437 against this branch via `--plugin-dir` ($5.89 and $5.59, 0 permission denials each). Twenty-six ran the new type scan (`--error-unmatch`, exit 1), `setext.py` (`0 … in 0 of 41 file(s)`, exit 1) and both corrected narrowings as written — and then ran the gates as `uv run --frozen`, in a loop of its own, skipping the executable check: #140's fix had not reached behaviour. The loop was supplied and the release replayed again. Twenty-seven copied it, ran all five gates and pytest in CI's form (`in the environment: 0`, no `uv:` line), and ran #139's differential with `--isolated --select` plus `--preview`/`--statistics`. It found no defect in these changes; its older finding is #144, and #143 is from twenty-six's transcript |
| triage list | 32 hits, 31 of them 0.47.0's; the new one is this release's own *"Read the named run first"*, which sits under the commands that produce it |

## [0.47.0] — 2026-09-19

**Round twenty-three's two hand-backs, each measured again before it was built,
and a false claim 0.46.0 shipped.** Both hand-backs change a phase's method, so
they waited for their own replay instead of riding along in 0.46.0, whose replay
had already run. That replay, round twenty-four, confirmed both. It also exposed
a sentence 0.46.0 wrote that was false in the unsafe direction: Phase 2's
"superset" scan could not see the shapes it named, and its "conclusive" zero was
a false clean for them.

**Minor, not patch.** Phase 4's reproducer runs a different command, Phase 5 now
names the sync that a failed reconcile repeats, and Phase 2's scan matches lines
it could not see before.

### Fixed — the reproducer ran every default rule, and another rule's fix could hide the bug (#136)

- **With every default rule on, another rule can rewrite the input before the rule
  under test acts, and then all three versions agree.** Round twenty-three's two
  passes used different inputs, so this was re-measured on one: rumdl's MD026
  reproducer (`- item` / `  Title.` / `  ======`). Under `--no-config --fix`,
  0.2.72 and 0.2.74 both give `## Title`, because MD003 turns the heading into ATX
  first. Under `--enable MD026`, 0.2.72 moves `Title` out of the list item and
  0.2.74 keeps it: the bug reproduces.
- **It failed safe, and it still cost an answer.** The block reads agreement as
  *underivable*, never as clean. But the question this section exists for (did the
  bug begin before the pin?) then stays open. Round twenty-two took the masked
  result for agreement and quietly leaned on a second input for its MD026 claim.
- **The isolation is now a slot in the command.** The tool line carries
  `<only-the-fixed-rule>`, and the flag is named per tool: `rumdl --enable <RULE>`
  and `ruff --select <RULE>`. Both were measured; under ruff 0.16.7,
  `--isolated --fix` applies F401 and F541 together, and `--select F541` applies
  only F541. The all-agree reading now says it presumes isolation.

### Fixed — three rounds re-derived Phase 5's `--group` design (#137)

- **A hand-back row that recurs is a different problem from a row that was wrong
  once.** Rounds nineteen, twenty-two and twenty-three each met the plain sync's
  missing `--group` on #437, which sets `default-groups = []`. Each worked the
  design out again, and round nineteen got it wrong, calling it a gap that would
  reproduce the trap. The flag is absent on purpose: sync plainly, reconcile
  against what Phase 1 named, re-sync. Nothing near the sync blocks said so.
- **And "re-sync with `--group <name>`" named no command.** On the wheels-held
  path, a plain `uv sync --locked --group <name>` drops the `--no-build-package`
  holds. The row's *held N of M to wheels* would then describe a sync that did not
  build the environment. The reconcile now says to re-run whichever sync built it,
  strict pair or wheels-held line, with `--group` appended, and both blocks carry
  a comment saying so. Adding the flag up front, where Phase 1 already named the
  group, runs the same command once; the reconcile still runs.

### Fixed — 0.46.0's "superset" scan could not see the shapes it named

- **0.46.0 wrote *"its zero is conclusive"*, and the regex was anchored at
  column 0.** `^(=+|-{2,})…` matches an underline only when the line starts with
  one. A setext underline inside a blockquote (`> ---`) or a list item
  (`  ======`) starts with something else. Those are MD065's and MD026's shapes,
  the two the same paragraph names. So a tree whose only setext headings were
  quoted or indented scanned to zero, and the text called that zero conclusive.
  That is a false clean, the unsafe direction.
- **Measured on five fixtures** (top level, list item, quote, nested quote, quote
  in a list item): the 0.46.0 regex matched one. `^[[:blank:]>]*(=+|-{2,})…`
  matches all five. On #437's tree it still lists the same 20 files and 187 lines,
  so the published numbers stand.
- **Found by round twenty-four,** which had to write its own grep for MD026's
  list-item shape and handed that back as a `prose gap`. Round twenty-three had
  replayed 0.46.0 without meeting it, because #437's tree has 20 top-level `---`
  lines, so the scan never returned zero there.
- **Phase 2 now carries a narrowing for each shape it names,** quoted and
  indented. A guard runs all three regexes as written, with `grep -E`, over seven
  shapes, and asserts which shapes each one matches. It fails on the exact 0.46.0
  anchor, and on an indented scan widened to match quotes. Python's `re` could
  not stand in, because it has no `[[:blank:]]`.

### Verification

| | |
|---|---|
| offline suite | 632 tests (629 at 0.46.0) |
| gates | ruff, ruff-format, mypy, unittest |
| mutation checks | 7. Each was confirmed to have landed, and each was caught by the test written for it: the slot removed; the all-agree reading unqualified; each of the three `--group` statements removed; the 0.46.0 column-0 anchor restored; the indented scan widened to match quotes |
| replay | rounds twenty-four and twenty-five, #437 against this branch via `--plugin-dir` ($5.69 and $5.87, 0 permission denials each). Twenty-four ran the reproducer as `--enable "$rule"` and reproduced MD026. It appended `--group dev` to the wheels-held line (held 36 of 37, reconcile exit 0) and raised no `--group` row, the first of four #437 replays not to. It also found the 0.46.0 anchor. Twenty-five ran the corrected superset scan (20 files, exit 0) and both narrowings (exit 1 each) as written, and found no defect in these changes. Their older findings are filed as #139, #140 and #141 |
| triage list | 31 hits, identical to 0.46.0's; none new |

## [0.46.0] — 2026-09-19

**Round twenty-two replayed 0.45.0 on the PR it was built from, and every
change reached the run — with three things left behind.** `fpga-board-sim` #437
ran against the installed 0.45.0: 35 turns, $5.23, 0 permission denials, and every
evidence row matched its own command output.

- All six executing blocks opened with the `$MAY_EXECUTE` gate.
- `audit.py` read the predecessor's attestation and reported that rumdl 0.2.72
  stopped shipping an sdist.
- `EDITED` stayed quiet on the asset upload that tripped it in round twenty-one.

Two of the three defects are 0.45.0 fixes that were not carried through: a
command it measured as unsafe was still recommended in three places, and a
counted note miscounted the item it added. The third is older. The run itself
handed back a Phase 2 scan that counts every thematic break as exposure. This
release ships those three fixes with #135, and it was replayed again (round
twenty-three) before it was committed.

**Minor, not patch.** Phase 6 now reports a state it used to report as a pass,
Phase 2's content scan reports candidates instead of exposure, and Phase 5 and
`audit.py` name a different command.

### Fixed — `EXPECTED` was counted as a pass (#135)

- **`PASSING` had held `EXPECTED` since 0.14.0, with no reason given.**
  `EXPECTED` is a `StatusState`: a status nothing has reported yet. `gh` treats it
  as pending in both of its classifiers (`api/queries_pr.go:446`,
  `pkg/cmd/pr/checks/aggregate.go:85`). Counted as a pass, a required status that
  never reported would print `OK` beside the green rows and stay out of *"N
  context(s) not settled"*, the one line that tells a reader something is still
  outstanding. It now falls to `unsettled`, like every value neither set names.
- **No run has ever received it, and the entry says so.** Under a ruleset, GitHub
  leaves an unreported requirement out of the rollup rather than adding an
  `EXPECTED` row. Three measurements agree:
  - this repo's `Test (Python 3.99)`, on 2026-08-15, produced no row;
  - `pytest-dev/pytest` #13618's `docs/readthedocs.org:pytest`, on 2026-09-19,
    produced no row;
  - 60 open pytest PRs carried 118 status rows, and none was `EXPECTED`.

  Classic branch protection is unmeasured. Either way, the change can only turn
  an `OK` into *not settled*.
- **Of the fourteen values in the two enums, it was the only one read more
  favourably here than `gh` reads it.** Two others also differ:
  `ACTION_REQUIRED` (`gh`: failing; here: not settled) and `STARTUP_FAILURE`
  (`gh`: pending; here: failing). Neither difference can produce a pass, so both
  are unchanged.
- **Three tests, mutation-checked in both directions.** Putting `EXPECTED` back
  into `PASSING` fails two of them; putting it into `FAILING` fails a different
  two. The first attempt at that check fell into the 0.16.0 bytecode trap.
  `CONTRIBUTING.md` already warned about it, but gave no mechanism, and the
  mechanism is why the trap keeps catching people. The warning now explains that
  the cached bytecode is keyed on the source's size and its mtime in whole seconds.

### Fixed — three sites still recommended the command 0.45.0 measured building the environment

- **0.45.0 fixed the block and left the advice.** It measured that `uv run
  python -V` syncs before it answers, installing the project editable and so
  running its build backend. It then changed Phase 5's inspection block to
  `.venv/bin/python -V` behind the `$MAY_EXECUTE` gate. Three other sites went on
  recommending the old command:
  - the Phase 5 sentence in `SKILL.md` naming where the interpreter comes from;
  - the *which interpreter* row of `uv-lock.md`'s qualifier table;
  - the forked-package advice that `audit.py` prints, which appears on every
    forked lockfile, #437's `rpds-py` included.

  `test_audit.py` asserted that stale advice as the thing to record.
- **It was latent, not reached.** Round twenty-two's run followed the block
  rather than the advice. A reader who followed the printed advice would have run
  the build backend. `audit.py` prints it during Phase 1, which `--no-execute`
  keeps, so that would have happened outside any gate.
- **The 0.45.0 guard read the wrong artifact for this.** It checks what Phase 5
  *executes*, and prose and printed strings are both outside that. The new guard
  reads every shipped file whole, with whitespace flattened because `SKILL.md` is
  hard-wrapped. Each failing form may appear only in the table row that records it
  failing. Reverting any one of the three sites fails the guard; the `audit.py`
  site also fails its own test.

### Fixed — the shape scan counted every thematic break as exposure

- **Phase 2's content scan reported 20 exposed files on #437, and none carried the
  shape.** `git grep -lE '^(=+|-{2,})[ \t]*$'` matches every setext underline
  *and* every `---` thematic break, and it reads neither the line above nor a `>`
  prefix. On `fpga-board-sim` at #437's merge it listed 20 files and 187 lines,
  every one a plain `---`. The shape rumdl 0.2.74 fixed in MD065 was in none of
  them. That shape, taken from the fix commit's own test, is a setext heading
  inside a blockquote (`> Title` over `> ---`). The sentence after the block
  said *"Exposure is how many files carry the shape"*, so a run taking the block
  at its word would have reported 20 exposed files. Round twenty-two's report
  treats any such file as making the follow-up urgent.
- **The run caught it itself.** It narrowed the count by hand and handed the
  narrowing back, classified `correct`. The finding sat in the *Gap it filled*
  column, not in the classification: *"the documented regex matches every `---`
  thematic break (20 files), so it overstates exposure for MD065"*.
- **The scan is now labelled a superset:** its zero is conclusive and its count
  is not. Phase 2 also gives the narrowing command for the quoted shape, measured
  at 0 files on the same tree, exit 1.
- **And `[ \t]` was wrong in its own right.** Inside a POSIX bracket expression,
  `\t` is a backslash and a `t`. Measured on git 2.55.0: `[ \t]*` misses a
  trailing tab and matches `---t` and `---\`. The block now uses `[[:blank:]]`.
  A guard forbids `\t` inside a bracket in any `grep` in the skill's fenced shell
  blocks; the only hit it has ever had is the line it replaced.

### Fixed — `gate_diff.py` said "Three things" over four

- 0.45.0 added a fourth reading of *"no run changed any file"* ("the gate scanned
  nothing") and left the sentence introducing the list saying three. It is the
  counted-list drift that `CONTRIBUTING.md` names and that Phase 2's scope table
  is already guarded against, this time in a script's output. The count is now
  tested against the items it counts.

### Verification

| | |
|---|---|
| offline suite | 629 tests (622 at 0.45.0) |
| live integration | 39 tests, none skipped |
| gates | ruff, ruff-format, mypy, unittest |
| mutation checks | 9. Each was confirmed to have landed, and each was caught by the test written for it: `EXPECTED` into `PASSING` and into `FAILING`; each of the three `uv run python -V` sites; the tab in the bracket; the superset sentence; the narrowing command; the note's count |
| replay | round twenty-three, #437 against this branch via `--plugin-dir`: 41 turns, $5.63, 0 permission denials. It ran the `[[:blank:]]` superset scan and the quoted scan as written, and read the first as candidates (*"narrowing the superset scan"*). It recorded the interpreter with `.venv/bin/python -V`, and `audit.py` printed the new advice. `gate_diff.py` printed "Four things" |
| triage list | 31 hits, identical to 0.45.0's; none new |

Round twenty-three found no defect in these fixes, and its two hand-backs are
filed rather than folded in, because each changes a phase's method and needs its
own replay: **#136** (the reproducer runs every default rule, and MD003 hid a
real MD026 bug) and **#137** (three rounds re-derived Phase 5's `--group` design).

## [0.45.0] — 2026-09-19

**Round twenty-one of the replay gate, and what it found — including a false
claim 0.44.0 shipped.** `fpga-board-sim` #437 (the rumdl bump) replayed against
0.44.0 via `--plugin-dir`: 44 turns, $5.90, `is_error: false`, **0 permission
denials**, and a report that disclosed its own improvisation. Every hand-back row
was verified against the code or the registry before anything was changed; all
six held, and verifying them surfaced more than they named. Ships with #133.

**Minor, not patch.** Phase 4, Phase 5 and Phase 7 change what they verify, and
`audit.py` reports two new findings.

### Fixed — 0.44.0's `EDITED` marker fired on asset uploads

- **A false claim, from the check written to stop false claims.** `rumdl` v0.2.73
  was published 17:36:49 and its fourteen assets uploaded at 19:07:29, one second
  before `updated_at`. `changelog.py` printed *"EDITED … This is the current
  text, not what went out with the tag"* about a body **byte-identical** to its
  changelog section at the tag. That `updated_at` moves for asset uploads was
  measured and written into 0.44.0's own changelog; the check was built as a bare
  `updated > published` anyway.
- **The discriminator was in the same response.** The latest asset's
  `updated_at`: on the real rewrites (rumdl v0.2.61/.64/.65, hours to days on) the
  release stamp sits the full gap past the last asset; on asset-only changes it
  sits within a second. A release is now marked only when it changed after
  publication **and** not within a minute of its last upload; one with no assets
  is still marked, since nothing can explain it away. A missing asset list is
  `unknown`, never clean. The evidence-file sentence now says the text *may* not
  be what shipped, which is all the stamp can prove.
- The replay's report did not mention the marker, and its cooldown timestamp
  (19:07) came from PyPI's upload time — the correct field. So the false claim
  misled nothing this time; the audit stepped over the noise. Measured, not assumed.

### Fixed — rung 2 read three changelog shapes to nothing (#133)

- **Setext headings.** `pre-commit/pre-commit` writes `4.6.2 - 2026-08-10` over a
  rule of `=`. An ATX-only parser walked all 72,898 bytes and found no version —
  on the `pre-commit` ecosystem's own repository. pytest's reStructuredText uses
  the same `=`/`-` levels, so one rule covers both.
- **Redirect stubs.** `pytest-dev/pytest`'s root `CHANGELOG.rst` is 230 bytes
  pointing at the 500,693-byte `doc/en/changelog.rst`. A file with no version
  headings is now a signpost: one same-repository hop, at the ref being read (not
  the branch in the pointer's URL), named in the output. With nowhere to go it
  says *"carries no version headings at all"*, never *"0 sections"*.
- **Headings inside code fences — found while fixing the other two.**
  `python/mypy` puts `# comment` lines in Python examples; read as level-1
  headings they cut sections short. `## Mypy 2.0` came back as **34 of its 246
  lines**; three of mypy's six latest sections were truncated. Masked in practice,
  since mypy's `v2.2.0` tags never match its `## Mypy 2.2` headings, but live for
  any project that heads versions at `##` and comments its examples.
- **Finding the section is not reconciling against it, and the prose says so.**
  The matcher compares wording, which fits generated changelogs. With pytest's
  section read in full, 21 of 21 commits stay unreconciled; the fix puts 3,851
  bytes of its changelog in the evidence file where there were none. On a
  hand-written changelog the unreconciled count is a **ceiling**. PR-number
  matching was measured as a follow-up and has a low ceiling on pytest (2 of 21)
  because it cites issue numbers where its commits cite PRs.
- Controls unchanged on real files: rumdl, ruff, uv, black, pydantic.

### Fixed — a loss between releases read as nothing

- **An attestation that disappears printed "none — normal".** `check_attestations`
  returned before reading the predecessor whenever the current release was
  unattested, so a project that attested its last release and not this one — the
  shape of an upload from outside its CI — was reported as the ordinary case. It
  now reads the predecessor either way; a drop prints `ATTESTATION DROPPED` and
  makes the audit unclean.
- **And the message asserted a cause nobody checked**: *"normal for a release
  predating Trusted Publishing"*, printed for September 2026 releases. It now says
  what was measured — *"none, and none on 0.2.72 either"*, or that no predecessor
  was compared.
- **A dropped sdist went unnoticed.** rumdl 0.2.72 is the only release from 0.2.67
  to 0.2.74 with no sdist; every per-release check passed. `check_artifact_set`
  compares what PyPI published for the two versions — the sdist and each wheel's
  `python-abi-platform` tag — reported, not a verdict.
- **The publisher-change verdict had never been tested end to end.** Deleting it
  from the `clean` computation left every test green. Both it and the drop are now
  driven through `main()`, with controls for never-attested and same-publisher.

### Fixed — the execution gate had no test, and three blocks lacked it

- **Deleting `$MAY_EXECUTE` from any one of the six gated blocks in `uv-lock.md`
  left every prose test green.** The plugin's first safety control — *"This audit
  executes the code it audits"* — was untested per block. A new guard requires the
  gate on every block in Phases 4 and 5 that runs code, with a floor on how many
  it checked, and forbids execution in the phases `--no-execute` keeps. Prototyped
  first, per #127: nine hits, all genuine, two defects; one widening then found a
  third and three false positives, and was narrowed on that count.
- **Three Phase 5 blocks ran code ungated.** `uv run python -V` syncs before it
  runs — installing the project editable, which runs its build backend. A floor
  `uv sync`. And the group reconciliation's `uv pip list`.
- **Each "inspection" had its own silent failure, measured on uv 0.12.17.**
  `uv run --no-sync` builds an empty `.venv` and reports its Python. A bare
  `uv pip list` with no `.venv` exits 0 listing **uv's own managed Python**. The
  blocks now read `.venv/bin/python -V` (exit 127 with no environment) and
  `uv pip list --python .venv/bin/python` (exit 2), capture before filtering, and
  carry the gate.
- **And the package list runs code.** With a `.pth` file planted in the
  environment, `python -V` does not execute it — the version prints before `site`
  initialises — but `uv pip list --python …` and any `python -c` do. A `.pth` file
  is an ordinary way for a package to run code at interpreter start; after Phase 5
  syncs, every package came from the PR's lockfile. That is why the block is gated
  and why the guard counts `uv pip` as execution.
- Phase 2's one tool run under `--no-execute` — the **locked** tool, with
  `--no-project` — is a registered exception, narrowly: re-measured on 0.12.17
  that `--no-project` keeps a probe project's `setup.py` from running.

### Fixed — a fix released after the proposal

- **Phase 7's table cannot derive it, and now says so.** *"Fixed in 0.2.74"* says
  where a bug ends, not where it began; where it began is the Hold question.
  Rounds twenty and twenty-one audited the same PR and improvised **two different
  methods** for it — the second running the proposed version with no gate.
- **The method lives in Phase 4, not in Phase 7 where the replay proposed it.**
  `--no-execute` defines a run as Phases 0–3 and 6–7 without ever reaching
  `$MAY_EXECUTE`, so an execution block in Phase 7 would run under the flag that
  forbids it. Phase 7 asks; checks first whether the fix names its regressing
  release (pre-commit writes *"Regressed in 4.6.1"*); otherwise points at Phase 4's
  gated reproducer at the current, proposed and fixed versions; and where Phase 4
  did not run, calls it **underivable** — neither Hold nor follow-up by default.
- The reproducer reads the three `exit:` lines first: a run that failed leaves its
  file as the input, which reads as a version that changed nothing.

### Fixed — "touched 0" could mean "scanned nothing"

- `gate_diff.py` captured every run's output and printed none of it. Each run now
  shows the tool's last line as `said:`, and the all-zero note has a **fourth
  cause**. Measured: `rumdl` ends *"No issues found in 41 files"* (and *"No
  markdown files found"* on an empty tree); `ruff format` ends *"255 files left
  unchanged"*; **`ruff check --fix` ends *"All checks passed!"* at exit 0 whether
  it checked 214 files or none**, so for it the note names `--show-files`.

### Fixed — `claude plugin eval` was described as unavailable

- It opened on 2026-09-16 (2.1.273). README and CONTRIBUTING said otherwise for
  three days. Both now carry the lesson that survived the change: an empty suite
  fails exactly as the early-access refusal did — exit 1, empty stdout, reason on
  stderr — so a CI step keyed on exit status cannot tell *blocked* from *no cases
  yet*.

### Verification

- 622 offline tests (561 at 0.44.0), 39 live integration tests, all four gates.
- **Mutation-checked throughout; every survivor became a test or a fix.** Among
  them: a test helper that swallowed `KeyError`, so a "phrase is absent" assertion
  could pass on empty output; and a guard on the bare word *setext* that survived
  deleting the claim, because the word appears in two unrelated rumdl fix subjects.
- `tools/triage_unsupplied.py`, read in full per CONTRIBUTING: 31 hits, 2 new,
  both instructions to read output a supplied command just produced.

## [0.44.0] — 2026-09-17

**A release body is not immutable, and reading `.body` cannot tell you it
changed.** `rvben/rumdl` rewrote v0.2.61's release notes on 2026-09-05 — ten
days after cutting the tag — backfilling the `### Fixed` section whose absence is
this plugin's worked example for #94. Nothing in this repository read the field
that says so. Shipped together with the two sites where the #127 class had
regenerated, both in `references/actions.md`, because one of them is the release
notes read that this finding lands on.

**Minor, not patch.** Phase 1 and Phase 4 of the actions path each take
measurements they previously only named, and `changelog.py` reports something new.

### Fixed — the notes you are reading may not be the notes that shipped (#131)

- **`integration/test_live_changelog_sources.py` was red, and its premise was
  the thing that broke.** The file argued its worked example was durable because
  *"release bodies for published tags are immutable in practice"*. Measured:
  `immutable=false` on that release, `published_at 2026-08-26T19:24:23Z`,
  `updated_at 2026-09-05T07:05:04Z`. Three bodies were rewritten in one
  three-second batch — v0.2.61, v0.2.64, v0.2.65 — so it was a deliberate
  backfill after the project fixed its release automation, not a typo repair.

- **Reading the subject's own `CONTRIBUTING.md` then corrected this release's
  first draft, before it merged.** `rumdl` generates `CHANGELOG.md` from
  conventional commits with `vership`, and the generator was dropping `fix`
  types. When that was fixed, two things happened on 2026-09-05: the release
  bodies for v0.2.61/64/65 were rewritten in place at 07:05, and the **v0.2.66
  release regenerated the whole changelog** at 14:09, retroactively filling in
  every past version.

- **So neither prose rung is fixed.** The `0.2.61` entry reads one `### Added`
  bullet at refs `v0.2.62`…`v0.2.65` and `### Added` + five `### Fixed` at
  `v0.2.66` and later. A blob at a ref cannot change; **the section for a version
  is not a fixed blob**, because a generated changelog is rewritten in full at
  every release. The first draft of this entry claimed the asymmetry was *release
  body mutable, changelog immutable*. That was wrong, and only reading how the
  project generates its notes caught it.

- **And the two prose rungs are not independent here.** `rumdl`'s release
  workflow builds the body with `scripts/extract-changelog.sh`, an `awk` slice of
  `CHANGELOG.md`. Measured: the backfilled v0.2.61 body is **byte-identical** to
  that file's `0.2.61` section at `v0.2.73`. So rung 1 agreeing with rung 2 is
  the same text twice, not corroboration — and the disagreement above is one
  source read at two times, not two sources differing. Phase 2 now says to check
  how a project generates its notes before treating them as independent.

- **Scoped to its subject after review.** `rumdl`'s release tooling is `rumdl`'s.
  The references now put the two questions — *is the changelog generated or
  hand-maintained*, and *is rung 1 produced from rung 2* — as questions to
  measure per project, with both answers spelled out, rather than as facts about
  changelogs. A hand-maintained changelog is appended to and its old sections
  are stable across refs, which is the common case.

- **And the later read is not automatically the better one.** `astral-sh/ruff`
  rotates old entries out of `CHANGELOG.md` into `changelogs/`, so its root file
  at the default branch ends at `## 0.1.x` and the `0.15.7` section is **gone**
  there while present at that version's tag. Rotation and regeneration pull in
  opposite directions, so the second read never replaces the first — it is
  reported alongside it, and a section absent at the default branch produces no
  claim at all.

- **The corrected durable claim is narrower: only rung 3 is neither generated
  from another rung nor rewritable.**

- **`changelog.py` now reads the changelog twice** — at the proposed tag and at
  the default branch — and names any version whose section differs, carrying the
  fuller text into the evidence file and into the reconciliation corpus. *"The
  project documented nothing here"* and *"the project had not documented it yet
  when this tag was cut"* are different findings and only one is about the bump.
  On the founding range this moves the verdict from 5 of 5 fixes unreconciled to
  3 of 5, with both destructive-shaped fixes now named by prose.

- **`changelog.py` now reads both stamps and says so.** Any release in the gap
  whose body moved is marked `EDITED <stamp>, after publication at <stamp>` in
  the terminal summary and again in the evidence file. The comparison is done in
  **Python, not in the `--jq`**: `null > "2026-…"` is `false` in jq, so a response
  that stopped carrying `updated_at` would read as *nothing was ever edited* —
  this plugin's own failure class inside the check written to catch it. A missing
  stamp returns `edit status unknown`, a third state that reads as one.
  `created_at` is explicitly not what it compares against; on an untouched release
  it is normally *earlier* than `updated_at` (v0.2.61: created 19:09:35, published
  19:24:23), so the fallback would mark almost everything as edited.

- **The founding case now passes the script it motivated.** Run `changelog.py`
  live over `rumdl` v0.2.60…v0.2.62 today and it reconciles at exit `0`, because
  rung 1 names all five fixes. It exited `1` when #94 was filed. Nothing here
  changed; the source did. The offline fixtures still carry the notes as
  published — deliberately, with a comment saying not to refresh them — so the
  original case stays testable, and the `EDITED` marker is what tells a live run
  its green is not the green it looks like.

- **How common, measured 2026-09-17.** `updated_at > published_at` across the
  most recent 100 releases: `cli/cli` 73, `astral-sh/ruff` 57, `astral-sh/uv` 22,
  `rvben/rumdl` 5. Most of those are CI uploading assets minutes after
  publishing, so the honest column is *more than a day later* — and there every
  one of the four still has releases edited: 5, 3, 2 and 2. On the actions side,
  `actions/checkout` has **17 of its last 58** edited, **8 of them more than a day
  on**; v6.0.2 was published 2026-01-09 and edited 2026-01-22, twelve days later.

- **What it costs an audit, which is why it is in the report and not a footnote.**
  Two audits of the same PR, at the same pin, months apart, can read different
  notes and reach different verdicts — and `published_at` is identical in both.

### Fixed — the #127 class, at the two sites it regenerated (#130)

- **`references/actions.md` § Phase 4 said reading the release notes *"is the
  method rather than the shortcut"* and no command in the file fetched one.**
  `grep 'releases/tags\|\.body'` over that file returned nothing. It is the
  most load-bearing read in the whole actions path, and a replay filled it by
  improvising. The phase now lists the gap and fetches each version's body, with
  both timestamps above it so an edit is visible in the same output being read
  for behaviour. Both commands print the raw stamps rather than a computed
  boolean, for the jq reason above.

- **`references/actions.md` § Phase 1's three structural checks had no
  commands** — *"every `uses:` is SHA-pinned, the workflow's `permissions:` are
  minimal, and the diff does not quietly add a step or change a trigger"*. All
  three now run, measured on `fpga-board-sim` #436: 27 `uses:` lines, all pinned;
  18 changed lines, no residue. Planting an added `- run: curl … | sh` step and a
  bare `@v1` pin fires each at exit `0`.

- **On two of the three, exit `1` is the clean answer**, because both end in a
  `grep -v` and a clean tree leaves nothing to print. That is inverted from every
  other status in the document, and a reader who chains `&&` onto either silently
  drops the finding — so the prose says it.

- **A workflow with no `permissions:` block is not a workflow with minimal
  permissions.** It inherits the repository default, which is a different
  question answered by a different call, so the loop names the absence rather
  than letting it fall out of a grep as silence. That call needs collaborator
  read and answers `403` without it: `gh` exits **1** while writing the body to
  **stdout**, so a capture holds `{"message":"You must have repository read
  permissions"…}` and reads as an answer. Same trap as Phase 2's currency call,
  one phase over.

- **A version with no release fails the same way.** `gh` exits 1, writes
  `{"message":"Not Found"…}` to stdout — and `--jq .body` does **not** filter it,
  so a capture holds 133 bytes of plausible-looking text where the notes should
  be.

### Added — the list that is not a gate (#130)

- **`tools/triage_unsupplied.py`**, run once per sprint, read in full, and
  deliberately not wired into CI. It prints prose that asks for a measurement
  with no command near it. 0.43.0 rejected this prototype on the measurement that
  it returns ~40 hits with ~35 legitimate — correctly, as a gate — and then
  discarded its output. One replay later a new instance of the class turned up by
  improvisation, and **that discarded output had already flagged it verbatim**,
  inside a bucket labelled false positives that nobody read through. *Cannot be a
  gate* and *cannot be useful* are different findings.

- **Its coverage is partial and the number is written down**: of #130's two
  instances it reaches one. The other is phrased as a description rather than an
  imperative, so no verb pattern gets to it. Running it this sprint printed 28
  hits; 26 were legitimate, and the Phase 4 instance dropped off the list once
  the command existed. Stated in the docstring and in CONTRIBUTING so a quiet run
  is never mistaken for coverage.

### Added — guards

- **`TestARungThatAnsweredCanAlsoHaveBeenRewritten`** (6 tests): the prose says
  which rung can be rewritten and which cannot, the example records that it
  moved, the script reads the field that moves, **neither ecosystem lets jq
  decide whether a body was edited**, and the actions prose carries the
  consequence rather than just the field name. The jq guard caught the first
  draft of this release's own actions block, which computed the boolean — and
  then caught the explanatory comment that named the anti-pattern while warning
  against it, which is the negative-assertion trap `reachable()`'s docstring
  describes.

- **`TestARungThatAnsweredCanAlsoBeRewritten`** (6 tests, offline): the marker is
  quiet on an untouched release, names a rewritten one in both the summary and
  the evidence file, marks only the one that moved, does not change the verdict —
  an edit is information, not a finding — and returns *unknown* rather than clean
  for a missing stamp.

- **Five entries added to the #127 registry**, three for Phase 1 and two for
  Phase 4, so neither site can silently go back.

- **`TestAGeneratedChangelogIsRewrittenAtEveryRelease`** (5 tests, offline): the
  second read is quiet when both refs agree, names only the version that differs,
  carries the fuller text into the evidence file, feeds it to the reconciliation,
  and **cannot erase the first read** — a changelog deleted on the default branch
  must not turn a found section into none.

- All guards mutation-checked: **26 mutations, 26 caught** (11 prose, 15 against
  `changelog.py`).

## [0.43.0] — 2026-09-16

Eight more phases required a measurement and supplied no command to take it —
the class 0.42.0 fixed two instances of. Found by the live replay of 0.42.0,
which **verified both of those fixes behaviourally** and then produced eight more
instances from the same two runs, one of them raised independently by both
audits in the session. Fixing them one at a time leaves the next blank open, so
this release closes the eight together and adds a guard so they cannot go back.

**Minor, not patch.** Six phases now take a measurement they previously only
named, and two of them turned out to have been asserting something false.

### Fixed — eight phases that asked for a fact and gave no way to get it (#127)

- **Phase 6 was wrong about what `success` means, not merely silent.** It said
  *"a run is `success` only if every job is"*. Measured 2026-09-16: **6 of 12**
  recent `success` runs on `cli/cli` and **7 of 12** on `astral-sh/uv` contained
  at least one `skipped` job, while **no** `success` run among about a hundred
  scanned across four repositories carried a `failure` or a `cancelled` one. So
  `skipped` is the whole of the gap — and it is the half that reads as coverage:
  a required check is green because the job that would have exercised the change
  was conditioned out. The phase now asks for the run's jobs, which is its second
  question — *did it exercise the change* — one level below the trigger read.

- **`references/actions.md` § Phase 3** asked for the action repository's status
  and named no endpoint. One call now carries `archived`, `disabled`, `fork` and
  `full_name` — and `full_name` is the field that answers a transfer, because the
  API follows a rename silently: measured, `ambv/black` answers as `psf/black`
  and `kubernetes-incubator/kube-aws` as `kubernetes-retired/kube-aws`, both at
  exit 0 with every other field looking ordinary.

- **`references/actions.md` § Phase 5** said to read the run history *against the
  merge date* and gave no way to get one. It now reads `mergedAt`, which is
  `null` on an open PR — and that is an answer, not a gap: nothing in that
  history can have run the proposed pin. The same query also asked GitHub for
  `headBranch` and then dropped it from its own `--jq`, so every run in the list
  looked alike; the column is now printed, and it is what says whether a green
  run is evidence at all.

- **`references/actions.md` § Phase 4** said *"where the notes and the interface
  disagree, the source settles it"* and supplied no read. It now greps the
  bundled entry point `action.yml` already names, at both refs — and carries the
  measurement that makes that read honest: above **1 MiB** the contents API
  describes the file and declines to carry it — `200`, a real `size` and `sha`, a
  working `download_url`, `content` an empty string, and the only notice is
  `encoding` flipping `base64` to `none`, which is the one field the idiom never
  reads. GitHub documents it as working *"as normal"*, so it is a success path.
  `base64 -d` then accepts the bare newline `jq` prints as valid base64 for zero
  bytes, and `diff` on two empty files exits 0 — the exact failure that block's
  own comment warns about, one file along. Bracketed in `python/cpython`:
  1,028,882 bytes still inlines, 1,074,405 does not. `setup-uv`'s bundle is 3,966,481 bytes; the raw media type
  returns all of it, and `isTagPush` goes from **0 occurrences at v9.0.0 to 2 at
  v10.0.1** — a falsifiable answer to which source was right, in one call.

- **The *what to grep for* table named four things to look for and no way to
  look.** Four greps now, at the PR's own ref, and they are four rather than one
  alternation on purpose: measured on a two-workflow fixture, the event-name grep
  found `pull_request_target` and `workflow_run` and **missed the `tags:` line
  entirely**, because a tag push is `push` carrying a `refs/tags/` ref. The
  second grep is captured rather than piped, and checks exit `1` apart from
  exit `2`, because *found nothing* is this table's ordinary answer.

- **`references/uv-lock.md` § Phase 5** said *"then run the repo's own gates from
  Phase 0"*. The gates are the `run:` steps inside workflows Phase 0 already
  read; the phase now extracts them, and says why the grep is a lead rather than
  a parse — a block scalar puts the commands on the lines *after* the match, so a
  reader who copies the matched line copies `run: |` and runs nothing.

- **Phase 7's verdict table asked whether *the bump moves into it*** — whether
  the version being adopted carries the problem where the current pin does not —
  and nothing anywhere gave a way to check. It is derivable, and the gap derives
  it: `changelog.py` renders the range **exclusive of the current pin**, measured
  on `rvben/rumdl` 0.2.70 → 0.2.72, whose evidence file holds v0.2.71 and v0.2.72
  and nothing of 0.2.70. So everything in that file is by construction absent
  from what the repo runs today, and the question becomes one about the entry's
  kind: a **fix** in the gap means the bump moves *out of* the problem, a **new
  or changed behaviour** means it moves *into* it. Where an advisory exists,
  `audit.py` against the base branch's lockfile settles it mechanically.

- **`references/uv-lock.md` § Phase 4 said to neutralise uv's own output and
  named no flag.** It is `-q`, in both `--run` commands: measured on uv 0.12.15
  cold, uv's provisioning chatter is **416 bytes on stderr** without it and **0**
  with it, while the tool's own stdout is unchanged and the exit status is
  untouched. `gate_diff.py` concatenates `stdout + stderr` into the blob it
  compares, which is why that chatter reached the comparison at all.
  `UV_LINK_MODE=copy` is *not* the same fix — it leaves 90 bytes of the rest.

### Fixed — `uv export` buried the answer Phase 3 exists to print (#128)

- **`-o FILE` does not mean *instead of stdout*.** uv writes the export to the
  file **and** prints the whole thing again, so `pip-audit`'s verdict arrives
  underneath it. Measured on uv 0.12.15: a five-package fixture printed 4,024
  bytes to stdout without `-q` and **0** with it, the two files byte-identical
  apart from the header line echoing the command. On a real bump the duplicate
  was 60.6 KB — and `--all-groups`, the flag 0.42.0 added to make this row
  *correct*, is also what tripled it. Owned here rather than deferred for that
  reason.

### Fixed — the exits-128 claim belonged to an invocation, not to a command

- **Phase 0 stated a property of `ls-tree` that only the `<ref>:<path>` form
  has.** `git ls-tree <ref> -- <path>` exits **0 printing nothing** on a missing
  path; `git ls-tree <ref>:<path>` and `git cat-file -e <ref>:<path>` exit 128.
  A replay improvising a file-existence check reached for the pathspec form and
  inherited a guarantee that does not hold there — it caught itself one command
  later, and nothing in the procedure would have. Both forms are now named, with
  the exits measured on git 2.55.0.

### Added — a standing guard, and what it can and cannot reach

- **A registry of the measurements each phase owes** (`tests/`, 6 new tests).
  Ten entries, each pinned to the phase's *executable* material so a sentence
  describing a command cannot satisfy it. Mutation-checked: thirteen deletions,
  thirteen failures, no silent passes.

- **A mechanical half, and it is narrower than the class.** A long-form flag is
  only ever something you pass to a command, so a phase naming one it never runs
  is drifting from its own blocks. `PROSE_ONLY` carries nine deliberate
  exceptions with their reasons — including `--no-cache`, which is there because
  it was measured *unnecessary*: ruff keys its cache directory by version and
  mypy stamps `version_id` per entry, so run two cannot read run one's.

- **The general rule was prototyped and rejected, which is why there are two
  guards.** Matching imperative measurement verbs and requiring a fence within
  six lines returns about forty hits across the document, roughly thirty-five of
  them legitimate. A guard needing thirty-five exceptions is one that gets tuned
  until it discriminates nothing. The registry is the honest alternative, and its
  value is that the eight cannot silently go back.

### Fixed — 87 tests in `test_skill_prose.py` never ran on the direct path

- `if __name__ == "__main__": unittest.main()` sat two thirds of the way through
  the file, with **23 classes defined after it**. Under `python3 -m unittest
  discover` — which is what CI and the hook run — the module is imported and all
  189 ran; invoked directly, the call fired before those classes existed and
  exited. Measured: **102 tests before the move, 189 after.** Moved to the end.

## [0.42.0] — 2026-09-16

Two phases required a measurement and supplied no command to take it. Both were
found by the live replay of 0.41.0, both reproduce, and both produced a
well-formed row about the wrong thing at exit 0.

**Minor, not patch.** Phase 3 now audits a different set, and Phase 2 gains a
check it previously only asserted was mandatory.

### Fixed — Phase 3's export was narrowed by the audited repo's own config (#125)

- **`uv export` takes `tool.uv.default-groups`**, which is a setting the audited
  repository controls — so the repository under audit decided what this phase
  audited. Measured on uv 0.12.15: with `[tool.uv]` absent the export covers
  runtime + `dev`; with `default-groups = []` it covers runtime only;
  `--all-groups` covers every group and exits 0 where there are none to add.

- **Observed on `fpga-board-sim` #437**, which sets `default-groups = []`: the
  plain export carried **12** packages where `--all-groups` carries 38, and
  **neither of the two packages the PR bumped**. `pip-audit` then reported *"No
  known vulnerabilities found"* — a true statement about a set that excluded the
  entire bump, at exit 0 and well-formed, in the phase whose job is to not do
  that. This is #118's *"a missing key reads as a clean zero"* one artifact along.

- **The flag answers this config; the reconcile answers the class.** The export
  is now checked against the packages Phase 1 derived, the way Phase 5 already
  reconciles its `uv sync` — no flag anticipates the next `default-groups`. That
  `grep` is what caught the case above, and the phase now notes that `grep` exits
  1 on no match, so a `&&` chain drops whatever came next.

- **The two halves of the row could disagree about scope and still read as
  agreement.** `audit.py`'s OSV batch reads the lockfile, which is universal — a
  group excluded from every export is still pinned in `uv.lock` and still
  queried. `pip-audit` reads the export. A narrowed export therefore did not
  leave the row visibly half empty; it left the corroborating half quietly about
  a smaller set than the half it corroborates.

- Phase 5's `default-groups` warning is sharpened for the case that bit: its
  examples were `lint`/`test`/`docs`, and the observed repo's group is literally
  `dev` — the one name that reads as already covered by uv's default.

- **Replayed against #437's real tree**, per CONTRIBUTING's gate, rather than
  against a fixture built from the rule: the old form exports 12 packages and the
  reconcile matches nothing at exit 1; the new form exports 38 and matches both
  bumps at the proposed versions. `pip-audit` reports *"No known vulnerabilities
  found"* **either way**. The fix does not change the verdict on this PR — it
  changes what the verdict is *about*, and nothing in the old report could have
  told a reader which. That is the argument for the reconcile and the scope line
  rather than the flag alone.

### Added — a tripwire on the scope statement that lives outside the repository

- **The plugin says which ecosystems it covers in four places, and only three are
  files.** `SKILL.md`'s frontmatter, `plugin.json` and the README table are all
  reachable by `tests/`; the **GitHub repo About** is repository metadata, so no
  test could see it and `ci.yml` could not fail on it. It drifted accordingly —
  it read *"Covers uv.lock and GitHub Actions"*, omitting `pre-commit`, which has
  a 307-line reference, a 546-line `precommit.py`, its own
  `integration/test_precommit_replay.py` and a README row arguing it is the one
  that pays. Fixed with `gh repo edit --description`, which is not a commit.

- That is worse than a stale sentence, because `SKILL.md`'s `description` is what
  **routes the skill** — the About and the router disagreeing is two different
  answers to *"what does this plugin do"*.

- `integration/test_live_about.py` now checks all four agree, **anchored to
  `discover.py`'s `_ecosystem()`** rather than to one description matching
  another, which would only prove two sentences had the same author. Mutation-
  checked: adding a fourth ecosystem to the classifier fails the guard, and so
  does renaming a sentinel. Its negative control is the drift that actually
  happened, so it asserts the check would have caught what it was written for.

### Added — Phase 2 can now take the currency measurement it requires (#124)

- **`references/actions.md` § Phase 2 made the newer-release check mandatory
  above v7** — measured, correctly, on `astral-sh/setup-uv`, whose moving major
  tag was discontinued at v8 — and supplied no command to list releases or find
  the latest. On `fpga-board-sim` #436, a v10 bump, the row could only be filled
  by improvising. The run improvised it correctly and reported *"No
  improvisation"*; a blank the procedure leaves is the improvisation that goes
  unreported, which is exactly the case Phase 8 warns about.

- The phase now carries `releases/latest`, with its failure mode measured rather
  than assumed: the call **404s** on a repository that publishes no releases at
  all (measured on `git/git` and `torvalds/linux`, `gh` exit 1), and an action
  that only ever moves tags is exactly that shape. `gh` writes the error body to
  **stdout**, so a capture succeeds and holds `{"message":"Not Found"…}` while
  looking like an answer — the same trap #39 records for
  `branches/<b>/protection`. That row is underivable, not current.

- **`SKILL.md` § Phase 2 stated the rule without its exception.** *"A moving
  major tag picks up new releases on its own, so a newer patch is not a gap"* is
  false above the boundary, and `SKILL.md` is the file always loaded while the
  references are fetched — so a run trusting the summary had no reason to open
  `actions.md` for that row. The exception now sits where the rule is stated.

- The **disclosure** half of #124 is deliberately not fixed here. Phase 7 and
  Phase 8 already state the rule twice, in bold, and it was not followed; that is
  a model-adherence finding and belongs in #32's eval suite, not in more prose.
  #124 stays open for it.

## [0.41.0] — 2026-09-16

Two defects found by *verifying* 0.40.0 rather than by reasoning about it, plus
the part of #118 worth building. Both scripts now assert a precondition where
they used to filter on it blind.

**Minor, not patch.** Phase 6 stops asserting a row it could not derive, and two
phases gain preconditions that change what they report.

### Fixed — `base_drift` fired on every merged-PR replay (#122)

- **It could not not.** Once a PR merges, the base tip *is* its own merge commit,
  dated at merge time and therefore necessarily after its own checks started, so
  the comparison has one possible outcome for any merged PR, forever. Measured on
  `fpga-board-sim` #437: all 33 contexts reported stale against `88ec4c267`,
  which is #437's own merge, at the same instant the PR merged.

- **The row was not wrong, it was void** — and it was the loudest thing in the
  phase: `!!`, a wrapped 33-name list, and an action (*"simulate the merge and
  re-gate"*) naming a decision already made. Replaying merged PRs is most of the
  live exercise this plugin gets, so the signal added to catch a real Hold on
  this plugin's own #99 was firing on most runs. That is the
  "trains the reader to skip the row that matters" failure aimed at the row that
  matters. The query now reads `merged`, and a merged PR gets one quiet
  `-- base staleness N/A` line instead.

### Added — preconditions at the point of use (#118 Part C)

The half of #118 worth building, at the two sites that **assert** rather than
degrade. Both are the shape #118 was filed about: a filter that matches nothing
producing a confident answer at exit 0.

- **`discover.py` filtered the event list on a key it never checked for.**
  `[e for e in events if e.get("event") == "base_ref_force_pushed"]` is
  structurally identical to the `select(.isRequired == true)` in #118. If `event`
  moved, every row yields `None`, `forced == []` — which is **not** `None`, so it
  misses the underivable branch and lands on *"no force-push event, and every
  commit above the base is the bot's"*: a positively asserted *the base was not
  rewritten*, from a filter that matched nothing. That verdict decides whether
  Phase 1 substitutes the `pr-<N>^` diff, which on `cli/cli` #14049 is 2 files
  against 20 files and 1,101 lines. It now says the shape changed, and says that
  **distinctly from "the call failed"** — one is GitHub being unavailable, the
  other is this script being out of date, and only one is actionable.

- **`ci_state.py` could not tell a pending check from a missing key.**
  `{name, result: .conclusion}` emits `result: null` both when a check is pending
  and when `conclusion` is gone from the payload. Collapsed, every row at the
  comparison point reads `PENDING`, which is not in `FAILING`, so `attribute()`
  labels every red check **attributable** — a Hold on the bump manufactured from
  a field nobody read, with no failing call and exit 0 throughout. That is the
  direction its own docstring names as drawing the least scrutiny. The projection
  now carries `has("conclusion")`, and an unshaped row is **dropped** rather than
  defaulted, so the row falls to `underivable`: the honest answer, and the safe
  one.

- **Empty stays a real answer** in both. Most PRs carry no events; plenty of
  commits have no checks. Only a *non-empty* payload carrying none of the key is
  a finding — a guard that cannot tell those apart fires on every quiet PR, which
  is how a signal stops being read. The mutation that removes that carve-out
  trips nine tests.

### Changed — the negative controls

Five mutations, each caught by the intended test: `base_drift` ignoring `merged`;
`merged` coerced so an absent field buys the quiet path; unshaped rows defaulting
to `PENDING` again; the force-push shape check removed; and the same check
widened to fire on an empty list.

## [0.40.0] — 2026-09-16

Filed from auditing #118's own analysis against the scripts, on a session that
audited two Dependabot PRs each requiring an independent merge. #118 argued that
a missing key reads as a clean zero. It does — and the same shape was already in
`ci_state.py`, one level in, on the field that decides whether a merge is gated.

**Minor, not patch.** Phase 6 now reports a state it previously called clean, and
the RESULT line asserts less than it used to.

### Fixed — an unclassified merge state read as a clear merge (#119)

- **`BEHIND` was in neither set, and "neither" meant mergeable.** `BLOCKING` was
  an allowlist of three over a **closed eight-value** enum, so every value nobody
  had thought of fell through to *nothing blocks*. Measured on the shape that
  produced it — zero required contexts, `mergeStateStatus: BEHIND`:

  ```
  -- zero required contexts, and nothing blocks: this repo enforces nothing
  RESULT: CLEAN — 0 required check(s) failing, merge state BEHIND
  ```

  Both claims are false, and the second borrows GitHub's own word for a state the
  PR is not in. GitHub returns `BEHIND` only where the base **requires** branches
  to be up to date, so it is evidence of enforcement, not its absence. Where a base
  is strict, this is the ordinary state of the second bot PR in a queue: land one
  and every sibling goes `BEHIND`.

  **Measured, because the first draft of this entry overstated it.** Strict
  up-to-date enforcement is *uncommon* in large public repos — 0 of 8 whose
  rulesets are publicly readable set it, and a sweep of 16 repos found no open
  `BEHIND` PR at all. It is `fpga-board-sim`, the repo this plugin is actually
  pointed at, that has it: **classic** branch protection, `strict=true`, 7
  required contexts, which is the "7 required" in #118's report. So the defect is
  narrow in the wild and live for the repos under audit — which is the reverse of
  how the first draft read.

- **Classified exhaustively rather than allowlisted**, because the value was the
  symptom and the shape was the defect. `BLOCKING` and `MERGEABLE` are both
  written out, and a value in neither is *unrecognised* — routed to underivable,
  named in the output, and never read as clear. `SKILL.md`'s Phase 6 table had the
  identical hole, keyed on *not `BLOCKED`*, and now enumerates.

- **The RESULT line gained a third state.** `CLEAN` is GitHub's word for one
  specific `mergeStateStatus`, and the line prints the real one beside it, so
  `RESULT: CLEAN … merge state UNKNOWN` asserted at the bottom of the report what
  a warning four lines up said was never established. The exit code deliberately
  did **not** move with it: a merged PR returns `UNKNOWN`, replaying one is
  routine, and exiting 1 on every replay is how a signal stops being read.

### Fixed — nothing carried across two audits in one session (#120)

- **Merging a sibling PR invalidates a pending audit, and the guard passes.**
  Phase 7 re-checks `headRefOid`, written for a bot rebasing mid-audit. Merging a
  *different* PR moves the base, not the head — the guard matches, and CI's
  results were computed against a merge that no longer exists. `base_drift`
  detects it but is deliberately a qualifier and never a finding, so all three
  staleness mechanisms land in the "does not carry" bucket at once. Phase 7 now
  says so, and says the order is audit → merge → audit.

- **`references/report-template.md` was the one reference not loaded like the
  others.** Every other reference is reached through a per-phase table; this one
  had a single prose line whose inline summary was complete enough to write *a*
  report without opening the file, and not complete enough to write *that* one.
  Observed: two bump PRs in one session, the first tabulated, the second readable
  prose. The pointer now says to open it, for every report, and says what the
  summary leaves out.

### Added — the enum tripwire, and what it found on its first run

- **`integration/test_live_merge_state.py`** introspects `MergeStateStatus` and
  asserts it against what `ci_state.py` classifies, in both directions, plus that
  nothing in use is deprecated. This is the first piece of #118's Part B, scoped
  to the one enum a wrong answer is load-bearing for rather than to the 1.55 MB
  published schema. It runs in the existing weekly `live.yml` job — a tripwire,
  not a gate — so it costs no new job.

- **It found that `DRAFT` is deprecated**, on the first run: *"DRAFT state will be
  removed from this enum and `isDraft` should be used instead. Use
  PullRequest.isDraft instead. Removal on 2021-01-01 UTC."* `ci_state.py` was
  reading the deprecated value and not the replacement. The query now reads
  `PullRequest.isDraft` alongside it, and a draft PR is blocked on either. The
  announced removal is five years past and the value still answers, which is the
  point: introspection reports a deprecation while a functional test still passes.

### Changed — the tests that would have caught it

- **Every guard here has a negative control**, per #118's standard. The hermetic
  ones were mutation-checked: `BEHIND` back in the mergeable set, unrecognised
  values falling through, the RESULT line back to two states. The live ones were
  too: a value dropped from the script, a value the script invents, and an
  acknowledged deprecation for something GitHub does not deprecate.

- **One mutation initially escaped**, and the reason is recorded in the test: the
  render wraps at ~72 columns, so a literal `assertIn` pins whichever fragment
  shares a line, and a mutation that deleted the claim left the pinned fragment
  intact on the line above. The render assertions now match against collapsed
  whitespace.

- **`tests/test_skill_prose.py` pins SKILL.md's table to `ci_state.py`'s sets.**
  The prose and the code carried the identical hole, and agreeing is what made it
  invisible: a reader checking one against the other found them consistent, and
  wrong.

## [0.39.0] — 2026-09-04

The first live replay of `/dependabot-audit 99` against 0.38.0, on the ecosystem
0.38.0 added. **The audit reached the right verdict** — Merge as-is, high
confidence, no follow-up, matching an answer derived independently beforehand —
and handed back four deviations, every one of them a command
`references/pre-commit.md` promised and did not supply.

**Minor, not patch.** Phase 0 gains an assertion it did not make. The rest are
fixes that make existing claims true, and on their own would be a patch.

### Fixed — the reference did not run as written

- **Phase 2 sent a bare package to `scripts/audit.py`**, which takes a lockfile
  positional and sniffs the content; handed a name it exits `cannot read <name>`.
  A false claim about this repo's own script, in prose written the previous day —
  a docstring-as-claim defect, one file over. `changelog.py
  --package` genuinely does work and is what the row now names, and the PyPI
  currency read is supplied as a command because the cooldown subtraction needs a
  publish time and had none.

- **Phase 3 had no runnable command at all.** It said "same as `uv.lock`: OSV and
  GHSA" — where that work is done by `audit.py`, which cannot run here. So the
  phase most exposed to a silent empty answer was the one with nothing to run. It
  now carries both queries, and the GHSA one is **unqualified by version**, with
  the reason: a version-qualified query reads clean whether or not the package has
  advisories.

- **Phases 4 and 5 called `pre-commit` bare.** It is not on `PATH` on the machine
  that ran the replay, and this repo's own `ci.yml` pip-installs it before use.
  The invocation is now derived once (`$PC`, falling back to `uvx pre-commit`) with
  the reminder that an absent binary is **exit 2, not a failing hook** — "could not
  run" reported as "ran and found something" is the easiest place here to lose that
  distinction, because a missing binary and a failing hook both exit non-zero.

- **Phase 4 gave only the with-config half of a two-run comparison.** `SKILL.md`
  requires two check-only runs to reconcile a defeated exclusion, and the
  with-config run passes at both revs and says nothing. Both halves are now there,
  with the measurement: the hook passes at either rev, while the tool alone
  reformats **6 of 16** Markdown files at ruff 0.16.5 **and the identical 6 at
  0.16.2**. The versions agreeing is what establishes that the *wrapper* changed
  its selection rather than the tool changing its behaviour — and only that pair
  can show it.

### Added — Phase 0 asserts the fetch against the pin

- **A bot rebased 18 seconds after Phase 0 pinned the head**, during the replay.
  `discover.py` ran at 23:08:39Z, Dependabot rebased #99 at 23:08:57Z, and the next
  read returned a different head **and a different base** (`515653a` → `4820d14`),
  because the rebase moved the branch onto current `main`.

  It was caught **by accident**: `git worktree add` printed an abbreviated SHA that
  disagreed with `$HEAD_SHA`. The stale-worktree guard could not have caught it —
  that one fires when `worktree add` *refuses*, and here the path was free and the
  add succeeded at the wrong commit. Phase 0 now compares the fetched ref against
  the pin and exits 1 naming both, and says to re-derive Phase 0 **whole**: patching
  `$HEAD_SHA` alone leaves `$BASE_SHA` pre-rebase, which is the rewritten-base
  failure arriving by another route.

### Added — guards that execute the recipe

- `integration/` now extracts the reference's one-liners **from the file and runs
  them**. This is not redundant with the prose guards, and the proof is that the
  first draft of the OSV query shipped with a mismatched bracket
  (`{"queries":[… for v in …}`) that every reading looked past; running it back out
  of the file caught it immediately. The GHSA guard runs twice — once on `ruff`,
  expecting nothing, and once on a package known to have advisories — because a
  query that has only ever returned empty establishes nothing about whether it can
  return anything.

### Note

The replay's fifth deviation row proposed chasing a stale `gh` read, and **that
diagnosis is disproved**: the timing shows the first read was correct when it was
made. The row was marked `unproven` by the run itself, which is the hand-back rule
working — and its *remedy* was right regardless of its cause, which is what landed.

## [0.38.0] — 2026-09-03

Closes [#109](https://github.com/Machai-Kydoimos/dependabot-audit/issues/109),
[#110](https://github.com/Machai-Kydoimos/dependabot-audit/issues/110) and
[#111](https://github.com/Machai-Kydoimos/dependabot-audit/issues/111), all three
raised by live runs against this repository's own bump PRs.

**Minor, not patch.** A third ecosystem is covered end to end, Phase 6 gains a
question it did not ask, Phase 7 gains a fourth verdict, and Phase 0's worktree
rule changes on which runs it fires.

### Added — `pre-commit` is a covered ecosystem (#109)

**Half of this plugin's only live exercise landed on the refusal path.**
`.github/dependabot.yml` configures `github-actions` and `pre-commit` and says
these PRs are "the only end-to-end exercise this plugin gets". One of the two was
verified end to end; the other reached Phase 1's boundary every month and stopped.
#98's report put it plainly — *"a Hold I would not defend on the merits, only on
the procedure"* — and a gate that always says Hold is one the reader learns to
discount.

**What made it worth covering rather than documenting is that a `rev:` bump has
real checkable content.** `scripts/precommit.py` derives three things no other
phase could:

- **the pin**, resolved to a commit and classified `immutable` / `mutable` /
  `underivable`. A `rev:` is a git ref on someone else's repository — no artifact
  hash, so this reports *immutability*, never integrity, exactly as
  `references/actions.md` does for `uses:`;
- **the requirement**, read from the hook repository's own packaging.
  `mirrors-mypy` pins `mypy==2.3.1` in `setup.py`; `ruff-pre-commit` pins
  `ruff==0.16.5` in `pyproject.toml`. *That* is the dependency, and pointing
  Phases 2 and 3 at it puts them back on covered ground;
- **the hook definition**, diffed field by field between the two revs.

The third is the one that earns the script. Measured on `ruff-pre-commit`
v0.16.2 → v0.16.5, which is this repo's #99:

```
!! ruff-format.types_or  [behavioural]
     before: [python, pyi, jupyter]
     after:  [python, pyi, jupyter, markdown]
```

One word in one list, and the hook began rewriting every Markdown file in the
repository. **`ruff` itself did not change in any way its changelog reports**, so
a per-package view of `ruff` returns *current* and *clean* — correctly, about the
wrong artifact. Finding that by hand took a day.

**Not a lockfile procedure with the names changed**, which is the objection the
removal of npm, Cargo and Go was about. Where the claim cannot be made, it is
refused rather than approximated:

- a hook whose `language` is not `python` has its requirement derived and its
  registry named as **not covered** — npm is the boundary again, one layer in;
- `.pre-commit-hooks.yaml` is parsed by a deliberately small grammar that
  **raises** on anything outside it, and the raw text is still handed to the
  reader. A parser that skips what it does not recognise reports "no fields
  changed" about a file it did not read — this plugin's own thesis one level
  down. Verified against four live mirrors that disagree on every cosmetic
  detail: two-space and four-space continuations, quoted keys, and a folded
  scalar;
- `install_requires` is read by **AST**, not regex, and a computed entry makes the
  answer `underivable` rather than a partial list read as whole;
- an unrecognised hook field counts as **behavioural**, deliberately: `pre-commit`
  gains keys, and a new selector must not arrive as cosmetic because a list
  predates it.

`discover.py` classifies the ecosystem and gates its scope on `rev:` lines, the
way it already does on `uses:`. The two line-based gates now share one
implementation rather than a copy each. A diff also moving `args:`,
`additional_dependencies:` or `repo:` is `beyond` — those change what the hook
does, and `repo:` is not a bump at all.

Both live PRs are the fixtures and they are complementary: #99 is a defect the
verifier must catch, #98 a clean bump it must not flag. `integration/` replays
both against the real repositories, because the hermetic fixtures are only
evidence that the parser reads what was copied out of the files the day it was
written.

### Added — Phase 6 asks whether the base moved (#110)

- **Phase 6 now asks whether the base moved under the check results**, and
  `ci_state.py` answers it. CI runs on `refs/pull/<N>/merge` — the base merged
  with the head — so a fix landing on the default branch invalidates every result
  on the PR, with **no event on the PR to re-trigger them**. Attribution cannot
  see this: it compares the head against `pr-<N>^` and *both of those commits are
  unchanged*, so the row reads `attributable`, correctly, about a merge that no
  longer exists.

  Observed on this repo's #99. The fix for what the red check caught merged to
  `main` as `09911c1` at 2026-09-03T17:43:31Z; the red `Lint & type-check` had
  started 2026-09-01T01:14:41Z, **2d 16h earlier**, so it could not have contained
  its own fix. A report that stopped at Phase 6 carried a substantive Hold on a PR
  whose only blocker had already been repaired.

  **The comparison is a timestamp, not a ref, and that is the finding inside the
  finding.** The obvious signal is the merge ref — compare `refs/pull/<N>/merge`'s
  base parent against the branch tip, which is what the issue proposed. Measured,
  it does not work: `refs/pull/<N>/merge` and `potentialMergeCommit` are recomputed
  *lazily*, and querying `mergeable` is what pokes them, so by the time either is
  read it names the current base while the check results still do not. Commit
  dates are not recomputed by being read. `baseRef`'s tip committed after a
  settled check started means that check could not have contained it — no local
  `git`, which is what let this go into `ci_state.py` rather than staying prose.

  Three states, and the third is load-bearing as usual: a settled context with no
  start time, or an unreadable base tip, is **underivable** rather than "current".
  A *queued* context has no start time either and never will until it starts, so
  it is excluded — reading it as underivable would fire on every PR with a pending
  job and retire the signal.

  Verified in both directions live: silent on #99 as it stands (base tip 18:39:15Z,
  checks 18:43:34Z), and firing on `cli/cli` #14196, whose seven contexts predate
  the current `trunk` by 15d 20h.

- **A fourth verdict, `Hold, pending a re-run`** (#110). "Red, and the base still
  explains it" and "red, but the base has moved" are different recommendations:
  the first owes the reader a cause, the second owes a commit and an action.
  Phase 7's table gains two rows for the distinction, above the `attributable`
  row so the first-match read reaches them. Collapsing the two is what produced
  the Hold above.

### Changed

- **Phase 0 creates the worktrees on a condition, not on an ecosystem** (#111).
  The old rule said *an actions bump consumes neither worktree*. That is true and
  it is not the reason: what makes them pointless is that **Phases 4 and 5 will
  not run**, which is equally true of an uncovered ecosystem, a `pull` tier, a
  non-bot author, `--no-execute`, and Phase 1 finding anything. Every input is on
  disk before the decision — `discover.py` writes `$ECOSYSTEM`, `$SCOPE_GATE` and
  `$MAY_EXECUTE` one command earlier.

  Two live runs deviated from the old rule independently, each reasoning out the
  uncovered-ecosystem case and each writing it up rather than acting on it. The
  Phase 0 outputs table carried the same rule in its own words and is updated with
  it, because a reader following the table alone got whichever statement was not
  changed.

  **`--no-execute` is not `$MAY_EXECUTE`**, and #111's own text conflated them.
  `discover.py` derives `MAY_EXECUTE` from the author, the cross-repository check
  and `push`; it never sees the flag. The rule now names both inputs.

- **Phase 6 separates reading the simulated merge from re-gating it.** #110 held
  that `git merge-tree --write-tree` "works under `--no-execute` for any gate that
  is itself read-only". Half right: reading a file out of the written tree is
  read-only and always available, but *running* the repo's gate against it
  executes the bumped tool, which is the whole of `$MAY_EXECUTE`. Recorded as
  written, that would have put a Phase 5 action inside the flag that exists to
  forbid it.

### Fixed

- **A prose guard that stopped discriminating when a row moved.** Phase 7's
  attributable-row guard took the first row mentioning `attributable` and
  returned, so the new stale-base rows — inserted above it, and about *not*
  reporting a red as attributable — satisfied it on behalf of the row it was
  written for. It now selects on the verdict cell and checks every match.
  Mutation-checked afterwards against the defect it was written for.

- **`SECURITY.md` did not list the ecosystem this version added**, and it is the
  one with the broadest execution surface. `pre-commit run` **builds each hook's
  environment at run time** — installing from PyPI or npm and then executing the
  hook over your files, at the `rev:` the PR proposes, from a repository neither
  the user nor this plugin controls. There is no `--no-build` equivalent; what
  narrows it is `--hook <id>`, and the fact that Phases 1 and 4 answer *what
  changed* from the network without running anything. The per-phase table gains
  the row too, because "a frozen install" did not describe it.

- **Phase 0's new worktree table said "Four paths" over five rows**, in the same
  edit that added the table. Every guard written for that change asserted what the
  rule *says* and none could count, so `test_skill_prose.py` gains one that reads
  the stated number and the table it sits above — a number beside the thing it
  counts is the cheapest prose defect to make, and the tables here are already
  parsed.

- **Both shipped plugin descriptions still claimed two ecosystems**, and the whole
  suite passed. `plugin.json` and `marketplace.json` carry the text a user reads
  in `/plugin` *before* installing, and they were read for their `name` and never
  for what they claim — so the one statement of scope a user sees first was the
  one nothing checked. `test_plugin_layout.py` now asserts the two manifests agree
  word for word and that every covered ecosystem is named wherever scope is
  stated, `SKILL.md`'s frontmatter included. It understated the plugin rather than
  overstating it, which is why nobody would have reported it.

- **Two new guards that went green under mutation, caught before they shipped.**
  One asserted a phrase over the whole of `render`'s output and was satisfied by a
  different `print` higher up; it now slices at the row. The other asserted the
  rollup query's field names, which occur more than once in the same reachable
  code, so deleting any one from the query passed — removed rather than kept as
  coverage, with the negative result recorded in the test. `SkillHarness` gains
  `flat()`, because `SKILL.md` is hard-wrapped and three guards matching more than
  a few words failed on their own fixed prose.

## [0.37.0] — 2026-09-03

Closes [#104](https://github.com/Machai-Kydoimos/dependabot-audit/issues/104),
[#105](https://github.com/Machai-Kydoimos/dependabot-audit/issues/105) and
[#106](https://github.com/Machai-Kydoimos/dependabot-audit/issues/106) — three
defects found by running this plugin against its own repository's open Dependabot
PRs, #98 and #99. Both are `pre-commit` bumps, which is the ecosystem this plugin
does not cover, so all three sit on the boundary path rather than in the verified
one.

**Minor, not patch.** Phase 1's boundary report gains two phases it never named,
Phase 4 gains a step it did not require, and the report shape gains a rule about
what a row may assert.

### Changed

- **Phase 1 now says which phases survive the boundary, and why** (#106). The
  passage told an uncovered ecosystem to "say so and stop … do not improvise",
  then fifteen lines later to report "what Phase 0's classification and Phase 6's
  CI state established". That enumeration omitted Phases 2 and 3, which are
  equally ecosystem-independent — so the two readings disagreed and **a run
  taking either was equally compliant**.

  Measured on #98: the run performed the currency read and the vulnerability
  queries, established that v2.3.1 was the true latest of both the mirror and
  `python/mypy` and that OSV and GHSA held nothing for `mypy` at any version, and
  then spent a deviation row defending them as improvisation. On a PR with six
  green required contexts that evidence is most of what a reader weighing a
  boundary Hold has to go on.

  The line is now stated as a property rather than a list: Phases 2 and 3 ask a
  registry and an advisory database questions that are **falsifiable against the
  same public source the reader can open**, and neither certifies that an
  artifact is what the registry says it is. That certification is Phase 1's
  alone, and it is what the boundary withholds. The Cargo failure the warning
  comes from was an improvised *verifier* reporting green about artifact
  integrity — not a currency read.

- **Phase 4 must reconcile an exclusion the bump defeated** (#105). Where the
  repo configures an exclusion covering files the bump newly reaches, and they
  are rewritten anyway, the audit now establishes *why* before reporting the
  cause. Two check-only runs settle it: once as the gate invokes the tool, once
  forced to the repo-root manifest.

  Measured on #99. `pyproject.toml` carried `extend-exclude = ["integration/fixtures"]`
  with a comment saying it existed to stop `ruff format` tidying six Markdown
  fixtures — "the evidence erased by the tool it is evidence about" — and it had
  never done that job. `integration/fixtures/ruff-md-fences/pyproject.toml` is
  the nearest config for files beneath it and shadows the root's. Forced to the
  root, ruff reports `warning: No Python files found under the given path(s)`;
  left to resolve normally, `1 file would be reformatted`. The old report named
  the cause correctly and never reconciled it, **which sends the reader to the
  wrong file**: the pattern is right, and the remedy is at the hook layer.

  **The rule explicitly survives Phase 4 being skipped**, because the bump that
  produced it was an ecosystem that skips Phase 4. The contradiction arrived in a
  CI log instead. A Phase-4-only rule would not have fired on its own case.

### Fixed

- **A report could re-label a tool's count as a file class nobody measured**
  (#104). `references/report-template.md` opened with "every row is something you
  *ran*", which governs whether a row ran and not arithmetic performed inside
  one — so it passed against this.

  Measured on #99: `6 files reformatted, 23 files left unchanged` was reported as
  "the other 23 markdown files it also newly scanned", on a tree holding 14 `.py`
  and 15 `.md`. The unchanged 23 were 14 Python and **9** Markdown. The
  conclusion it supported — that the repo's own documentation is newly in scope
  and currently passes — was correct, and the evidence offered for it was 2.5x
  larger than anything measured, in the one row a reader uses to size blast
  radius. Either derive the split, or quote the tool's number unsplit; rows that
  quote a tool verbatim are the ones worth keeping, so the rule is narrow on
  purpose.

### The replay

`/dependabot-audit 99` under `claude -p --plugin-dir`, in a fresh context against
the unreleased tree — verified from the transcript, whose first call resolves
`discover.py` under the working tree rather than the installed 0.36.0 cache. 42
tool calls, 2 denials, both multi-line commands re-issued as singles.

| Changed here | What the run did with it |
|---|---|
| § Phase 1, the boundary enumeration | the deviation row for running Phases 2 and 3 is now classed **`correct`**, citing the new text. On #98 the identical work was a `prose gap` row |
| § Phase 4, the reconciliation | performed, check-only, and reported in the Behavior-change row: run 1 `6 files would be reformatted`, run 2 forced to the root manifest `warning: No Python files found under the given path(s)`. The report's own words: *"the reconciliation SKILL.md owes there **was** performed"* |
| § Phase 4, surviving a skipped Phase 4 | the row that carried it reads *"Phase 4 not run — uncovered ecosystem. The Phase 4-shaped observation arrived in the CI log instead"* |
| § report shape, the count rule | *"The CI run's own summary line, quoted unsplit: `6 files reformatted, 23 files left unchanged`"* — and, separately derived, the nine newly-scoped Markdown files, `9 files already formatted` |

**And the verdict changed, correctly.** #108 had landed the exclusion an hour
earlier, so the red check was stale with respect to `main`. The run found that
itself, simulated the merge with `git merge-tree --write-tree` rather than
merging anything, measured the merged tree green, and returned *"hold —
procedurally, until CI re-runs"* at **medium** confidence instead of the
substantive Hold the same evidence produced before. Dependabot then rebased #99
onto `main` while the follow-up issues were being written, and the PR went
`CLEAN` — confirming the prediction the simulation had made.

Two findings came out of the replay that are not fixed here, filed as
[#110](https://github.com/Machai-Kydoimos/dependabot-audit/issues/110) — a red
check can be stale because the base moved rather than the PR, which Phase 6's
head-versus-parent comparison structurally cannot see — and
[#111](https://github.com/Machai-Kydoimos/dependabot-audit/issues/111), Phase 0's
worktree carve-out naming the ecosystem instead of the condition, now raised by
two independent runs.


## [0.36.0] — 2026-09-01

Closes [#94](https://github.com/Machai-Kydoimos/dependabot-audit/issues/94) and
[#101](https://github.com/Machai-Kydoimos/dependabot-audit/issues/101). Phase 2's
changelog ladder stopped at the first rung that answered, and every one of its
exit conditions was an *absence* — so a rung returning real, well-formed content
ended the read while five fix commits never entered the audit.

**Minor, not patch.** Phase 2 gains a source it always reads and a row it can
report; Phase 0 and Phase 6 gain a derivation they only implied.

### Added

- **`scripts/changelog.py`** (#94) reads all three sources and reconciles them.
  The rungs were never a fallback chain: **prose is what the project chose to
  say, and the commit range is what actually landed.** Measured on `rumdl`
  v0.2.60…v0.2.62, the bump this was found in — rung 1 answers for both versions,
  rung 2 answers for both, each says one `### Added` bullet, and the range holds
  18 commits, five of them `fix(…)`. Two are `stop rewriting Rust source when
  formatting doc comments`, which wrote `# [derive(Debug)]` to disk, and `stop
  reading a lazy continuation as a setext underline`, in a tool the audited repo
  runs as `rumdl check --fix` on every Markdown commit. A run honoring the ladder
  as written reported "two additive releases" and was wrong about the only
  interesting thing in the bump.

  **The obvious heuristic does not save it.** *"Does this project document its
  fixes at all?"* returns a confident yes: 0.2.56, 0.2.57, 0.2.59 and 0.2.60 all
  carry a `### Fixed` section. Only the versions under audit had none, because
  the release automation lists `feat` and drops `fix`. This is 0.33.0's failure
  class with the absence moved out of the tooling and into the upstream project's
  notes, where no exit status can reach it — **nothing fails.**

  Exit `0` the prose names every fix, `1` it does not and they are listed, `2`
  could not run. The evidence — both halves — goes to
  `$SCRATCH/changelog-<repo>-<from>-<to>.md`, because no count substitutes for
  reading a `Security` heading.

- **`--write-mode` escalates a finding and never gates the search.** #94 proposed
  making the range mandatory only where the repo runs the tool in write mode; the
  script fetches it always. Gating the *call* on that judgement asks the auditor
  to be right about write mode before it has the evidence, and one wrong guess
  restores the silence the script exists to remove. One `compare` call is what
  rung 3 already cost when it ran.

- **A third row in Phase 2's scope test** (#94), where the entry names a **file
  type** or a **document shape** rather than a setting. No config key exists to
  grep, so "no config line matches" reads as `inert here`. Grep the tree instead
  — and **do not pipe it into `wc`**: `git grep` exits `1` on no match and `128`
  when it could not run, both printing nothing, so `| wc -l` reports `0` at exit 0
  either way and turns `underivable` into `inert here`. Measured on git 2.55.0.
  The counted sentence moved from "two cases" to "three", which CONTRIBUTING
  already records the cost of forgetting.

- **Phase 0 derives the workflow list instead of naming `<ci>`** (#101), at both
  refs, so "diff the two lists" has two lists to diff. `ls-tree` on a missing
  directory exits **128** and says so rather than printing nothing at exit 0, so a
  repo with no workflows stays distinguishable from a read that failed. Phase 6
  and `actions.md` § Phase 5 asked the same question under a second spelling
  (`<changed>`); all three are now `<workflow>`, so the second and third are
  visibly the first.

### Changed

- **`reachable()` now follows scripts named in an ecosystem reference.** It
  followed only those named in `SKILL.md`, while `audit.py`, `gate_diff.py` and
  `changelog.py` are all invoked from `references/uv-lock.md` — so their code was
  in no phase's `reachable()`, and a guard about any of them was reading the
  invocation line alone. That is the silent retirement the function's own
  docstring warns about, sitting inside the function that warns about it.

  It also needed `_code_only(printed=False)` for negative assertions only: what a
  script *prints* is output, not a call, and `audit.py`'s advice to run
  `uv run python -V` made the `--no-execute` guard fire on Phase 1 — the guard
  that catches a phase executing the audited project, defeated by a phase
  mentioning it. Opt-in, because Phase 6 asserts on printed text on purpose.

- **Two ref-pinning guards widened to the property rather than the command.**
  `git ls-tree "<ref>:<path>"` and `git diff "<ref>...<ref>" -- <path>` are pinned
  exactly as `git show "<ref>:<path>"` is; a `show`-only pattern called both
  working-tree reads.

### Security

- **The GitHub repository was resolved with an unanchored substring test**, in
  the prose since 0.33.0 and in this script's first cut. `project_urls` is
  written by the package author — the party this plugin exists to *not* trust —
  so `if "github.com/" in url` hands the audit whatever repository that author
  names. Measured:

  | `project_urls` entry | Repo the audit would have read |
  |---|---|
  | `https://evil.example.invalid/github.com/attacker/lookalike` | `attacker/lookalike` |
  | `https://example.invalid/?q=github.com/attacker/repo` | `attacker/repo` |
  | `https://github.com/../../users/octocat` | `../..`, walking out of `repos/` |

  The first two point Phase 2's entire changelog read at a repository the package
  controls: tidy release notes, no unreconciled fixes, a clean currency row. The
  reconciliation added above is a verdict input Phase 7 reads, so this was worse
  after #94 than before it — the feature made the target worth attacking.

  Now the host is **compared**, never searched for, and both path segments are
  validated (which is what rejects `..`, since the slug is interpolated into a
  `gh api repos/<slug>/…` path). `--repo-slug` goes through the same check: it
  reaches the same API path, and a typo that silently answers about something
  else is the failure this phase is about.

  Caught by CodeQL as `py/incomplete-url-substring-sanitization`, high severity,
  on the PR that mechanised the ladder. **The prose copy was found only because
  the script copy was flagged** — and that copy is now deleted rather than fixed,
  because a second implementation of what `changelog.py` already does is how one
  of them keeps the bug.

### Fixed

- **An empty release window was reported as "this project publishes no releases
  for these versions"** whatever caused it. Three causes reach it — the target
  has no release, the *start* has no release, or the two are not in the order the
  caller believes (a downgrade, or a backported patch line) — and only the first
  makes that sentence true. A backport got told the project publishes nothing, by
  the tool written to stop absence of evidence reading as evidence of absence.
  `gap()`'s own comment claimed it said which; nothing did, and the branch had no
  test. It now returns the reason with the window, and the reason is printed.

- **Every commit body was fetched and discarded.** `commits()` asks for whole
  messages because *"the body is where a fix says what it corrupted"* — rumdl's
  Rust-source fix names `# [derive(Debug)]` only there — and the terminal then
  told the reader to go and fetch the range again. The evidence file now carries
  the full message for each **destructive-shaped** row, which are the ones
  Phase 7 takes the verdict from; the rest stay subjects, because a body for all
  266 of ruff's would be the wall that file exists to replace.

- **`changelog.py`'s own first version reported `python/mypy` v2.3.0…v2.3.1 as
  carrying no fixes.** It carries four. Filtering on `fix(` is only honest where
  the project did the labelling, and mypy labels nothing — so the script now says
  **which classifier ran**, and filters nothing when the project did not. Caught
  by running it against the range the reference already cites, not by reading it.

- **`section_for` found no changelog section in a file that has one per release.**
  A generated heading links to a compare range carrying the *previous* version, so
  the raw line matches the wrong one. Caught by replaying the script live; the
  offline suite now pins it in both directions.

- **`--jq '.commits[].commit.message'` runs eighteen messages together** with no
  record boundary, landing one commit's subject inside the last one's body.
  `@json` escapes the newlines so one line is one message. The same fix was needed
  in `integration/`, where `--jq .body` returned unparseable raw text.

## [0.35.0] — 2026-09-01

Closes [#97](https://github.com/Machai-Kydoimos/dependabot-audit/issues/97) and
[#95](https://github.com/Machai-Kydoimos/dependabot-audit/issues/95). Phase 7's
tidy-up becomes a script, because the three commands it replaces said nothing
about what does or does not dirty a worktree — and two separate audits therefore
reasoned it out and reached the same wrong answer.

**Minor, not patch.** Phase 7 changes what it does and gains a row it can report;
Phase 5 gains a stated expectation it did not have.

### Added

- **`scripts/cleanup.py`** (#97) removes exactly what Phase 0 created — `pr-<N>`,
  `base-<N>`, `tip-<N>` and the `pr-<N>` branch — discovering which are actually
  present, so a rewritten base needs no extra line and an actions bump, which
  creates no worktree at all, needs none removed. The prose used to ask the reader
  to adjust the command list for both cases, which is the kind of instruction that
  gets skipped.

  **Why a script for three commands.** Prose is the weakest of the three levers,
  and this trap kept recurring through it: on 2026-08-30 and again on 2026-09-01,
  two different audits handed back the claim that Phase 5's `uv sync` leaves a
  `.venv/` which makes `git worktree remove` refuse. It does not — `remove` gates
  on `git status --porcelain`, which omits *ignored* files, and uv, pytest, ruff
  and mypy each write a `.gitignore` containing `*` inside their own directory.
  Measured on git 2.55.0 and uv 0.12.8 in a worktree of a repo with **no
  `.gitignore` at all**, the plain form exits 0. A run that types the command
  re-derives that question every time; a run that calls the script never asks it.

- **The residue is written out before the tree goes.** `$SCRATCH/residue-<tree>.diff`
  carries the porcelain output and `git diff HEAD`; untracked paths are listed and
  not dumped. `$SCRATCH` outlives the worktrees, so the evidence outlives the tree
  that held it — which is what makes the removal safe. Forcing without writing
  would discard something the audit produced and had not yet reported, the loss
  `gate_diff.py`'s `restore()` declines `-x` to avoid.

  Per-tree rather than one file: `pr-<N>` dirty is Phase 5's gates, `base-<N>`
  dirty means `gate_diff.py`'s restore did not hold, and those are different
  findings that must not land in one buffer under one heading.

- **Exit `1` means residue was found and the worktree was still removed** — a
  finding for the report, not a cleanup failure. `0` is clean and `2` is
  could-not-run, the same contract `gate_diff.py` uses. Phase 7 says to read the
  code and not to chain on it: `cleanup.py … && next` swallows the finding, the
  same shape as Phase 5's `cmd | tail && next` trap one phase over.

### Fixed

- **Phase 5's residue has somewhere to go** (#95). Phase 4 mutates `base-<N>` and
  `gate_diff.py` restores it after every run; Phase 5 mutates `pr-<N>` and nothing
  restored it, so a fix-mode gate — `rumdl check --fix`, `ruff format`, a
  `pre-commit` run that stages what it fixes — left tracked files modified or
  staged and Phase 7 exited 128 on them. Phase 5 now says the dirt is **expected
  and is a result**, and that tidying it destroys the finding: *"the repo's own
  gates rewrote N tracked files at the proposed version"* is Phase 4's question
  reached from the other direction.

- **Phase 0's reuse remedy no longer refuses on the state it was written for.**
  *"If either check fails, `git worktree remove` it and re-add"* followed a check
  that fails precisely when the tree is dirty — which is what a plain `remove`
  refuses on. It now calls `cleanup.py`, so a previous run's residue is saved
  rather than discarded unread.

### Tests

- **`tests/test_cleanup.py`**, 14 cases on real git worktrees: clean removal, a
  missing path (exit 0, per #90's measurement), the actions-bump shape, a
  rewritten base's `tip-<N>`, a self-ignoring `.venv`, un-ignored `__pycache__`,
  a modified tracked file, a staged one, a dirty `base-<N>` getting its own file,
  and the three exit codes including a crash reporting 2 rather than 1.

- **One case asks `uv` rather than restating it.** CONTRIBUTING's rule is that a
  fixture built from the rule can only ever agree with it, and the rule here is a
  claim about what uv writes — so `test_a_real_uv_venv_does_not_count_either`
  builds a real venv and skips where `uv` is absent. The hand-built equivalent
  stays, because it is what CI on four interpreters actually runs.

- **A guard retired itself, exactly as predicted, and the suite caught it.**
  `reachable()`'s docstring warns that a guard scanning only a phase's own bash
  goes green the moment its mechanism moves into a script. Mechanising Phase 7 did
  that to `TestCleanupRunsOnEveryPath`, on the same commit — the pattern now
  matches `cleanup.py` too, and the artifact list is read through `reachable()`,
  where `_code_only` strips docstrings so the script's own prose about `WORKTREES`
  cannot satisfy the assertion that the tuple must.

- **Quote-agnostic argv matching.** `_code_only` normalises source through
  `ast.unparse`, so a double-quoted argv in a script arrives single-quoted and a
  literal match fails silently. Noted in the guard that hit it.


## [0.34.0] — 2026-09-01

Closes [#93](https://github.com/Machai-Kydoimos/dependabot-audit/issues/93) and
[#96](https://github.com/Machai-Kydoimos/dependabot-audit/issues/96), both raised
from a Phase 8 hand-back of a `uv.lock` audit of PR #384. They are the same shape
from two directions: a claim this procedure makes **about itself** that its own
commands falsified, and nothing anywhere to catch it.

**Minor, not patch.** Phase 3 changes what it audits and what it runs to do it,
and Phase 8 gains a class the hand-back did not have.

### Fixed

- **Phase 3 audits the lockfile, and no longer executes the PR** (#93). The only
  recipe was `uv run --with pip-audit pip-audit --skip-editable`, and `uv run`
  syncs the project first — installing it editable and building any sdist in the
  resolution. Measured on uv 0.12.8 against a project whose `setup.py` writes a
  file when it runs: the file appears, and `pip-audit`'s own output names the
  project as `distribution marked as editable`.

  `--no-execute` runs Phases 0–3 and 6–7 and says *"every one of those is a
  network read"*. So the mode that exists for **a PR you have no reason to trust
  yet** ran that PR's build code — with no `MAY_EXECUTE` gate and no banner, both
  of which Phases 4 and 5 carry.

  The phase now exports and audits the lockfile: `uv export --frozen` into
  `$SCRATCH`, then `uvx pip-audit -r … --no-deps --disable-pip`. No resolution, no
  `pip`, no environment. **Verified in both directions**, because an auditor that
  cannot report dirty is worse than none: a clean export exits 0, and
  `jinja2==2.11.3` through the same command exits 1 with four advisories.

  Two further gaps closed with it. The recipe never said **which tree** — run in
  the user's checkout it audits the currently installed set and reports clean
  about a dependency set that is not the one under audit, the same silent-failure
  shape as the interpreter trap already documented beside it. And it audited **one
  resolution**; the export emits every fork with its marker, which is the scope
  `uv sync --locked` asserts and the install does not.

- **Phase 2's config differential stopped syncing the project too** (#93). Found
  by the new guard rather than by reading — `uv run <tool> check` is the same
  defect in the same `--no-execute` set, and it had been there since 0.32.0. It
  now reads `uv run --no-project --with <tool>==<locked>`, the spelling Phase 4
  already used. Measured on uv 0.12.8: plain `uv run` produces the build trace and
  a `.venv`; `--no-project` produces neither.

- **The `--no-execute` claim now says what it depends on.** *"Every one of those
  is a network read"* is a property of each phase's commands, not of its number,
  and a phase in that set which gains a command has to be checked against it. The
  paragraph says so, and the suite now enforces it.

### Added

- **A hand-back row carries its evidence, or it is `unproven`** (#96). Phase 8's
  deviation list classified as **plugin defect**, **prose gap** or **correct**,
  with no requirement to say how the class was reached — so a row's classification
  carried the authority of a measurement while resting on an inference. It is the
  only output in this plugin that classifies without citing; Phase 7's report has
  a verdict table and a confidence rule that is *"derived, not felt"*.

  A `plugin defect` row now names the command that failed and the exit status it
  returned. Where the run went straight to a workaround and never issued the form
  the procedure specifies, the class is the new **`unproven`** — the deviation is
  still real and still handed back, but its cause was inferred and the row says so.

- **"Did this happen?" before "is this mechanism right?"** The cheapest check is
  searching the session's own history for the command the row says failed. Where
  it was never issued, that settles the row in seconds, before any measurement.

- **An `unproven` row is a question, not a ticket.** The reader-facing half, and
  the one that actually broke: the same claim — that Phase 7's `git worktree
  remove` fails because Phase 5's `uv sync` leaves a `.venv/` — arrived on
  2026-08-30 and again on 2026-09-01 from two different audits, each with a stated
  mechanism, neither having run the plain command. Measured on git 2.55.0 and uv
  0.12.8 in a worktree of a repo with **no `.gitignore` at all**: `remove` exits 0.
  It gates on `git status --porcelain`, which omits *ignored* files, and uv writes
  a `.gitignore` containing `*` inside `.venv/`. The second row labelled itself
  unproven and became an issue anyway.

### Tests

- **`TestNoExecutePhaseBuildsTheAuditedProject`** holds every phase in the
  `--no-execute` set to running nothing that builds or installs the audited
  project, reading `reachable()` so it follows a phase into its ecosystem
  reference and into any script the phase is mechanised into later. It found the
  Phase 2 instance above on its first run, which is the argument for it.

- **The anti-vacuity check is pinned to literals, not to the document.** A pattern
  that matches nothing satisfies a negative guard in silence, so the discrimination
  is asserted against the two commands that shipped and the three that replaced
  them. A live check that the pattern still fires on Phase 5 sits beside it.

- **The guard scans code, not comments.** Its first version fired on a comment in
  `uv-lock.md` § Phase 2 warning against the very command it forbids — the failure
  `reachable()`'s own docstring names, reproduced by the guard written to use it.
  Whole-line comments are dropped before matching, and the explanation moved out of
  the fence into the prose where it reads better anyway.

- **Mutation checking caught a dead guard before it shipped.** The
  "did this happen?" assertion was written as an alternation and stayed green with
  half its rule deleted. It now binds both halves — the question and the place to
  look — and each half fails the guard on its own.


## [0.33.0] — 2026-08-30

Closes [#90](https://github.com/Machai-Kydoimos/dependabot-audit/issues/90) and
[#91](https://github.com/Machai-Kydoimos/dependabot-audit/issues/91), handed back
by the round-12 and round-13 replays of `fpga-board-sim` #365. Both are the same
shape: a phase names a step it never says how to take, so the run improvises one
— and an improvisation that comes up empty is indistinguishable from a real
absence.

**Minor, not patch.** Phase 0 gains a command in its state-changing block, and
Phase 2 gains a documented method where it had none. Both change what the phase
does and what its row can assert.

### Fixed

- **Phase 0 prunes stale worktree registrations before it fetches** (#90).
  `$SCRATCH` lives under `$TMPDIR`, so a reboot or a tmp sweep between two audits
  of the same PR deletes the worktrees and leaves their registrations behind. Git
  then refuses **the fetch** — one command before either `worktree add` — with
  `refusing to fetch into branch 'refs/heads/pr-<N>' checked out at '<a path that
  no longer exists>'`. The stale-worktree paragraph that exists for exactly this
  is keyed to `git worktree add` refusing, so Phase 0 died two commands before
  reaching its own remedy. Measured on git 2.55.0: stale registration → fetch
  exits 128; `prune` first → fetch and both adds exit 0; `prune` on clean state
  is a no-op.

  **The hand-back was wrong about both remedies**, and the issue records the
  measurement rather than the row: `git worktree remove` does *not* fail on a
  missing path (exit 0, and git's own message for the `add` case names it), and
  `git branch -D` was never needed once the registration was gone. `prune` is
  preferred for taking no path argument and clearing `pr-<N>` and `base-<N>`
  together.

### Added

- **Phase 2 has a way to reach a changelog** (#91). *"Read the changelog for
  every version in the gap"* had no method anywhere in the plugin — not how to
  find the project's repository, not how to name the release tag, not what to do
  when there is no release. `references/uv-lock.md` § Phase 2 now carries the
  repo lookup and a three-rung ladder: release notes, then a changelog section
  for that exact version, then the tag-to-tag commit range. **Say which rung
  produced the row**, for the same reason Phase 5 says which install ran.

- **The tag is matched against the release list, never constructed.** Measured
  2026-08-30 across one bump's three tools: `ruff` releases as `0.16.4` (and
  `gh release view v0.16.4` is *release not found*, while its **older** tags do
  carry `v`), `rumdl` as `v0.2.58`, and `python/mypy` publishes **zero** releases
  while tagging `v2.3.1`. A guessed prefix returns "release not found", which
  reads exactly like "this version has no notes" — so the audit reports an
  absence of evidence as evidence of absence for a version whose notes are
  sitting there.

  mypy is the worked example because it needs all three rungs: no releases, a
  `CHANGELOG.md` written per *minor* release so there is no `2.3.1` section, and
  then six commits in the range. It is also in the `dev` group of most repos this
  plugin audits, so the row that used to go quiet went quiet often.

### Tests

- **The repo's own pipe guard caught the first version of the ladder.**
  `gh api … | grep | head` reports `head`'s status, so a failed lookup yields an
  empty tag at exit 0 — the exact failure the new prose warns about, reintroduced
  by the code teaching it. The block now captures the release list, checks the
  status, and filters the variable.

- **`integration/test_live_changelog_sources.py`** holds the two claims about
  other people's repositories that the prose rests on: that mypy still publishes
  no releases, and that ruff and rumdl still disagree about the `v` prefix. They
  belong in the network suite precisely because they can change under us — if
  mypy starts cutting releases, the example should be revisited rather than left
  quietly asserting something that stopped being true.

- **A guard anchored to the whole of `material(2)` passed trivially** and was
  narrowed. `actions.md` § Phase 2 carries its own `compare` call, so a check for
  the commit-range rung was satisfied by a different reference's prose — the
  round-8 trap, recurring. Six mutants confirm the guards, including that one.

## [0.32.0] — 2026-08-30

Closes [#87](https://github.com/Machai-Kydoimos/dependabot-audit/issues/87) and
[#88](https://github.com/Machai-Kydoimos/dependabot-audit/issues/88), the two
deviations the round-11 replay of `fpga-board-sim` #365 handed back. Both are
Phase 5, and both are the same failure in different clothing: the phase asks for
a disclosure the run cannot actually make, so the auditor improvises one — and
the improvisation is not the same twice.

**Minor, not patch.** The fork list now covers the whole lockfile instead of the
changed set, and Phase 5 gained a documented salvage where it previously
recorded an accepted loss. Both change what the phase verifies and what its row
asserts.

### Fixed

- **`audit.py`'s fork list covers the lockfile, not the bump** (#88). It was
  built from `report["currency"]`, which only ever holds the changed set, so a
  package that is forked and *unchanged* produced no fork list at all — while
  `pins`, four lines above it, was already lockfile-wide and said so in its own
  comment. On #365 that left the auditor deriving the list by hand and the report
  asserting *"`rpds-py 0.30.0` … was verified by Phase 1 but not installed"*,
  false in its first half: `rpds-py` was never in the audited set.

- **The widened list keeps the two claims apart**, which is the half that makes
  widening safe rather than worse. Forks print under one of two headings —
  `artifacts verified against the registry above` for packages this run audited,
  `NOT audited by this run` for the rest. Artifact provenance really is
  changed-only; conflating it with pin structure is how #88 started.

- **Three sentences in `references/uv-lock.md` that were wrong about their own
  script.** The scope table promised *"**every** fork's artifacts"*, the
  qualifier row claimed *"Phase 1 checked all of them"*, and the worked example
  modelled *"the 3.11 fork of `rpds-py` was verified but not installed"* — the
  exact wrong sentence a real report then reproduced.

- **An unparseable version in an unaudited fork no longer aborts the run.**
  `_version_key` refuses what it cannot order, and for a package under audit that
  refusal is the contract. The fork list is wider than the audited set now, so
  the same raise would let one odd version in a package nobody asked about kill a
  complete audit. Disclosure is not judgment: `_ordered_pins` falls back to
  lockfile order.

### Added

- **A documented salvage for a refused `--no-build`** (#87). The refusal names
  the package it rejected; when that is a *dependency* rather than the project,
  the loss can be narrowed instead of accepted. The lockfile already identifies
  the offenders — a package with no `wheels` array is one uv must build — so
  excluding every package that *has* one leaves the offenders as the only source
  builds, and yields a falsifiable row: *"4 of 6 third-party packages resolved to
  wheels; `actionlint-py` was the only sdist built"*.

  This existed as a gap because the same refusal on the same PR produced two
  different rows in two consecutive replays: round 10 fell back to a plain
  `uv sync --locked` and dropped the wheels claim, round 11 improvised the
  enumeration for 36 of 38 packages. Phase 5's own text says *"'Frozen install
  passed' is not the same claim in the two cases"*, so a non-deterministic row
  here is a defect rather than a preference.

  Two boundaries ship with it, both measured on uv 0.12.7: the narrowing **proves
  less than a true `--no-build`**, because the conceded package's build code did
  run; and uv **fails fast, naming one package per run**, so the lockfile read is
  a predictor and the sync remains the proof.

- **The recipe counts packages, not lockfile blocks** — a correction the replay
  made to the first version of it, which had shipped in this same branch. Run
  against #365 it printed *"held 37 of 38 third-party packages to wheels"*, and
  the lockfile has 39 blocks, 38 remote, but **37 remote packages**: `rpds-py` is
  forked across two. The block-wise count inflated both halves of the row and
  passed the duplicate to `--no-build-package` twice. Corrected, the same lockfile
  yields *"36 of 37"*, with no duplicate. A forked package is now held to a wheel
  only if **every** one of its forks has one, since uv must build the fork that
  does not. Getting this wrong is the sharpest possible version of the phase's own
  failure mode: a row whose entire value is that a reader can check the numbers.

- **The local-versus-remote distinction the recipe turns on.** Filtering on
  `registry` looks equivalent and is not — measured, uv also emits `url` and
  `git` (remote, and a `url` wheel *does* carry a `wheels` array) alongside
  `editable`, `virtual` and `directory` (local). Registry-only filtering lets a
  `url` or `git` dependency escape both the exclusion and the denominator, so a
  package built from source goes unnamed in a row claiming to name them all.
  This was caught by the guard below, on the first version of the recipe.

### Tests

- **The salvage guard runs the documented snippet**, against a fixture carrying
  every `source` kind uv was observed to emit, rather than matching it for
  substrings. Inverting the condition to `not p.get("wheels")` — the mistake that
  makes the recipe a no-op — leaves every substring in place, so a
  pattern-matching guard cannot tell the recipe from the one that does nothing.
  Four mutants confirm it: the inversion, the dropped local filter, the
  registry-only filter, and a `LOCAL` set missing `directory`.

- **The cross-artifact quotation guard reads its quote out of the prose** instead
  of holding a third copy of the literal. It was passing by agreeing with itself;
  derived, a reworded script fails until the reference is brought along.

## [0.31.0] — 2026-08-30

Closes [#85](https://github.com/Machai-Kydoimos/dependabot-audit/issues/85), which
the round-10 replay of `fpga-board-sim` #365 found while validating 0.30.1 — and
which shows why that validation is a separate gate from the test suite.

**0.30.1 shipped green, mutation-checked, and inert.** Its neutralisation is a
`--run` fragment, and the replay never built a `--run` to put it in: Phase 4 took
ruff and rumdl through `gate_diff.py` and compared **mypy** — the
project-importing gate the whole `--no-project` exception exists for — with a
bare `cd` into the worktree and two `uv run` calls. The residue fix reached
nothing, and three older guarantees went with it: `require_clean_worktree`, the
`reset --hard` between runs, and the tree snapshot the phase exists to take. The
run then reported *"no improvisation affecting the evidence — every phase ran
through the plugin's own scripts (`gate_diff.py`) as written"*, which is the
Phase 8 line a reader trusts to decide whether to re-check.

Two candidate causes, and the fix closes both rather than settling which:

- **the example was a fragment.** Every other block in Phase 4 is a whole
  `python3 "$G" --tree …` invocation; the project-importing one was a lone
  `--run` line, reading as advice about a flag rather than a call to make.
- **the prose arguably licensed it.** *"A read-only gate has no tree diff to fall
  back on, so this capture is the measurement"* is a defensible warrant for
  capturing the output by hand.

**Minor, not patch.** Phase 4 now takes a tree measurement for a class of gate it
was only comparing by output, and its report says so — a change to what the phase
verifies.

### Fixed

- **The project-importing example is a whole invocation**, preamble and all,
  matching every other block in the phase. So is the residue example from 0.30.1,
  which had the same fragment shape and the same consequence.

- **A new rule, "through the script, not beside it — including the gates with no
  write mode."** It names the #365 bypass, what it costs, and the sharp half: for
  a read-only gate, a tree delta is not a lesser signal but the **only** thing it
  can contain — a gate that writes nothing, measured as having written something,
  has measured its own cache. That makes 0.30.1's neutralisation matter most
  exactly where it looked least relevant.

- **The warm-up line no longer reads as a licence.** "Warming beforehand is a
  `--run` you discard, not a licence to drive the tool by hand."

- **`.pre-commit-config.yaml`'s header stopped arguing a policy that reversed.**
  It claimed branch protection and rulesets were unavailable "on this repo's plan
  (private repo, free org)", so CI "can never be made required" and the hooks
  "are what can actually stop a bad commit". The repo went public 2026-08-15 and a
  ruleset on `main` requires six contexts, so a red check blocks the merge. The
  stale text argued the opposite. The version-pinning paragraph below it was
  correct and is untouched.

### Tests

Two guards in `tests/test_skill_prose.py`, **structural rather than textual on
purpose**: every Phase 4 block that pins a version under test must contain an
actual invocation, and the neutralisation must sit inside one. A guard asserting
the phase *says* to use the script would have passed against the text that did
not elicit it — 298 tests did exactly that, which is the whole lesson of #85.
Both mutation-checked by restoring each example to its fragment form.

### Replay

`fpga-board-sim` #365, headless against the working tree, **before** this PR
rather than after — 40 turns, 8m12s, $4.16.

`gate_diff.py` calls went 3 → 5, and mypy is now one of them:

```
--run warm-locked "PYTHONDONTWRITEBYTECODE=1 uv run --group dev --with mypy==2.3.0 mypy ."
--run locked      "PYTHONDONTWRITEBYTECODE=1 uv run --group dev --with mypy==2.3.0 mypy ."
--run proposed    "PYTHONDONTWRITEBYTECODE=1 uv run --group dev --with mypy==2.3.1 mypy ."
```

The discarded warm-up run is the new warm-up line being followed. The report's
disclosure is now accurate — it names its one real improvisation instead of
claiming none — and the run's own hand-back reads: *"That guidance worked — I
took mypy through the script with a discarded warm-up run, and the uv-provisioning
artifact it warns about did not appear."* Verdict unchanged and correct: merge
as-is, then follow up.

## [0.30.1] — 2026-08-30

[#83](https://github.com/Machai-Kydoimos/dependabot-audit/issues/83), handed back
by the `fpga-board-sim` #365 replay against the released 0.30.0 and classified a
prose gap. The hand-back was right that 0.30.0 opened a hole, and wrong about
where it is. Measuring moved the fix.

0.30.0 tells Phase 4 to drop `--no-project` for a gate that imports the project.
Such a gate writes its own bookkeeping into the tree `gate_diff.py` is measuring,
and the issue read the cache directories as the hazard — to be closed by checking
they are gitignored. Measured with `gate_diff.py` itself, that is the one shape
that never was:

| What the gate leaves behind | Reaches `snapshot_changes` |
|---|---|
| `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/` | **never** — each tool writes a `.gitignore` of `*` into its own cache; measured on mypy 1.18.2, ruff 0.14.2 and pytest 8.4.2 against a repo with no `.gitignore` at all |
| another untracked directory, `__pycache__/` above all | **not by default** — `git status --porcelain` collapses it to `dir/`, and `_content_key` returns `None` for anything that is not a file, so the entry is dropped before it can be compared |
| a file at a non-ignored path — `.coverage`, `coverage.xml`, `junit.xml` | **always** |

So the proposed fix would have sent auditors to gitignore directories that were
already invisible, while the shape that does fire went unnamed. Both false
findings reproduced end to end, and neither run touched a line of the repo's code:

- a real `coverage 7.6.1 -> 7.13.0` bump, `.coverage` untracked and unignored, in
  the **default** git configuration, reports `~ .coverage  both act, different
  result — the fix itself changed`. That is the destructive-fix vocabulary — the
  finding this phase exists for — spent on coverage's own data file.
- with `status.showUntrackedFiles=all` in the repo under test, which un-collapses
  the directory row, a real `pytest 8.4.2 -> 9.1.1` bump reports a `+`/`-` pair on
  `tests/__pycache__/test_ok.cpython-313-pytest-9.1.1.pyc` — *widened scope* and
  *narrowed scope* — because pytest stamps its own version into the name of every
  file it rewrites.

**Patch rather than minor.** Phase 4 verifies what it always did, on the tree it
always did. What changes is that the measurement stops carrying the tool's own
bookkeeping into the answer, which is this file's definition of a patch: a fix
that only makes an existing claim true.

### Fixed

- **`references/uv-lock.md` Phase 4 names the residue that actually reaches the
  comparison**, as a table rather than a caution. The useful half is which rows to
  stop worrying about — a reference that says "check your caches are ignored"
  spends the auditor's attention on the two rows that were never visible.

- **The neutralisation goes in the command, not in the repo's `.gitignore`.**
  `PYTHONDONTWRITEBYTECODE=1 COVERAGE_FILE=../cov-<label>`, prepended identically
  to every `--run`: the runs have to be treated alike for the comparison to mean
  anything, and only the command reaches both. `gate_diff.py` runs each command
  with the tree as its working directory, so the relative `../` lands the data
  file beside the worktree and needs no handoff to resolve. That spelling is the
  suite's doing — the first draft wrote `$SCRATCH/cov-proposed` and the guard
  against a block reading the handoff without sourcing it failed on it — the
  guard 0.28.0 added, doing the job it was added for.

### Tests

Three guards in `tests/test_gate_diff.py` pin the mechanics the prose describes: a
collapsed directory is dropped, a file at the root is compared, and
`status.showUntrackedFiles=all` is the repo setting that turns the first into the
second. Two in `tests/test_skill_prose.py` hold Phase 4 to naming both the
neutralisation and the residue.

All five mutation-checked. Returning `_content_key`'s `None` to a sentinel fails
the directory guard and nothing else; deleting either token from the reference
fails one prose guard each.

## [0.30.0] — 2026-08-24

The `uv.lock` path had never been replayed in a fresh context. `fpga-board-sim`
#363 is a `setup-uv` bump, and every round of the replay gate since 0.24.0 rode
on it — so fifteen versions of the Python method shipped without a run against
it. The first one handed back five things, and one of them was a line that could
never have worked. Minor: it changes what Phase 2 verifies, what Phase 5's row
asserts, and what Phase 0 hands over.

### `references/uv-lock.md` named its scripts with a token nothing expands

Two measurements this repo already had, never put together:

- **0.24.0**: `${CLAUDE_PLUGIN_ROOT}` is expanded *textually at skill load*, into
  `SKILL.md`'s injected text. That is why Phase 0's `D=` line resolves.
- **#52**: `$CLAUDE_PLUGIN_ROOT` is *empty* in the Bash tool's environment —
  `ROOT=[]`, marketplace install and `--plugin-dir` alike.

A reference file is never injected. The model reads it off disk, so the token
reaches the shell intact and the path collapses. Measured, both spellings, with a
real handoff:

| `S=` as the file wrote it | resolves to |
|---|---|
| `${CLAUDE_PLUGIN_ROOT}/skills/dependabot-audit/scripts/audit.py` | `/skills/dependabot-audit/scripts/audit.py` — **exit 2** |
| `${SCRIPTS:?not in the handoff — re-run Phase 0}/audit.py` | the real file |

`references/actions.md` contains no occurrence, which is the whole reason three
replay rounds on an actions bump never ran one.

**#52 named this and closed with it still in.** Its premise was that *every*
handoff fails and every audit silently substitutes an absolute path; 0.24.0
corrected that for `SKILL.md` and nobody re-checked the files the harness never
touches. Its option 1 is what ships here:

> Drop the variable and have Phase 0 derive the plugin root once […] into a Phase
> 0 output the later phases consume.

`discover.py --shell` now emits `SCRIPTS=`, from
`os.path.dirname(os.path.realpath(__file__))`. Derived rather than named, which
also closes the hazard 0.23.0 flagged from the other side: an invented
`export CLAUDE_PLUGIN_ROOT=…/0.22.1` pins a release into a cache that keeps every
older copy, and carried forward it audits with a stale plugin silently and
successfully. **A path taken from the file that just ran cannot name a different
copy than the one running.** Phase 6's `ci_state.py` moved to the same spelling,
so exactly one line in the plugin depends on the substitution — Phase 0's
bootstrap — and a guard holds it there.

### Phase 5 could report a green install of an environment without the package

And the hand-back's reason for it was wrong, which is worth more than the fix.

It proposed `uv sync --locked --group dev`, because *"for a dev-dependency bump
the plain form installs none of the packages under audit"*. Measured on uv 0.12.5
against a project with two groups:

| Command | a `dev` package | a package in any other group |
|---|---|---|
| `uv sync --locked` | **installed** | absent |
| `uv sync --locked --group lint` | installed | **installed** |

`default-groups` defaults to `["dev"]`. `fpga-board-sim` declares its group as
`dev` and has no `[tool.uv]` table at all, so the flag was a no-op and Phase 5
did exercise the bump. **The row underneath is the defect**: a bump into `lint`,
`test`, `docs` — or anything once `default-groups` is narrowed — is not
installed, nothing fails, and the phase reports a reproduction for an environment
that never held the package the PR is about.

So the fix is not the flag. It is the fourth qualifier in the table Phase 5
already keeps — *which install*, *which interpreter*, *which forks*, and now
**which groups** — plus the reconciliation that closes it: Phase 1 derived which
packages moved, and `uv pip list` will say which ones are there. A memorised
`--group dev` is a no-op where it was proposed and still wrong where it matters.

### Phase 4 isolated gates that cannot answer without the project

`--no-project` was written for ruff and given for every gate. A type checker
denied the project's dependencies degrades every expression from them to `Any`
under `ignore_missing_imports`, and `warn_return_any` — implied by
`strict = true` — fires on code that is fine. `gate_diff.py` reports the
difference faithfully; the difference is the environment.

The audited repo documents the trap in its own `.pre-commit-config.yaml`, as the
reason its mypy hook is local rather than `mirrors-mypy` — and **so does this
repo's**, one directory over, as the reason `mirrors-mypy` is safe here. Both
were written before Phase 4 walked into it.

**Measured while fixing it, and not in the hand-back: `--no-project` is not
isolation.** uv 0.12.5, one command, one difference:

| The working directory | a project dependency, under `--no-project --with …` |
|---|---|
| has a `.venv` beside it | **importable**, and the project's own `src/` is on `sys.path` |
| has none | absent |

The overlay layers on a `.venv` when it finds one. Phase 4's worktree is fresh,
so isolation is what it gets — the half that is wrong for a type checker. Worth
knowing anyway: a re-run after anything has synced there is a different
measurement wearing an identical command, and the phase compares three of them.
`--with` still pins the version under test without the flag, measured against a
project locking `iniconfig 2.1.0` where `--with iniconfig==2.0.0` resolves to
2.0.0.

### Phase 2 called its scope test "one `grep`", and two ordinary cases fall outside it

Both return a confident `inert here` nobody established. `references/uv-lock.md`
gains a `## Phase 2` section for them, and Phase 2 joins the split phases.

**A changelog entry naming a dependency.** `rumdl` 0.2.60 ships one line —
`deps: update h2 to 0.4.16`, under **Fixed**, no `Security` heading — and that is
RUSTSEC-2026-0258 / GHSA-q83h-524g-xf6h, *h2 unbounded empty DATA frames*. The
crate is Rust inside a Python wheel, so `pip-audit` is clean under both
`-s pypi` and `-s osv`, correctly, and this repo's config has never heard of
`h2`. The wheel answers it — PEP 770 puts an SBOM in `.dist-info/sboms/`:

```
rumdl-0.2.60-py3-none-manylinux_2_28_x86_64.whl   6,657,559 bytes
  dist-info/sboms/rumdl.cyclonedx.json   CycloneDX 1.5, 178 components
  h2, reqwest, hyper, jsonschema         absent
  tokio                                  present — so the document is the shipped set
```

**`Cargo.lock` says the opposite, and that is the trap.** It records
`[dev-dependencies]`, and `rumdl`'s `Cargo.toml` at `v0.2.60` has
`jsonschema = "0.46"` under exactly that heading — which is what pulls `reqwest`
→ `h2`. Reaching for the lockfile finds the crate and calls it exposure.

A wheel with no SBOM is **`underivable`, never clean**. PEP 770 coverage is
partial, so absence of the file says nothing about absence of the crate, and the
recipe exits non-zero saying so rather than printing an empty component list.

**A rule the repo disables.** `rumdl` 0.2.59 fixed a *destructive* autofix — "stop
reflow from joining a setext heading into its underline" — in a repo running
`rumdl check --fix` on every Markdown commit. `disable = ["MD013", "MD036"]` is a
claim about a file; the verdict is about the tool:

```
$ uv run rumdl check README.md                 Success: No issues found
$ uv run rumdl check --no-config README.md     Issues: Found 32 issues
```

That is Phase 6's rule one phase over. A red check does not carry a verdict until
it is attributed; a config line does not carry `inert` until the tool has been run
both ways. The hand-back classified this row **correct** — ordinary judgement, not
a gap — and it is promoted because the judgement was right and the procedure did
not ask for it.

### Tests

Fifteen guards in `tests/test_skill_prose.py`, four classes, every one
mutation-checked against the prose or the code it was written for, with the
mutation asserted to have landed before the result was read.

**Two did not discriminate as first written, and both are the house failure.**
One asserted `"group"` appeared in Phase 5 and passed against `grouped`,
`--group` and `default-groups` alike; it now reads the qualifier *table*. The
other asserted `uv pip list` and passed against prose that has printed the
installed versions since 0.20.0 to answer a different question — the same shape
as the 0.24.0 guard satisfied by a narrative quoting the string it looked for. It
now asserts the filter is fed from the set Phase 1 derived.

`reachable()` had to learn the new spelling in the same commit, and the reason is
its own docstring: converting Phase 6's `C=` line silently emptied
`reachable(6)`, and four guards asserting on `ci_state.py`'s query went to
matching nothing. They failed loudly, which is the only reason this is a footnote
rather than an entry of its own.

### The replay

`fpga-board-sim` #365 — a grouped `python-deps` bump, mypy 2.3.0 → 2.3.1, ruff
0.16.3 → 0.16.4, rumdl 0.2.55 → 0.2.58 — audited end to end in a fresh context
via `claude -p --plugin-dir`, execution authorised deliberately because Phase 4
and Phase 5 both changed and `fpga-board-sim` is a repo this account can push to.
Checked against the session transcript's actual `Bash` calls, not the report's
recollection.

**It ran out of budget at Phase 7 and never printed a report, so there is no
verdict and no Phase 8 hand-back from it.** What it did reach is every surface
this release changes, and the transcript is the record:

| Changed here | What the run did with it |
|---|---|
| `SCRIPTS=` in the handoff | emitted, sourced, and `S="${SCRIPTS:?…}/audit.py"` resolved — the Phase 1 block ran **as written** and verified all three packages against PyPI |
| § Phase 2, the SBOM recipe | run against `rumdl` 0.2.58: `h2 -> no`, `hyper -> no`, `reqwest -> no`, `jsonschema -> no`, `tokio -> YES` |
| § Phase 2, the config differential | `rumdl check README.md` clean against `--no-config` finding 32, reproduced — then it went further and grepped the repo for setext headings, which is the question behind the question |
| § Phase 4, no `--no-project` for a type checker | `uv run --group dev --with mypy==2.3.0/2.3.1 mypy .`, both `Success: no issues found in 157 source files`. Under the old recipe those 157 files would have been resolved against nothing |
| § Phase 5, reconcile against Phase 1's set | `uv pip list --format=freeze \| grep -iE '^(mypy\|ruff\|rumdl)='` → `mypy==2.3.1 ruff==0.16.4 rumdl==0.2.58`, and it read `[tool.uv]` for `default-groups` unprompted |

**And it found a defect in the Phase 4 prose written one hour earlier.** Dropping
`--no-project` means the diagnostics comparison is a capture of `uv run`, and the
first invocation provisions the environment while the second does not. Both mypy
runs printed `Success: no issues found in 157 source files`; the diff came back
eight lines long, every one of them uv's own `Creating virtual environment` /
`Installed 35 packages` / hardlink warning. A read-only gate has no tree diff to
fall back on, so that capture *is* the measurement — a false difference of
exactly the kind this phase exists to catch, introduced by the fix for the last
one. Folded in rather than filed.

Two deviations visible in the transcript, both minor: a repeat `gate_diff.py`
call abbreviated `G="${SCRIPTS:?…}"` to `G="$SCRIPTS"`, dropping the fail-loudly
guard the file writes; and `gate_diff.py --help` was invoked by absolute path for
reconnaissance before first use. Neither changed a result.

`uv sync --locked --no-build --no-install-project` failed on `actionlint-py`,
exit 2, and step 2 succeeded — the known sdist-only case, reproduced, not a
finding against this bump.


## [0.29.0] — 2026-08-22

Phase 1's scope gate — the branch that decides whether Phases 4 and 5 get a
shell — was the reader's. `discover.py` derives it now, and the ecosystem with
it. Minor: it changes what Phase 1 verifies and what Phase 0 hands over.

### The gate's rule was already deterministic; only its execution was not

`SKILL.md` stated both halves exactly. For a lockfile bump, *"the diff should
touch **only** the manifest and the lockfile"*. For an actions bump,
`actions.md`'s *"every changed line across them is a `uses:` line or its trailing
version comment. That is the invariant."* A file-set test and a line-kind test —
and the block under them printed a sorted file list and left the decision to
whoever read it.

Three properties made it worth a script rather than a paragraph:

- **It is the highest-stakes branch in the procedure.** A gate that answers
  *clean* is what lets the audit go on to install the PR's dependencies and run
  its test suite. Every way it goes wrong goes wrong in that direction.
- **Its failure modes are all silent.** An unset `$BOT_COMMITS` iterates zero
  times; an empty file list has nothing to object to; the API caps a commit's
  `files` at 300 and says nothing about the rest; a withheld `patch` reads as no
  lines beyond the pin. Each arrives as *no objection*.
- **The wrong heuristic is the reachable one.** `SKILL.md` warns that *"the count
  of files is not the invariant and never was"*, which is a warning precisely
  because a four-file diff invites the count.

### Measured on the PRs the rule was written from

`fpga-board-sim` #334 is the case 0.28.0 named and could not close. Its branch
carries the bot's bump, a maintainer's `style: reformat docs for ruff 0.16`
fixup, and a merge of `main`; gated on the union it reported eight files as
*"this bump reaches beyond the manifest and lockfile"* and stopped **before Phase
4** — the phase that would have measured `ruff` 0.15.22 → 0.16.0, this plugin's
founding Phase 4 observation, occurring for real. 0.28.0 emitted the authorship
split; the loop that consumed it stayed in the shell and the judgement stayed
with the reader.

Now, unchanged inputs:

```
=== scope: CLEAN  [uv.lock]
    every changed file is the manifest or the lockfile
    read from the bot's own commits
      pyproject.toml
      uv.lock
```

Every documented case, live:

| PR | Result |
|---|---|
| `fpga-board-sim` #363 — `setup-uv` 9.0.0 → 10.0.1 | `CLEAN [github-actions]` |
| `fpga-board-sim` #364 — grouped `python-deps`, 3 updates | `CLEAN [uv.lock]` |
| `fpga-board-sim` #334 — bot + human fixup + merge | `CLEAN [uv.lock]` — the false Hold, closed |
| `cli/cli` #14091 / #13981 / #14147 — two, three and four files | `CLEAN [github-actions]`, all three |
| `cli/cli` #14049 — two-parent head | `CLEAN [github-actions]`, base not substituted |
| `dependabot-audit` #60 — human PR, no bot commit | `BEYOND [unknown]`, the four files 0.28.0 named |

### The first implementation failed two of the three PRs the rule cites

Written from `actions.md`'s wording, the line test accepted a `uses:` line and
its **trailing** comment. Replayed against `cli/cli` it fired on #13981 and
#14147:

```
-#   - actions/checkout@9c091bb21b7c1c1d1991bb908d89e4e9dddfe3e0 # v7.0.0
+#   - actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
```

A compiler that emits workflows records the pins it wrote in a header block, so a
correct bump changes the `uses:` line **and** the comment naming the same pin. The
trailing version comment is not always trailing. Read as a line beyond the pin,
the gate produced the false Hold the file-count rule exists to prevent, on two of
the three PRs `actions.md` offers as its own measurement — and the synthetic
patches in the first test pass could not see it.

`actions.md` said *"a `uses:` line or its **trailing** version comment"*, which is
the wording the first implementation was written from — so the reference was
inaccurate against the very PRs it cites, and is corrected here too. It now names
the comment half properly and points at `$SCOPE_GATE` rather than restating a rule
the script owns.

**Fixed in the same change**, not deferred: a YAML comment cannot execute, so it
is inside the pin for a gate that asks what the diff makes *run*. Comment lines
are counted and reported rather than ignored, because a pin manifest is how a
generated workflow announces itself — which is a Phase 7 row of its own.

### `$BOT_COMMITS` stops crossing the shell boundary

It was emitted for Phase 1 to iterate, and `$SCOPE_GATE` is the answer that loop
was computing. Emitting both would leave the shell holding everything it needs to
roll a second gate by hand, which is how a prose copy and a script copy drift. It
stays in the report output and in `--json`, where it is evidence rather than an
input. `$HUMAN_COMMITS` has no script consumer and still crosses.

Two new outputs replace it — `$ECOSYSTEM` and `$SCOPE_GATE` — and Phase 1's block
is now the branch it always described:

```bash
[ "$SCOPE_GATE" = clean ] \
  || { echo "scope $SCOPE_GATE — report it, and STOP before Phase 4" >&2; exit 1; }
```

Unset compares equal to nothing, so a missing handoff stops here rather than
reading as clean.

### The tip worktree was gated in prose only

Removing Phase 1's `[ "$BRANCH_POINT" = rewritten ]` branch left `$BRANCH_POINT`
with no shell consumer at all, and the completeness guard added in 0.26.1 said
so. Following it found the block that creates `$SCRATCH/tip-<N>` running
unconditionally under a paragraph that says to run it only when the base was
rewritten — 0.28.0's own lesson, one phase along. It now tests the variable.

Phase 0's substitution list also claimed *"Phase 1 takes its scope diff from
`pr-<N>^..pr-<N>`"*, in `SKILL.md` and in `discover.py`'s report. Phase 1 needs no
substitution now: it reads the bot's own commits, and a commit carries its own
diff with no range to be wrong about. Where the split is *also* underivable the
gate answers `underivable` rather than falling back to a range that, under a
rewritten base, is the entire divergence.

### Two more defects, found by review and by replay

- **A patch withheld in one of the bot's commits was covered by another's.** The
  union kept the half that *was* readable, so it read as "these are the lines
  that changed" while the lines the API never sent were the ones the gate would
  have objected to. Withheld on either side is now withheld for the union.
- **The unrecognised-manifest branch could answer `beyond` while naming nothing.**
  A `pyproject.toml`-only bump — pip with nothing locked — is all manifest, so the
  beyond list filtered to empty and the verdict fired anyway. It reaches a report
  as *"this bump reaches past the manifest"* over a blank list, which is the one
  verdict a reader cannot act on. There is no scope rule for that ecosystem, and
  `underivable` says so.

### Replayed end to end

`fpga-board-sim` #334 under `claude -p --plugin-dir`, in a fresh context against
the unreleased plugin. Phase 0's report returned:

```
=== scope: CLEAN  [uv.lock]
    every changed file is the manifest or the lockfile
    read from the bot's own commits
      pyproject.toml
      uv.lock

RESULT: ORDINARY — 0 finding(s)
```

Phase 1's block then ran as written, `[ "$SCOPE_GATE" = clean ]` passed, and the
audit **continued into Phase 2** — reading `ruff` 0.16.0's release notes, which is
the phase the gate used to stop one short of. The run ended on a spend limit
rather than a verdict; what it establishes is the gate, and the gate is what
changed.

### Measured

| | 0.28.0 | 0.29.0 |
|---|---|---|
| `SKILL.md` | 74,778 B / ~18,694 tok | **73,786 B / ~18,446 tok** |
| `discover.py` output, `fpga-board-sim` #363 | 1,026 B | **1,201 B** |
| `discover.py` output, `cli/cli` #14147 | 1,354 B | **1,889 B** |

`SKILL.md` is re-read from cache every turn and the script's output only from the
turn it lands on, so on the 52-turn shape measured in 0.16.0 the net is about
**−11,000 token-turns for a lockfile bump and −7,000 for the worst actions case**
— roughly half a cent a run. The saving is real and it is not the reason: a rule
in prose costs tokens every turn *and* can be misapplied, and this one was
misapplied on the PR that mattered most.

### Tests

Thirteen cases in `tests/test_discover.py`, each a failure the prose already
names: the four-file trap, a `with:` edit past the pin, the generated pin
manifest, the bot-versus-branch split, a withheld patch, an empty file list, the
API's cap, an unsupported lockfile, a rewritten base with no split. Five
load-bearing behaviours were mutation-checked and each was caught by exactly the
intended case.

Five prose guards moved with the rule rather than being deleted:
`test_phase_1_gates_on_the_bots_own_commits` now reads Phase 1's prose (the claim
the report makes) and requires the shell to consult `$SCOPE_GATE`;
`test_every_capture_of_git_output_is_checked` covers the one remaining half of
the split; the unset-fallback canary asserts the gate moved rather than vanished.

## [0.28.0] — 2026-08-22

One sprint, one release: a producer/consumer sweep of the plugin — for every
value a phase produces, who consumes it; for every value a phase consumes, who
reliably produces it. Six defects, each with its own commit below. Minor: several
of them change what a phase verifies or what the report asserts.

### Phase 0's handoff was sourced once, in Phase 0

`discover.py --shell` writes `$SCRATCH/phase0.env` and Phase 0 sources it. That
was the only `. "$SCRATCH/phase0.env"` in the plugin, and eleven blocks across
`SKILL.md` and both references read what it carries.

`SKILL.md` has stated the mechanism since 0.26.0, in its own Phase 0:

> Measured against this harness, two separate calls: an `export` in the first is
> **unset** in the second, shell functions likewise, and each call is a new shell
> process.

Re-measured across two Bash calls in one session: a variable exported in the
first reads `<UNSET>` in the second, a function defined in the first is `not
found`, the pids differ. 0.26.0 fixed `$SCRATCH`'s **derivation** so the next
call could name the directory. **Recomputable is not recomputed** — nothing told
the next call to go and find it.

Each consuming block, run alone with nothing sourced:

| Block | Result |
|---|---|
| Phase 1, `uv.lock` | `/base.uv.lock: Permission denied` — loud |
| Phase 4, `gate_diff.py` | `error: /base-1 is not a git worktree`, exit 2 — loud |
| Phase 6, `ci_state.py` | `Could not resolve to a Repository with the name '/'`, exit 2 — loud |
| Phase 7, cleanup | `fatal: '/pr-1' is not a working tree`, exit 128 — loud, worktrees left registered |
| Phase 0, the gate read | **exit 0, 17,623 bytes from the INDEX** |
| **Phase 1, the authorship gate** | **silent** |

Two of those are silent, and both are the failure this procedure is most explicit
about. `for c in $BOT_COMMITS` over an unset variable iterates zero times, so the
gate's file list is empty and it passes — *"the one outcome worse than a false
Hold"*, in `SKILL.md`'s own words. And `git show ":path"` with an empty rev is
the **index**, so Phase 0's gate list came from the user's working tree — the
exact failure its *"read every one of them at a ref"* rule exists to prevent,
reached through an empty variable rather than a forgotten ref.

**Fixed.** Every block that consumes a Phase 0 output opens with three lines that
re-derive `$SCRATCH` and re-source the handoff, `Phase 0's own later blocks
included` — the exemption is the block that *writes* the handoff, keyed on
`--shell >`, not the phase it sits in. Repeated in all eleven rather than stated
once, because a step merely implied is one that gets skipped. The `||` is the
load-bearing half: a `.` on a missing file returns 1 and keeps going.

Phase 1's underivable fallback moved out of the prose and into the shell too:
Phase 0 already emits `# BOT_COMMITS is absent` commented out so the variable
stays unset, and the prose already said to gate on the whole diff instead. The
block did not implement it.

`git` state is the exception and now says so. The `pr-<N>` ref lives in the
repository, so `git show "pr-<N>:…"` works from any call; only the shell handoff
is lost, and conflating the two is what made the reload look unnecessary.

**Replayed** two deliberately separate calls against two PRs, for the two
branches of the gate. `fpga-board-sim` #363 (bot PR, `BOT_COMMITS` set): call 2
opened with `SCRATCH` and `BASE_SHA` unset, re-derived, re-sourced, gated
correctly on `.github/workflows/ci.yml`. `dependabot-audit` #60 (human PR, split
absent) is the discriminating one — same handoff, both blocks:

```
OLD:  (empty)  0 files. The gate passes.
NEW:  BOT_COMMITS underivable — gating on the whole $BASE_SHA..pr-60 diff
      CHANGELOG.md
      .claude-plugin/plugin.json
      skills/dependabot-audit/references/actions.md
      tests/test_skill_prose.py
```

Four files, one inside the plugin's own `references/`, reported as a clean scope
by the shipped gate.

**Tests.** Three guards, each mutation-checked: every block reading a handoff
value sources it; the `$SCRATCH` derivation exists in exactly one form; a value
the prose promises to handle when unset is tested rather than iterated. The
second mutation was run twice — the first attempt used a malformed `sed` that
never landed, and the guard passed. A mutation that does not mutate reads exactly
like a guard that discriminates.

### `ci_state.py` made five API calls on a green PR and read one

Measured with a logging passthrough around `gh`, on `fpga-board-sim` #363:

```
CALL: api graphql <rollup>                                  <- the answer
CALL: api repos/…/commits/bddcc474b7/check-runs --paginate  <- never read
CALL: api repos/…/commits/bddcc474b7/status                 <- never read
CALL: api repos/…/commits/bddcc474b7/check-runs --paginate  <- never read
CALL: api repos/…/commits/bddcc474b7/status                 <- never read
```

Note the SHA. `pr-<N>^` and `$BASE_SHA` are the same commit on a genuine
one-commit bot PR — `SKILL.md` says so and calls it the ordinary case — so the
ordinary case fetched **the same two endpoints twice** and consulted neither.

Every consumer is gated on red: `attribute()` runs once per red context, and
`parent_names` renders only under `if report["red"] and …`. `conclusions_at()`
ran before `analyse()` had computed `report["red"]`, so it could not know. The
script already applied this reasoning one rung lower — *"Only worth two calls
when there is a red row for them to qualify"*, on `committed_at` — and had never
applied it to the pair above it, which is twice the calls and paginates.

**Fixed.** `analyse()` hoisted above the comparison reads, both gated on
`report["red"]`, and the merge base fetched only when the parent has no runs —
the single branch `attribute()` reads it in. `committed_at` follows the dict it
qualifies.

**Replayed** live through the same tap, on the two PRs this phase's prose cites:
`fpga-board-sim` #363 (green) **5 → 1** calls, verdict unchanged; `BIRSAx2/mdcat`
#6 (red) **7 → 4**, verdict unchanged at `PRE-EXISTING — red at b1b0dd4c1
(pr-<N>^) too`. The second is the one that had to be checked: it is the case the
attribution comparison exists for, and the saving must not reach it. It does not.

**Tests.** Three guards on the *shape of the work* rather than its output, each
mutation-checked. The third — *a red PR with no runs at the parent still falls
back to the base* — was written first, as the control: a saving that also removes
a fallback is not a saving.

`--json` now reports `parent_names: []` on a PR with nothing red. Nothing reads
it there and no phase consumes `--json`, but it is visible.

### `MAY_EXECUTE` was emitted, documented as load-bearing, and read by nothing

`discover.py` derives the classification — a fork PR, a non-bot author, an
account without `push` — and reduces it to one bit. Phase 0's prose said why:

> Reducing it to the one bit later phases actually branch on is what
> `MAY_EXECUTE` is.

No phase branched on it. Every occurrence in the plugin was the emit, the
key-list comment, and two sentences explaining its purpose; the gate itself lived
only in Phase 0's own table, six phases before the phases that execute, as advice
to *run `--no-execute`*.

**Fixed.** Both `uv-lock.md` blocks that run the audited repo's code — `gate_diff.py`,
and the frozen `uv sync` pair — open with the test, and both phases' contract
lines say so. The test is **for `yes`, never against `no`**, measured across the
three states a block can see:

| | `[ = yes ]` | `[ != no ]` |
|---|---|---|
| `MAY_EXECUTE=yes` | proceeds | proceeds |
| `MAY_EXECUTE=no` | refuses, exit 2 | refuses, exit 2 |
| **unset** | **refuses, exit 2** | **proceeds** |

A block whose handoff did not load sees the empty string, and the negative form
passes it. The one direction this must never fail in is open.

**`BRANCH_POINT` was the same defect**, found by the guard written for
`MAY_EXECUTE`: emitted, said to be read by Phase 1, and read by no block — the
rewritten-base substitution was prose telling the reader to use a different
range. It is now a conditional in Phase 1's fallback, the one path where it still
decides anything: with `$BOT_COMMITS` derivable the bot's own commits are the
bump wherever the base moved to.

**`BASE_REF` is declared a diagnostic**, in the line the new guard reads. 0.26.1
settled that it is deliberately unconsumed; the exemption is now written down
instead of inferred from nobody having used it.

**Replayed.** The gate, derived live against four PRs:

| Repo | `push` | Author | `MAY_EXECUTE` |
|---|---|---|---|
| `fpga-board-sim` #363 | true | `dependabot[bot]` | **yes** |
| `dependabot-audit` #60 | true | human | no |
| `BIRSAx2/mdcat` #6 | false | — | no |
| `cli/cli` #14147 | false | — | no |

Row two is the one worth reading: full `admin` on a repo this account owns, and
still `no`, because the classification is two questions and only one is about
permissions.

The `BRANCH_POINT` substitution needed a base that had actually been rewritten,
and no reachable PR is in that state — CONTRIBUTING's fifth row. Built one: a
root commit, a commit vendoring a `supply-chain` tree, a third commit, a PR
branching from the third and adding `manifest.txt`, then the base rewritten so
the shared ancestor falls back past the vendored tree.

```
BRANCH_POINT=ok         -> 7 file(s): manifest.txt src.py vendor-{a..e}.txt
BRANCH_POINT=rewritten  -> 1 file(s): manifest.txt
```

Without the conditional the fallback gates on seven files and Holds a one-file
manifest bump for reaching beyond the manifest — the shape `SKILL.md` records
from a real Cargo bump at 14 files and 3,682 deletions. A first attempt at that
construction force-pushed *forward* rather than rewriting, so both ranges
returned one file and agreed; agreement there would have read as *the conditional
is unnecessary*.

**Tests.** Four guards, mutation-checked in five directions. The completeness
rule now runs **both** ways: 0.26.1's guards ask that every promised name is
produced, these ask that every produced name is consumed or named inert. The
drift was already bidirectional when 0.26.1 shipped — its own changelog says so —
and only one direction had a guard.

### Phase 2 required an input the handoff never carried

> *Requires: the Phase 1 script output, and the PR's `createdAt` from Phase 0.*

`discover.py` renders `createdAt` and the emitter never wrote it, so the input
crossed by being on screen. It is the class 0.26.1 closed for `$PERMS`, and it
slipped that guard twice over on punctuation: the phrase is `Requires:` rather
than `Requires from Phase 0:`, and the name is neither `$`-prefixed nor
upper-case.

**Fixed.** `CREATED_AT` is emitted, tabled, and read — Phase 2 computes the
cooldown boundary from it rather than subtracting three days by eye, and the
window is measured from when the **PR opened**, not from now, which is the drift
Phase 7's table already calls out in itself. `python3` rather than `date -d`,
which is GNU-only.

**The pin's own publish date reaches the report.** `locked_published` was
computed and rendered nowhere, so the currency block could say when the newer
release landed and never when the current one did. On `fpga-board-sim`'s live
lockfile:

```
=== pytest: locked 9.1.1 (published 2026-06-19T10:58:31Z) IS the latest
=== ruff: locked 0.16.3 (published 2026-08-13T15:16:27Z), registry latest 0.16.4  <-- NOT CURRENT
      0.16.4       published 2026-08-20T17:43:16Z
```

**And a hole in the guard itself**, which is the more useful half. Deleting the
`CREATED_AT` emit left **every test green**. `_produced()` unions the emitter's
names with `ASSIGNED.findall(self.shell[0])`, and Phase 0 documents the entire
handoff in a bash fence of `#   NAME=<...>` comment lines — so a requires-line
could be satisfied by the very key list it is meant to be checked against.
Comments are now stripped before that scan. It is the same failure `_code_only`
exists for one file over — *a rule must not be satisfiable by a comment claiming
it* — and it had been sitting under 0.26.1's two guards since they were written.

**Replayed.** `fpga-board-sim` #363, two deliberately separate calls:

```
call 1:  CREATED_AT=2026-08-17T13:07:54Z          # emitted
call 2:  cooldown boundary: 2026-08-14T13:07:54+00:00   # sourced, computed
```

**Tests.** The requires-line guard is widened to `Requires:` and paired with a new
one refusing a bare backticked name in such a line — the exact shape `createdAt`
had, so the hole is closed as a class rather than at the instance.

### Five findings had no row in Phase 7's verdict table

The table exists for one reason, which it states: *"leaving that function
implicit is how two audits with the same evidence reach different
recommendations."* A finding that lands on the fall-through — *"Everything
derived, nothing above matched → **Merge as-is**"* — is, in the report,
indistinguishable from no finding at all.

| Finding | Old verdict |
|---|---|
| a red required check labelled **underivable** | Merge as-is |
| an actions pin that is **not a 40-hex SHA** | Merge as-is |
| `BRANCH_POINT=rewritten` | Merge as-is |
| `BRANCH_POINT=suspect` | Merge as-is |
| `BRANCH_POINT=underivable` | Merge as-is |

The first is the worst: `ci_state.py` has three labels and the table had two, so
a red **required** check whose cause could not be established resolved to *Merge
as-is* on a PR that cannot merge.

**Fixed.** Five rows, in the *not a Hold on this bump* register the `pre-existing`
row already uses. The top-down rule now admits that some rows do not end the read
— *"take the first row that matches"* and a row saying *take the verdict from the
remaining evidence* were already in tension, and the `pre-existing` row has worked
that way since 0.20.0. `report-template.md` carries the reporting obligation,
since the template is what gets copied.

**Tests.** The label vocabularies are read from the **scripts' source** rather
than typed — `attribute()`'s `label`, `branch_point()`'s `verdict` — so a fourth
label in either script fails until the table names it. Two rounds of narrowing,
both driven by mutation rather than by review:

1. The first extractor took every lower-case string constant in the function and
   returned `compared`, `basis`, `login`, `sha` — dict keys and API field names.
   It would have demanded verdict rows for things that are not labels.
2. The first *assertion* asked whether the label appeared anywhere in Phase 7.
   Deleting the `underivable` attribution row left it **green**, because the word
   also appears in the confidence table and in the `BRANCH_POINT` row two lines
   below. A label now has to be found in a row that is **about** it.

Seven mutations, each verified to have landed before its result was read. All
seven caught.

### The procedure never read an exit status, in three places

A pipeline's exit status is its **last** stage, and `sort`, `sed` and `base64`
all succeed on empty input. So a failing `git` or `gh` produced empty output at
exit 0 — and in each case the empty result is the *reassuring* answer:

| Block | Measured | Reads as |
|---|---|---|
| Phase 1's scope gate | exit 0, empty file list | **clean scope** — nothing outside the manifest |
| Phase 6's trigger read | exit 0, empty output | **no `pull_request` trigger** → "CI is green for unrelated reasons" |
| `actions.md` Phase 4's interface fetch | two empty files, `diff` exit 0 | **no interface change** |

The third is the sharpest, because `actions.md` says of exactly this method:
*"'Inert here' is a result, not silence. Reaching it deliberately is this phase
working; reaching it by not looking is the failure."* The block could reach it by
not looking.

None of this is exotic to trigger: an unfetched ref is enough. Hit by accident on
a scratch clone where `pr-363` had been deleted — `fatal: ambiguous argument`,
then exit 0 and a clean gate.

**And the plugin already states the rule, two phases away.** `SKILL.md` § Phase 5
and `references/uv-lock.md` § Phase 5: *"Gate on exit codes. `cmd | tail && next`
gates on `tail`, so a failing suite sails through."* Phase 1's gate is the
highest-stakes command in the procedure — what stops the audit before Phases 4
and 5 execute the PR's code — and it was among the places the rule was not
followed.

**Fixed** by capture-and-check in all three, plus `PARENT` in Phase 6, whose
empty value silently weakened the attribution comparison. Exit 2 is this plugin's
*could not run*, and it is the honest answer: no evidence is not evidence of
nothing.

**Not fixed with `set -o pipefail`, and the measurement says why.** It catches
one of the three:

| Instance | none | `pipefail` | `-eo pipefail` |
|---|---|---|---|
| Phase 1 gate (full block) | 0 | **0** | 128 |
| Phase 6 trigger read | 0 | **128** ✓ | — |
| `actions.md` fetch | 0 | **0** | 1 |

It misses the gate because the failing pipeline is not the block's *last*
statement, and misses the fetch because the status was already non-zero and was
discarded by the control flow. Two of the three were *status unconsumed*, not
*status wrong*, and `pipefail` only fixes the latter. It also cannot live in the
shared preamble — the one instance it alone would catch is the block with no
preamble — and after capture-and-check no meaningful pipes remain for it to
guard.

`set -e` catches all three and is ruled out on a different measurement: every
script here exits **1** to mean *ran, found something*. Under `errexit` a
`discover.py` that reports a human commit on the bot's branch kills the block,
and Phase 7's head re-check aborts at exactly the moment the head moved.

**Replayed**, each block extracted from the file rather than retyped:

```
Phase 1 gate, ref missing            exit 0, empty  ->  exit 2
Phase 1 gate, bad commit in the list exit 0, empty  ->  exit 2
Phase 6 triggers, workflow absent    exit 0, empty  ->  exit 2
Phase 6 triggers, real workflow                     ->  exit 0, `on: push:`
actions.md fetch, bad refs           exit 0, "no interface change"
                                                    ->  exit 2, zero files written
actions.md fetch, v9.0.0 -> v10.0.1                 ->  28 diff lines, the
                                                       description-only change
                                                       0.27.0 documents
```

The first attempt at that last replay reported `exit=2` for the right reason and
the wrong cause — the preamble aborted on a missing `phase0.env` and the fetch
never ran. Recorded because it is the trap this release is about, met while
verifying the fix for it.

**Tests.** One guard, class-wide: no block reads `git` or `gh` output through a
pipe. jq's `|` inside a quoted `--jq` argument is stripped first, and **line
continuations are joined** — `actions.md` wrote the fetch as `gh api … \` then
`| base64 -d`, two physical lines and one statement, so a per-line regex went
green against the very instance the guard was widened for. Found by mutation,
which is the only reason it is not still green.

Also in `CONTRIBUTING.md`: the replay gate now says **run the block as written,
and read its exit status** — extracted rather than retyped, `$?` rather than
output — with the three measured shapes that look identical to success.

## [0.27.0] — 2026-08-21

Phase 4 for actions had one source and no way to check it. An action cannot be
run locally at two versions, so reading the release notes is the method rather
than the shortcut — which makes it load-bearing that what is read is complete.
It is not. Minor: it changes what Phase 4 verifies.

Measured on `fpga-board-sim` #363, `astral-sh/setup-uv` 9.0.0 → 10.0.1, where
v10.0.0 disables the cache under `enable-cache: auto`:

| Source | Conditions it names |
|---|---|
| the release notes | **3** — `pull_request_target`, `workflow_run`, `release` |
| `action.yml` description | **5** — "GitHub-hosted runners except for release, **tag push**, `pull_request_target`, and `workflow_run`" |
| `src/utils/inputs.ts` | **5** — `isTagPush` checked *first*, its own branch and its own log line, then the three-event `||` chain |

The word *tag* appears nowhere in the notes body. They were written from the
second `if` and missed the first.

### Added

- **Phase 4 reads the action's interface at both pins.** `action.yml` ships in
  the action's own repo, so it is fetchable at any SHA, and the diff answers the
  *a default input flips* row mechanically instead of by inference.

- **A description-only diff is a finding, not a clean bill.** `default: "auto"`
  is **unchanged** across #363 — what changed is what `auto` means — so a check
  asking whether a default flipped correctly answers *no* while the behaviour
  moves underneath it. The only place the fourth condition surfaced was
  description prose.

- **Where the notes and the interface disagree, the source settles it**, and it
  ships in the same repo at the same ref.

### Fixed

- **The trigger row could not see a tag push.** It greps for event names, and a
  tag push is not one: it is `push` with a `refs/tags/` ref. Grepping
  `pull_request_target:` and `workflow_run:` finds nothing; grepping `push:`
  matches nearly every workflow ever written. The row now names the shape —
  `push:` carrying a `tags:` key — and `release:`, which it had also omitted.

### The replay

Two targets, both merged PRs on a repo this account controls, chosen to exercise
the two branches — CONTRIBUTING's fifth row, since #363 alone reaches only one:

| Replayed | `action.yml` diff | Outcome |
|---|---|---|
| #363 — setup-uv 9.0.0 → 10.0.1 | description text only | **discovers** — the fourth condition exists nowhere in the notes |
| #333 — setup-uv 8.3.2 → 9.0.0 | one line: `prune-cache` `default: "true"` → `"false"` | **confirms** — v9.0.0 announces it under *🚨 Breaking changes* |

The second is the one worth having: interface and notes agree, the read costs one
call, and it returns a falsifiable *no surprises*. A method that only ever fires
is one nobody runs. It also exercises the *default input flips* row end to end —
`fpga-board-sim` sets `prune-cache` nowhere, so it takes the new default rather
than pinning the old one, and the finding is real rather than inert.

On #363 the original verdict of *inert here* was correct, and correct **by luck**:
that repo triggers on `push: branches: [main]` and `pull_request:` only. The same
procedure on a repo with `push: tags:` reports inert about a change that is live.

### Tests

Four guards, all mutation-checked against the pre-fix prose. One asserts the
phase carries the **query** rather than the advice to compare — a phase that says
"check the interface" and hands over no command is a wish, and the existing
handoff guards would have been satisfied by the sentence alone. 246 tests.


## [0.26.1] — 2026-08-21

Phase 6 declared a requirement the handoff has never carried:

> *Requires from Phase 0: `$HEAD_SHA`, `$BASE_SHA`, `$OWNER`, `$NAME`, `$PERMS`.*

`discover.py --shell` does not write `$PERMS`. It prints it in the
human-readable report and writes only the derived `MAY_EXECUTE` to `phase0.env`,
so a phase that sourced the handoff and read `$PERMS` would get the empty string.
The Phase 0 outputs table listed it too, under a heading saying *every later phase
consumes these and nothing else*.

**Patch rather than minor**, unlike the two fixes before it. Nothing was broken in
execution: no shell block reads `$PERMS`, so the empty value never reached a
command, and Phase 6 behaves exactly as it did. This only makes an existing claim
true, which is this file's own definition of a patch.

### Fixed

- **Phase 6's requires-line drops `$PERMS`**, and the direction of the fix is
  settled by the phase it was attached to rather than by convenience: Phase 0
  says the required-checks question "moved to Phase 6, which asks it per-PR in a
  form readable at `pull`". Needing no permission tier is the whole point of that
  design, so `$PERMS` in its contract contradicted it.

- **The outputs table lists only what crosses.** `$PERMS` comes off the row —
  it is read from the report *in Phase 0*, where the execution gate and the
  actionability question both use it, and the handoff carries `MAY_EXECUTE`
  instead, which is the decision `$PERMS` was consulted to make. The reason it
  cannot cross is now stated: `$PERMS` is a set of flags, `$PERMS.push` is how
  the gate addresses it, and there is no shell form of that.

- **`$BRANCH_POINT` goes on**, which the drift ran the other way. It is emitted,
  and Phase 1 reads it, and it was missing from the table that claims to be
  complete.

### Tests

Two guards, closing the class rather than the instance, as the issue that filed
it proposed: every name in a *Requires from Phase 0* line, and every `$VAR` row in
the outputs table, must be something Phase 0 actually produces — from
`discover.py`'s emitter or from Phase 0's own shell.

The emitter's names are read from the script's **source**, since the suite is
offline and `discover.py` needs `gh`. It is located by the header it prints
rather than by its function name: found by name, a rename would silently empty
the set and every guard would pass by matching nothing. The second half of
`_produced()` is not padding either — `$SCRATCH` never passes through the script,
so an emitter-only guard would call the most-used output of all a broken promise.

Both mutation-checked against the pre-fix prose, and re-checked afterwards by
restoring `$PERMS` to the requires-line, which fails as it should. 242 tests.

### Measured

Replayed against `fpga-board-sim` #363 as two calls, sourcing a real
`phase0.env`. Phase 6's four remaining requirements resolve —
`9cea0a0e9647`, `bddcc474b732`, `Machai-Kydoimos`, `fpga-board-sim` — while
`$PERMS` is empty exactly as the corrected table now says, `$BRANCH_POINT=ok` is
carried, and `$MAY_EXECUTE=yes` is what crosses in its place.

The drift was **bidirectional**, which the issue did not catch and the guards now
do: the table promised `$PERMS` and `$SCRATCH` while the emitter writes ten names
including `BASE_REF`, `BRANCH_POINT` and `MAY_EXECUTE`. `$SCRATCH` is legitimate —
Phase 0's shell assigns it directly — and `BASE_REF` is Phase 0's own cross-check
that no later phase consumes, so the completeness rule runs one way only: the
table may omit an output nothing downstream reads, but it may not promise one
that does not exist.


## [0.26.0] — 2026-08-21

Phase 0 wrote its handoff to a directory the next call could not name. The line
was `SCRATCH=${SCRATCH:-$(mktemp -d)}`, commented *"any directory OUTSIDE the
repo"* — which says what the directory must **be** and never that it must be the
**same one** next time. Everything downstream depends on the second property:
`$SCRATCH/phase0.env` is written by one call and sourced by another, and both
worktrees are addressed across calls. Minor rather than patch: it changes what
Phase 0 can hand to the phases after it.

Found by 0.24.0's deviation clause during the #51 replays and classified by the
run itself as a prose gap (#55). Two of three rounds hit it and repaired it
unprompted — one pinned `export SCRATCH=/tmp/tmp.5tGlKz9N3s` after the fact and
re-sourced at the top of every later call. Both reached correct results, which is
the point: the workaround that works is the one nobody reports.

### Fixed

- **`$SCRATCH` is derived rather than remembered**, so any call can recompute it:

  ```bash
  SCRATCH="${SCRATCH:-${TMPDIR:-/tmp}/dbaudit-${REPO/\//-}-<N>}"; mkdir -p "$SCRATCH"
  ```

  `REPO` moves above it, since the name is derived from it. A harness-provided
  `SCRATCH` still wins, and now for a stated reason: if one is exported into every
  call's environment it is stable by definition, and the derived default is what
  applies when it is not.

### Measured

Against this harness, two separate `Bash` calls — the claim the issue flagged as
worth checking rather than assuming:

| Carried across a call boundary? | |
|---|---|
| environment variables | **no** — `export PROBE_VAR=…` in call 1 is unset in call 2 |
| shell functions | **no** — each call is a new shell process (pid 3634427 → 3634720) |
| working directory | **yes**, while it stays inside the project — but a call that ends outside has its cwd **reset** back |

So nothing ambient crosses the boundary, and the one thing that appeared to —
cwd — is unusable here precisely because `$SCRATCH` is required to be *outside*
the repo. What is left is a path each call can recompute from what it already
has, which is the repo and `<N>`.

Replayed with the real `discover.py` against `fpga-board-sim` #363, the PR the
deviation was found on, as two separate calls:

| | Call 2 resolves `$SCRATCH` to | `phase0.env` | Outputs downstream |
|---|---|---|---|
| old | `/tmp/tmp.WxRwlYLFeq` — a new directory | absent | `$DEFAULT`, `$HEAD_SHA`, `$BASE_SHA`, `$BOT_COMMITS` all **silently empty** |
| new | `/tmp/dbaudit-Machai-Kydoimos-fpga-board-sim-363` | sourced | `main`, `9cea0a0e9647`, `bddcc474b732`, `9cea0a0e9647` |

Silently empty rather than erroring is what made it survive: a truncated
`$HEAD_SHA` matches no CI run and reads exactly like *CI never ran*.

### Added

- **The scratch rule now states both requirements**, not just the one about
  location, and says why the second exists. The Phase 0 outputs table row says it
  too, since that table is what later phases are told they may consume.
- **`TMPDIR` joins `EXTERNAL`** in `tests/test_skill_prose.py` — the allowlist of
  variables supplied by the environment rather than by a phase. Without it the
  forward-reference guard reads `${TMPDIR:-/tmp}` as an output one phase owes
  another. It caught exactly that on the first run of the fix, which is the guard
  working.

### Tests

Three guards, all mutation-checked against the pre-fix prose. The third needed a
second attempt and is the more interesting one: scanning all of Phase 0 for
stability language went **green on the pre-fix file**, matching the *caching*
paragraph — "persist the answers to these … Deriving costs one call" — which has
nothing to do with where the handoff is written. Re-anchored to the paragraphs
that name the scratch directory, it fails as it should. A guard that matches
anything anywhere stops discriminating. 240 tests.

### Not done, deliberately

`$PERMS` is listed in the Phase 0 outputs table and named in Phase 6's *Requires
from Phase 0* line, and `discover.py --shell` **does not emit it** — it prints
`$PERMS` in the human-readable report and writes only `MAY_EXECUTE` to
`phase0.env`. Same class as this fix, different cause, and the remedy is a choice
between two designs rather than a correction. Filed separately.


## [0.25.0] — 2026-08-21

Phase 2 asks whether a moving major tag exists, and the recipe it used to ask
with **crashed on the answer**. `git/refs/tags/<tag>` is *get all references in a
namespace*: given a name that is a prefix rather than a ref it returns the array
of everything matching, and `.object.type` against an array is a jq type error at
exit 1. The names Phase 2 asks with — `v1`, `v4`, `v10` — are exactly the
prefixes of the point releases beneath them, so the recipe failed on the question
it existed to answer and worked only on the exact tags Phase 1 already had from
the pin comment. Minor rather than patch: it changes what Phase 2 can establish.

Found by 0.24.0's own deviation clause, on its first replay against the shipped
text — the audit worked around it in one call, reached the right answer, and
would never have mentioned it before #50.

### Fixed

- **The tag recipe branches on the array** instead of dying on it, and reports it
  as what it is: `no such tag — these share the prefix: …`, enumerating the refs
  that do exist.

  **The array is the answer, not a failed call.** It arrives exactly when the
  question is answerable, and `expected an object but got: array` reads like an
  API fault — inviting a retry that returns it again and a report calling
  currency *underivable* when it was fully derivable. The same shape as
  CONTRIBUTING's `branches/<b>/protection` table: a confident-looking error about
  the wrong thing.

  The singular `git/ref/tags/<tag>` was rejected, and the reason is recorded: it
  does not crash, and it is worse. It answers a bare `404` to both "no such tag,
  and here is what does exist" and "nothing here at all", discarding the half
  Phase 2 needs. Not crashing is not the same as answering.

### Added

- **The three outcomes, as a table in `references/actions.md` § Phase 1** — object,
  array, `404` — measured rather than described. The first row is the one that
  keeps the fix honest: `actions/checkout@v5` returns the **object** although
  `v5.0.0`, `v5.0.1` and `v5.1.0` all sit under the same prefix. An exact ref
  wins. Without that row, "an array means no such tag" generalises to "a moving
  major tag returns an array", which is false and inverts the answer for every
  action that publishes one.

- **Phase 2 checks the tag line exists before reasoning about it.** The rule that
  a newer patch is not a gap holds only where a moving major tag exists — and one
  that existed can be discontinued.

  Measured on `astral-sh/setup-uv` 2026-08-21: `v1` through `v7` are refs; `v8`,
  `v9` and `v10` are not. The moving tag stopped at v8 (2026-03-29) and every
  release since stands alone, so above v7 a newer patch **is** a gap and reads
  like a registry currency gap; at v7 and below it does not. One repository
  answers both ways depending on the major under audit, which is why it is asked
  per bump rather than settled once per action.

### The replay

Both branches, on two merged PRs in a repo this account controls — the fifth-row
lesson in CONTRIBUTING, which is that a defect on a path no reachable PR
exercises survives this gate:

| Replayed | Phase 2 asks | Old | New |
|---|---|---|---|
| `fpga-board-sim` #363 — `astral-sh/setup-uv` 9.0.0 → 10.0.1 | `v10`, `v9` | `expected an object but got: array`, **exit 1** | `no such tag — these share the prefix: refs/tags/v10.0.0, refs/tags/v10.0.1`, exit 0 |
| `fpga-board-sim` #332 — `actions/checkout` 7.0.0 → 7.0.1 | `v7` | `commit 3d3c42e5…`, exit 0 | `commit 3d3c42e5…`, exit 0 — byte-identical |

Phase 1's exact tags (`v10.0.1`, `v9.0.0`, `v7.0.1`) agree under both recipes, so
the change is non-regressive on the case that already worked. The absent case
still exits 1 with a `404`, keeping the three outcomes distinguishable.

**The exit codes above were re-measured without a pipe.** The first run of this
replay read them through `| tr`, which reports `tr`'s status and showed the
crashing case as exit 0 — the trap CONTRIBUTING already records against
`claude plugin eval | head`, hit again in the harness written to verify the fix.

### Tests

Four guards in `tests/test_skill_prose.py`, anchored to the recipe block and to
the outcome table rather than to the phase, since Phase 1 hands off to two
ecosystem files and "the word appears somewhere in Phase 1" would be satisfied by
any of it. All four mutation-checked: verified failing against the pre-fix prose
before the fix was written. 237 tests.

### Measured

`astral-sh/setup-uv` moving-major refs, and `actions/checkout` as the control —
both publish `v1`–`v7`; only checkout still publishes one above that. The claim
that `setup-uv` publishes no moving major tag was **false and was corrected
before it reached the prose**: it publishes seven and discontinued the eighth.


## [0.24.0] — 2026-08-20

An audit that works around a defect in **this plugin** reports nothing about it,
and the report's silence reads as compliance. `fpga-board-sim` #363 ran to a
complete, well-formed report under 0.22.1 while `SKILL.md` had never loaded at
all: every row in it was true, and the procedure that produced them was not this
procedure. Phase 8 could not have asked — its scope was a landmine in the
*audited* repo or a portable trap in an ecosystem, and a defect in the plugin's
own machinery is neither. Minor rather than patch: it changes what Phase 8 hands
back and what the report asserts.

### Added

- **Phase 8 hands back the audit's own deviations**, separately from what it
  found about the PR: every shell command run that `SKILL.md` did not specify,
  quoted with the gap it filled, and every plugin file read directly rather than
  invoked as written. Each classified **plugin defect**, **prose gap**, or
  **correct**; printed, never filed, on the same contract as the landmine
  hand-back above it.

  The two categories are the two commands from the #363 transcript, and the pair
  is load-bearing: a clause asking only about surprising commands misses the
  `cat SKILL.md`, and one asking only about plugin files misses the invented
  `export CLAUDE_PLUGIN_ROOT=…`.

  `correct` is a real answer and the common one. The goal is not to suppress
  improvisation — no procedure enumerates every repo it will meet — but to stop
  it being invisible, because the workaround that *works* is precisely the one
  nobody reports. That is how the shadowing shipped in 0.2.1 and survived to
  0.23.0.

- **Phase 7 discloses a deviation in the report itself**, in one line, and
  `references/report-template.md` carries the matching slot so the instruction
  has somewhere to land.

  Stated in Phase 7's **own** terms — "a command this procedure did not specify,
  or a plugin file read by hand" — rather than by deferring to Phase 8's
  classification. Phase 8 runs *after* Phase 7, and a phase that consumes what a
  later phase produces is the forward-reference defect `test_skill_prose.py`
  already guards twice.

### The replay

`fpga-board-sim` #363 — the PR that motivated the change — audited end to end in
a fresh context via `claude -p --plugin-dir`, then the hand-back checked against
that session transcript's actual `Bash` calls. The transcript is the independent
record; the model's recollection is not.

**The hand-back appeared unprompted and was substantive.** Three `gh api` calls
correctly identified as outside the procedure, two of them classified a **prose
gap** with a portable addition proposed for `references/actions.md`: `setup-uv`
v10.0.0's release notes name three events for the `enable-cache: auto` change,
while `action.yml` and `src/utils/inputs.ts` name four, so a scope grep built
from the notes checks three triggers and misses tag pushes. Filed as its own
issue. Verdict unaffected — **merge as-is, high confidence** — so the clause did
not distort the audit it rides on.

**Checked against the transcript, the list was materially complete.** One
unreported item: an `ls` of the plugin's own `scripts/` and `references/`, run to
get bearings before Phase 0.

### The round that replayed what ships

The clause above, reverted to #50's form, replayed against #363 once more —
because the second round had tested prose that is not shipping. Third run, fresh
context, and the first one whose subject is the released text.

**It found a plugin defect.** `references/actions.md` § Phase 1 documents:

```bash
gh api repos/<owner>/<repo>/git/refs/tags/<tag> --jq '.object.type, .object.sha'
```

That recipe has three outcomes, not two, and the middle one is the case Phase 2
actually asks about — *does a moving major tag exist?* Reproduced by hand,
independently of the run:

| Tag asked for | Result |
|---|---|
| `v10.0.1` — exact | `commit`, `20cfd1bf9…`, exit 0 |
| **`v10` — a prefix of existing tags** | **`expected an object but got: array ([{…`, exit 1** |
| `v999` — absent, not a prefix | clean `404 Not Found` |

GitHub's refs endpoint returns an **array** for a namespace prefix, so asking
whether `v10` exists — against a repo publishing `v10.0.0` and `v10.0.1` — kills
the documented `--jq` with what reads like an API fault. The array *is* the
answer: it lists the tags that do exist and thereby says no `v10` ref does. The
recipe crashes precisely when it has the data. Filed separately; not fixed here.

**And a prose gap.** Phase 0's `SCRATCH=${SCRATCH:-$(mktemp -d)}` assumes one
persistent shell. Each `Bash` call is a fresh shell, so `mktemp -d` yields a new
directory per invocation and the next call's `. "$SCRATCH/phase0.env"` reads a
path that does not exist. Two of the three rounds worked around it by pinning a
fixed path; nothing in `SKILL.md` says the scratch path must be *stable*, only
that it must be outside the repo. Filed separately.

Both were handed back classified, with the gap each filled, alongside a third row
of ordinary judgement marked **correct** — including the `ls` of the plugin's own
`scripts/` that round one omitted. The run also stated the contrast this whole
release exists for, unprompted:

> this time the skill loaded, `disallowed-tools` applied, and no
> `CLAUDE_PLUGIN_ROOT` export or `cat` of the procedure was needed. **The
> evidence table came out the same, which is exactly what made the original
> failure invisible.**

Verdict unchanged across all three rounds: **merge as-is, high confidence**.

### The second round, and why it is not in this release

A second round ran against an amended clause that named *path resolution* as the
row most likely to go missing, on the reading that the audit had silently
replaced every `${CLAUDE_PLUGIN_ROOT}/scripts/…` with an absolute path. **That
reading was wrong, and the amendment is reverted.** It is recorded because the
error is the exact class this release exists to surface.

`${CLAUDE_PLUGIN_ROOT}` is expanded **textually at skill load**; it is not an
environment variable. 0.23.0 said so. Settled from the round-two transcript,
where the 62,674-character skill injection delivered to the model reads:

```
D="/home/rick/Projects/dependabot-audit/skills/dependabot-audit/scripts/discover.py"
```

against a `SKILL.md` that holds `D="${CLAUDE_PLUGIN_ROOT}/…"` on disk at line
104. The model ran exactly what it was handed. **There was no substitution and no
deviation** — and round two, following the amended prose, dutifully reported one
as its first row. A clause that manufactures false deviations is worse than one
that misses an `ls`, so the clause ships as #50 proposed it.

What found this was neither round: it was a project memory recording 0.23.0's own
conclusion, read back afterwards. The replay gate proved the clause works and did
**not** catch the error in the amendment written from it — the amendment's row
looked like a success in both the report and the transcript.

### Measured

- **`$CLAUDE_PLUGIN_ROOT` is empty in the Bash tool's environment, and that is
  correct.** Claude Code 2.1.238, skill loaded and confirmed loaded, marketplace
  install and `--plugin-dir` alike: `printf 'ROOT=[%s]' "$CLAUDE_PLUGIN_ROOT"`
  gives `ROOT=[]` on both. This looks like a defect and is not one — the token is
  substituted into the skill *text* before the model ever sees it, so nothing at
  runtime needs the variable. Recorded because the naive probe points the wrong
  way, and because 0.23.0 left "whether a correctly loaded skill is given it" as
  an open question. It is not given it, and does not need to be.

### Tests

- **Six guards in `tests/test_skill_prose.py`**, one class, each mutation-checked
  against the prose that preceded it — all six fail against 0.23.0's Phase 8 and
  report-template.

  A seventh, written for the amended clause, is gone with it. It is worth its own
  line: as first written it asserted that the clause **names**
  `CLAUDE_PLUGIN_ROOT`, and it **passed against prose carrying no
  path-resolution clause at all**, because the narrative above already quotes the
  #363 `export`. Rewriting it to assert the measurement made it discriminate —
  and the measurement it then asserted was false. A guard can be made to fail
  correctly against the old text and still encode a wrong claim; mutation
  checking sizes the discrimination, never the truth.

### Not done, deliberately

- **Two candidates the second round raised** stay out: enumerating workflows at a
  ref in `references/actions.md`, and Phase 7's cleanup block leading with the
  two-worktree case so the actions exception reads as a parenthetical. Both are
  real; neither is this change, and neither has a defect behind it yet.

## [0.23.0] — 2026-08-19

A skill and a command are not in separate namespaces. Both are addressed as
`<plugin>:<name>`, so `commands/dependabot-audit.md` and
`skills/dependabot-audit/` claimed the same address — and the command won. This
is a minor bump rather than a patch because it changes which tools are withheld
while an audit runs, and removes a shipped artifact.

### Removed

- **`commands/dependabot-audit.md`.** Its entire body said *"invoke the
  `dependabot-audit` skill"*, which resolved back to the command: a delegation
  loop that closed on itself, leaving `SKILL.md` unloadable rather than merely
  deprioritised.

  Measured on Claude Code 2.1.235. The single listed entry for
  `dependabot-audit:dependabot-audit` carried the *command's* description, not
  the skill's; and a real audit — `fpga-board-sim` #363 — was handed the
  1527-character command body with `$1` expanded to `363`, never the skill's 999
  lines.

  **What that cost is `disallowed-tools`.** `Edit`, `Write` and `NotebookEdit`
  were never withheld, because the file that withholds them never loaded. The
  read-only contract the command file itself called "the whole point" was
  enforced by nothing: the #363 audit stayed read-only because the model chose
  to, and got the procedure at all only by reading `SKILL.md` off disk by hand.

  The same run had to invent `export CLAUDE_PLUGIN_ROOT=…/0.22.1`. That variable
  measures empty in the environment — `CLAUDE_PLUGIN_ROOT=[]`, which expands the
  script paths to `/skills/…` and resolves to nothing. Whether a correctly loaded
  skill is given it has never been measured, because no recorded run ever loaded
  one; that is now measurable and is deliberately left for a separate change. The
  invented workaround is worth naming, because it pins a version into a cache
  that retains every older copy — carried forward after a release, it runs a
  stale plugin silently and successfully.

  `/dependabot-audit <PR>` is unchanged for anyone typing it. With nothing
  shadowing the name, it now reaches the skill.

### Added

- **`tests/test_plugin_layout.py`.** Nothing in `tests/` had ever looked inside
  `commands/`, which is how a file whose only purpose was delegation survived
  twenty versions as the thing that broke delegation. Three guards: no command
  may claim a skill directory's name, none may claim the plugin's own name, and
  every skill's `name:` must equal its directory — the last is load-bearing for
  the other two, which compare directory names on the assumption that the
  directory *is* the address. Verified in both directions: two of the three fail
  with the command restored, all three pass without it.

- **`SKILL.md` § Arguments**, carrying the two rules that existed only in the
  command file — ask which PR when none arrived, rather than reaching for the
  most recent bump or the checked-out branch; and refuse an unrecognised flag
  rather than inferring what it might have meant.

## [0.22.1] — 2026-08-16

`CONTRIBUTING.md`'s release step stopped at the annotated tag and the CHANGELOG
entry, so a contributor following it exactly would not cut a GitHub Release. The
practice changed at 0.22.0; the instruction had not caught up, and an instruction
that omits a required step is the kind of claim this repo treats as false rather
than merely incomplete.

The step is now written out, along with the two things about it that are not
obvious:

- **It is presentation, not distribution.** `.claude-plugin/marketplace.json`
  declares `"source": "./"`, so `/plugin marketplace add` installs from the
  default branch and never resolves a Release. Publishing one is for readers who
  take a Release as more authoritative than a bare tag — and against the failure
  0.21.1 shipped into, where `releases/latest` advertised `v0.17.0` while the
  plugin was four versions ahead.
- **Releases start at `v0.22.0`.** The 35 tags before it are deliberately
  release-less. Recorded so the gap reads as a decision rather than an omission
  somebody later tidies up.

## [0.22.0] — 2026-08-16

### Fixed

- **A registry host that merely *starts with* `https://pypi.org` is no longer
  taken for PyPI.** `_is_pypi` tested the URL with
  `startswith("https://pypi.org")`, so `https://pypi.org.evil.com/simple` passed
  it. Found by CodeQL (`py/incomplete-url-substring-sanitization`) once code
  scanning was made a required check.

  **The damage was silence, not a bad hash.** Artifacts are fetched from the
  `SIMPLE` constant regardless of what the lockfile names, so a look-alike index
  was still compared against the real pypi.org and a substituted artifact would
  still have failed. What the prefix match cost was the *other* half of the
  report: classifying the package as PyPI-sourced kept it out of `non_pypi`, and
  `non_pypi` exists precisely so that a dependency this script cannot verify is
  named rather than dropped. Run against a lockfile carrying such an entry, the
  old code printed `RESULT: CLEAN — 1 package(s) NOT checked … fpga-simulator`
  and never mentioned the look-alike at all — it even reached OSV as though it
  were a real PyPI package. An under-audit indistinguishable from a clean one,
  which is the failure `non_pypi`'s own docstring names.

  Now `urllib.parse.urlsplit` is used and the **host is compared exactly**, with
  the scheme required to be `https`. A look-alike index falls into `non_pypi`
  and is reported as not checked, which is the honest answer.

### Decided

- **The evidence split is dropped**, closing 0.15.0's *Not done, deliberately*.
  It was held pending something that could detect a narrative turning out to be
  discriminating rather than motivating. Measuring it first is what settled it
  instead.

  Every narrative block left in `SKILL.md` totals **2,260 tokens** — that is the
  figure for moving *all* of them, including the ones designated to stay. The
  defensible set is ~1,470. The ~4k projection was taken against the 970-line
  file, and 0.15.0 had already harvested most of it: `setup-nvc`, the seven green
  release runs and `cli/cli` #14124 left for `actions.md` with the ecosystem
  split. Of the four narratives listed to move, only the 3,682-deletion
  `Cargo.lock` story survives, at 78 tokens.

  **The classification had expired in both directions**, and that is the part
  worth keeping. *Does removing this example make the rule ambiguous?* is a
  question answered by someone who already knows the rule. The mechanical test is
  **who enforces this rule now**: `discover.py` decides `BRANCH_POINT`, so
  `cli/cli` #14049 no longer discriminates a choice the model makes, and
  `ci_state.py` picks the comparison point, so `mdcat` #6's four-point table does
  not either — both were listed as staying inline. Phase 4's ruff narrative *is*
  discriminating and was never a candidate, because `gate_diff.py` takes `--tree`
  from the caller.

  The destination was also wrong: `evidence.md` is `traps.md` renamed, and
  `SKILL.md` points at `traps.md` four times, so the move was into a file the
  per-run cost tables exclude and nothing had measured.

  Against that, ~1,470 tokens buys the property `CONTRIBUTING.md` argues for
  everywhere else — a rule sitting next to the measurement that produced it
  resists being reasoned away, which is the failure mode every entry in the
  replay table shares. Priced honestly that is ~$0.09 of a ~$1.6 run — about 5%,
  since documentation is re-read from cache on every turn, not once.

### Measured

Two cold runs against the **installed** 0.16.0 plugin, `--no-execute`, each in a
fresh session so nothing was already in context:

| | `cli/cli` #14091 | `cli/cli` #14049 |
|---|---|---|
| turns / cost | 30 / $1.61 | 27 / $1.63 |
| `actions.md` | fetched | fetched |
| `report-template.md` | fetched | fetched |
| **`traps.md`** | **never** | **never** |

Three `traps.md` pointers fire in each run — the preamble, Phase 0's
branch-protection line, and Phase 6's tail — and none was followed. Both runs
reached Phase 6 (`discover.py` twice, `ci_state.py` once each), so the phases
carrying those pointers did execute.

**Soft pointers are not followed; structural handoffs are.** *"`references/traps.md`
has the reasoning"* does not load a file. *"Method: `references/actions.md` §
Phase 1"*, in a table the phase must consult to proceed, does. That is why
0.15.0's split worked, and it is the load-bearing reason this one was dropped:
`evidence.md` would have been a document no run reaches.

Both audits were sound without it. #14049 — the two-parent maintainer merge —
came back `BRANCH_POINT=ok` with the base **not** substituted and a correct
2-file, 4-`uses:`-line scope, which is the narrative that stayed inline doing
exactly what keeping it inline was for.

### Known, not yet addressed

`traps.md` is ~4,891 tokens that no run reaches. `ci_state.py` mechanised most of
its CI-state traps in 0.14.0, so what is actually unreachable is narrow: stale
`CLEAN` right after a push, taking the *latest* run for a SHA, and a bot's own
rebase not re-triggering CI. Promoting those into Phase 6 versus retiring the
file changes what a phase verifies, so it belongs in its own release behind the
replay gate rather than in this entry.

## [0.21.1] — 2026-08-16

`claude plugin eval` does not refuse at exit 0. Re-checked while answering "how
will I know when it opens up", and the answer needed the refusal's shape to be
right (#32).

Measured directly on `claude` 2.1.233, no pipe, on both the run path and `init`:

```
$ claude plugin eval dependabot-audit >out 2>err
$ echo $?
1
$ cat out          # empty
$ cat err
`plugin eval` is currently in early access
```

Two corrections, and the second inverts the argument built on the first:

- **It exits 1**, not 0.
- **The refusal is on stderr and stdout is empty.** So *"a CI step written from
  the help text goes green while running nothing"* is backwards — at exit 1 that
  step goes red, the safe direction. The real hazard is the undocumented one: a
  check that greps the subcommand's **output** sees a clean empty result.

**How the wrong reading arose**, reproduced: `claude plugin eval … | head` returns
`head`'s status, which is 0. That is `SKILL.md` Phase 5's own trap — *"`cmd | tail
&& next` gates on `tail`, so a failing suite sails through"* — landing on the
measurement that argues for measuring. Whether the code was 0 then and is 1 now,
or was always 1 with the pipe hiding it, is not separable after the fact; the
claim is false today either way.

Corrected in `README.md`, `CONTRIBUTING.md` and `tests/test_skill_prose.py`'s
module docstring. Nothing else in #32 changes — the ten cases, the `live.yml`
placement and the "not an oracle for a new rule" boundary all stand, and the
suite is still blocked.

## [0.21.0] — 2026-08-16

`ATTRIBUTABLE` is the only one of Phase 6's three labels that produces a **Hold**,
and it said the least about its own evidence (#41). `PRE-EXISTING` ships with a
caveat and `underivable` gets a paragraph in `SKILL.md`; attribution was a bare
assertion.

### The replay

`fpga-board-sim` #332, `actions/checkout` 7.0.0 → 7.0.1. What 0.20.0 printed:

```
RED  Board-data drift  FAILURE  [CheckRun]
     ATTRIBUTABLE — green at 3a5b0b4ed (pr-<N>^)
```

Every cell true. The causal reading it invites is false. That job re-syncs
generated board sources from **other people's repositories** through the API and
requires a zero diff; the cause was an upstream ref moving, fixed in that repo's
own #335 and #336. `actions/checkout` 7.0.1 is "skip running unsafe pr check if
input is default", "trim only ascii whitespace for branch" and "escape values
passed to `--unset`" — none of which changes what `litex-boards` serves.

**The comparison could not have settled it.** `pr-332^` is from
2026-07-23T20:07:40Z, the head from 2026-07-27T13:09:25Z: **3d 17h**, on a check
whose inputs live upstream. That is the asymmetry, and it is the whole finding:

| Label | Survives a wide interval? |
|---|---|
| `pre-existing` | **yes.** If the check was already red the bump is exonerated, whatever else moved |
| `attributable` | **no.** Green-then-red across 3d 17h is equally consistent with the bump, an upstream change, a runner image roll, or a flake |

The two are not equally strong evidence and were presented as though they were.

**No Hold fired only because `Board-data drift` is not required.** Phase 7's row
reads "a red **required** check labelled attributable → Hold", so had the repo
marked it so, this would have Held a security backport released across six majors
inside 34 minutes, on an upstream board-data change. The guard was the audited
repo's branch-protection configuration, not anything in the procedure.

### Added

- **The interval travels with the row.** `ATTRIBUTABLE — green at 3a5b0b4ed
  (pr-<N>^), 3d 17h earlier`, live on #332. Minutes apart on a one-commit bot PR
  is a strong claim; most of a week is not, and the reader cannot discount what
  they are not shown.

- **A hedge on the attributable row**, as the other two labels carry: *green-then-
  red across that interval is CONSISTENT WITH the bump, not proof of it. Read the
  failing step's log at both commits before this row carries a Hold — especially
  where the check has inputs outside this repo.* The rule was already in
  `SKILL.md`, sitting under the *pre-existing* discussion where the reader has
  been told what to conclude; nothing on the attributable path prompted it.

- **`interval underivable`** rather than silence when a timestamp cannot be read.
  A missing interval must not be indistinguishable from a tight one — that is the
  original complaint reproduced inside the fix.

### Changed

- **Phase 7's Hold row keeps the verdict and drops the causal claim.** A red
  required check blocks the merge either way; what needed qualifying was the
  report saying the bump *caused* it.

- **`_gh_soft`**, for reads that qualify a row rather than establish one. The
  interval is a hedge on a claim, so a failed read weakens the row and must never
  turn Phase 6 into an exit 2. Two calls, and only when a red row exists to
  qualify.

### Tests

`TestAnAttributableRowSaysWhatItRestsOn` (5) and
`TestTheAttributableLabelIsHedgedLikeTheOthers` (3). Mutation-checked: hedging
the pre-existing row identically, making a failed date read fatal, printing
nothing for an underivable interval, and the 0.20.0 prose.

## [0.20.0] — 2026-08-16

Phase 2's prose and Phase 7's table disagreed about the case Phase 2 was written
for (#42). Phase 2: *"What outranks the hold is what this phase reads for next: a
`Security` entry or a destructive-fix bug in the gap."* Phase 7's security row
was gated on `and the gap is outside the cooldown`, so on a gap **inside** the
window it could not match, and the fall-through landed on *"Merge as-is. Do not
offer a follow-up"* — the opposite instruction.

### The replay

`fpga-board-sim` #355 and #359, both `rumdl`, three days apart. Publish times
from PyPI, PR open times from the API:

| | #355 | #359 |
|---|---|---|
| proposed | 0.2.43 → **0.2.47** | 0.2.49 → **0.2.52** |
| opened | 2026-08-03T13:11:49Z | 2026-08-10T13:11:23Z |
| the evidence in the gap | 0.2.49's `Security` section, published 16h54m before the PR opened | 0.2.53's `md084` / `md038` destructive fixes, 7h13m before |
| cooldown | **inside** | **inside** |
| OSV / GHSA / CVE | none — `audit.py` clean across 37 packages | none |
| does this repo exercise it | **no** — `[tool.rumdl]` inline, `extends` count 0 | **yes** — `entry: uv run rumdl check --fix` |
| 0.19.0's verdict | merge, do **not** follow up | merge, do **not** follow up |
| 0.20.0's verdict | merge, then follow up on the merits | merge, then follow up **at once** |
| what the maintainer did | — | merged, followed up four minutes later |

Three defects in those rows, not one. **Destructive-fix bugs had no row at all**,
though Phase 2 ranks them equal to `Security` entries — the only evidence class
this procedure finds that no security feed carries. And **the recommendation
turned on when you ran the audit**: replayed today, 0.2.49 is outside the window,
the old row 3 matches, and identical evidence produces the opposite advice.
Phase 7's stated reason for having a table at all is that leaving the function
implicit is how two audits with the same evidence reach different
recommendations.

### Changed

- **Three rows replace one, and none of them reads the clock.** The cooldown
  decides Hold-versus-follow-up; it never decides whether to look. The wait
  exempts Dependabot's *security updates* — the advisory-driven kind — not a
  version update whose changelog happens to carry a privately disclosed fix.

- **"Exercises the affected path" moved from the prose into the row**, where a
  verdict rule reads it. It was doing real work in both measured cases and no
  verdict consumed it.

- **Exposure sets the urgency of the follow-up, not the verdict.** The issue
  proposed `Hold if the repo exercises the affected path`; replaying #359 — the
  only exposed case measured — says otherwise. The gap is *newer* than what the
  PR proposes, so the bump moves toward the fix and never away: holding #359
  leaves the repo on 0.2.49, carrying **both** destructive bugs, rather than
  0.2.52 carrying neither more of them. Its maintainer merged and followed up
  four minutes later. Hold is kept for the one configuration where merging is
  what increases exposure — the bump moving *into* the bug, adopted version
  affected where the current pin is not.

- **Phase 2 asks the exposure question for `Security` entries too**, not only for
  destructive fixes. Same `grep`, and Phase 7 now takes a verdict from it.

- **The report template's Security row** carries the exposure answer and the
  config line that settles it.

### Tests

`TestSecurityEvidenceOutranksTheCooldown`, three guards, asserted on the parsed
verdict table rather than on the phase text. Mutation-checked against the 0.19.0
table: all three fire.

## [0.19.0] — 2026-08-16

Phase 1's scope gate fired on a bump that never left the manifest and the
lockfile (#43). Same family as #19 and the same shape — the gate stopping the
audit for a reason that is not true, in language that reads exactly like a bump
reaching into source. #19 was a rewritten base; this is a **human commit on the
bot's own branch**.

### The replay

`fpga-board-sim` #334, `ruff` 0.15.22 → 0.16.0. Three commits above the base, and
Phase 0 already printed `HUMAN` against two of them:

| | Files gated on |
|---|---|
| 0.18.0 — `git diff $BASE_SHA..pr-334` | **8**: 6 docs, `pyproject.toml`, `uv.lock` → gate fires → Hold |
| 0.19.0 — the bot's own commits | **2**: `pyproject.toml`, `uv.lock` → gate does not fire |
| reported separately — the human commits | the 6 docs, as their own finding |

The six files are `8a5f2e130`, *"style: reformat docs for ruff 0.16's markdown
code-fence formatting"* — a maintainer landing the reformat the bump requires, on
the bot's branch, so a required check passes again. Merging it is correct.

**The signal was already derived and then thrown away.** Phase 0 reads the
authorship of every commit above the base; Phase 1 consumed none of it and gated
on the union. That is this file's forward-reference defect inverted — an output
derived early and dropped.

**It cost more than the verdict.** The gate stops the audit *before Phase 4*, and
Phase 4 was the phase that would have measured this bump: ruff 0.16.0 "can now
format Python code blocks in Markdown files and will do this by default" is this
plugin's founding Phase 4 observation occurring for real. Phase 4 measures on the
merge base precisely because a PR carrying the fixup reports no difference on its
own tree. The base worktree was built, the measurement was available, and the
gate stopped one phase short of it. Of the five PRs in that batch it is the only
one where Phase 4 had something to find, and the only one where it did not run.

**A no-op wherever the old form worked.** Replayed against #359, #355 and #332 —
ordinary one-commit bot PRs — the bot's-commits gate returns exactly the files
the merge-base diff returned, and `$HUMAN_COMMITS` is correctly unset.

### Added

- **`$BOT_COMMITS` and `$HUMAN_COMMITS`**, Phase 0 outputs. Full 40-character
  SHAs; the report still abbreviates to nine for reading.

- **A merge commit is in the human half**, not dropped. The branch-point scan
  drops two-parent commits deliberately — `cli/cli` #14049 — and reusing that
  filter here would be the obvious move and wrong: `git show` on a clean merge
  prints nothing, and on an **evil** merge prints what the merge itself changed.

### Changed

- **An empty gate list is never emitted.** `for c in $BOT_COMMITS` over an empty
  string iterates zero times, so the gate would pass *trivially* — clean rather
  than erroring, on the one phase whose whole job is to refuse. Underivable is
  emitted commented-out, and Phase 1 falls back to the whole-diff gate saying so.

### Tests

`TestTheScopeDiffIsSplitByAuthorship` (5) and
`TestTheScopeGateIsAboutTheBumpNotTheBranch` (3). Mutation-checked: emitting
unconditionally, reusing `parents == 1` for the split, keeping the `[:9]`
truncation, and the 0.18.0 Phase 1 prose — each caught by 2–3 cases.

## [0.18.0] — 2026-08-16

Phase 0 read the repo's own gate list out of the **working tree** (#44). Every
other Phase 0 output is pinned to the PR, and the lockfile reads in
`uv-lock.md` do it properly — `git show "pr-<N>:uv.lock"`. The gate read was the
one that did not.

### The replay

`fpga-board-sim` #359, merged. `ci.yml` read three ways:

| Read from | Gates |
|---|---|
| the checkout — `main` at `bddcc47` | 6, including `uv run actionlint` |
| `git show "pr-359:.github/workflows/ci.yml"` | **5** — no `actionlint` |
| the PR's merge base, `fff3eaf12` | 5 |

`actionlint` arrived in that repo's #362, three PRs *after* the one under audit.
Run in the PR's worktree it exits **2** — `Failed to spawn: actionlint` — which
reads downstream as a Phase 5 gate failure on a gate the PR never had. Exit 2 is
the status this procedure is most careful about everywhere else: "could not run",
never "ran and found something". Here the procedure manufactured one.

**Not only a replay problem.** Auditing merged PRs is supported and makes the
divergence certain — the checkout is ahead of every merged PR by construction,
and every replay CONTRIBUTING's gate asks for is one. The same gap opens on an
**open** PR whenever another branch is checked out, or the default branch has
moved since the bot branched.

### Changed

- **Phase 0 reads the gates, and the bot config, at a ref.** The bot config went
  with them for the same reason: whether a currency gap is lag or a deliberate
  hold is decided by the config in force on the PR, not by the copy in whatever
  is checked out.

- **Each phase's gate list comes from the tree that phase runs it in.** Phase 5
  reproduces in `$SCRATCH/pr-<N>`, Phase 4 measures in `$SCRATCH/base-<N>`, and
  one list served both. On #359 the two lists agree, which is the honest thing to
  report and not a reason to read only one.

- **A gate on only one side of the bump is now a finding.** Quiet in both
  directions: a gate since *removed* runs against a tree that never had it, and a
  gate the PR *adds* never runs at all. The second is the one that matters — an
  actions or tooling bump can legitimately add its own.

- **An actions bump creates no worktrees.** `actions.md` reads the diff with
  `git show` throughout, Phase 4 reads release notes, and Phase 5's substitute is
  `gh run list`, so Phase 0 was adding and Phase 7 removing two worktrees that no
  phase consumed. The fetch stays: `git show` needs the ref.

### Tests

`TestTheRepoConfigIsReadAtARef`, three guards. Mutation-checked against the
0.17.0 prose: the positive guard found no `git show` of a gate list in Phase 0 at
all, and the per-line negative guard fired on `cat .github/dependabot.yml`.

## [0.17.0] — 2026-08-15

`references/traps.md` is retired (#35). It was never fetched — measured, not
suspected — and by the time that was measured, almost nothing in it was still
load-bearing.

### The audit that decided it

Every trap in the file, checked against everything else that ships:

| Section | Where its content already lived |
|---|---|
| Installing is executing | `SKILL.md`'s execution preamble and `SECURITY.md`; the npm/Cargo/Go rows address a human with an out-of-scope repo, not a run |
| Currency and changelogs | `SKILL.md` Phase 2, in full; the `cli/cli` #13996 measurement in a test docstring |
| Behavior change | allow-list vs disable-list, hook-scope ≠ CI-scope and formatter-vs-linter in `uv-lock.md`, reachable through Phase 4's handoff |
| Lockfile shape | `audit.py` — `(name, version)` keying, artifact-moved-at-unchanged-version, forked packages |
| Registry and pinning | `audit.py` for PEP 440 epochs and provenance; `actions.md` for tag dereferencing and the two-way `compare` |
| CI state | `ci_state.py`, except three |
| Verification hygiene | `SKILL.md` Phase 5 and `uv-lock.md` |

**The file was a fossil of the pre-script era.** 0.14.0's `ci_state.py`, 0.16.0's
`discover.py`, `audit.py`'s accumulated guards and 0.15.0's ecosystem split each
absorbed a section, and nobody went back to see what was left. Exactly one rule
was unique to it and unmechanised — *"nor can you diff the two versions'
output"* — and it warns against an approach `gate_diff.py` makes impossible.

### Added

- **Three CI-state traps promoted into `SKILL.md` Phase 6**, the only run-relevant
  content at stake. Each is about whether an answer is *current* rather than how
  to read it, which is why no script covers them: a merge state reading `CLEAN`
  on stale checks, taking the **latest** run for a SHA where `cancelled` is not
  `failure`, and a bot's own rebase not re-triggering CI — so a green may belong
  to the commit before the rebase.

- **The founding Phase 4 measurement is inline** rather than pointed at: ruff
  0.15.22 → 0.16.0, identical exit 0, **33 more files** formatted. With the reason
  diffing the two versions' *output* does not rescue it.

- **Phase 0 states both endpoint failures instead of deferring them** — the bare
  `404` needing `admin`, and `rules/branches/<b>` reporting rulesets only.

### Changed

- **The cross-ecosystem execution table moved to `SECURITY.md`**, which already
  had that audience and that section. It is a warning for a human arriving with
  an out-of-scope repository, not a rule on any run's path.
- **The four-state branch-protection table moved to `CONTRIBUTING.md`**, beside
  the ruleset-vs-classic mirror measured in 0.16.2.
- **Five soft pointers removed** — four in `SKILL.md`, one in `uv-lock.md`.

### Measured

**This costs tokens; it does not save them**, and saying otherwise would invert
the finding:

| | 0.16.2 | 0.17.0 |
|---|---|---|
| `SKILL.md` | ~11,660 tok | **~12,104** |
| a `uv.lock` run | ~16,743 | **~17,191** |
| an actions run | ~16,000 | **~16,444** |

A retired file that was never loaded frees nothing at run time. What changes is
that three traps which *could not fire* now always do, at +448 tokens, and 4,891
tokens of prose stop being maintained, tested and shipped for no reader.

**No rule was lost, verified mechanically rather than asserted.** All 40
rule-bearing spans extracted from `traps.md` before the change were located in
the shipped corpus after it — `SKILL.md`, the two ecosystem references,
`SECURITY.md`, `CONTRIBUTING.md`, `README.md`, or a script that enforces them.

### Tests

201, unchanged. The prose suite needed no new guard: `TestEverythingTheProseNamesExists`
already fails on a named path that does not exist, which is what would catch a
missed pointer.

## [0.16.2] — 2026-08-15

The repository went public. Four statements that were accurate about a private
free-org repo stopped being accurate the moment it flipped, and one question the
plugin has argued about for six releases became measurable for the first time.

### Changed

- **CI is the enforcing gate; the hooks are the fast local pre-check.** A ruleset
  on `main` requires `Lint & type-check` and all four `Test (Python 3.x)` legs.
  The README said the reverse, correctly — rulesets and branch protection are
  unavailable on a private free-org repo (`403 Upgrade to GitHub Pro or make this
  repository public`), so nothing could be marked required and the hooks carried
  the whole load.

- **`SECURITY.md` points at GitHub private vulnerability reporting**, now enabled.
  It previously said an issue *was* a private report, which was true while only
  org members could see the repo and became false on the flip.

- **The install paragraph no longer asks for credentials**, verified rather than
  assumed with a credential-free anonymous clone — `GIT_TERMINAL_PROMPT=0`, no
  credential helper, global and system git config discarded. Exit 0.

### Measured

**A required check that never reports blocks the merge and is invisible to the
auditor — both, at the same time.** Measured on PR #37 by requiring a context
(`Test (Python 3.99)`) that can never report:

| | Baseline | With the unsatisfiable requirement |
|---|---|---|
| contexts in the rollup | 5 | **5** — the missing one produces no row |
| every listed `isRequired` | true | true |
| `statusCheckRollup.state` | SUCCESS | **SUCCESS** |
| `mergeable` | MERGEABLE | MERGEABLE |
| `mergeStateStatus` | CLEAN | **BLOCKED** |

The repository's view is loud; the auditor's view is silent. A procedure reading
`isRequired` and the rollup sees five of five required checks green and reports
all-clear on a PR GitHub will refuse. That is exactly why Phase 6 reads
`mergeStateStatus` alongside the rollup, and it is the first time the claim has
been tested on a repository where the right answer was known in advance rather
than inferred from someone else's PR.

The genuinely silent variant is the inverse and nothing here catches it: rename a
job *and* update the ruleset but miss a leg, and that leg still runs, still
reports, is no longer required, and nothing says so. Recorded in
`CONTRIBUTING.md` as a hand-check.

- **`references/traps.md` gains the mirror of its own endpoint case.** It already
  recorded classic protection making `rules/branches/<b>` return `[]` on `mdcat`.
  Measured here at `admin`, ruleset active, no classic protection:
  `rules/branches/main` reports the three rules, and `branches/main/protection`
  returns `404 Branch not protected` about a branch requiring five checks. That
  404 is the *distinguishable* one, not the bare `404 Not Found` that means you
  lack `admin`, so permissions do not explain it. Neither endpoint answers "what
  gates this branch"; each answers for its own mechanism and returns a confident
  nothing about the other.

### Note on the version

A **patch**, by this file's own rule. Nothing changed about what a phase verifies
or what the report asserts — the procedure is untouched. Going public is not a
procedural event, which is the same reasoning recorded on #17 for why the flip
itself earns no bump.

## [0.16.1] — 2026-08-15

### Fixed

- **Every description now names the covered ecosystems.** `plugin.json`,
  `marketplace.json`, `SKILL.md`'s frontmatter and the command's all promised to
  *"audit an automated dependency-bump PR"* and named no ecosystem, while the
  plugin verifies exactly two. `README.md` has always been scrupulous about this
  — a table naming both, then a section on why npm, Cargo and Go are out of scope
  rather than unimplemented — but the descriptions are what a marketplace listing
  shows, so the first place a user learned otherwise was `audit.py` exiting 2 on
  their lockfile.

  The added clause is *"verifies uv.lock and GitHub Actions end to end; any other
  ecosystem gets the ecosystem-independent phases and a stated boundary"*. The
  second half is deliberate: an out-of-scope PR is meant to load the skill and
  receive Phase 0's classification, Phase 6's CI state and a named boundary. A
  refusal with reasons is the product. So the trigger list in `SKILL.md`'s
  frontmatter is left broad rather than narrowed to the two ecosystems — stating
  coverage should not suppress the match.

  A patch by this file's own rule: nothing changed about what a phase verifies,
  only about whether an existing claim was true.

  Considered and rejected: **renaming the repo.** The name is not where the
  over-promise lives. It under-claims on the bot axis if anything — Renovate is
  covered too — and encoding coverage in the identifier puts the most volatile
  fact in the least changeable place, given `CONTRIBUTING.md`'s ecosystem rule is
  conditional on having a repository to test against rather than a permanent
  closure. Domain in the name, coverage in the description, evidence in the
  README.

## [0.16.0] — 2026-08-15

Phase 0 was the last large block of prose asking a reader to hold a three-state
discipline in their head, and both defects that have ever shipped in it were in
**one output**: `$BASE_SHA`. A rewritten base sent `git merge-base` nineteen
months too far and presented a two-file bump as fourteen files and 3,682
deletions; a merged PR collapsed the base onto the head, so Phase 1's diff came
back empty, Phase 4 measured the PR against itself, and Phase 6 cross-checked the
head against itself. Neither raises.

### Added

- **`scripts/discover.py`.** Derives every Phase 0 output and tags each
  **derived / absent / underivable**, proves whether the merge base is the branch
  point rather than assuming it, and decides whether Phases 4 and 5 are
  authorised.

  **Read-only** — no fetch, no worktree, no local `git` at all. The merge base
  comes from GitHub's `compare` endpoint, which is right whether or not the PR
  has landed, so no phase runs a local merge base any more. The two things Phase
  0 changes in the user's repository stay visible in `SKILL.md`, where a plugin
  whose contract is "reports, never merges" should keep them.

- **`--shell`, so the outputs are sourced rather than transcribed.** Four of them
  are 40-character SHAs and a wrong one is not detectable downstream: a truncated
  `$HEAD_SHA` matches no CI run and reads exactly like *CI never ran*. An
  **underivable output is emitted commented-out** so the variable stays unset —
  a later phase then fails loudly on an empty value instead of quietly on a
  plausible one, which is the distinction the whole phase exists to preserve.

### Fixed

Two defects in the new script, both found by replaying rather than reasoning,
and the second created by the fix for the first:

- **The corroboration scan fired on every human PR.** "A non-bot commit above the
  base" is the signal that a bot PR has been tampered with — and on a *human* PR
  it is the definition of the PR. Replaying this plugin's own #26: five human
  commits, no force-push, reported `SUSPECT` on a branch nobody had touched.
  Applied to human PRs it manufactures a finding on every one, which is the
  fastest way to train a reader to skip the row that matters.

- **Suppressing it left the explanation false.** The `ok` verdict then fell into
  a branch reading *"every commit above the base is the bot's"* — on a PR with no
  bot commits at all. A correct verdict carried by a false sentence is the same
  family as a red check reported without its attribution: every cell true except
  the one doing the work.

### Changed

- **Phase 0 lost the prose the script now enforces**, 305 → 238 lines. Three of
  the four cuts were material that had already stopped being true:

  | Cut | Why it was stale |
  |---|---|
  | the `git merge-base` collapse worked example | no phase runs a local merge base any more |
  | `gh pr view --json files` as a cross-check | `files` stopped being fetched in 0.12.0 |
  | branch protection, ~33 lines | the required checks moved to Phase 6 in 0.14.0; `traps.md` still carries the four states those endpoints return |

- **Two Phase 0 guards re-pointed at `reachable(0)`** and tightened. One asserted
  on `merge_base_commit|baseRefOid`, which kept passing when the compare call was
  removed — because `baseRefOid` survived as a *display label* in the script's
  own output. The label was also simply wrong: the script reads REST `base.sha`,
  not the GraphQL field. Renamed, and the guard now asserts on the field alone.

### Measured

| | v0.11.0 | v0.15.0 | 0.16.0 |
|---|---|---|---|
| a `uv.lock` run | ~18,600 tok | ~17,500 | **~16,700** |
| an actions run | ~18,600 tok | ~17,500 | **~16,000** |
| `SKILL.md` alone | ~13,100 tok | ~12,500 | **~11,700** |

−10% and −14% against where this round started, which is less than the file
shrank: `SKILL.md` went 970 → 828 lines while *gaining* the verdict table, the
confidence rule, the truncation guidance and two script handoffs. The
documentation got smaller and said more.

### Note on the mutation harness

Three mutation runs in this release reported "not caught" against a defect the
tests do catch. The cause was stale `__pycache__` — the mutated module was
edited, and the test imported the previously compiled one. A verification method
that silently checks the wrong artifact is the same failure the suite exists to
find, one level up. Clear `__pycache__` between mutations, or run with `-B`.

### Tests

182 → 201.

## [0.15.0] — 2026-08-15

Every run paid for both ecosystems. A `uv.lock` bump loaded the whole GitHub
Actions recipe and an actions bump loaded the whole PyPI one, and roughly a third
of the documentation a run carried was guaranteed irrelevant before it started.

**No rule was removed. Only its location changed.** Verified mechanically rather
than asserted: extracting every non-comment command line from `SKILL.md` and
`ecosystems.md` at v0.14.0 and from all four documents now gives **0 commands
gained and 0 genuinely lost** — the two the diff flags are the same `uv sync`
pair, which `ecosystems.md` and `SKILL.md` each carried with different trailing
comments.

### Changed

- **`references/ecosystems.md` is retired, split into `references/uv-lock.md`
  and `references/actions.md`**, each sectioned by phase. `SKILL.md`'s Phases 1
  through 5 now carry the phase's *question* and its gate, and hand off to the
  section for the ecosystem in front of them.

  Sectioning by phase is a constraint, not tidiness. The prose suite attributes a
  command to the phase whose heading it sits under, and that attribution is the
  check which has caught three shipped forward-reference defects. A section
  retitled out of that shape takes its guard with it.

- **What stays in `SKILL.md` is anything that must fire without a reference being
  fetched**: the read-only contract, the execution warning, Phase 1's gate, the
  Phase 0 outputs table and the three-state rule, and Phase 7's verdict
  derivation. A rule in `SKILL.md` is *guaranteed* loaded; a rule in a reference
  loads only if the pointer is followed. That is acceptable for a recipe and not
  for a gate.

- **The cross-ecosystem "installing is executing" table moved to `traps.md`**,
  where it belongs: it is a warning for a reader who arrived with an out-of-scope
  repository, not a rule on this plugin's own path.

### Added

- **A guard that every handoff lands.** Two halves, because they fail
  independently: each split phase must name both ecosystem references, and each
  named reference must actually have the `## Phase N` section it is pointed at.

  This is the risk the split creates and the reason it is worth gating. Moving a
  method converts it from *text the model already has* into *text the model must
  go and fetch*, and a pointer into a section that does not exist leaves a
  question, a promise, and nothing to answer it with — where the likeliest
  recovery is improvising a method, which is exactly what the ecosystem boundary
  exists to prevent.

- **`material(n)` beside `reachable(n)` in the prose suite.** Guards about what a
  phase *says* read the first; guards about what it *calls* read the second.
  Keeping them apart is what stops a negative assertion firing on a paragraph
  that warns against the very thing it forbids — which is how the first version
  of `reachable` failed the `/protection` guard on the prose explaining why never
  to call it.

### Measured

Per-run documentation cost, `SKILL.md` + one ecosystem + the report template:

| | v0.14.0 | 0.15.0 |
|---|---|---|
| a `uv.lock` bump | ~20,700 tok | **~17,500 tok** (−15%) |
| an actions bump | ~20,700 tok | **~16,800 tok** (−19%) |

Less than the ~25% projected, and the reason is worth recording rather than
rounding away: the two largest blocks left in `SKILL.md` are Phase 0 (284 lines)
and Phase 6 (179), both **ecosystem-independent**, so an ecosystem split cannot
reach either. The remaining saving is in relocating motivating narrative and in
mechanising Phase 0 — both still ahead, and both carrying more risk than this one
did.

### Not done, deliberately

The **evidence split** — moving motivating case narratives out of `SKILL.md` —
is held. The ecosystem split extends a pattern with a track record: the plugin
has depended on the model following pointers into `ecosystems.md` for many
releases. Moving *justification* away from *rules* is a different bet, and a
narrative that turns out to be discriminating rather than merely motivating goes
missing silently. With `claude plugin eval` still unavailable (#32) there is
nothing that would detect it.

### Tests

179 → 182.

## [0.14.0] — 2026-08-15

Phase 6 was 188 lines of prose carrying **three of the seven** defects that have
shipped in `SKILL.md`, and all three were the same mistake: a real endpoint asked
the wrong question, answering in a well-formed way. A hand-run query cannot be
regression-tested. This file's own rule — *"a trap a script refuses cannot be
skipped, one in prose is silently skipped"* — has been applied to forked-package
disclosure since 0.9.0 and nowhere else.

### Added

- **`scripts/ci_state.py`**, and Phase 6 now invokes it. It pages the rollup to
  exhaustion, reads `isRequired` / `mergeStateStatus` / `reviewDecision`, merges
  the check-run and status lists at the comparison commit — they are separate,
  and reading one answers correctly about half the possible reds — and labels
  every red context **attributable | pre-existing | underivable**.

  It stops short of a verdict deliberately. That mapping is Phase 7's table, and
  putting it in two places is how the two drift.

  Exit codes match the other scripts: `0` clean, `1` found something, `2` could
  not run, with the `cli()` backstop so an unhandled exception cannot exit 1 and
  read as a red required check.

- **23 → 24 cases in `tests/test_ci_state.py`**, every one mutation-checked
  against a broken implementation. The first round caught 8 of 9 mutations; the
  miss is recorded below because it is more interesting than the hits.

### Fixed

- **The script collapsed three states into two on its own first live run.** With
  zero required contexts it read `blocked` as a boolean, which is False both when
  the merge state is genuinely clear *and* when it was never established. So it
  printed these four lines apart, on this plugin's own #26:

      !! mergeStateStatus is UNKNOWN ... *not established*, not 'nothing blocks'
      -- zero required contexts, and nothing blocks: this repo enforces nothing

  The second asserts exactly what the first says was never established — the
  collapse the whole discipline exists to prevent, reproduced inside the script
  written to enforce it. "This repo enforces nothing" is a strong claim about a
  repository, and it needs the merge state to have been *read*, not merely to be
  un-blocking.

  Found by replaying, not by reasoning. The unit suite was green.

### Changed

- **`tests/test_skill_prose.py` follows a phase into its script.** Six guards
  asserted on `self.shell[6]`; moving the query out would have left every one of
  them green against an empty string. `reachable(n)` now returns the phase's
  shell **plus the code of every script it names**, so the property survives
  relocation while staying the same property.

  Two corrections to that, both caught by mutation-checking rather than review:

  1. The first version concatenated the phase *body* and immediately failed the
     `/protection` guard — on Phase 0's paragraph explaining why never to call
     that endpoint. A negative assertion over prose cannot tell a warning from an
     instruction, so it fires on the document that gets it right. Executable
     material only.
  2. Scripts contribute their **code**, never docstrings or comments.
     `ci_state.py`'s module docstring names `isRequired`, `totalCount` and
     `check-runs` while explaining them, so deleting all three from the actual
     query left every guard green. A rule must not be satisfiable by a comment
     claiming it.

- **The parent-attribution guard asserts what Phase 6 *hands* the comparison**,
  not that `pr-<N>^` appears somewhere reachable — `ci_state.py` spells it in the
  basis text it prints, so a phase that derived the parent wrongly and described
  it correctly passed the looser form. It now also refuses `--parent "$BASE_SHA"`,
  which is defect #25 exactly.

### Verified

Replayed against both PRs the method comes from, since CONTRIBUTING records that
one cannot reach what the other does:

    BIRSAx2/mdcat #6          rollup FAILURE, mergeStateStatus DIRTY
      test (ubuntu-latest)    FAILURE
        -> PRE-EXISTING — red at b1b0dd4c1 (pr-<N>^) too
      exit 1

    dependabot-audit #26      rollup SUCCESS, mergeStateStatus UNKNOWN
      5 of 5 contexts, 0 required
        -> UNDERIVABLE, not "nothing enforced"
      exit 0

The first is the false-Hold case the section exists for, answered correctly. The
second is what surfaced the three-state defect above.

`SKILL.md` is 1083 lines — Phase 6 fell 188 → 179, less than the mechanism
removed, because what stays is the *reading* guidance the script cannot carry.
The restructure that shortens the file is separate and still ahead.

## [0.13.0] — 2026-08-15

Every phase was rigorous about establishing evidence, and then the step that
turns evidence into a recommendation was left entirely implicit. Two audits with
identical findings could reach different verdicts and neither report would show
where they diverged.

### Added

- **Phase 7 derives the verdict from a table rather than from judgment.** The
  three verdicts had one-line definitions — "Hold — a discrepancy, a regression,
  or a behavior change that breaks a gate" — which do not decide the cases the
  procedure works hardest to establish:

  | Case the old wording did not cover | What it now produces |
  |---|---|
  | a red required check labelled **pre-existing** | not a Hold *on this bump*; a separate finding, and the PR is unmergeable until someone fixes it |
  | Phase 4: base differs, PR agrees — real and absorbed | **Merge as-is**, naming what the PR absorbed |
  | `mergeStateStatus: BLOCKED` with everything green | **Merge as-is** on the bump's merits; name what blocks |
  | a gap **inside** the cooldown window | **Merge as-is**, and explicitly *no* follow-up |
  | an actions tag rolled **behind** | **Hold**, close the bot's PR, replace by hand |

  The pre-existing row is the one that mattered most. Phase 6 has said since
  0.10.0 that such a check "must not produce a Hold on this bump", and nothing
  downstream consumed the label — so the rule existed in the phase that derives
  it and not in the phase that acts on it.

  Replayed against `BIRSAx2/mdcat` #6, the PR the rule comes from:

      head   65bfd8e  failure test (ubuntu-latest)  success lint  success test (windows-latest)
      parent b1b0dd4  failure test (ubuntu-latest)  success lint  success test (windows-latest)

  Red at both points, so **pre-existing**, so not a Hold on the bump — while the
  report still has to say the PR cannot merge. Two things to carry at once, which
  the report template now spells out, because reporting only the first reads as
  "merge this" on a PR that will not merge and reporting only the second blames
  the bump.

- **A precedence order for when phases disagree.** Phase 1's gate, then changelog
  `Security`, then OSV/GHSA, then Phase 4's measurement, then Phase 5, then Phase
  6. Disagreement is the designed case rather than a problem: a privately
  disclosed fix ships with no CVE, so *clean scanner, dirty changelog* is the
  expected reading and the reason Phase 2 reads changelogs at all. That was
  stated in one place about one pair and never generalised.

- **Confidence is now a function of what could not be derived.**
  `report-template.md` had asked for `high | medium | low` since the beginning and
  nothing anywhere defined it — the report's most visible field was its least
  falsifiable. It now reads off the three-state discipline the rows already
  carry: **high** when every verdict-bearing input was derived and the executing
  phases ran, **medium** when something underivable sits outside the verdict's
  path or `--no-execute` left a Phase 4-shaped question open, **low** when an
  input that would *change* the verdict could not be established — and then it
  has to name which.

  "Verdict-bearing" rather than "present in the table" is load-bearing: an
  underivable row no verdict rule reads must not lower confidence, or the field
  becomes noise and the reader learns to discount it.

### Tests

149 → 154. Five guards, mutation-checked against the pre-change prose: that the
precedence is stated, that a pre-existing red does not carry the verdict, that
the cooldown distinction reaches the verdict table, that confidence is defined in
terms of underivable inputs, and that the report template carries the same rule
rather than letting it drift from `SKILL.md`.

## [0.12.0] — 2026-08-15

A review pass over the whole plugin rather than a round of replays, so the
findings are structural: two of them are places where a rule was written into a
phase that the paths most needing it never reach, and one is a claim the preamble
made that the mechanism underneath it cannot support.

This release **adds** to `SKILL.md` (970 → 1053 lines). That is the wrong
direction and is deliberate for now: correctness first, relocation second. The
restructure that halves it is scheduled and gated on the eval suite existing, so
that "did a rule stop being followed when it moved" is a measurement rather than
a hope.

### Fixed

- **The cleanup ran only on the path that needed it least.** Phase 0 registers
  two worktrees and a `pr-<N>` branch in the **user's** repo, and the block that
  removed them lived in Phase 5. `--no-execute` skips Phase 5, and Phase 1's gate
  stops before it — so an audit that correctly refused to run an unexpected diff
  left litter behind, one set per PR audited, while an audit that ran to
  completion cleaned up after itself. Exactly backwards.

  The prose already said so, two lines above the block that never ran: *"The
  branch outlives an audit that stopped before Phase 5, too."* It was recorded and
  not acted on.

  Cleanup now lives in Phase 7, which is the only phase every audit reaches — a
  Phase 1 stop still writes a report, because stopping there "is not a failed
  audit… it reached a verdict early".

- **`contexts(first:100)` was read as the answer rather than as a page.** A repo
  reporting more than a hundred contexts returns the first hundred and says
  nothing about the rest, so a required check at position 101 is absent from the
  list — indistinguishable from one that passed. That is the same failure as the
  hand-written required-list join that `isRequired` was introduced to replace,
  reproduced one level up.

  The query now selects `totalCount` and `pageInfo`, and the prose gives an
  unpaged `totalCount > 100` Phase 0's third state: **underivable**, not
  complete. Verified live against `cli/cli` #14148 — `totalCount=25`,
  `hasNextPage=false`, 25 returned, 3 required — which confirms the fields exist
  and are accepted, on a PR small enough that nothing was being truncated.

- **`gate_diff.py` invented a file path and dropped a real one.** `git status
  --porcelain -z` emits a staged rename as *two* NUL-delimited fields,
  `R  <new>\0<orig>\0`, and only the first carries the `XY ` status prefix.
  Slicing three characters off every field turned `tracked.txt` into `cked.txt`:

      field='R  renamed.txt'  -> line[3:]='renamed.txt'
      field='tracked.txt'     -> line[3:]='cked.txt'

  So a run reported `cked.txt` as deleted — a path that never existed — while the
  real deletion of the source went unreported. Both halves fail in the reporting
  direction this repo cares about: a change invented, and a change dropped.

  The old comment claimed "a rename shows as delete + add", which is true of the
  **unstaged** case only (` D a` + `?? b`, two entries). Git detects renames in
  the index, and `restore()`'s own docstring already names `pre-commit` as a gate
  that stages directly. Measured against git 2.55.0; both shapes are now in the
  docstring.

### Changed

- **Phase 0 switches to `--no-execute` when `$PERMS.push` is false.** The
  classification already refused to execute a cross-repository or non-bot PR;
  it never asked whether this was a repository you control. A PR you cannot merge
  is one whose code you had no plan to run, and the usual defence — "CI would run
  it anyway" — stops holding there: CI runs it in a fresh container with a scoped
  token, and this procedure runs it on a workstation with the auditor's
  credentials in the environment.

  Replayed: `cli/cli` and `BIRSAx2/mdcat` are both `pull`-only for this account,
  `dependabot-audit` is `push: true`. Which has a consequence for this repo's own
  process, now recorded in CONTRIBUTING — the documented replay targets no longer
  execute by default, so a Phase 4 or Phase 5 method change replayed against them
  exercises everything except the phase being changed.

- **`$PERMS` gets the three-state treatment, found while replaying the above.** A
  failed `repos/:owner/:repo` call writes its error body to stdout, so the capture
  succeeds and `$PERMS` holds `{"message":"Not Found",…}` — at which point `push`
  is not `true` and reads exactly like a pull-only account. The **exit code is 1**,
  which is what separates this from the branch-protection trap where the same
  shape arrives at exit 0, so the derivation now gates on the call rather than the
  value. Failing closed is right; reporting "you lack `push` here" when the audit
  could not tell is not.

- **The preamble no longer claims the ordering catches a bad dependency.** Phase 1
  compares the lockfile against what the registry serves *today*, so a maliciously
  published release passes it clean: the record and the lockfile agree, and
  agreement is the entire test. `traps.md` has said this for several releases
  while the preamble asserted otherwise two screens above it. The gate catches a
  lockfile edited after it was written honestly, and a diff reaching into source.
  PEP 740 `PUBLISHER CHANGED` is the only signal that speaks to the other case,
  and its coverage is partial.

- **Phase 0 derives both SHAs from one call.** `headRefOid` and `baseRefOid` were
  two separate `gh pr view` invocations, which can straddle a bot rebase and pin a
  head and a base that never coexisted — with nothing downstream able to tell,
  because each is individually a real commit. Also dropped `files` (GitHub
  computes it from the merge base, so it agrees with a rewritten one rather than
  correcting it, and `SKILL.md` already warned against using it) and
  `mergeStateStatus` (computed lazily; Phase 6 reads it fresh).

- **`claude plugin eval` is still unavailable, and the three places that say so
  now say how.** The subcommand exists in the CLI and prints a complete `--help`
  — graders, ablation arms, cost ceilings, thresholds — which reads exactly like
  a usable feature. Invoking it, on both `init` and the run path, prints
  ``plugin eval` is currently in early access` and does nothing, **at exit 0**.

  So a CI step added on the strength of the help text goes green while running
  nothing: the silent-failure shape this whole repo is organised around, arriving
  in the tool meant to close its largest gap. The first draft of this release
  asserted the opposite, from reading `--help` rather than running it — which is
  the same error one level up, and is why CONTRIBUTING now says to verify by
  invoking.

### Tests

139 → 149. Seven new prose guards (cleanup placement, context truncation, the
permission switch, and the scoped execution warning) and three for the staged
rename. All ten mutation-checked against the pre-fix artifact.

One of the seven did not discriminate on the first attempt and the mutation check
is what caught it: a guard asserting `underivable` appears in Phase 6 passed
against the defective prose, because that word was already there for
`mergeStateStatus: UNKNOWN`. It now asserts on the table row that reads
`totalCount`. This is the second time that exact trap has been recorded — the
first is in `test_a_base_with_no_run_is_underivable_rather_than_attributable` —
which is an argument for the mutation check rather than for reading more
carefully.

## [0.11.0] — 2026-08-15

Findings from running the procedure against `cli/cli`. Go is out of scope and
stayed out — the Go PRs were used to test the boundary, not to audit them — but
`cli/cli`'s Dependabot queue is half GitHub Actions, which **is** in scope, and
its bot config turned out to be running against a rule this plugin had not
noticed changing.

Most of them are the same shape as the `mdcat` round: a rule that was true when
it was written and returns a confident wrong answer now. The first was found by
replaying the *fixed* Phase 1 gate across eleven bumps, which is the gate in
CONTRIBUTING doing exactly what it is for — the finding is not in the phase the
replay was checking.

### Fixed

- **`$BASE_SHA` collapsed onto `$HEAD_SHA` on any PR that had already landed.**
  Phase 0 derived it as `git merge-base "$DEFAULT" pr-<N>`, and a merged PR's head
  *is* an ancestor of the default branch — so the merge base of the two is the
  head itself. Nothing raises, and three phases downstream quietly answer a
  different question than the one they were asked:

  | Phase | What it did with `$BASE_SHA == $HEAD_SHA` |
  |---|---|
  | 1 | scope diff against the head: **empty**, so the gate passes on a diff it never saw |
  | 4 | `base-<N>` checked out at the head, so the differential measures the PR's tree against itself — reinstating the defect 0.6.0 exists to prevent |
  | 6 | the cross-check compares the head with itself, so every red check reads **pre-existing** |

  Phase 0's own branch-point proof does not catch it either: `git log
  "$BASE_SHA..pr-<N>"` over an empty range finds no non-bot commit above the base,
  so the check passes.

  Measured on `cli/cli`'s merged bumps #14147, #14091, #13981 and #14049:
  `git merge-base trunk pr-<N>` returns the head for all four, and the scope diff
  is **0 files** where GitHub reports 4, 2, 3 and 2. Taken from `baseRefOid` — the
  base commit GitHub itself diffs against — it is those four numbers exactly, and
  on open PR #14148 both forms return the same commit, so the correction is a
  no-op wherever the old form already worked.

  This is not an edge case dressed up as one. Auditing a merged PR is supported —
  Phase 6 has a row for `mergeStateStatus: UNKNOWN`, `ecosystems.md` has a
  paragraph on comparing against the repo's current pin — and CONTRIBUTING's
  replay gate asks for a merged PR before every method change, so the defect sat
  directly on the path this project uses to verify itself.

  It is a separate failure from the rewritten base (#19) and does not replace its
  checks: there, `baseRefOid` is the current tip of a branch that moved out from
  under the PR, and `merge-base` still walks back too far.

  Found while replaying the corrected Phase 1 gate across eleven `cli/cli` bumps:
  ten showed a clean `uses:`-only diff and #14049 showed 20 files and 1,101
  changed lines, because its head is a human merge commit — *"Merge branch 'trunk'
  into dependabot/…"* — so the `pr-<N>^` fallback spans everything trunk brought
  in. Chasing that one row is what exposed the merge base underneath it.

- **A merge of the base branch into the bot's branch read as a rewritten base.**
  Fixing the merge base made this reachable, so it ships in the same release: with
  `$BASE_SHA` correct, Phase 0's author scan now *sees* the commits above it, and
  its rule was that any non-bot commit there means the base moved (#19). On
  `cli/cli` #14049 that commit is a maintainer's merge **of** trunk **into** the
  bot's branch — the branch point has not moved at all. Zero
  `base_ref_force_pushed` events; a correct two-file scope diff from `$BASE_SHA`;
  and the substitution the rule would trigger produces the 20-file diff above and
  halts the audit on a bump that changes four workflow lines.

  The force-push event is now the authority and the author scan is corroboration,
  split by parent count: one parent is a human commit on the branch, two is a
  merge and the substitutions must not fire. `git log` in Phase 0 prints `%p` so
  the distinction is visible rather than inferred. Trading a silent false negative
  for a loud false positive would not have been a fix.

- **Phase 2 read a configured hold as ingestion lag.** Its test was the publish
  timestamp — *if a newer version existed before the PR was opened, that is
  ingestion lag, not a deliberate hold* — and on **2026-07-14** that inference
  became wrong by default. Dependabot now withholds a version update until the
  release is **three days old**, across every ecosystem it supports, with no
  `cooldown:` block required in `dependabot.yml` and nothing in the PR body to
  say so.

  Measured on `cli/cli` #13996, opened 2026-07-28T14:06Z proposing
  `github/gh-aw-actions/setup-cli` 0.83.2 → 0.83.3 under an explicit
  `cooldown: default-days: 3`: upstream 0.83.4 had been published
  2026-07-27T09:07Z, 29 hours earlier. The bot proposed 0.83.4 itself two days
  later, in #14018. Four PR bodies were grepped for the word; it appears in none
  of them.

  The consequence was not a cosmetic mislabel. A gap read as lag earns **Merge
  as-is, then follow up** — take the newer version on a separate branch — so the
  procedure would have recommended hand-landing the release the cooldown exists
  to delay, at the exact moment the delay is doing its work. An audit whose
  thesis is *verify before you trust* proposing the bypass of a supply-chain
  control, on the strength of a rule that predates it.

  Phase 2 now reads the **age** of the gap rather than only its existence, and
  ranks a cooldown beside the yanked release and the `ignore` rule. Two clauses
  came with it. The `ignore` rule can be written `dependency-name: "*"` and
  scoped by `update-types` — `cli/cli`'s gomod block holds every major of every
  package that way — so a search for the dependency's own name finds nothing
  while a rule covers it. And the cooldown's exemption is for Dependabot's
  *security updates*, the advisory-driven kind: a version update whose changelog
  carries a **privately disclosed** fix is held like any other, which puts this
  procedure's highest-value finding squarely inside the three-day window where
  no timestamp will point at it.

- **Phase 1's scope gate refused the ordinary actions bump.** It read *only the
  manifest and the lockfile (or a single workflow file for an actions bump)*, and
  an action is pinned in every workflow that uses it. Measured on `cli/cli`, all
  three merged and all three ordinary: #14091 two files, #13981 three, #14147
  four — every changed line across them a `uses:` line or its trailing version
  comment.

  The gate is a **stop**, so the failure is not a warning: it halts the audit
  before Phase 4 and reports a bump reaching past the manifest, which is the same
  false finding the rewritten-base case (#19) produced and reads identically in
  the report. The invariant is the kind of line the diff touches, which holds at
  any file count, so that is what the gate now says.

- **`audit.py` blamed a valid `go.mod` for a syntax error.** 0.10.0 gave the
  ecosystem boundary a message that names the file; `go.sum` was on the list and
  `go.mod` was not, though it is the other half of every Go bump's two-file diff
  and the half whose name reads like the file Phase 1 asks for. Handed `cli/cli`'s,
  the TOML parser reached line 1 column 8 of `module github.com/cli/cli/v2` and
  reported `Expected '=' after a key in a key/value pair`. Exit 2 was already
  right; the diagnosis pointed at the reader's file instead of at the tool's
  edge. The signature requires **both** a `module` line and a `go` line, because
  it runs before the parse and one line of prose inside a TOML string is far
  likelier than two.

### Added

- **The actions recipe takes the versions under audit from the diff.** Phase 1's
  rule against reading package *names* off the PR title extends to versions here,
  where no script derives them and the prose is the whole method. `cli/cli`
  #13981 — titled *and* summarised "bump actions/checkout from 6 to 7" — moves one
  bare `@v6` pin to `@v7` **and** nine SHA pins from `v7.0.0` to `v7.0.1`. Two
  transitions; one of them described. Its embedded release notes stop at v7.0.0
  and are marked `(truncated)`, and `7.0.1` appears once in 10 KB of body, as a
  commit subject inside a collapsed `Commits` list. An auditor who takes the range
  from the PR reads the wrong release notes for nine of the eleven pins — and
  reads them for the *earlier* version, which is the direction that misses things.

- **A workflow file can be generated, and then the bot's edit does not stick.**
  Compilers that emit workflows own the `uses:` pins they write, and Dependabot
  edits the emitted file because that is where the pin lives. Merging is not
  wrong; it is transient.

  Observed on `cli/cli`, whose `*.lock.yml` workflows are generated by `gh-aw`
  from a `.md` source and carry a `DO NOT EDIT` header: #14124 merged
  `github/gh-aw-actions/setup` to v0.86.1 (`8914f47b`) on 2026-08-10, and the
  regeneration commit `ed5a99f` three days later rewrote it to `2709137e`,
  v0.85.4. `compare` reports `behind ahead=0 behind=2` — the same shape as the
  rolled-back tag already in `ecosystems.md`, arrived at from the other
  direction. The bot's own next PR, #14147, then reads the current pin as
  **0.85.4**: the version its previous merged PR had already moved past, which is
  the revert stating itself in the bot's own words.

  Detection is one `grep` for the generator's header over the files the diff
  touches, and the report should say that the durable fix is a bump of the
  generator.

Also validated, and unchanged: the default branch is `trunk`, so Phase 0's refusal
to assume `main` earns itself; `isRequired` returns 3 required contexts out of 41
at `pull`-only permission; `mergeStateStatus` is `UNKNOWN` on every merged PR, as
Phase 6 says; the attribution query reads 43 check runs by context name at the
bot's parent; and all four workflows in #14147 are `schedule`/`issues`/
`workflow_dispatch`-triggered, so Phase 6's empty-intersection case — CI green for
reasons unrelated to the diff — is the common case on an actions bump rather than
the exotic one.

## [0.10.1] — 2026-08-15

One clause, on one row. A patch by this file's own rule: it makes an existing
claim true rather than changing what a phase verifies or what the report asserts.

The rest of this window was #27's contributor-process work — the live replay is
now a gate with a checkbox in `.github/PULL_REQUEST_TEMPLATE.md` rather than a
habit. It changes nothing anyone installs, so it has no entry below; it is in
`CONTRIBUTING.md` and in the log.

### Fixed

- **`traps.md`'s `403 Upgrade to GitHub Pro…` row read as a permission symptom.**
  It sits directly beneath *"you lack `admin`"*, in a table about a
  permission-gated read, and said only "a private repo on a free plan" — so the
  natural response to it is to go chasing access that would not help. Measured on
  this repo, private on a free org, holding
  `{"admin":true,"maintain":true,"pull":true,"push":true,"triage":true}`:
  `branches/<b>/protection`, `rules/branches/<b>` and `rulesets` all return the
  same 403. The row now carries the one clause neither it nor Phase 0 had — the
  plan gate survives the top permission tier, and only the plan or the repo's
  visibility changes it.

## [0.10.0] — 2026-08-15

The last three findings from the `BIRSAx2/mdcat` run. All three are the same
shape: a row that is accurate and asserts more than it established.

### Fixed

- **`audit.py` blamed itself for a bug when handed a lockfile it does not
  support.** Pointed at a `Cargo.lock` it printed `unexpected AttributeError:
  'str' object has no attribute 'get'` followed by `This is a bug, not a
  finding` — everything right except the diagnosis. Exit 2 was correct and no
  false `CLEAN` was printed; the failure-versus-finding contract held against an
  input it was never designed to see. But Cargo writes `source` as a *string*
  where uv writes a table, so the run reached `_is_pypi` and died, and the
  message sent the reader hunting for a defect that does not exist.

  It got more important with 0.8.0, not less: `uv.lock` and GitHub Actions are
  now the entire supported surface, so this message is the **boundary of the
  tool** and the first thing anyone arriving with a different lockfile sees.
  Phase 1 leads with the script, so arriving there innocently is the ordinary
  path.

  The script now sniffs before parsing and names what it found — `Cargo.lock`,
  `poetry.lock`, `package-lock.json`, `Pipfile.lock`, `go.sum`, `yarn.lock`,
  `pnpm-lock.yaml`, `pyproject.toml` — and refuses anything else whose
  `[[package]]` blocks are not uv-shaped without guessing a name. Exit stays 2;
  `This is a bug` is reserved for exceptions that are one, which is what makes
  the phrase worth anything when it appears.

  **`poetry.lock` was worse than the Rust case**, and is why the list is longer
  than the three formats the issue named. It parses, yields zero PyPI-sourced
  packages, and exits 2 saying *"either this lockfile did not change, or it is
  being compared against itself"* — a confident false diagnosis, in this
  plugin's own vocabulary, on Python's other lockfile.

  Two ordering traps found while building it, both now the reason the sniffer is
  shaped as it is. Identifying uv *first* and diagnosing second — the apparently
  safe order — lets a real `poetry.lock` through, because poetry writes a
  `[package.source]` table too; the invariant that works is that every foreign
  signature must be one a `uv.lock` **cannot** produce, checked against a real
  uv.lock's keys. And sniffing only after a `TOMLDecodeError` never sees a yarn
  v1 lockfile, whose two-line comment header is valid TOML.

### Added

- **Phase 5 says which interpreter and which fork produced its row.**
  `uv sync --locked` asserts the whole lockfile is consistent with the manifest,
  across every `resolution-markers` fork, and Phase 1 verifies **every** fork's
  artifacts against the registry. The install then materialises only the
  resolution matching the interpreter present — which need not be the highest
  pin. A green row on 3.14 therefore said nothing about whether the 3.11 fork's
  artifacts fetch or its older release installs, and nothing distinguished the
  two.

  Phase 5 already required the row to name *which install* ran. The same rule now
  applies to the interpreter, where it matters more, and `audit.py` prints the
  fork list for any selected package pinned more than once — mechanised rather
  than left to prose, per CONTRIBUTING's rule that a disclosure the report is
  merely asked to remember is one it can omit. A second `uv sync --locked
  --python <floor>` is documented as the thorough answer and as a deliberate
  escalation, worth its interpreter download only when the un-installed fork
  belongs to a package under audit.

  The Cargo instance is what made it visible — `cargo build --locked` passing on
  1.97.1 against a repo declaring `rust-version = "1.83"` — and the uv analogue
  is narrower, because uv honours `requires-python` and forks rather than
  breaking the floor. What survives the scope cut is the reproduction claim, not
  a resolution failure.

- **Phase 6 establishes whether a red required check is the bump's fault.** It
  reported conclusions and never asked. Observed on `mdcat` #6:
  `test (ubuntu-latest)` red beside two green siblings, which reads exactly like
  a dependency bump breaking one platform. It was `unresolved link to
  pulldown-cmark-mdcat` — a rustdoc intra-doc-link error under
  `#[deny(warnings)]`, failing identically on the base commit, with nothing to do
  with the dependency.

  A Hold driven by that row would have been **correct by accident and
  unfalsifiable in the report**: every cell true, the causal claim never
  established. Same family as the rewritten base (#19) and the hand-joined
  required list (#20). It is also the direction that costs least to be wrong in
  and so draws the least scrutiny — a false Hold looks conservative, so nobody
  goes back to check whether the bump was the cause.

  A red check is now labelled **attributable**, **pre-existing**, or
  **underivable** against the commit the bot branched from. A pre-existing
  failure stays a finding — the tree the bump landed on was already red — but a
  different one, and it must not produce a Hold on a bump. A red check on a
  workflow the diff never touched is a strong prior for pre-existing, and shares
  its input with the PR-reachability check added in 0.9.0.

  **The comparison point is `pr-<N>^`, not `$BASE_SHA`,** and replaying the
  original PR is what settled it. `mdcat` #6 carries a human commit under the
  bot's — a #19 case — so its four candidate comparison points disagree:

  | Commit | `test (ubuntu-latest)` |
  |---|---|
  | the bot's commit, the PR head | `failure` |
  | `pr-6^`, the human commit below it | `failure` — pre-existing, and the answer |
  | `git merge-base main pr-6` | the check does not exist there at all |
  | the base branch's tip | `success` — which would say **attributable** |

  Two of those four produce the false Hold this change exists to prevent, and
  one of them is the merge base. `pr-<N>^` *is* `$BASE_SHA` for a genuine
  one-commit bot PR, so it costs nothing in the ordinary case and is right in
  the case that is not — the same substitution #19 established for Phase 1's
  scope diff.

  Two more causes of the underivable state came out of the same replay and out
  of dogfooding the query on this repo's own PR #26. Check names drift —
  `mdcat`'s `main` now reports `test` and `test-windows` where the PR reports
  `test (ubuntu-latest)`, so a name match against a distant commit finds nothing
  and reads as "never ran". And an intermediate commit of a multi-commit branch
  is often never built at all: `pr-26^` carries zero check runs, because CI ran
  on the head and nowhere else. Phase 6 falls back to `$BASE_SHA` there and says
  which question it answered — red *before this branch* is a weaker claim than
  red *before this commit*, and passing one off as the other is the failure.

  **The obvious query for this is wrong in the same direction as the defect.**
  `gh run list --commit <sha> --json name` returns the *workflow* name, so a
  per-check match against it is empty for every matrix job — and empty reads as
  "no run at the base", marking every matrix failure underivable. Measured on a
  repo whose five contexts are `Test (Python 3.11)` through `Lint & type-check`:
  `gh run list --json name` returns a single `CI`, while
  `commits/<sha>/check-runs` returns all five by context name. Phase 6 uses the
  latter, and `commits/<sha>/status` for a `StatusContext` rather than a
  `CheckRun`, since the two live in separate lists.

## [0.9.0] — 2026-08-14

Two releases' worth of findings from the `BIRSAx2/mdcat` run, and a correction.

0.8.0 narrowed the supported surface to `uv.lock` and GitHub Actions. That made
a structural problem impossible to keep deferring: the eight phases were designed
around an immutable artifact, identified by a version, resolved through a
lockfile, installed locally and exercised by tests. Actions has a **mutable ref**,
no lockfile, no local execution and no visibility into its own transitive `uses:`.
Treating it as a thin registry was a category error — for a library the dependency
is data your code consumes, for an action it is code that runs your pipeline with
your token.

Each phase now states an ecosystem-neutral *question* and gives a method per
ecosystem, rather than applying to one and being marked N/A for the other.

### Fixed

- **GitHub Actions has an advisory database, and three places here said it did
  not.** `references/ecosystems.md` in two spots and `SKILL.md`'s Phase 1 — one
  predating 0.8.0 and two introduced by it. GHSA carries an `actions` ecosystem;
  `/advisories?ecosystem=actions&affects=<owner>/<name>` returns real advisories,
  including both against `tj-actions/changed-files`. A Phase 3 that believed the
  claim skipped a real check on every actions bump this plugin has ever audited.

  The trap underneath it is worse than the omission. OSV carries the same
  advisories but its GitHub Actions entries have no usable version ranges, so the
  obvious port of the `uv.lock` query — batch by `(package, version)` — returns
  empty. Measured: package-only returns 2 vulns, `45.0.7` (the compromised
  release) returns 0, and `0.0.0` returns 0, which a working range check would
  match. A PyPI control confirms the pattern itself is sound. Copying the house
  style here reports **clean on a known-compromised action**, which is this
  plugin's signature failure mode generated by its own idiom.

### Added

- **Phase 3 gets an actions method** — the GHSA query, the action repository's
  `archived` / `disabled` / transferred status, and the OSV version trap with the
  measurements behind it.
- **Phase 4 gets an actions method.** An action cannot be run locally at two
  versions, so reading the release notes is the method rather than the shortcut —
  which makes the second step load-bearing: a change is a finding only if this
  repo's workflows are in its scope. The table pairs each kind of change with the
  line to grep for. **"Inert here" is a result, not silence**: `actions/checkout@v7`
  blocks fork-PR checkout under `pull_request_target` and `workflow_run`, shipped
  as a plain bullet with no heading, and was genuinely inert on a repo using
  neither trigger.

  Two signals the notes alone will not give you, both observed: a coordinated
  release across every supported major is a security backport (`checkout` shipped
  v7.0.1, v6.1.0, v5.1.0, v4.4.0, v3.7.0 and v2.8.0 within 35 minutes, and only
  the backports carry `[BREAKING]`), and version-coupled actions must move
  together (`upload-artifact` v7 and `download-artifact` v8 went out eight seconds
  apart).
- **Phase 5 gets an actions method.** No local reproduction exists, so the
  substitute is run history for the workflow the bump changed, read strictly
  against the merge date — a green history predating the merge says nothing about
  the version being adopted. Three outcomes, including "reproduction is impossible
  before merge", which is a property of the change and belongs in the report.
- **Phase 6 checks whether the changed file is reachable from a pull request.**
  A workflow triggered only by `push: tags:` never runs on a PR, so its checks
  come from other workflows and none execute the changed line. Observed: a PR
  changing only `release.yml` carried three green checks, all from the repo's
  separate test workflow.
- **Phase 2 gets an actions method** — "current" is a question about the tag line,
  not the pin, because a moving major picks up releases on its own.
- **A bot's ignore state is not always in a config file.** `@dependabot ignore this
  major version` records the hold on the PR, so a dependency can be pinned
  indefinitely with nothing in `dependabot.yml` to show it. Phase 2 now lists
  closed bot PRs before reporting an unexplained gap.

### Changed

- `references/ecosystems.md` states Phase 1's real question for actions: **is the
  pin immutable?** A SHA is content-addressed and what you audit is what will run;
  a tag, branch or bare `docker://` is a promise someone else can revoke, and what
  you audit is what runs *today*. A repo that pins nothing by SHA does not have a
  stale pin — its pins are not evidence.

### Tests

118, up from 115. A new **ecosystem coverage** group asserts that no phase from 1
to 6 is written for only one ecosystem, that Phase 3 names an advisory source for
actions, and that it keeps the measured case behind the OSV trap. All
mutation-checked.

The group exists because of the correction above: **"not applicable" is an
assertion too**, and this one shipped false in three places. Marking a phase
inapplicable is the mechanism that produced the defect, which is the argument for
restating the question per ecosystem rather than gating it.

## [0.8.0] — 2026-08-14

Found by auditing `BIRSAx2/mdcat` PRs #15, #14 and #6 — the first run against a
repository this account does not administer, and the first against a `Cargo.lock`.
Both were new ground; the Cargo half is what this release acts on.

The deciding observation is that the Cargo recipe, followed faithfully, returned
matching checksums, a current `max_stable_version` and a clean OSV batch on a bump
that raised the project's minimum Rust version from 1.83 to 1.85. Nothing in that
output looked partial. `references/ecosystems.md` already warned that an
unverified verifier is worse than none, because it emits confident green output
nobody checks — this is that sentence describing the file it appears in.

Documentation only; no code moved. Under this file's versioning rule that is still
a minor bump, because it changes what the procedure claims to verify.

### Removed

- **The npm, Cargo and Go recipes.** Out of scope now, not deferred. Removing them
  rather than completing them is the point: adding the missing MSRV check would
  have corrected one bump and left the class untouched. A prose recipe is a
  verifier too, and it inherits none of the guards `scripts/audit.py` has earned —
  the Cargo OSV query written while investigating that bump had no batch cap and
  no 429 retry, which is 0.3.1 and 0.4.0 re-derived from scratch and got wrong.
  The audited lockfile's 286 crates fit under the cap; a larger one would have
  failed exactly as 0.3.1 describes.

### Changed

- **The supported surface is `uv.lock` and GitHub Actions, and it is now stated
  rather than implied.** Together they are what a Python project's Dependabot queue
  actually holds — on this plugin's own test repo the bot PRs split `uv: 11` /
  `github_actions: 10`. Actions is not a partial ecosystem here: it has no
  lockfile, no artifact hash and no vulnerability database, so its recipe is the
  whole mechanical half rather than a stopgap for absent script support.
- **Phase 1 now says what to do with an ecosystem that is not covered — say so and
  stop.** Deleting the recipes without this would have left silence for a model to
  fill, and that improvisation is the exact failure the deletion exists to prevent.
  It also fails in the dangerous direction: it returns a green result rather than
  an error.
- **The `Installing is executing` table keeps its npm, Cargo and Go rows.** The cut
  runs between the half that *warns* and the half that *verifies* — a warning that
  is ignored costs nothing, where a verification that is wrong reports green.
  `cargo build --locked` running every crate's `build.rs` with no flag to stop it
  stays true whatever this plugin reads; 58 of them fired on the audited repo.
- Phase 5's install forms, the "name the form" rule in
  `references/report-template.md`, and two lines in `references/traps.md` are now
  `uv`-only. Two other cross-ecosystem mentions in `traps.md` stay deliberately:
  they illustrate general lockfile and provenance principles, and the examples are
  what show a reader those are not uv quirks.
- **Other Python lockfiles are named as out of scope too.** The script reads
  `uv.lock` specifically, so "Python" was a wider promise than it could keep —
  Poetry, pip-tools and PDM are not covered.

### Verified, unchanged

- Phase 0's pin-and-worktree discipline held across all three PRs, including one
  whose head branch had been deleted from the remote: `refs/pull/<N>/head` still
  fetches.
- Phase 2's timestamp comparison correctly *suppressed* a false currency finding.
  A release newer than the lockfile's, published after the PR was opened, is
  elapsed time rather than ingestion lag, and the rule already said so.
- `scripts/audit.py` exits 2, never 1, when handed a `Cargo.lock`, and never prints
  a false `CLEAN`. The failure-versus-finding contract held against an input it was
  never designed to see. Its *message* is wrong — it blames itself for a bug rather
  than naming an unsupported format — which the scope statement now makes worth
  fixing rather than moot.

### Not addressed here

The same run found two defects in the ecosystem-**independent** phases, which this
release does not touch and which affect `uv.lock` audits identically: Phase 1's
scope gate false-fires when the base branch has been rewritten (#19), and Phase 0's
branch-protection call requires admin, with its failure indistinguishable from an
unprotected branch (#20). #20 bears on the public flip tracked in #14 — after the
flip, most runs will be against repositories the user does not administer, which
is precisely when it misfires.

## [0.7.0] — 2026-08-14

Found by auditing `Machai-Kydoimos/fpga-board-sim` PR #99, a SHA-to-SHA GitHub
Actions bump — the first run against an ecosystem where `scripts/audit.py` does
not apply at all and the per-registry recipe is the entire mechanical half. It
held up, and it was thin in three places.

### Changed

- **The GitHub Actions recipe now prescribes what to do when the tag does not
  point at the proposed SHA.** It previously said to confirm the pin "really is
  the commit the claimed tag points at" and stopped there, so a mismatch had no
  defined next step — and the two mismatches mean opposite things.

  A two-way `compare` separates them: *ahead* means the tag moved on after the PR
  was opened, which is ordinary lag; **behind** means the tag was rolled backward
  and merging pins a commit the tag no longer covers. Only the second is a
  finding, and a bare equality check reports both identically.

  The `behind` case is the one a bot cannot fix, because retargeting would be a
  downgrade — `@dependabot recreate` does not help either. Close the PR and
  replace it by hand.

  Observed end to end: a `nickg/setup-nvc` bump proposed the branch tip
  `8bdacf7f`; upstream then moved `v1` back two commits to `48f966df`, dropping
  "Bump ESLint version" and "Bump Actions SDK". `compare` reports the proposal two
  commits *ahead* of the tag. The audit reached that conclusion from the API
  before reading the maintainer's own explanation, which says the same thing.
- **The tag is documented as a claim in a comment, not part of the pin.** The
  convention is `uses: owner/action@<40-hex>  # v1`, where only the SHA is
  load-bearing and `# v1` is unverified metadata. A bump that leaves the comment
  unchanged on both sides is tracking a *moving* tag, which is what makes the
  question time-dependent.
- Auditing an old or merged actions PR now compares against **the repo's current
  pin** as well as the PR's proposal, because the mismatch may already have been
  fixed on the default branch.

### Verified, unchanged

- The annotated-tag dereference fired for real: `nickg/setup-nvc@v1` is annotated,
  and the undereferenced ref SHA matches nothing. The recipe's mandatory
  dereference step is doing exactly the job it was written for.
- Phase 1's scope rule handled a diff of one workflow file correctly, and routed
  to the recipe rather than to `audit.py`, with no lockfile to read.
- All seven required checks were green on this PR, and the correct verdict is
  still *do not merge*. Recorded in the recipe: green says the pin resolves, not
  that upstream still stands behind it.

## [0.6.0] — 2026-08-14

Found by auditing `Machai-Kydoimos/fpga-board-sim` PR #334 — the exact
`ruff 0.15.22 -> 0.16.0` bump this plugin's founding observation came from, which
made it the one PR where the right answer was already known.

### Changed

- **Phase 4 measures on the merge base, not on the PR's tree.** This is the
  difference between finding a behaviour change and missing it, and the wrong
  choice fails silently.

  A PR that already contains the fixup — someone reformatted, or re-ran the tool,
  to make CI pass — has a tree the new version is already satisfied by. Measuring
  there reports **no difference**. And a PR carrying a fixup is precisely one
  whose behaviour change was real enough that a human had to deal with it, so the
  phase returned a confident "no change" in exactly the case it exists for.

  Measured on #334, both ways, against ground truth: on the merge base, six
  Markdown files; on the PR's tree, nothing. The six were exactly the files the
  maintainer had hand-reformatted onto the bot's branch in a separate commit — so
  the run predicted the work before it existed, and the old invocation would have
  called the same bump inert.

  Phase 0 now builds `$SCRATCH/base-<N>` alongside `$SCRATCH/pr-<N>`, and Phase 4
  documents reading both: base-differs-and-PR-agrees means the change is real
  *and* handled, which is the answer you actually want and neither tree gives
  alone.

  This is the fifth defect to ship in the prose and the worst of them — the others
  stalled a run or made noise. `tests/test_skill_prose.py` gates it.

### Fixed

Both of these came from the same exercise, against PRs #359 and #355.

- **`uv sync --locked --no-build` does not work**, and 0.3.0 documented it as the
  default. `--no-build` refuses *every* source build including the project's own,
  and a project with a `[project]` table installs itself editable — which is a
  build. It fails outright:

  ```
  error: Distribution `fpga-simulator==0.20.0 @ editable+.` can't be installed
         because it is marked as `--no-build` but has no binary distribution
  ```

  uv has `--no-build-package` but no inverse, so there is no single flag for
  "build my project, nothing else". Phase 5 for Python is now two commands:
  `uv sync --locked --no-build --no-install-project` proves every dependency
  resolved to a wheel and ran no third-party build code, then `uv sync --locked`
  adds the project so its suite can run. The two-step is the better shape anyway,
  because the steps prove different things.
- **`gate_diff`'s "no run changed any file" note asserted a cause it could not
  know.** It told the operator they had "measured the wrong thing" and should
  re-run with the write mode — advice that is wrong when the write mode *was*
  given and the tree is simply already compliant with every version under test.
  That was the outcome on all three real runs. The note now names all three
  causes and hands the choice over. The report key is renamed `nothing_touched`
  from `no_write_mode` for the same reason: it now says what was observed rather
  than what it implies.

## [0.5.0] — 2026-08-14

### Added

- **PEP 740 build provenance.** Comparing a lockfile's hash against what the
  registry serves today catches a lockfile edited after it was written honestly.
  It cannot catch a bad artifact PyPI itself is serving, because then the record
  and the lockfile agree and agreement is the whole test. An attestation names the
  repository and workflow that built the file — *this wheel was built by the
  project's own CI*, not merely *this wheel is what PyPI is serving*.

  Reported as three states, never two: attested; **no attestation, which is not a
  finding** (Trusted Publishing postdates most of PyPI, and collapsing absence
  into a warning would make the row noise on most lockfiles); and a publisher that
  moved, which is a loud one.

  In `--changed-vs` mode the publisher is compared against the release being
  replaced — both versions are in the same Simple API response, so it costs one
  request and needs no external source of truth. "The previous release was built
  by the project's CI and this one was not" is the signal worth having.

  Scope: this reads PyPI's *summary* of the bundle. It does not verify the
  Sigstore signature, which would mean a dependency, and stdlib-only is
  load-bearing. The report says so — stronger than a hash echo, not independent.
- **A live-checks suite and its own CI job**, scheduled weekly and never required.
  It holds the two things the hermetic suite cannot reach, both of which have
  wanted a home:
  - the ruff `0.15.22` → `0.16.0` replay, now against a checked-in fixture — six
    Markdown files reformatted by the newer version, both exiting 0. The README
    asserted this while nothing re-ran it; it had been verified by hand, once,
    against a tree in another repository.
  - a cross-check of the computed "latest" against what the legacy endpoint still
    declares, across fourteen real projects, plus assertions that the Simple API
    still has the shape `audit.py` reads.

### Changed

- **Migrated to the Simple API** (PEP 691/700/714) from the legacy
  `/pypi/<name>/json`, whose `releases` key is its undocumented, long-discouraged
  half. It is the specified interface, the one with a stability commitment, and
  the only one exposing `provenance`. One request either way.

  Two consequences worth stating plainly. `check_provenance` gets simpler — the
  flat `files` list is already keyed on filename, which is what it matched on
  anyway. And `latest` is now **computed** rather than declared, because the
  Simple API has no `info.version`; that is what the previous release's PEP 440
  comparator was for, and what the live cross-check now guards.
- Files are attributed to releases by filename, since the Simple API carries no
  per-file version. Measured across 24,512 real files from 12 projects: 2
  unattributable, both old setuptools sdists whose filename version predates
  normalisation. An unattributed file costs a **timestamp**, never a gap entry —
  which versions exist comes from `versions`, and that is complete.
- `latest` excludes pre-releases and fully-yanked releases, and deliberately
  *includes* a release whose files could not be attributed: naming an empty
  release as latest is a visible, recoverable wrong answer, while silently
  omitting a real one is how the epoch defect hid.

## [0.4.0] — 2026-08-14

### Changed

- **A PEP 440 version key replaces the best-effort one.** The old comparator split
  on `.` and mapped any non-numeric segment to `-1`, which is correct for ordinary
  versions and put an epoch (`2!1.0`) *below* unversioned releases. The gap is
  bounded by `locked < v <= latest`, so an epoch release dropped out of it
  entirely — and the gap is what Phase 2 reads changelogs across. A version that
  vanishes from the gap is one whose `Security` section never gets read. Epochs
  exist precisely because a project changed versioning scheme, which is when its
  changelog matters most.

  The new key covers epochs, numeric release segments, the full
  `dev → a → b → rc → final → post` cycle, `1.0 == 1.0.0`, and the spelling
  variants (`alpha`/`a`, `c`/`rc`, `1.0-1`/`1.0.post1`). `_is_prerelease` is now
  parsed rather than pattern-matched, so a dev release is excluded from the gap
  for the same reason an rc is.

  This is a minor bump rather than a patch because it changes which versions the
  currency phase reports.
- **A version the script cannot order now exits 2** rather than sorting to the
  bottom. A version whose place it cannot judge is one whose currency it cannot
  judge, and sorting it low quietly is exactly how the epoch defect hid.

### Fixed

- **429 is retried.** `_get_json` retried only `>= 500`, and the reasoning behind
  that — "a 4xx is an answer, not a hiccup" — is right for every 4xx except this
  one: `429 Too Many Requests` explicitly means try again, and usually says when.
  Both registries this script talks to rate-limit, and an audit issues one PyPI
  call per changed package plus the OSV batch, which is the burst shape that trips
  a limiter. `Retry-After` is honoured and **capped at 30s** — a registry may ask
  for ten minutes; an audit is not entitled to stall that long in silence — and an
  HTTP-date falls back to the ordinary backoff rather than crashing.

## [0.3.1] — 2026-08-14

Four defects in `audit.py`, all of which fail safe — toward exit 2, or toward
noise — and all of which cost an audit something anyway.

### Fixed

- **`--changed-vs` missed an artifact swap at an unchanged version.** The changed
  set was keyed on `(name, version)`, so a PR that rewrites a wheel's `url` and
  `hash` and leaves the version alone selected *no packages at all* — the single
  lockfile change most worth catching, on the path the skill documents as the
  default. The empty-selection guard stopped it reporting `CLEAN`, so it failed
  safe, but its message offered two benign explanations and neither was what
  happened: an operator who believed it dismissed a correctly-refused audit. The
  comparison now includes the artifact hashes, and the diagnostic distinguishes
  `added` / `version` / `ARTIFACTS CHANGED`, which is loud in both the stderr
  diagnostic and the report.
- **A lockfile entry without `size` reported a false size `MISMATCH`.** `size` is
  optional in a `uv.lock` artifact table — uv omits it when the index does not
  report one — and it was compared unconditionally, so an artifact matching PyPI
  byte-for-byte came back `BAD`. That is the report row a reader is least able to
  dismiss: "the hash matches but the size does not" reads like tampering. Absent
  is now a third state, `not recorded`, and `null` in `--json`.
- **An unhandled exception exited 1**, the status the contract reserves for "ran
  and found something". Every *foreseeable* failure already routed through
  `fail()`; there was no backstop for the rest, so a `KeyError` on a lockfile
  written by the PR under audit read as a discrepancy. Both scripts now dispatch
  through a `cli()` that re-raises `SystemExit` first — or `fail()`'s exit 2 and
  `main()`'s legitimate 0 and 1 all get rewritten — and route anything else to
  exit 2. `DEPENDABOT_AUDIT_DEBUG=1` keeps the traceback.
- **The OSV batch was unchunked**, and `querybatch` rejects more than 1000 queries
  with a 400 (measured at the boundary: 1000 returns 1000 results, 1001 returns
  HTTP 400). A lockfile large enough to trip it lost the whole vulnerability phase
  at the last step, after every provenance and currency call had been paid for,
  with a message pointing at OSV rather than at the lockfile size. A
  1000-package lockfile is ordinary for a monorepo.

### Added

- OSV `next_page_token` is followed rather than dropped. A `querybatch` result
  carries one page; unread, the remaining ids simply vanish from the report. If
  the page cap is reached the row says so instead of quietly truncating.
- `report["selection"]` in `--json`, so a consumer can read *why* each package was
  selected rather than inferring it.

## [0.3.0] — 2026-08-14

The audit executes code from the PR it audits, and said so nowhere. On a repo
whose dependencies you already run that is a non-issue; pointed at an arbitrary
repository's fork PR it is the largest thing this tool does that it cannot undo.
This release states it, orders the phases so the read-only checks can refuse, and
gives the read-only subset a name.

### Added

- **A `--no-execute` mode** — Phases 0–3 and 6–7 only. Every one is a network
  read: provenance, currency, changelogs, OSV, CI state. That is most of the
  procedure's value and the right default for a PR there is no reason to trust.
  The report names the phases that did not run.
- **Phase 0 classifies the PR.** Dependabot and Renovate push their branches
  *into* the repository, so a bump arriving from a fork did not come from the bot.
  `isCrossRepository`, or an author that is neither, is a finding in its own right
  and switches the run to `--no-execute` unless the user authorises otherwise.
- **A "What it executes" section** in the README, an execution section at the top
  of `SKILL.md` beside the read-only contract, and an *Installing is executing*
  table in `references/ecosystems.md`. The phases that run PR code are labelled in
  their own headers, and a test asserts they stay labelled.
- `SECURITY.md` and `CONTRIBUTING.md`. The skill's Phase 8 offers to write into a
  repo's `CONTRIBUTING.md` gotchas section, so the plugin had been recommending a
  file it did not have.

### Changed

- **Phase 1 is a gate, not a step.** A diff reaching past the manifest and
  lockfile, or a provenance discrepancy, stops the audit *before* Phase 4. Running
  the cheap read-only checks first is only worth something if they are allowed to
  refuse; a procedure whose thesis is "verify before you trust" must not run the
  artifact before it has finished deciding whether to trust it. Stopping there is
  a complete audit that reached a verdict early, and
  `references/report-template.md` now carries the row shapes for saying so.
- **Narrowed frozen installs are the documented default** — `npm ci
  --ignore-scripts`, `uv sync --locked --no-build`. They cost something real: a
  package that genuinely needs its install script is not exercised, so the report
  must name which form ran. `cargo build --locked` runs every crate's `build.rs`
  and has no equivalent flag, which the reference states rather than implying
  parity.
- The README distinguishes two claims that had been running together: what the
  *plugin* writes (the `disallowed-tools` contract) and what the *audited code*
  does. The worktree isolates the user's working tree from the audit; it does not
  isolate the machine from the PR, and nothing here is a sandbox.

## [0.2.1] — 2026-08-14

### Fixed

- **Phase 4 ran against a worktree Phase 5 created.** Read in order — which is how
  the skill is meant to be read — Phase 4 could not run at all. `git worktree add`
  moves to Phase 0 beside the fetch, so every later phase is consistent by
  construction, which was already Phase 0's stated principle. Phase 5 keeps the
  reproduction and the cleanup; the staleness check moves to where the worktree is
  now made.
- **`gate_diff` reported a false `GATES AGREE` when a gate staged its changes.**
  The restore was `git checkout -- .`, which restores the worktree *from the
  index*, so anything staged survived it and `clean -fd` will not remove a tracked
  file. Run two inherited run one's edits and was credited with them — the wrong
  direction to fail in for a tool whose job is reporting that two versions differ,
  and not exotic: `pre-commit` stages directly. Now `git reset --hard`.
- **Phase 6 hardcoded one repo's required check names** in the only snippet in
  `SKILL.md` that filled a placeholder in rather than showing one. Reused literally
  against a repo whose checks are named anything else, it matched nothing, printed
  nothing, and was indistinguishable from "no required checks configured" — Phase 6
  then verified nothing while the report asserted CI was checked. Phase 0 now
  derives the list into `$SCRATCH/required.txt` and Phase 6 reads the file, with
  every context producing a row so one that never reported says `NOT REPORTED`
  instead of vanishing.

### Added

- **`tests/test_skill_prose.py`** — `SKILL.md` checked against itself, offline, in
  the existing suite. Four defects have now shipped in the prose and nowhere else,
  two of them the same forward-reference shape, so fixing them one instance at a
  time was demonstrably not working. It asserts that no phase
  consumes what a later phase creates, that the required-context list is read from
  a Phase 0 artifact rather than typed, that every script and reference path the
  prose names exists, and that the frontmatter key withholding tools is the one
  that works rather than the inert key 0.1.9 shipped.

  It does not check whether the model *follows* the phases. That is behavioral,
  belongs in `claude plugin eval`, and remains unavailable — the README says so
  and continues to.
- **`commands/dependabot-audit.md`.** The README documented `/dependabot-audit`
  and the plugin shipped no `commands/` directory, so the first command a new user
  tried rested on bare-name resolution the plugin does not control. The command
  invokes the skill rather than restating the procedure, because `disallowed-tools`
  applies only while the skill is active and an inlined copy would silently drop
  the read-only contract.
- A `Requires:` line on every phase, and a **Phase 0 outputs** table naming
  everything later phases consume. The forward-reference test reads it.
- `CHANGELOG.md`, and annotated tags for every release back to `v0.1.0` — a
  dependency-provenance tool that ships untagged gives a user pinning to a version
  nothing to pin to. Each tag points at the last commit *declaring* that version in
  `plugin.json`, derived from the file rather than from commit subjects, because
  those differ.
- Issue templates, shaped like this repo's own bug reports: the exact command, the
  output verbatim, the exit status, and a lockfile excerpt with private index URLs
  and tokens stripped.

### Changed

- The README states both entry points as equals rather than presenting one as
  shorthand, and its usage example no longer cites a PR number from a different
  repository.
- The README's Tests section no longer presents the end-to-end ruff replay as
  something the suite does. It was verified by hand, once, against a tree that is
  not in this repository, and nothing re-runs it — it is the observation
  `gate_diff.py` was built from, and `references/traps.md` is where it lives.
- `.gitignore` now covers `.claude/settings.local.json`, which was untracked only
  because of one machine's *global* ignore file. A contributor without that rule
  would see it as untracked and could commit absolute scratch paths and session
  identifiers — the one thing the pre-release cleanliness sweep concluded the tree
  was free of.

## [0.2.0] — 2026-08-11

### Added

- `scripts/gate_diff.py`, and with it Phase 4 stops predicting behaviour change
  and starts measuring it. It runs the same gate once per version in a disposable
  worktree and compares what each run *did to the files*.

  Three findings from replaying a real bump — Dependabot's ruff `0.15.22` →
  `0.16.0` PR — drove the design. Exit codes miss it: both versions exit 0 on a
  compliant repo while the newer formats 33 more files. Output is not comparable
  across versions: `0.15` prints `Would reformat: x.py`, `0.16` prints an
  annotated diff, so a text comparison marks everything different. What the tool
  *touches* is stable and comparable, and that is what gets diffed.

  Being ecosystem-independent falls out of parsing nothing: the operator supplies
  the invocations and the tool's own output is never read.

### Changed

- `SKILL.md` deduplicated against the scripts. The rule adopted: a trap a script
  now *refuses* keeps its imperative inline and moves its explanation to
  `references/traps.md`; a trap still resting on the reader stays where it will be
  read. Branch protection's 404-vs-403 table, `pipefail`, worktree isolation, and
  never pushing to the bot's branch all stay — nothing enforces them.

### Fixed

- A `# noqa` only suppresses diagnostics reported on its own line, and
  `ruff check --fix` deletes any code that is not. `S603` belongs on the call and
  `S607` on the argv one line below; grouping them reads better and silently loses
  one.

## [0.1.10] — 2026-08-11

### Added

- The gates this plugin demands of every repo it audits: `ruff`, `mypy --strict`,
  and the suite as pre-commit hooks, plus CI across Python 3.11–3.14 — `audit.py`
  runs under whatever bare `python3` the audited repo has, and `tomllib` sets the
  floor.
- `dependabot.yml` watching the two dependency surfaces this repo has, which also
  gives the plugin the only end-to-end exercise available without
  `claude plugin eval`: a real bump PR to run itself against.

### Changed

- CI invokes `pre-commit run --all-files` rather than installing its own `ruff`
  and `mypy`, so tool versions have exactly one pin instead of two that drift.

### Fixed

- Selecting ruff's `S` rules made the pre-existing `# noqa: S310` mean something
  for the first time, and surfaced that it fires on `Request()` as well as
  `urlopen()`. Rather than silence it twice, `_get_json` now refuses a non-`https`
  URL outright, and the package name interpolated into the PyPI URL is
  percent-encoded — that name comes out of the lockfile written by the PR under
  audit, which is precisely the input not to trust.

## [0.1.9] — 2026-08-11

### Fixed

- **The read-only claim was decorative.** The skill declared
  `tools: Read, Grep, Glob, Bash` and the README said that withheld `Edit` and
  `Write`. It withheld nothing: `tools` is not a skill frontmatter field, and
  unknown keys load without complaint — the worst shape for a safety property,
  visible and documented and absent. The field that removes tools from the pool is
  `disallowed-tools`, which is what the skill now uses. (`allowed-tools` is the
  near neighbour that does the opposite: it grants use without prompting and
  restricts nothing.)
- Phase 8 stops describing a memory write as "the one exception" to the no-write
  rule. Once `Edit` and `Write` genuinely go, honouring that promise would mean
  shelling out — the skill routing around its own restriction. It now hands the
  memory entry back for the invoking session to save. There is no exception left.

## [0.1.8] — 2026-08-11

### Fixed

- **A failed audit no longer exits as though it found something.** An unhandled
  exception exits 1, the status reserved for "found a discrepancy, a stale
  version, or a vulnerability". Four failures took that route — a missing
  lockfile, malformed TOML, a lockfile with no `[[package]]` entries, and an
  unreachable OSV. The last is the one that mattered: with OSV down, anything
  gating on the status read an outage as a vulnerability. Everything foreseeable
  now routes through `fail()` and exits 2.
- The network handler widened to `OSError`, which covers `URLError` and
  `TimeoutError` both — a read that times out mid-body raises the latter, so the
  old `URLError`-only clause let the script's own timeout escape.
- `--json` is parseable again: the `derived N changed package(s)` diagnostic went
  to stdout in front of the JSON, breaking the documented machine-readable mode in
  `--changed-vs`, the mode the skill recommends. Diagnostics belong on stderr.

### Added

- One retry with a 2s backoff for 5xx and transport errors, plus a User-Agent. An
  audit makes a call per changed package plus the OSV batch, and losing a dozen
  good calls to one transient 502 is worse than waiting. A 4xx is not retried:
  "no such package" is the answer, and retrying only delays it.

## [0.1.7] — 2026-08-11

### Fixed

- **`resolution-markers` no longer excuse the pin that matters.** uv stamps them
  on *every* block of a forked package, so treating their presence as an exemption
  exempted the highest pin too — the version actually installed on a current
  interpreter, and the only one a follow-up bump could move. A live pin years
  behind the registry reported as "expected to trail". Exemption now depends on
  the entry's place among that package's pins: lower forks are held back, the
  highest is live and still checked.
- Publish times come from a version's *earliest* artifact, not its first-listed
  one. The currency question is whether a version existed before the PR was
  opened, and a wheel built by CI can land hours after its sdist.
- Pre-releases are filtered out of the gap — a bot never proposes an rc, so
  reporting `1.3.0rc1` sent the reader to a changelog that could not be the
  answer. Tail-anchored, so post-releases, which a bot *does* propose, survive.
- The gap is ordered by publish time rather than by version, because "compare the
  earliest of these against the PR's `createdAt`" is a time comparison, and a
  patch on an older line can be published after a higher version.

## [0.1.6] — 2026-08-11

### Fixed

- **Phase 1 audited the working tree rather than the PR.** It used the `pr-<N>`
  ref that Phase 5 created, and passed a bare `uv.lock` — a cwd-relative path
  resolving against whatever branch the user had checked out. Followed literally,
  the audited lockfile was the base branch's.
- The script made that failure look like success: with both sides on the base
  branch every `(name, version)` pair matches, nothing is selected, and `main()`
  printed `RESULT: CLEAN` and exited 0 — a complete audit of nothing wearing the
  output of a clean one. An empty selection now exits 2.
- Phase 0 pins the head SHA and fetches the ref once; Phase 1 reads both lockfiles
  out of git at that ref; Phase 7 re-checks the SHA before writing, because a bot
  rebase mid-audit otherwise leaves Phases 1–5 describing a commit that no longer
  exists while Phase 6 reports on the new one.

### Changed

- The `RESULT` line carries package and artifact counts, so a reader who skims to
  the verdict sees the size of the evidence behind it.
- Packages the script cannot reach — resolved from git, a path, or a private index
  — are named rather than dropped. A bumped git dependency absent from the output
  is an under-audit indistinguishable from a clean one.

## [0.1.5] — 2026-08-10

### Added

- The regression suite: 18 stdlib-only cases, offline and free. Every one
  corresponds to a defect that shipped or to a failure the audit exists to detect.
  Each was mutation-checked against the original buggy implementation rather than
  merely passing against the fixed one — a suite that only ever passes proves
  nothing.

## [0.1.4] — 2026-08-10

### Fixed

- **Three defects of one shape: a name treated as a unique key.** `--changed`
  ignored names it could not match, so asking for two packages and getting one
  produced output indistinguishable from success; it now exits 2 and names them.
  Matching is PEP 503 normalized, so `Pillow`/`pillow` and `foo_bar`/`foo-bar` no
  longer miss.
- Target selection returns *every* matching entry. A lockfile can pin one package
  at several versions under different `resolution-markers`; selecting through a
  name→entry dict kept the last and dropped the rest. Observed on `rpds-py` pinned
  at `0.30.0` and `2026.6.3`: 116 of 231 artifacts verified, while the output
  reported completeness.
- A marker-constrained pin trails the registry by design, so reporting it as stale
  invited a follow-up bump that can never be made. Now labelled and excluded from
  the clean determination.

### Added

- `--changed-vs`, deriving the changed set from a merge-base lockfile, because a
  grouped PR title names none of its packages.

## [0.1.3] — 2026-08-10

### Added

- Evidence provenance in the report. An unmarked table asserts everything in it
  was just observed, and silently lies when that is false. Rows now carry an
  `Observed` column, with reuse rules keyed to what invalidates each row rather
  than to its age: registry and CI rows must be fresh, changelog rows are reusable
  because published release notes are immutable, and reproduction rows are
  reusable only against an unchanged head SHA.

  The useful inversion: the *cheap* evidence is what must be fresh, and a full
  test suite is the only kind expensive enough to be worth reusing at all.

## [0.1.2] — 2026-08-10

### Fixed

- Phase 0 said `branches/<default>/protection` without saying how to obtain
  `<default>`. Guessing wrong returns an empty context list — identical to a repo
  with no protection — so Phase 6 would verify nothing while the report claimed CI
  was green. The name is now derived, and the status read to separate three
  verified cases: `404 Branch not found`, `404 Branch not protected`, and
  `403 Upgrade to GitHub Pro`. The latter two are findings, not omissions.
- Phase 5 created a worktree no phase removed, so audits left one registered in
  the user's repo per PR reviewed. Now either cleaned up or declared, with its
  command, in the report.
- Phase 5 left the scratch directory undefined. It is now named explicitly as a
  directory *outside* the repo — the obvious wrong choice pollutes `git status`
  and feeds a second copy of the project to any gate that walks the tree.
- Phase 3 read as asking for an OSV query Phase 1 had already run.

## [0.1.1] — 2026-08-10

### Fixed

- Phase 6 told the model to check required contexts "individually" but supplied no
  command. The obvious approach — post-processing `gh pr checks` with `awk` —
  mangles every check name containing spaces or an ampersand, turning
  `Lint & type-check` into `Lint`, and the audit then confidently reports on a
  check that does not exist. Ships the `--json statusCheckRollup` recipe instead.
- That recipe has its own trap, verified: a required context that never reported
  yields no row, indistinguishable from a passing one that was not printed. Rows
  must be counted against the required list.
- Phase 5 said nothing about a worktree left over from a prior run. A stale one
  silently audits the wrong commit, so head and cleanliness must now be proven
  before reuse.

## [0.1.0] — 2026-08-10

### Added

- First release. A Claude Code plugin that audits an automated dependency-bump PR
  and reports a merge recommendation with the evidence behind it. It never merges;
  it prints the merge command un-run.
- The procedure targets the three failure modes that actually bite: a proposed
  version lagging the registry, a fix in the gap that no vulnerability database
  knows about, and a bump that changes a default and breaks a required check the
  local hooks are scoped too narrowly to see. Each has been observed in practice.
- `scripts/audit.py` implements PyPI / `uv.lock` end-to-end and is tested against
  it; other registries are documented as procedures rather than shipped as
  untested code.
- Repo specifics are derived every run and never cached; only non-derivable
  landmines are persisted, via the Phase 8 learning loop.

[Unreleased]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.66.0...HEAD
[0.66.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.65.0...v0.66.0
[0.65.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.64.0...v0.65.0
[0.64.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.63.0...v0.64.0
[0.63.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.62.0...v0.63.0
[0.62.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.61.0...v0.62.0
[0.61.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.60.0...v0.61.0
[0.60.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.59.0...v0.60.0
[0.59.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.58.0...v0.59.0
[0.58.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.57.0...v0.58.0
[0.57.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.56.0...v0.57.0
[0.56.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.55.0...v0.56.0
[0.55.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.54.0...v0.55.0
[0.54.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.53.0...v0.54.0
[0.53.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.52.0...v0.53.0
[0.52.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.51.0...v0.52.0
[0.51.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.50.0...v0.51.0
[0.50.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.49.0...v0.50.0
[0.49.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.48.0...v0.49.0
[0.48.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.47.0...v0.48.0
[0.47.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.46.0...v0.47.0
[0.46.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.45.0...v0.46.0
[0.45.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.44.0...v0.45.0
[0.44.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.43.0...v0.44.0
[0.43.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.42.0...v0.43.0
[0.42.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.41.0...v0.42.0
[0.41.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.40.0...v0.41.0
[0.40.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.39.0...v0.40.0
[0.39.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.38.0...v0.39.0
[0.38.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.37.0...v0.38.0
[0.37.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.36.0...v0.37.0
[0.36.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.35.0...v0.36.0
[0.35.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.34.0...v0.35.0
[0.34.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.33.0...v0.34.0
[0.33.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.32.0...v0.33.0
[0.32.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.31.0...v0.32.0
[0.31.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.30.1...v0.31.0
[0.30.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.30.0...v0.30.1
[0.30.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.29.0...v0.30.0
[0.29.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.28.0...v0.29.0
[0.28.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.26.1...v0.27.0
[0.26.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.26.0...v0.26.1
[0.26.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.22.1...v0.23.0
[0.22.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.22.0...v0.22.1
[0.22.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.21.1...v0.22.0
[0.21.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.21.0...v0.21.1
[0.21.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.16.2...v0.17.0
[0.16.2]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.16.1...v0.16.2
[0.16.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.16.0...v0.16.1
[0.16.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.10...v0.2.0
[0.1.10]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.9...v0.1.10
[0.1.9]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/Machai-Kydoimos/dependabot-audit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Machai-Kydoimos/dependabot-audit/releases/tag/v0.1.0
