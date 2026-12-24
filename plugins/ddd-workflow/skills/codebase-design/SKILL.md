---
name: codebase-design
description: Shared vocabulary for designing deep modules — a lot of behaviour behind a small interface. Use when designing or improving a module's interface, finding deepening opportunities, deciding where a seam goes, making code more testable or AI-navigable, or when another skill needs the deep-module vocabulary.
---

# Codebase design

Design **deep modules**: a lot of behaviour behind a small interface, placed at a clean
seam, testable through that interface. Use this language wherever code is being designed
or restructured. The aim is leverage for callers, locality for maintainers, and
testability for everyone.

This is a vocabulary layer, complementary to — not a replacement for — the aggregate/
port/adapter shape `ddd-backend` already enforces. A hexagonal port *is* a seam; this
skill is about how deep the module behind it should be.

## Glossary

Use these terms exactly — not "component," "service," "API," or "boundary":

- **Module** — anything with an interface and an implementation. Scale-agnostic: a
  method, a class, a whole bounded context.
- **Interface** — everything a caller must know to use the module correctly: the type
  signature, plus invariants, ordering constraints, error modes, required configuration,
  performance characteristics. Not just the type-level surface.
- **Implementation** — what's inside. Distinct from **adapter**: a thing can be a small
  adapter with a large implementation (a Postgres repository) or a large adapter with a
  small one (an in-memory fake).
- **Depth** — leverage at the interface: how much behaviour a caller, or a test, can
  exercise per unit of interface they have to learn. **Deep** = a lot of behaviour behind
  a small interface. **Shallow** = the interface is nearly as complex as the
  implementation.
- **Seam** *(Michael Feathers)* — where you can alter behaviour without editing in that
  place: the location a module's interface lives at. Never "boundary" — that word is
  taken by DDD's bounded context.
- **Adapter** — a concrete thing satisfying an interface at a seam. Names the *role*
  (what slot it fills), not the substance.
- **Leverage** — what callers get from depth: more capability per unit of interface
  learned.
- **Locality** — what maintainers get from depth: bugs, changes and knowledge
  concentrate in one place instead of spreading across callers.

## Deep vs. shallow

A deep module — small interface, a lot behind it — pays for itself every time it's
called or tested. A shallow one — interface almost as large as the implementation — is
often just a pass-through, and every caller pays its full cost to learn it for little
behaviour in return.

When shaping an interface, ask: can the number of methods shrink? Can the parameters
simplify? Can more complexity move inside?

## Principles

- **Depth is a property of the interface, not the implementation.** A deep module can
  be internally composed of small, swappable parts — they're just not part of the
  interface. A module can have **internal seams**, private to its own tests, as well as
  the **external seam** at its interface.
- **The deletion test.** Imagine deleting the module. If complexity vanishes, it was a
  pass-through. If it reappears across N callers, the module was earning its keep.
- **The interface is the test surface.** Callers and tests cross the same seam. Wanting
  to test *past* the interface usually means the module is the wrong shape.
- **One adapter means a hypothetical seam. Two adapters means a real one.** Don't
  introduce a seam unless something actually varies across it.
- **A helper moves into a shared module when its second user arrives, not before.** With
  one user, keep it beside that user (removing a Qt array item stays in the one adapter
  that edits Qt arrays). The second user is the moment to move it, before that user
  copies it; the two callers then show what the shared interface really needs.
- **Depth is not size.** A deep module that has grown one class saying several things
  (a schema writer that states the envelope, maps types, owns shared definitions, and
  builds nodes) splits by what each part says. The interface stays the same, and the
  parts become internal seams.
- **One declaration per member, not N parallel registries.** When every group adds itself
  to several lists kept in step (its methods to one, its inputs to a second, its
  notifications to a third), the shared module repeats itself once per kind and a group
  can be half-registered. Give each group one value declaring all of its parts, and
  merge those values in one place.
- **Two similar methods say which input goes to which.** When an interface has two ways to
  do nearly the same thing (staging content for one game, placing content for all), route by
  a property the input already declares, such as its scope, and write that rule on both
  methods. A caller that tries one and falls back to the other cannot tell "wrong method"
  from a real failure.
