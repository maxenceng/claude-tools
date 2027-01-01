---
name: ddd-frontend
description: Conventions for writing frontend code in a DDD project's React + TypeScript client — a context's folder, its queries, error states and tests against the generated OpenAPI client, screens composed from the in-house design system, copy through i18n, and the lint that enforces both. Load before writing or restructuring frontend code.
---

# DDD frontend conventions

`src/architecture.test.ts`, the type checker and ESLint enforce the hard rules. This document covers
what they cannot check.

## Read the neighbour first

Before writing a query, a component or a test, open its counterpart in `src/training/` and copy its
shape, including what it does not do. Where the code and this document differ, the code wins. Name
the file you matched when you report back.

## Read what the work needs

| Before you | Read |
|---|---|
| add a context, share code, or name an API type | `references/structure.md` |
| write a query hook or a mutation | `references/queries.md` |
| render a failure | `references/errors.md` |
| add or extend a primitive or a token | `references/design-system.md` |
| lay out figures, tables or a dashboard | `references/data-display.md` |
| write a store, a controller, a state type or a set of named values | `references/state.md` |
| handle keys, measure text, or draw a long list with a cursor | `references/interaction.md` |
| add a namespace, a language or a key with a value in it | `references/i18n.md` |
| write a test | `references/tests.md` |
| disable or add a lint rule | `references/lint.md` |
| build from an approved prototype | `references/prototypes.md` |
| review your own change | `references/frequent-mistakes.md` |

## Structure and the API

- One folder per backend bounded context, named exactly like it. It never imports another context,
  nor `App.tsx` and the other files that compose contexts.
- The generated client is the whole truth about the API. Never edit `src/api/generated/`, and never
  read backend source to answer an API question: if the types do not answer it, the schema is
  incomplete, so say so.
- Regenerate in two steps with the backend running (`make run`): `make openapi`, then
  `make openapi-client`. A field that is `undefined` at runtime while the types insist it exists is a
  stale schema.
- Name an API type with `Schema<'Name'>`. Never redeclare or rename it.
- Never re-derive a rule the domain owns, such as whether a thing is overdue. The response carries it
  as a field; a missing field is a backend change.

## Server state

- TanStack Query owns server state and `useState` local state. Never copy query data into `useState`.
- One hook per read in `<context>/queries.ts`, named `use<Thing>`, with an explicit
  `UseQueryResult<Schema<'…'>>` return type. Its key comes from `<context>Keys` and its call goes
  through `unwrap`. Components never call `api`.
- `enabled` and `retry` take named, exported, unit-tested functions.
- Never retry an answered request automatically, whatever its status.
- A refetch never moves the user's scroll or selection. A failed one keeps the last answer shown, with
  the failure beside it.
- A state a user would share or come back to (a filter, a tab, the page) lives in the URL's search
  params.

## Errors

Read a failure only through the predicates in `src/api/problem.ts`, and map each status to a state:

| Status | Render |
|---|---|
| 400 | `rejectionOf(error)` as the field's `TextField` `error` |
| 404 | a neutral `Text tone="muted"`, no `Alert` |
| 409 | why, and what to do next |
| 5xx, network | an `Alert` with `detailOf(error)`, or a translated fallback, and a Retry `Button` |

After a failed write, offer Retry only when the write is known not to have landed. Otherwise read the
state again and show what is there.

## The four states

Every screen that reads the server renders and tests **loading**, **empty / not found**, **error** and
**populated**, plus **idle** where the query waits on input. Idle claims no result.

- **Loading** holds the populated layout: placeholders at their real size with labels and headers
  shown, no shimmer. A single lookup's `Status` line is enough. Each later lookup shows it again, so
  no `keepPreviousData`.
- **Empty** keeps the region's frame and heading and adds one sentence saying what belongs there, with
  the action that fills it where there is one.
- **Error** renders inside the region that failed, never as a whole-screen replacement.
- **Zero is data, absence is not**: a real zero prints as `0`, a missing value is a muted dash.
- **Counts follow the view**: a count beside a filter or tab is computed from the rows in that view.

Results sit in an always-mounted `aria-live="polite"` region.

## Design system and appearance

- Screens compose primitives from `src/design-system/`. When nothing fits, extend a primitive or add
  one in the same change, and never restyle in the screen.
- `tokens.css` holds the only raw values, layers (`z-index`) included. A new colour pair meets WCAG AA:
  4.5:1 for text, 3:1 for large text and marks.
- A primitive takes one prop per visual axis, typed as a literal union: never a boolean mode, `string`
  or a `className`. It owns its accessibility and is named for what it renders.
- Semantic HTML in the screen's own structure, and everything interactive reachable by keyboard.
- A state is never told by colour alone.
- Appearance follows the ticket's *Design direction*. An approved prototype is the spec. Do not restyle
  anything outside the ticket.
- Navigation starts as a top bar; a sidebar is earned by more than about seven destinations.

## Copy

Every word a user reads comes from `t()`, in the context's namespace, with the key in every language in
the same change. This holds for a product with one language too. Keys say what the text is for, values
are interpolated, and the server's `detail` is shown as sent.

## Code

- What keeps state and acts on it is a class with private fields, never a factory returning closures.
  A named helper sits at module level.
- A set of values with a meaning is an enum. A token prop stays a literal union.
- Name a condition instead of writing it inline, and use `unknown` with narrowing, not `any`.
- Write no comment, TSDoc included:
  `${CLAUDE_PLUGIN_ROOT}/skills/ddd-backend/references/comments.md`.
- Fix the code, not the lint rule. A disable is the last resort and states its reason after `--`.

## Tests

- MSW intercepts at the network. Never mock `api`, the client module or a hook.
- One test per state, named for what a user sees, found by role and label, asserting the English copy,
  with a fresh `QueryClient` each.
- jsdom lays nothing out: tick a criterion about how a screen looks only after a screenshot shows it.

`make fe-check` and `make fe-lint` are the fast loop; `make fe-ci` is what CI runs.

## General React advice

For what this document does not cover, invoke `vercel-react-best-practices` and
`vercel-composition-patterns` when they are installed; if not, say so once and continue. Their Next.js,
Server Component and server-side fetching rules do not apply to this Vite single-page app.
