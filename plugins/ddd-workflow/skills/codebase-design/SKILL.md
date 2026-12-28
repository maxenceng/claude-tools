---
name: codebase-design
description: Module-shape rules for a ddd-* project, on top of the deep-module vocabulary. Use when widening a port or shared interface, adding a second similar method, extracting a shared helper, composing a command from several steps, or writing a backup, rollback or dry run of another module's writes.
---

# Module shape in a hexagonal codebase

The vocabulary (module, interface, depth, seam, adapter) and its general principles are those
of `mattpocock-skills:codebase-design`; load that one to design an interface from scratch or
to deepen a cluster of modules. These rules come on top, and read without it: a *seam* is
where a module's interface lives, and a module is *deep* when much behaviour sits behind a
small one. Say seam, not "boundary", which here means a bounded context.

`ddd-backend` fixes the aggregate, port and adapter shape. A port is a seam; these rules are
about what sits behind it and who decides what.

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

Vocabulary from [mattpocock/skills](https://github.com/mattpocock/skills)'s `codebase-design`
(MIT), after John Ousterhout's *A Philosophy of Software Design*.
