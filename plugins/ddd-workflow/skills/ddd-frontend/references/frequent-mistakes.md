# Frequent mistakes

Read before a self-review.

- An inline query key array instead of the `<context>Keys` factory.
- `any` instead of `unknown` and narrowing — the compiler stops helping exactly where the
  shape is in doubt.
- A redeclared API type — a hand-written copy of what the generated client already says,
  which drifts silently.
- An error screen for a 404 — "not there yet" is a normal state, not a failure.
- A test that mocks `api.GET` — it proves the mock, not the request or the error mapping.
- A component that fetches and renders in one function past one screen — split the hook
  (or an `Outcome`-style child) from the presentation, as `CoursePopularity.tsx` does.
- A comment, in JSX or above the component — the explanation goes in a name, a test or an ADR.
- A string literal shown to a user, including a fallback (`detail ?? 'Something went
  wrong'`) — it is copy, so it is a key.
- A `className` on a raw element in a screen — compose primitives, and extend one when
  none fits.
- An inline condition or a magic status number in a component (`title.trim() !== ''`,
  `error.status === 404`) — name it as a predicate in `queries.ts` or `problem.ts`.
- A shared primitive still named for its first caller (`TicketList` rendering documents
  too) — rename it for what it renders when the second caller arrives.
- A new token prop typed `string` instead of a literal union — the compiler accepts any
  value, and the copy rule reads every literal passed to it as copy.
- A set of values with a meaning written as a string union outside the design system
  (`'diff' | 'comments' | 'files'`) — it is an enum.
- A CSS Module class named after another primitive (`.pane` when `Pane` exists) — name it
  for its role in this one.
- A frame-dependent primitive exported from the design system — any screen can render it
  outside the frame that makes it work.
- A hand-kept list of aliases renaming generated types — import the generated name.
- A bare `z-index` in a primitive's stylesheet — a sticky header then covers a dialog;
  take a layer token.
- A long list whose rows take the list, or a callback rebuilt every render, as a prop —
  every cursor move re-renders every row.
