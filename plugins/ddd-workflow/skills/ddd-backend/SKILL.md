---
name: ddd-backend
description: Conventions for writing backend code in a DDD/hexagonal Spring Boot project — adding a bounded context, modelling an aggregate, declaring ports and adapters, and testing each layer. Load before writing or restructuring backend code.
---

# DDD backend conventions

The house decisions that neither the build nor good practice would tell you. The project's
`CLAUDE.md` lists the hard rules and `ArchitectureTest` and `ModularityTest` enforce them: run
`make arch` and read the failures instead of checking a list by eye.

## Read the neighbour first

Before writing a type, open its counterpart in the most established context and match it,
including what it *does not* do: if no manager validates its arguments, the new one does not
either. Where the code and this document differ, the code wins. Name the file you matched when
you report back, so the check is visible.

## Read what the work needs

| Before you write | Read |
|---|---|
| an aggregate, value object, domain service or use-case input | `references/modelling.md` |
| a use case, or a rule more than one use case or client needs | `references/application.md` |
| a controller, a persistence adapter, or one that runs a program | `references/adapters.md` |
| a route, a request or a response | `references/http-contract.md` |
| a client of a vendor's API | `references/outbound-clients.md` |
| work started by a schedule (a Temporal workflow) | `references/workflows.md` |
| a test | `references/tests.md` |
| Java beyond a few lines | `references/idioms.md` |

Before a self-review, read `references/frequent-mistakes.md`.

## Adding a bounded context

Create the package with `@ApplicationModule` on its `package-info.java`, then `domain`,
`application` and `infrastructure.{primary,secondary}`. Add its row to `docs/context-map.md` and
its terms to `docs/glossary.md` in the same change. Do not add to the `shared` or `error` kernel
to avoid exposing something.

**A context holds only its core.** When a feature touches the host's aggregate through one call —
a run, its history, a vendor client, then a single write of the result — it is a context of its
own that calls the host. Propose the split while the ticket is refined.

## Reaching another context

A context exposes three kinds of package, each `@NamedInterface`, and nothing else:

| Package | Holds | Used for |
|---|---|---|
| `published` | ids and value types both sides name | naming the other context's things |
| `infrastructure.query` | a plain bean that answers | reading what the other context holds |
| `infrastructure.command` | a plain bean that writes, and what it is asked with | changing what the other context holds |

- The caller declares a port in its own words. A driven adapter in its `infrastructure.secondary`
  implements that port by calling the bean and translating with an exhaustive switch.
- A type moves into `published` with its first reader in another context, never ahead of it.
- A command takes a `*Payload` (`*Request` is HTTP's), whose `toDomain()` feeds the same
  `*ApplicationService` a route calls, so there is one write path. It is sealed, with one record
  for every kind it will plausibly need.

## Modelling

- **Aggregates** are immutable records with a builder; a change returns a new instance. The
  constructor checks what is true of every instance, the method checks the transition, even when
  a caller already did.
- **Value objects** wrap **one** attribute, never take a port, and validate without coercing:
  reject a non-canonical form, do not trim it.
- **Every domain type with more than a couple of fields has a hand-written builder**, except a
  value object and a domain service.
- **No static factory on a composite or sealed type.** The adapter that read the raw input picks
  the variant. A one-value type may parse its value (`fromWord`).
- **One field sometimes absent** is nullable behind an `Optional<T>` accessor. **Several that vary
  together** are a `sealed interface`, as are two `Optional`s that must agree.
- **A sealed type has a variant carrying data.** A set of empty records restates an enum or a
  boolean that already exists.
- **Methods take domain types**: no `Instant`, `String` or `Duration` in the signature of a manager,
  application service, aggregate or value object. The application service reads the clock and
  passes it down.
- **A field only one kind has gets that kind's own request, change type and route.** Behaviour that
  varies by kind is abstract on the sealed base; a `*Factory` creates first instances.
- **Domain services** are `<Aggregate>Manager` records holding ports only, never another manager.
  They fix an ordering, cheapest check first. When a manager needs another's decision, take that
  manager's port, or compose both in the `*ApplicationService`.
- **A value object built from configuration** is built where it is used, not cached at startup.
- **Name the concept**, not the first implementation (`StoreReviewsPort`) and not the shape
  (`KittyConfigKey`, not `ConfigKey`).
- **A design that needs the operator to avoid an ordinary configuration is a model bug.**

## Application layer

Application services load, call one method, save and return the aggregate. A conditional that
encodes a policy belongs on the aggregate. A decision a second client would repeat moves into the
context; whether input is valid at all is refused where it becomes a domain object, not in the
first use case that needed it.

## Adapters

- Persistence is `<Aggregate>Entity` (`create(...)`, `toDomain()`), `Jpa<Aggregate>Repository` and
  `<Aggregate>Repository`, which implements the port. Name every driven adapter for its port, not
  its technology.
- The database mints ids. Writes go through JPA `create`/`update`, never `nativeQuery`, with
  `saveAndFlush` where a constraint is translated.
- An adapter maps and never computes: a sum, a pick or a clamp is a domain factory it calls with
  the raw values.
- Whether another context's id exists is checked by the adapter that writes the row, through that
  context's `query` bean.
- Before writing a protocol (OAuth, JWT) or a transport workaround, look for it in Spring or a
  maintained library.

## Errors

A domain exception extends `DomainException`, is named after the rule, and declares a
`DomainErrorStatus`, which the one global handler maps to HTTP:

- `CONFLICT`: the request is fine and the state is not, so it may work later.
- `INVALID`: the request is wrong however the state changes.
- `NOT_FOUND`: the thing asked for does not exist.
- `UNAVAILABLE`: something the request depends on did not answer.

Its message is sent verbatim as the response's `detail`, so write it for that reader and put
diagnostics in the cause. It claims only what the check can observe. `AssertionException` guards
types and answers `400`.

## Unit tests

No Spring context: a rule that needs one is in the wrong layer. A test calls an action and
compares with a named fixture; one that reads back what it constructed proves nothing. Assert an
exception's type, and its message only where that tells two cases apart.

## Java idioms

- No `var`, no cast where `instanceof` with a pattern works, `_` for a binding the arm ignores.
- No mutation: a stream, not an accumulator, a `return switch`, not a local reassigned in the arms.
- No `List.copyOf`, `Set.copyOf` or `Map.copyOf` of a collection a class was given.
- No `Optional.get()` or no-argument `orElseThrow()`; `map` into what uses the value.
- A text block or `formatted`, never `+`. A literal is a `private static final` constant, except in
  an annotation, an exception message, an `Assert` field or a `formatted` template.
- Ask a named question (`isEmpty`), never compare a count to `0`.
- A new compiler warning on a touched line is a defect of the change.

## Comments

Comment the decision, not the mechanics, in two lines at most, and cite the ADR where one carries
the reasoning. A `deferred:` comment names a limit someone chose and what would justify closing it.
`references/comments.md` has the examples.

## Frequent mistakes

`references/frequent-mistakes.md` explains each. The ones that keep coming back: a rule never seen
to fail, an `ArchitectureTest` rule about something bytecode does not hold, a guard against a
vendor value nobody has observed, and reading a member with no modifier as public.
