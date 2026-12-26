---
name: domain-modeling
description: Actively challenge and sharpen a bounded context's ubiquitous language as you design — catching drift, inventing edge-case scenarios, and writing resolved terms into docs/glossary.md and decisions into docs/adr/ the moment they crystallise, not in a batch afterward. Use when discussing terminology, modelling an aggregate, or a decision is hard to reverse and surprising without context.
---

# Domain modelling

The *active* discipline, distinct from the one-line habit of reading `docs/glossary.md`
for vocabulary that any skill already does. This is for when the model is being changed,
not merely consumed.

This project already has the file conventions — `docs/glossary.md` (one section per
bounded context, listed in `docs/context-map.md`'s table), `docs/adr/NNNN-kebab-title.md`
— match the shape of the lowest-numbered ADR already there, the same "read the neighbour
first" habit `ddd-backend` uses for code. This skill is the behaviour on top: when to
challenge a term, when a decision earns an ADR, and doing it inline instead of batching
it up.

## During the session

### Challenge against the glossary

When the user uses a term that conflicts with `docs/glossary.md`, say so immediately:
"the glossary defines cancellation as X, but you seem to mean Y — which is it?" Silence
here is how two names for one thing start coexisting, which the glossary itself calls out
as the failure mode to avoid.

### Sharpen fuzzy language

When a term is vague or overloaded, propose the precise one. "You're saying 'account' —
do you mean the Customer or the User? Those are different things, and the glossary
should say which."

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

### Discuss concrete scenarios

When a domain relationship is on the table, stress-test it with a specific edge case.
Invent scenarios that force precision about where one concept ends and another begins —
this is usually where a term everyone thought was settled turns out not to be.

### Cross-reference with code

When the user states how something works, check whether the code agrees. Surface the
gap plainly: "the code cancels entire Orders, but you just said partial cancellation is
possible — which is right?"

### Update the glossary inline, not in a batch

The moment a term resolves, add or correct its row in `docs/glossary.md`, in the section
for that bounded context — same change, not a follow-up pass. A glossary updated later
documents what survived the session, not what the words actually mean, which is the
failure the file's own header warns against.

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
