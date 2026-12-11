# Frequent mistakes

Anaemic aggregates — fields and accessors with the logic in a service. This is the
default failure mode of this architecture and no test catches it.

Reaching for an interface with exactly one implementation because it feels like good
practice. Ports exist to invert a dependency across a boundary. An interface that
crosses no boundary is indirection with no benefit.

Adding to the shared kernel because a type is needed in two places. Ask whether it is
genuinely one concept or two that happen to share a name today.

Naming things `Helper`, `Processor`, or `Util`. These names appear when the real concept
has not been found yet, and they persist long after it has. `<Aggregate>Manager` is the
one exception and only in its narrow sense — a domain service holding a required
ordering. A `Manager` that has grown methods unrelated to that ordering has stopped
being one and is hiding a concept that still needs a name.

Wiring one manager into another because both are already there and the second one already
does most of what the first needs. It reads as reuse and costs little to write, which is
exactly why it recurs: a manager needing another manager's decision is a real, common shape,
not a one-off. Take the other manager's port directly and re-implement the small decision
instead — a few duplicated lines is cheaper than a manager whose own correctness now depends
on a sibling's. Reach for the `*ApplicationService` composition only once that duplication
would itself be worth avoiding.

Adding a rule to `ArchitectureTest` for something ArchUnit cannot see. It reads bytecode,
so anything the compiler erases is invisible to it: imports, generic type arguments, and
`SOURCE`-retention annotations — which is every Lombok annotation. Naming `lombok..` in a
package-based rule passes on a domain built entirely of `@Getter`, because the annotation
is gone by the time ArchUnit looks. Rules about those need a test that reads source. The
bar for writing one is not "ArchUnit made this awkward" but "ArchUnit cannot observe this
at all".

Trusting a rule that has never been seen to fail. A rule that reads as protection and
gives none is worse than no rule, because the next reader stops looking. Break the thing
it forbids, watch the build go red, then put it back. This takes a minute and is the only
evidence that the rule works.

Guarding a vendor field against a value the vendor has never actually been observed to
send — an out-of-range percentage, a malformed shape — because a neighbouring field
genuinely needs the guard. The neighbour's guard earned its place with evidence; this one
borrows the shape without the evidence and reads as equally justified. If a bounded domain
type already refuses the value on construction, let it: failing loud is a legitimate
answer, and a silent-skip guard built for a case nobody has seen is speculative surface
area, not a fix.

Removing every such guard on "unevidenced" alone, without checking what removal does to
the failure. Two shapes don't fit the pattern above, and look identical to it until
checked: a guard whose own effect is already to fail loud rather than skip or narrow
silently — one protecting a cached value from being read back as valid, say — where
removing it trades one clear, attributable failure for a quieter or misattributed one, not
for a louder one; and a guard over a field the domain already treats as optional, where the
malformed case collapses to the same accepted absent-value outcome an ordinary missing one
already produces — removing it turns an accepted outcome into a new exception, the reverse
of the fix. "No evidence this happens" is the trigger for asking whether a guard earns its
keep, never the answer by itself — ask what removing it does to the failure before removing
it.

Letting an adapter perform the side effect its caller should decide. An adapter that opens a
file, edits it and writes it back has also decided *that* it may write, and the safety check
that belongs with that decision (is the file in use, is this a dry run) ends up duplicated in
every adapter or missing from some. Have the adapter stage the change and return it, for
example the edited contents of each file it touched, and let the use case check its
preconditions and commit the write in one place. The adapter still owns the format; the use
case owns the decision.

Folding "nothing configured to check" and "the check failed" into one result. A probe that
returns `Unknown` both when no rule was declared and when the system call failed gives its
caller no way to warn about the first and refuse on the second. These are different facts with
different fixes: one is the user's setup, the other is the environment. Give each its own
variant and let the caller set the policy for each.

Listing in a shared type what each implementation needs. A value handed to every adapter,
such as the machine's environment, that keeps only the variables named in a constant of its
own makes each new adapter edit that constant, and a forgotten name reads as a variable the
user never set. Hand over the whole environment and let each adapter read its own names. The
shared type then knows nothing about its readers, and a test can set any variable.

Saving a file that does not exist yet by a different path from one that does. The replace is
careful (write a sibling, then rename it over the target) while the first save creates the
file in place, so a crash midway leaves a truncated file its reader takes for a real one. Send
both through one save: create the missing folders, write the sibling, rename. Test the first
save as well as the replace.

Reading a member with no modifier as public. A request such as "make every public member
explicit" or "no public static string" is about members that really are public. Taken
literally against every member that has no written modifier, it becomes a codebase-wide
rewrite: interface methods gain `public`, package-private fields gain a modifier nobody
asked for, and the review discards the work. A member with no modifier in a class is
package-private. Only an interface member is implicitly public. Before scoping the
change, list the members that really are public and confirm the ask against that list.

Documenting an intention rather than the code. A comment that states a rule the code
does not enforce is worse than silence: it is believed, and it stops the reader from
checking. If the invariant is real, enforce it; if it is not enforced yet, say exactly
where it is and is not.
