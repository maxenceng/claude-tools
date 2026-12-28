---
name: domain-modeling
description: Sharpen a bounded context's ubiquitous language while its model changes, in a project with docs/glossary.md, docs/context-map.md and docs/adr/. Use when naming a type or state, settling what a term means, modelling an aggregate, or deciding whether a decision earns an ADR. In such a project use this instead of mattpocock-skills:domain-modeling, which writes a CONTEXT.md.
---

# Domain modelling

For when the model is being changed, not merely read. The files exist already:
`docs/glossary.md` has one section per bounded context, listed in `docs/context-map.md`, and
an ADR is `docs/adr/NNNN-kebab-title.md`, shaped like the lowest-numbered one there.

## During the session

### Challenge the words

Say so at once when a term conflicts with `docs/glossary.md`, when it is vague ("account":
the Customer or the User?), or when the code does something other than what the user just
said. Ask which is right. Test a relationship with an invented edge case; that is usually
where a term everyone thought was settled turns out not to be.

### Leave the coming concepts their words

Before a new name settles, read the open tickets (`${CLAUDE_PLUGIN_ROOT}/scripts/ticket-tracker board`, then
`show <n>`) for the concept that will need the same word. A `PullRequestReviewManager` that only reads a diff takes the
word *review* from the GitHub review that a later ticket submits. That ticket then has to
pick a second-best name or rename this one. Name what the code does now
(`PullRequestDiffManager`). When the screen and the coming concept share an everyday word,
give the screen a glossary row that says which one the code means.

### Check a new name against the words already taken

Before a new type or state gets its name, look the word up in `docs/glossary.md` and in the
screen or context it lives on. A status-columns `ColumnCursor` collides with a `Column` that
already means the screen's halves, and a *folded* column collides with a group the board
already folds. Pick a word with no meaning there yet (`StatusColumnsPlace`, *narrow*). A
glossary drift check only catches a word used two ways after the fact.

The same goes for the words in a user-facing message. An everyday word the glossary has
already narrowed reads as that narrow meaning: "no declared emulator renders this layout"
says something wrong where *declared* is one install kind among several. Say it in words
the glossary leaves free ("no emulator in the intent").

### Keep one word when a value crosses contexts

When one context hands a value to another, both sides name it with the same glossary word.
An adapter that calls an unmatchable id `Other` while the context that judges it says
*opaque* has two words for one concept, and `other` may already mean something else there
(a catch-all family). Rename the side that drifted in the change that adds the crossing, and
give the word a glossary row that names the displaced one. The drift shows only when both
sides' code is read together, which review rarely does.

### Check whether two near-names are one concept at two levels

When two terms look alike, such as *id rules* and *id forms*, or a *policy* and a *rule*, ask
whether one is the other resolved for a single instance: general data valid across a range,
and the subset that applies to this install, this version or this tenant. If so, model them
that way. The resolved one is built from the general one and takes the instance as input
(`id_rules(install)`, not `id_rules()`), and the glossary says how they relate. Two
unrelated types end up with logic that drifts apart, and so does one type used for both levels.

### Update the glossary inline, not in a batch

The moment a term resolves, add or correct its row in `docs/glossary.md`, in the section
for that bounded context — same change, not a follow-up pass.

`docs/glossary.md` is a glossary, never a spec, a scratchpad, or a place to park an
implementation decision. If what you're about to write is "why", it's an ADR, not a
glossary row.

### Offer an ADR sparingly

Offer one only when all three hold:

1. **Hard to reverse** — the cost of changing your mind later is real.
2. **Surprising without context** — a future reader, or agent, will wonder why it's this
   way.
3. **The result of a genuine trade-off** — there were real alternatives, and one was
   picked for specific reasons.

Missing any of the three, skip it — most decisions aren't ADRs, and an ADR ledger nobody
trusts is as useless as a glossary nobody trusts. When you do write one, follow the
existing shape (context, decision, consequences) and let `scripts/check-adr-numbers.py`
catch a collided number rather than hand-picking one under time pressure. Then run
`make adr-index`: the ADR index is generated, and `make adr-check` fails until it lists the new one.

State a decision as a rule of its own, not as a copy of how some tool happens to be set up today.
"A folder's `README.md` comes first" holds in every project. "A folder's `README.md` comes first
because the site is built from it" stops making sense the day the site is reconfigured, or in a
project that has no site. Give the tool as the reason in *Context*, and keep it out of the rule in
*Decision*.

When an ADR names the check that holds its rule, describe the check by what it reads, not by the
behaviour it is meant to secure. "The architecture test fails when a bound action name has no
handler" is something a reader can verify against the test; "the test keeps every key working" is
a promise the check does not make, and the next person trusts it for more than it covers.

When a decision rests on how a library behaves rather than on its documented interface — which element
it listens on, which state it reads at a press — the ADR lists each such behaviour, not only the one
that prompted it, and its *Consequences* say which change in a library upgrade the tests would catch
and which they would not. An upgrade that breaks an unlisted one breaks the decision with nothing
pointing at why.

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills)'s `domain-modeling`
(MIT), retargeted at this repo's existing glossary/ADR conventions instead of introducing
a competing `CONTEXT.md` format.
