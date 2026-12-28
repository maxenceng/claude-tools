# Application layer

Where a rule ends up when it leaves the aggregate, beyond the conditional in a service.

A rule escapes the aggregate outward too: a client deciding something the context should decide.
Once a second client — another frontend, a CLI, a second screen — would repeat a decision
(which action to offer, where to resume), move it into the context and serve the answer
through one use case both clients call. Do this even when the ticket said "no backend
change", and record the reversal in an ADR. Two copies of a rule in two clients drift
apart the first time the rule changes, and nothing fails when they do.

A rule about whether input is valid at all escapes in another direction: into the one use
case that happened to need it first. If only `apply` refuses two settings that contradict
each other, `check` and `report` accept the same input and describe a state that `apply`
will never reach. Refuse at the place where the input becomes a domain object (the
aggregate's constructor or the factory that loads it). Every use case then sees the same
refusal, worded the same way. The use case that writes can keep its own check as well,
because the aggregate is the last place that can still refuse. Keeping that check is fine.
Having nothing in the shared place is the bug.

When one check depends on another input, an input already refused for its own reason
counts as present for the checks that follow. A loader that refuses an unparsable
`emulators/pcsx2.toml` and then also reports "no emulator renders layout `ps2`: add a file
for pcsx2" gives two problems for one cause, and the second tells the user to create a
file that is already there. Carry the refused inputs alongside the accepted ones and let
dependent checks look through both, so one cause gives one problem.