- **Fold overlapping methods in the change that added them.** A change that widens an
  interface often leaves two methods answering one question (a flag for "several files?"
  beside the method that returns the files, a list of warnings beside the check that
  refuses). Let one method return the whole answer before merging: each adapter written
  later makes the same narrowing cost more.
- **The caller words what only it knows.** A refusal from below the seam carries the facts
  (the target is running, its process list could not be read) and names nothing the caller
  owns: no command flag, no screen, no route. The command that owns `--force` writes "go on
  with `--force`". An adapter that names the flag ties every caller to one command's options,
  and the next command that reuses it shows the wrong advice.
- **The composition root passes values; it decides nothing.** When one module's result
  steers another (whether a display profile is docked, whether a frontend toggle blocks a
  write, which player counts as handheld), the module that owns the fact decides it and
  returns the verdict. The entry point that wires the modules hands that verdict on as a
  value, or as a function when only the receiver knows the keys to ask about. A rule written
  in the wiring has no tests of its own, is copied by the next command that needs it, and
  makes modules depend on each other through the entry point.
- **Each step of a composed command is gated by its own preconditions.** When one command
  runs several features in turn (write the config, then fix the bindings, then start), each
  step checks what *it* needs and is skipped alone when that is missing. Gating every step on
  the union of all their checks lets one unrelated failure, such as a bad display option,
  cost a step that never reads the display. The command's own checks decide only whether the
  command runs at all.
- **Stage a replacement; settle it only once every later step holds.** When a command
  replaces something it keeps as the way back (the previous build in a rollback store, the
  last good backup), write the new one beside the old and swap it in by one rename after
  the steps that follow have succeeded. Deleting the old one first means a later failure,
  such as a config write that fails after the build was swapped, loses the only way back
  to a state that worked.
- **To undo what a module writes, ask that module for its plan.** A backup, dry run or
  rollback covering another module's writes takes the paths from that module (the plan it
  would stage) and gets them as values, never from a second list of the files it is
  believed to touch. The copied list misses whatever the writer gains later (content
  placed beside the config, a folder placed whole), and nothing fails until someone needs
  the backup.
- **A pass that repeats until things settle remembers what it handled.** A sweep run again
  while work is still arriving (new downloads, a queue filling up) records each item it
  has dealt with and skips it on later passes. Judging "still to do" by what is still on
  disk fails when disposing of an item failed (the Trash or the failed folder could not
  take it): the item is handled again on every pass until the run's cap ends it.

## Designing for testability

1. **Accept dependencies, don't create them.** `processOrder(order, paymentGateway)`,
   not a function that `new`s its own `StripeGateway` inside.
2. **Return results, don't produce side effects.** `calculateDiscount(cart): Discount`,
   not `applyDiscount(cart): void` mutating `cart.total` in place.
3. **Small surface area.** Fewer methods means fewer tests to write; fewer parameters
   means simpler test setup.

## Relationships

A **module** has exactly one **interface**. **Depth** is measured against that
interface. A **seam** is where the interface lives. An **adapter** sits at a seam and
satisfies the interface. Depth produces **leverage** for callers and **locality** for
maintainers.

## Rejected framings

- **Depth as implementation-lines ÷ interface-lines** (Ousterhout) — rewards padding the
  implementation. Depth-as-leverage is used instead.
- **"Interface" as a language's `interface` keyword or a class's public methods** — too
  narrow; interface here is every fact a caller must know.
- **"Boundary"** — overloaded with DDD's bounded context. Say **seam** or **interface**.

## Going deeper

- Deepening a cluster given its dependencies: read `references/deepening.md` first — it
  covers dependency categories (in-process, local-substitutable, ports & adapters, true
  external) and testing a deepened module without layering old tests on top of new ones.
- Exploring alternative interfaces for a chosen candidate: read
  `references/design-it-twice.md` first — it covers the parallel-sub-agent pattern for
  designing the same interface several radically different ways before picking one.

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills)'s
`codebase-design` (MIT); vocabulary derives from John Ousterhout's *A Philosophy of
Software Design*.
