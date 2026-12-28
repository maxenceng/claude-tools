# run

Take one refined ticket to an open pull request: `start`, then `review`, each in a fresh context.
This session only launches the steps, puts their questions to the human and checks where each one
ended. It does not read the code, the diff or the other step files, which is what keeps it small
enough to last the whole ticket. It never merges.

`ticket-tracker` below is `${CLAUDE_PLUGIN_ROOT}/scripts/ticket-tracker`; it is the only way to
reach GitHub.

## Where to begin

If the checkout has uncommitted changes, stop and list them: the steps commit what they find.
Otherwise run `ticket-tracker show <n>` and go by its status, so a run that was interrupted is
picked up by running it again:

| Status | Do |
|---|---|
| `draft`, `done` | Stop. A draft needs `/ticket refine <n>`. |
| `todo` | `ticket-tracker ready <n> start`, stop on a refusal, then *Start*. |
| `in-progress` | Check out the ticket's branch, whose name `ticket-tracker develop <n>` prints (it creates one if there is none). With commits ahead of main, say in one line that the build is taken as finished, then *Review*. With none, *Start*. |
| `in-review` | Stop. `/ticket respond <n>` if the pull request is open, `/ticket review <n>` if it never was. |

## Running a step

Dispatch one `general-purpose` subagent per step, with no `model`, so it runs on this session's.
Its prompt is this and nothing about the ticket: the issue already holds what the step needs, and
a summary from here would be a second version of it.

> Invoke the Skill tool with `ddd-workflow:ticket` and the arguments `<step> <n>`, and follow it
> to the end. Dispatch the agents it names yourself and wait for their reports.
>
> You cannot ask the human anything directly. Where the step needs a decision that is theirs,
> finish what does not depend on it, then end your turn with the questions. You will be resumed
> with the answers. Never answer one yourself and carry on.
>
> Commit your work before you finish. Begin your last message with one of these words:
>
> - `DONE`: the branch, the pull request number if there is one, the commands you ran to prove
>   it and what they printed, and anything left unfinished.
> - `QUESTIONS`: for each, the context someone who has not seen your work needs, two to four
>   options with their trade-offs, and the one you recommend.
> - `STOPPED`: what refused or failed, its output, and the state you left the branch in.

Wait for its report without starting anything else on this branch. Then:

- **`QUESTIONS`**: ask them as *Asking* in `/ticket` says, all of them, even where the
  recommendation looks obvious. Send the answers in the human's words to the same agent with
  `SendMessage`. A new agent would have to rebuild everything this one knows. Repeat until it
  reports something else.
- **`STOPPED`**, or no report at all: show the human what it said and stop. Do not retry the step
  or repair the branch from here.
- **`DONE`**: check it as below before going on. A report says what the agent remembers doing.

## Start

Run the step `start`. It is done when `git status` is clean, the ticket's branch is checked out with
commits ahead of main, and `ticket-tracker show <n>` says `in-progress`. If any of these is false,
stop and say which.

If the ticket touches `frontend/**`, read its *Design direction*. When it names an approved
prototype, or says the look is already settled, go on. Otherwise stop here: the look needs the
human's eye, round by round. Tell them to run `/ticket design <n>`, then `/ticket run <n>` again,
which picks up at the review.

## Review

Run the step `review`, in a new subagent: whoever built the change must not be the one to review it.
It is done when `ticket-tracker show <n>` says `in-review` and `ticket-tracker pr-feedback <pr>`
returns the pull request it reported.

Read `Open` in that `body`. Ask its items now, all in one batch, and say in each question that one
left unanswered stays on the pull request. Send the answers to the review agent: it reads
`respond.md` beside the other step files, moves each answered item from `Open` to `Decided` as step
2 there says, and applies them by steps 5 to 7. If that raises a new `Open` item, ask again.

## Finishing

Report in a few lines: the pull request's address, what `make verify` printed, what was tried and what it showed, any criterion left
unticked and why, what is still `Open`, and `ci` as `pr-feedback` gives it now. Do not wait for a
pending pipeline, and do not call it green. The human reviews next: `/ticket respond <n>` for their
comments, `/ticket done <n>` after the merge.
