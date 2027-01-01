# review

`ticket-tracker` below is `${CLAUDE_PLUGIN_ROOT}/scripts/ticket-tracker`; it is the only way to
reach GitHub.

1. `ticket-tracker move <n> in-review`. It refuses a ticket it cannot read; stop there.
2. Run `make verify`. Report what actually passed — not what should pass.

   `make verify` is the pipeline, and `make ci` is not: `ci` is the backend job's first
   step alone, so a criterion that says "`make ci` passes" can be true while the branch is
   red on the schema capture, on a skipped Testcontainers test, or on the frontend bundle.
   `verify` is defined to run the workflow's steps in the workflow's order — if the two
   ever disagree, that is a defect in the Makefile and not a step to run by hand.

   The capture step boots the application, so it needs whatever the application needs to
   start. When it fails and `make ci` did not, read `.github/workflows/` before assuming
   the branch is fine.
3. Use what was built, as its user would. Tests show the code does what its author expected; a run
   shows what it does.

   `docs/user-actions.md` lists what a user can do, the command that tries each one, and what shows it
   works. Run the rows this change touches, on the build of this branch, and one case where the user
   gets something wrong. Read the output against the criteria, not only the exit code: a wrong message
   or a missing line is a finding for step 6. Keep the commands and the lines that matter for the PR.

   - **Ask before a row that says to**, or any command that starts a program the project does not own,
     downloads, spends money, or touches data that is not throwaway. A no, or no answer, goes in the PR
     as not run.
   - **A new thing a user can do** gets its row in this change.
   - **A project without the page** gets no page here. Work out one run from its `Makefile` and docs,
     and say in the PR that the page is missing.
   - **A change no user can reach**, such as a refactor, CI or docs, is not run. Say so in one line.
   - Stop whatever you started.

4. Dispatch two reviewers together. They have separate jobs, so keep their reports apart:

   - `architecture-reviewer`, for the modelling and the conventions: does the behaviour sit
     where the ticket said it would, does the language hold, does the code follow the `ddd-*`
     skill for its stack? Hand it the ticket's *Model decision* and the diff, so it reviews
     against what was decided rather than against taste.
   - `criteria-reviewer`, for whether the ticket was met. Hand it the ticket's text without
     *Notes*, and the command that prints the diff. Add nothing about how the work was built
     or which criteria you believe are met: its value is that it does not know.
5. Then run a general code review for bugs only — `/code-review`, or the
   `pr-review-toolkit` reviewers — and tell it to leave conventions and modelling alone. This
   plugin ships no general reviewer on purpose.

   For a diff touching `frontend/**`, add another: invoke the `impeccable:impeccable`
   skill with `audit`, scoped to the changed frontend files. Design quality is its own
   axis and none of the others reads for it. When the diff lays out figures, tables
   or a dashboard, also check it against the *Signs of a generated dashboard* table in
   `${CLAUDE_PLUGIN_ROOT}/skills/ddd-frontend/references/data-display.md` and the four
   states' appearance in `ddd-frontend`'s `SKILL.md`; impeccable reads neither.

   When *Design direction* names an approved prototype, compare the build with it before any
   reviewer runs: screenshot the same state and put the two side by side, pane by pane — each
   pane's title text and tab names, title row height, row structure (columns, cards or lines,
   outlines), spacing around labels, hover. Fix every difference that no decision recorded.
   Checking only the pane the ticket is about leaves the rest for the human to find, one
   review round each. Compare every state the prototype shot, the empty one included. Where
   the app cannot show a state live, render the build with the prototype's canned data in a
   plain browser: mount the real component in the prototype's harness, over its window, and
   diff each state's screenshot pixel by pixel against the prototype's shot. First mount the
   prototype's own components the same way and diff them against its shots: zero pixels off
   says the harness is faithful, so what differs next is the build. A diff finds
   what a side-by-side look misses, like a padding applied twice. The PR then says the live
   check was not made, and why. A difference a
   decision does explain, a field an ADR keeps off or a non-colour marker added, goes in
   the PR as kept on purpose, so the human does not flag it again.

   Behaviour `criteria-reviewer` lists as not asked for, a new pane, a new key, a changed
   focus rule, is removed or gets its ADR or a *Notes* line now, before the PR. Recording it at `done` comes after the human has already reviewed
   it unexplained.

   Scope the general review, because a reviewer is a cold start: it re-reads what this session already
   knows, and it costs the running sum of everything it opens rather than the last file.
   Name the files the correctness review should read and tell it not to open the whole
   branch diff. On a second round, dispatch only the reviewers whose findings led to a change
   — re-reviewing what did not change buys the same report at full price.
