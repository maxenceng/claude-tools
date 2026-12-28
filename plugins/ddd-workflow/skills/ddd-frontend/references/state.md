# State shapes and stateful pieces

For a state written by hand, a set of named values, or anything that keeps state and acts on it.

## State shapes

A state the project writes by hand — a screen's four states, a connection's phases — is a
set of classes discriminated by an enum `kind`, not a union of object literals. The union
of the classes keeps `switch` narrowing; each class answers the questions its callers ask
(`isReady()`, `shown()`), so no caller compares a kind to reach a field. Behaviour is a
prototype method, not an arrow field, so two equal states compare equal.

- A closed set of names that means something (an action, a cause, a panel, a kind of
  comment) is an enum, compared and passed by its members, never a union of string
  literals. Lint refuses the union outside `src/design-system/`. A design token prop stays a
  literal union: it names a token, not a meaning.
- Generated types stay plain objects. A store turns a response into a state class at the
  boundary.

## Stateful pieces

Anything that keeps state and acts on it — a store, a controller, the client, a key
handler, a test fake — is a class with private fields and methods. It is never a factory
that returns an object of closures over its local variables. A factory hides its state
where neither a type nor a test can name it, and it keeps growing: the first one becomes
the 300-line closure every feature is added to. A named helper sits at module level, never
inside another function. A callback passed inline (a listener, a `map`, a JSX handler)
stays an inline arrow.

A method passed as a value loses its `this`, so wrap it in an arrow where it is handed over
(`useSyncExternalStore((l) => store.subscribe(l), () => store.snapshot())`).

ESLint enforces both, tests included for the nested functions (`lint.md`).