6. Act on what came back before pushing, and do not stop to ask.

   A finding with one obvious fix and no design choice gets fixed here, together with the
   test that would have caught it. A finding that forks the design does not: it goes in
   the PR body under an `Open` heading, written as the decision it needs rather than as a
   fix. Push either way.

   A branch rebased on main may find that main has taken the number its new ADR used. Before
   pushing, run the project's ADR check (`make adr-check` where there is one). If the number
   is taken, renumber the ADR: its file, its title, the index, and every reference in code,
   tests and the PR body. Parallel branches pick numbers independently, and the clash only
   shows once one of them lands.

   `Open` is for forks in this ticket's design and nothing else. Try the smallest fix
   that makes the code honest first; it is a fork only if two fixes genuinely differ in
   design. Drop a reviewer's question about behaviour the project has not asked for
   (deletion, moderation, a future lifecycle) rather than carrying it as an `Open` item.
   Two findings are always forks, never fixed here:
   - one that contradicts something the human asked for explicitly, however sure the
     reviewer is;
   - one that reopens a gap an ADR already accepted, where closing it needs new
     infrastructure. Put it as a choice between a follow-up ticket and leaving it
     documented. A gap that closes without new infrastructure is just a fix.

   Mentioning the conflict in a report and shipping the reviewer's version anyway is not
   asking.

   Check a finding against the code before acting on it. A reviewer reads the diff and not
   always the file the diff lands in, so it will name a cause confidently and get it
   wrong, and a fix aimed at the wrong cause is worse than the defect, which at least sat
   still. Where a finding contradicts an ADR or a ticket's decision that argued the opposite on
   purpose, that contradiction is itself the finding — settle it in favour of the recorded
   decision, or say in the PR why the decision no longer holds.

   Check a dispatched agent's report the same way, against the tree rather than against
   the report. An agent reports what it remembers doing, which is not always what it did —
   most sharply after it was interrupted and resumed, where whole items go missing
   silently. Diff what you asked for against `git status` and read the files that matter.
   "It says it added the rule" is not evidence the rule is there, and a report claiming a
   guard was added is the claim to distrust most: watch the guard fail on the case it
   exists for before believing it. A rule that reads as protection and gives none is worse
   than no rule, because the next reader stops looking.

   Stopping to ask here is what strands a branch. Nothing is pushed, no PR exists, and
   `respond` has no comments to read, so the round is lost rather than paused. The PR is
   the channel between verbs, and a fork is answered by a human on it — which is what
   `respond` is for.
7. Open a PR with `ticket-tracker pr-create --title "<the change, in words>" --body-file
   <file> --closes <n>`. It pushes the checked-out branch first, and refuses on the default branch
   or a detached HEAD. The title says the change and carries no ticket id; the script puts
   `Closes #<n>` in the body if the file lacks it, which is what closes the issue at the merge and
   makes it `done`. It refuses to close a map. Its body, briefly and in the glossary's words:

   - **Summary** — the smallest view that shows the change: a call
     tree, a diff-shaped sketch of the package layout or the flow, or a few lines of
     pseudocode. Not a file list; the diff already is one.
   - **Criteria** — each acceptance criterion, ticked or not, with what demonstrated it:
     the test that now passes, the command output, a screenshot for a frontend change. Where
     `criteria-reviewer` judged one anything but met and you did not change the code, say why.
   - **Tried** — from step 3: each command run and the lines of its output that show the result, or why
     nothing was run. A fix from step 6 that touches a row means running it again. No home path, name or token from this machine.
   - **Merge danger** — a one-way or two-way door (a migration, a removed endpoint or a
     published contract is one-way), and the blast radius in a word or two. The reviewer
     spends their care where this says to.
   - **Open** — from step 6, if anything forked.

   Feedback arriving on that PR is `respond` — not a second `review`, which would re-run
   the reviewers over comments a human has already made.

Before ticking anything or reporting that a step passed, run the command that proves it
in this session and read its output — the exit code, the failure count, `Skipped:`.
"Should pass", a run from before the last edit, or an agent saying it passed is not that.

Tick an acceptance criterion only once something demonstrates it, by rewriting the issue's
*Acceptance criteria* section through `ticket-tracker write-sections`. An unticked box is
information; a ticked one that nothing verifies is a lie the next reader will act on.
