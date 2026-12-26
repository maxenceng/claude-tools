---
name: ddd-backend
description: Conventions for writing backend code in a DDD/hexagonal Spring Boot project — adding a bounded context, modelling an aggregate, declaring ports and adapters, and testing each layer. Load before writing or restructuring backend code.
---

# DDD backend conventions

The hard rules are enforced by `ArchitectureTest` and `ModularityTest`. This document
covers the things a test cannot check: where a concept belongs, what to name it, and
which shape to reach for.

## Read the neighbour first

Before writing a type, open its counterpart in the most established context and match
it. A project's real conventions live in its code, not here — this document is general
and the code is specific, so where they differ the code wins. Name the file you matched
when you report back, because that is what makes the check visible rather than assumed.

The question to answer is not "what is a reasonable way to write this" but "how did this
project already write this". A new aggregate copies the shape of an existing aggregate.
A new manager copies an existing manager, including what it *does not* do — if no manager
in the codebase validates its arguments, the new one does not either, and the absence is
the convention. A new value object copies the one next to it, including whether it bounds
its value.

This is the cheapest check available and it catches the failure this document cannot: a
convention that is real, consistent and written down nowhere. Grepping one sibling file
takes seconds; a reviewer explaining the same convention for the third time does not.

## Package layout

```
com.example.<app>.<context>
├── package-info.java              @ApplicationModule
├── domain
│   ├── <Aggregate>.java           aggregate root
│   ├── <ValueObject>.java         records
│   ├── <Aggregate>Id.java         identity
│   ├── <Aggregate>Manager.java    domain service, when ordering matters
│   ├── <Name>Port.java            interfaces the domain requires
│   └── <Rule>Exception.java       named after the rule that was broken
├── application
│   └── <UseCase>ApplicationService.java
└── infrastructure
    ├── primary                    driving adapters: HTTP, CLI, messaging consumers
    └── secondary                  driven adapters: persistence, external APIs
```

A bounded context is a direct subpackage of the application root. Its nested packages
are internal unless one carries `@NamedInterface`: another context can only reach the ids in
its `published` package, or a bean in its `infrastructure.query` / `infrastructure.command`.
This is enforced, so a cross-context import of `training.domain.Course` fails the build
rather than being caught in review.

Two kernels sit outside the contexts and are open modules, so their nested packages stay
visible: `shared` and `error`. `error` holds `DomainException`, `Assert` and the single
global exception handler; `shared` holds application-wide technical configuration such as
the `OpenAPI` bean, under `shared.infrastructure.primary`. Keep both small — anything
that belongs to one context belongs in that context.

## Adding a bounded context

1. Create the package and a `package-info.java` with `@ApplicationModule`.
2. Add `domain`, `application`, `infrastructure.primary`, `infrastructure.secondary`.
3. Expose to other contexts only through the packages *Reaching another context* names.
4. Record the context and its relationships in `docs/context-map.md`, and its terms in
   `docs/glossary.md`, in the same change. Written later, both describe what someone
   remembers rather than what was built.
5. Run `make arch`.

Most of the shape is enforced, not advised. `ArchitectureTest` checks that `@Service`
classes are `*ApplicationService` in `application`, that `@Repository` is in
`infrastructure.secondary`, that `*Request`/`*Response` live in `infrastructure.primary`,
that domain exceptions extend `DomainException`, that domain fields are final, and that
nothing is field-injected but a bean's own `@Value` config. Run it and read the failures rather than checking this list by
eye — and if a rule reports it "failed to check any classes", something was renamed out
from under it.

Do not add to the shared kernel to avoid the exposure step. The shared kernel couples
every context to itself, so each addition costs more than the last.

**A context holds only its core.** Before putting a feature in the context whose aggregate
it ends up writing, count how much of it touches that aggregate. When the answer is one
call — a run, its history, a workflow per vendor, a client, a record of what failed, and
then a single write of the result — the feature is a context of its own that calls the host,
not a growth on the host. Propose the split while the ticket is being refined; found in
review, it moves dozens of files.

## Reaching another context

A context exposes three kinds of package, each `@NamedInterface`, and nothing else:

| Package | Holds | Used for |
|---|---|---|
| `published` | ids and value types both sides name | naming the other context's things |
| `infrastructure.query` | a plain bean that answers | reading what the other context holds |
| `infrastructure.command` | a plain bean that writes, and what it is asked with | changing what the other context holds |

A type moves into `published` with its first reader in another context, never ahead of
it: one published for a later ticket stays in the domain until that ticket reads it.
`ArchitectureTest` can pin this — a published type is read when an outside class depends
on it or calls a method returning it, and its sealed variants, nested builder and the
exceptions it throws count as read with it. A type on an accessor nobody outside calls
still fails.

A bean that writes goes in `command`, never in `query`: a `query` package that changes
state makes its name a lie. The command's argument is a `*Payload` — not `*Request`, which
is kept for what HTTP sends, and not `*Command`, which names the bean. Each payload has a
`toDomain()` into the owning context's internal change type, the way a route's `*Request`
does, and the command calls the same `*ApplicationService` a route does, so there is one
write path and one set of rules. Build every kind the payload will plausibly need now, as a
sealed type with one record per kind, so a later caller adds nothing to the owner.

The calling context never imports `query` or `command` from its domain. It declares its own
port, in its own words — its own model of what it writes — and a driven adapter in
`infrastructure.secondary` implements that port by calling the bean and translating with an
exhaustive switch.

## Modelling

**Aggregate roots** are records with a builder. State changes return a new instance
rather than mutating in place. The aggregate is the last place that can still refuse, so
it re-checks its own rules even when a caller already did. Validate presence and
value-object validity in the compact constructor; a rule about a *transition* belongs on
the method that performs the transition.

**Value objects** are records wrapping **one** attribute, validated in the compact
constructor so an invalid instance cannot exist. A type's name carries what it is a
value of: `EnvironmentVariableValue`, not `VariableValue`; `KittyConfigKey`, not `ConfigKey`.

**Every domain type with more than a couple of fields gets a builder** — hand-written,
never Lombok's `@Builder`, in the shape `Price` and `CastMember` use. Two exceptions: a
genuine value object (one or two positional arguments read fine) and a domain service
whose fields are wired ports, not domain data.

**A value object built from external config** is constructed at its call site, not
cached as a field built once at startup — a misconfigured property should throw the
first time it's actually needed, not at boot.

A value object never takes a port; loading, saving and anything that calls out belong to
the manager.

**A value that is sometimes absent**: one field not always supplied stays nullable
behind an `Optional<T>` accessor. Once more than one field varies together, split into a
`sealed interface` instead. Two `Optional`s that must agree, one present only when the
other is absent, are one sealed type too, in an adapter as much as in the domain.

**A sealed type has at least one variant carrying data.** A set of empty records is just a
flag, and an enum that restates an existing one adds a translation switch with nothing
behind it. If the value collapses from a type you already have (a CI result is the worst
check's outcome), derive it from that type and return `Optional` when there is nothing.
Add a new tag-only type only for a distinction no existing type makes.
Before adding one, name the existing type it is not. A type whose value changes whenever
another type's does is a restatement even without a translation switch. A zoom that ends on
every focus move is a `boolean` plus the focus, not a `Zoom` enum listing the panes.

**A composite or sealed type declares no static factory.** Only its builder builds a
composite, and the adapter that reads the raw input chooses a sealed variant: a
`Title.of(Optional<String>)` that picks `Title | NoTitle` has moved the reader's decision
into the value. A one-value type keeps a factory that parses its one value (`fromWord`).

**Things keyed by their own id are a list, not a map.** When each element already carries
its id, hold a `List<Thing>` and answer `of(id)` with an `Optional`; a `Map<Id, Thing>`
stores the id twice and leaves every caller to unwrap `get` into `Optional.ofNullable`.

**Identities** are records wrapping a `UUID`, one per aggregate.

**Domain services** (`<Aggregate>Manager`) are records taking the ports they need, for a
sequence that must not be reordered or half-copied into a caller. They run the use
case's rules cheapest-first — check what costs nothing before what costs a query.

**Use case input** with more than one part gets a record of its own.

**Methods take domain types.** A manager, application service, aggregate or value-object
method takes no `Instant`, `String`, `Duration` or other JDK value: wrap it in a value
object named for the concept. `boolean`, `List` and `Set` pass as they are. The application
service reads the clock and passes it down.

**A field only one kind has gets that kind's own types.** When one subtype of a sealed
hierarchy gains an attribute, its request, change type and route are its own. Never use a
shared input type that refuses the field at run time for the other kinds.

**Behaviour that varies by kind** is an abstract method on the sealed base. First
instances come from a `*Factory` switching over the sealed input. Not overloads funnelling
into a generic helper that takes a `Class<E>` and lambdas.

**Name the concept, not the first implementation.** A store's score is
`StoreReviewsPort`, parameterised by the store, even while only one store exists.

**A context holds what its name is about.** A cluster of types that reaches the context's
aggregate through one call — an import run, its workflow, its vendor client — is a context
of its own. Propose the split at refine, not at review.

**A design that only works if the operator avoids an ordinary configuration is a model
bug.** Fix the model; do not document the configuration to avoid.

**Ports** are interfaces in `domain`, named for what the domain needs. Only a domain
service holds a port — an adapter that holds one, or depends on another adapter, is a
second place deciding what the use case means.

**A manager depends on ports only, and never on another manager.** Where a manager's own
use case genuinely needs a decision another manager makes, take that manager's port
directly and re-implement the small decision inline, or, where duplicating it would
itself be the bug, wire both managers into the `*ApplicationService` instead.

Read `references/modelling.md` before modelling an aggregate, value object, domain
service, or use-case input — it has the reasoning behind each rule and the trade-offs
this summary drops (the builder exceptions in full, the sealed-type threshold, what a
`Manager` drifting toward carried data means, the `ArchitectureTest`/`AssertTest` rules
that pin these, and the worked examples for domain-type parameters, per-kind types and
the factory shape).

**Exceptions** extend `DomainException`, are named after the rule (`CourseFullException`),
and pass a `DomainErrorStatus` to `super`. See *Errors* below. Its javadoc says what the failure leaves the
caller with when that differs by caller — nothing on a first load, the previous result kept
on a refresh, one item marked failed rather than the whole read.

## Application layer

Application services orchestrate: load an aggregate, call one method on it, save it,
return a result. They hold no business rules.

The reliable smell is a conditional in an application service that encodes a policy.
`if (course.enrolledSeats() >= course.seats().get())` in a service means the rule
escaped the aggregate — move it to `Course.enroll()` and let it throw.

The same rule escapes outward too: a client deciding something the context should decide.
Once a second client — another frontend, a CLI, a second screen — would repeat a decision
(which action to offer, where to resume), move it into the context and serve the answer
through one use case both clients call. Do this even when the ticket said "no backend
change", and record the reversal in an ADR. Two copies of a rule in two clients drift
apart the first time the rule changes, and nothing fails when they do.

A rule about whether input is valid at all escapes in a third direction: into the one use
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

They return the aggregate. That is safe here because aggregates are immutable records,
so an adapter cannot mutate what it is handed. The wire format still stays independent:
the primary adapter owns a response record and maps to it (`CourseResponse.from(course)`).

Where a domain service exists, the application service delegates to it and adds only the
Spring wiring. That looks like duplication and is not: it is the one place the framework
is allowed to touch, keeping the sequencing rule testable without a context.

## Visibility

A member with no modifier is package-private, not public. Before acting on a request to
make public members "explicit", or to narrow them, check which members are actually
public. Reading "no modifier" as public turns a narrow rule into a codebase-wide rewrite
of modifiers.

**A static `String` field is `private`**, in `src/main` and `src/test`. A string constant
reachable from outside its class becomes part of that class's surface without anyone
deciding it should. A `String` constant declared in an interface counts too, because the
language makes it `public static` without the words being written. A `static String`
*method* is not a field and stays allowed.

There is one exception, a **constants holder**: a `final` class with only `static final
String` constants and a private constructor, whose constants are package-private and
never `public`. It exists because an annotation attribute accepts only a compile-time
constant (`@WorkflowImpl(taskQueues = …)`, Feign's `@Param`), so a method or enum cannot
replace it when several classes of one package share the value. Keep the holder in the
package that reads it. A business class never gets the exception. A test that needs one
of its string values declares its own copy, and the stub it sets up still pins what
production sends. A fixture exposes its values through methods, not `public static`
fields.

Enforce it with a test that reads source. Bytecode does not record whether an interface
constant's modifiers were written, and a holder can only be recognised by the shape of
its source.

## Adapters

**Primary** adapters translate an external protocol into a use-case call and back.
Request/response records live beside the controller, not in the domain.

**Every primary adapter reads the same wiring.** When a second entry point appears (a CLI
runner, a message consumer, a sidecar beside the HTTP API), it takes the use cases the first one
already uses. It never builds its own subset with `new`. In Spring the container does this as
long as nothing bypasses it. Without a framework, one composition root builds every context
once and hands the whole set to whichever frontend runs, and an architecture rule refuses a
`*Query`/`*Command` constructor call anywhere else. Two wirings drift: a port gets a different
adapter in each, or a context ends up available to only one frontend.

**Secondary** adapters implement domain ports. Persistence entities are mapped to domain
types, never annotated `@Entity` directly. A context's persistence is three types in
`infrastructure.secondary`:

| Type | Role |
|---|---|
| `<Aggregate>Entity` | `@Entity`, private fields, mutable through setters, with `create(...)` and `toDomain()` |
| `Jpa<Aggregate>Repository` | `extends JpaRepository`, derived queries only |
| `<Aggregate>Repository` | `@Repository`, implements the domain port, maps and translates |

Name a driven adapter for the port it satisfies, not its technology: `NotifierPort` is
implemented by `NotifierRepository`, not `SmtpNotifier`.

Writes go through JPA `create`/`update` port methods, never `nativeQuery`. The database
mints ids, and a type identified by a natural pair (a user and a course) has no id at
all.

A check that another context's id exists happens in the adapter that writes the row,
through that context's `query` bean. It is not in the manager, which has no business
need for it. Where an input came from (an API write, an import) is set by the `toDomain`
that builds it, never hardcoded in the domain.

A secondary adapter maps fields; it never computes over them. A count that adds two of the
vendor's totals and subtracts a third, a pick of the first matching item, a clamp at zero —
each is a rule, so it is a domain factory or method the adapter calls with the raw values
(`SeatCount.free(capacity, booked, held)`). Left in the adapter, the rule is
tested only through a mocked vendor response, and a negative result goes unnoticed.

Read `references/adapters.md` before writing a primary or secondary adapter — it covers
entity field access rules, `saveAndFlush` vs `save`, translating the specific constraint
exception rather than its parent, database-generated ids, and never editing a Liquibase
changeset that has run.

**An outbound client to a vendor's API is a secondary adapter too**, just not persistence's
shape. Read `references/outbound-clients.md` before writing one — it covers the package
placement, the declarative client shape, and the factories every vendor client reuses so the
second one is smaller than the first. Before writing a protocol (OAuth, JWT, crypto) or a
transport workaround, look for it in Spring Security, Spring, or a maintained library; a
class written to get around a library is a sign to change library.

**An adapter that runs an external program** follows two more rules. First, judge the run by
what it should have left, not by its exit status: an installer can exit non-zero on success
(a teardown crash) or zero on failure, so check for the files, rows or state the run was meant
to produce, and treat the exit code and log as the reason given when that check fails. Observe
the real program once before trusting either. Second, a call made only to read something
(`--version`, `--help`, a status probe) can still write: config files, caches, logs, a
first-run setup. Run it with its config, cache and data folders (`XDG_CONFIG_HOME`,
`XDG_CACHE_HOME`, `XDG_DATA_HOME`, or the tool's own override) pointed at scratch, so asking a
question never changes the user's setup, and check the user's folders are unchanged when you
first try it.

Where the trigger is a schedule rather than a request — a nightly re-sync, a batch lookup —
the driving side is a Temporal workflow, not a controller. Read
`references/workflows.md` before writing one. A type that crosses a workflow or activity
boundary has no `is`/`get`-prefixed derived method: Temporal serialises through Jackson,
which writes it as a field and then refuses to read it back.

## Errors

One `@RestControllerAdvice` for the whole application, in
`error.infrastructure.primary`. `ArchitectureTest` fails the build if a second one
appears anywhere else.

A per-context handler looks tidier and is a trap: it has to be remembered when a context
is added, and until someone does, that context's failures leave as 500s. It also cannot
be written without importing the context's internals, which the module boundaries forbid.

So the handler maps a status *enum*, not exception types:

```java
public abstract class DomainException extends RuntimeException {
    protected DomainException(DomainErrorStatus status, String message) { ... }
}

// error.domain — deliberately not HTTP
public enum DomainErrorStatus { NOT_FOUND, CONFLICT, INVALID, UNAVAILABLE }
```

Each exception declares its status where the rule lives, and the handler translates
`DomainErrorStatus` to `HttpStatus` in one switch. A new context is covered the moment
its exceptions extend `DomainException`; nobody has to remember anything.

`DomainErrorStatus` is not an HTTP leak into the domain. The domain distinguishes "does
not exist" from "not allowed right now" for its own reasons, and the same distinction
maps to different codes over different protocols.

Choose the status by what it tells the caller: `CONFLICT` when the request is fine and
the state is not (a full course — retry later and it may work), `INVALID` when the
request is wrong however the state changes.
`UNAVAILABLE` when something the request depends on did not answer — retrying later may
work, and it is nobody's input error.

A `DomainException`'s message *is* the public `ProblemDetail` `detail` — the handler
sends it verbatim — so write it for the person reading the response. Diagnostics (the
request without its query string, the exception type, the upstream status) go in the
cause, and the handler logs the cause of an `UNAVAILABLE` at warn rather than sending it.

A message claims only what its check can observe. A check that re-reads what was just
written, through the same code that wrote it, can see that the data changed underneath or
that the code did not keep it. It cannot see a downstream consumer reject the value, so its
message does not say the consumer rejected anything. A message that blames the wrong party
sends the reader to fix the wrong thing. If the failure that matters is downstream, write a
check that reaches downstream and name it in the message.

`AssertionException` is a separate hierarchy — it guards types rather than business
rules — and the same handler answers `400` for it.

## The HTTP contract

The `@ApiResponse` annotations on a controller are the API contract: the frontend's
client is generated from them, so a wrong code there becomes a wrong type in the
frontend. Every failure code a route can produce comes from the global handler — read
it before writing them, and do not document a code no handler emits.

A response every route shares (the global 400/401/404, `@SecurityRequirement`) goes on the
controller class once; springdoc applies it to every operation. Each route keeps its
`@Operation` and its success schema.

Mark each response record component `@Schema(requiredMode = RequiredMode.REQUIRED)`, or
the generated client types every field optional.

The schema states what the wire carries only when both are produced by the same rules:

- **The declared success type is the returned type.** A route returns
  `ResponseEntity<CourseResponse>`, never `ResponseEntity<?>` or `Object` with
  `@Schema(implementation = CourseResponse.class)` added. The annotation can name a type the method
  no longer returns, and nothing fails. The typed return lets springdoc infer the schema, and the
  compiler enforces it. The same holds for any contract declared away from its handler: bind it
  through a typed declaration the handler answers through (`Method<Payload, View>`), so a wrong
  type does not compile.
- **One set of serialisation rules, read by both.** springdoc reads Jackson's annotations, not a
  custom `ValueSerializer` registered on a module, so a rule written only there is a shape the
  schema never shows. Express it as something the generator reads (`@JsonValue`, `@JsonTypeInfo`
  for a sealed type's discriminator), or, for a protocol springdoc does not describe, generate the
  schema from the code that writes the messages. Do not add a second schema library with one
  override per rule: each override restates a rule, and the copies drift.
- **A shape the generator cannot state fails, not degrades.** `Object`, a raw `Map`, or an
  interface whose implementations serialise differently becomes a free-form object, so the
  client gets `any` where it needed a type. Response records hold none of them. A hand-written
  generator throws on them rather than describing them as a string.
- **A request is read as the schema states it.** Jackson 3, Spring Boot 4's, reads an enum by
  its `toString()` by default (`EnumFeature.READ_ENUMS_USING_TO_STRING`), while the schema lists
  its names. It also reads a `Path` holding a `:` (`/tmp/a:b`) as a URI with a scheme and refuses
  it. Read enums by name and paths through `Path.of`, and pin each with a test that deserialises
  the literal JSON a client sends.
- **A request the schema does not state is refused, not tolerated.** A property the schema does
  not list (`additionalProperties: false`), a `null` inside a list, and a sealed type's missing or
  unknown discriminator are each an invalid request, answered as the 400 the handler already
  emits. A reader that drops what it does not recognise accepts a client the schema calls wrong,
  and a misspelt field becomes a silently absent value. Check the mapper's
  `FAIL_ON_UNKNOWN_PROPERTIES` rather than assuming it, and pin each refusal with a test.

The generated client goes stale silently, because regenerating is two steps and only the
second is obvious:

```
make run              # the schema is read from the live app
make openapi          # writes docs/openapi.json
make openapi-client   # writes the typed client
```

Commit `docs/openapi.json`. Without it there is nothing to diff a drifting client
against, and the drift surfaces as a field that is `undefined` at runtime rather than as
a compile error.

Because it is committed, the capture has to be **stable and portable**, and springdoc's
defaults are neither. Two settings earn their place:

```properties
springdoc.writer-with-order-by-keys=true   # sort keys, or an unrelated edit reorders
                                           # the file and buries the real diff
```

and a relative server URL, set on the `OpenAPI` bean:

```java
.servers(List.of(new Server().url("/")))
```

Left alone, springdoc writes an absolute `http://localhost:8080`, which pins whichever
machine ran the capture and produces a spurious diff on every other one.

The description itself lives in an `OpenAPI` bean in `shared.infrastructure.primary` —
title, description, license, and an **API version distinct from the build version**.
Bumping the Maven version does not change what a client may rely on; a breaking change
to a route does. Only the second belongs in the schema.

Verify a capture by taking it twice and diffing. If the two differ, the schema is not
committable yet, whatever it looks like on one run.

## Unit tests

JUnit 5, AssertJ, Mockito. No Spring context anywhere in a unit test — if a business rule
needs `@SpringBootTest` to exercise it, the rule is in the wrong layer, and that is
diagnostic rather than a hurdle.

Read `references/tests.md` before writing one — it covers placement and naming, why
`src/test` carries no comments, fixture conventions, assertion style, what each layer's
test looks like (including why a bean's `@Value` config is a field, so that `@InjectMocks` can
always build the subject), and what earns a test at all.

- A test calls an action, and the expected value is a named fixture:
  `assertThat(course().enroll(student())).usingRecursiveComparison().isEqualTo(enrolledCourse())`.
  A test with no action reads back what it constructed and proves nothing.
- An exception test asserts the type. Assert the message only where it is what tells two
  cases apart, such as which field was missing.

## Java idioms

- `instanceof` with a pattern and a typed domain exception, never a cast justified by a
  comment.
- A stream, not an accumulator filled in a loop: `toMap` with a merge function,
  `IntStream.iterate` for batches, `reduce` for a fold. Never reassign a local in a loop.
  The aim is no mutation: no `forEach` that adds, no collection handed to a helper to
  fill, and changing state is an immutable value replaced whole.
- A worker loop is `while (!Thread.currentThread().isInterrupted())`, never `while (true)`.
- No local copy of a field unless the field can change between reads in a way that matters.
- No `List.copyOf`, `Set.copyOf` or `Map.copyOf` of a collection a class was given. An input
  that has to hold goes through `Assert`; state handed out is an immutable value replaced whole.
- A text block for a multi-line string and `formatted` for interpolation. Never `+`.
- A string literal is a named `static final` constant, except in an annotation, an enum
  constant, an exception message, an `Assert` field or a `formatted` template. A count is
  never compared to `0`. Ask a named question (`isEmpty`, `hasLines`).
- `_` for a pattern binding the arm does not use, on every arm of the switch.
- A value that depends on a sealed type's kind is a `return switch` expression whose arms
  yield it. Never a statement `switch` that fills or reassigns a local and returns it after.
- A new compiler or CI warning on a touched line is a defect of the change.
- The compiler fails the build on a warning (`-Xlint:all,-serial -Werror`, main and test).
- An `Optional` is unwrapped where it is checked: `map` it into the method that uses the
  value. No `get()` and no no-argument `orElseThrow()`, which ArchUnit can fail on.
- No `var`, record patterns and tests included. PMD sees only local declarations.

Read `references/idioms.md` for the shapes and the traps (`toMap` without a merge function,
`javap` hiding `@Deprecated`, what PMD's `var` rule misses).

## Comments

Comment the decision, not the mechanics — two lines is the ceiling for Java, less
elsewhere, and class/method javadoc restates a decision's reasoning only where no ADR
already covers it. Check a comment against the code before trusting it; names rot the
same way comments do. A `FIXME` is a decision deferred — carry it out or record why it
stands; a `deferred:` comment names a limit someone chose to live with and the trigger
that would justify closing it.

Read `references/comments.md` for the worked examples — a stale assertion doc, a bulk
rename that corrupted javadoc, and the `FIXME` vs `deferred:` distinction in full.

## Frequent mistakes

- Anaemic aggregates — logic living in a service instead of the aggregate. The default
  failure mode of this architecture, and no test catches it.
- An interface with exactly one implementation, reached for out of habit rather than to
  invert a real dependency across a boundary.
- Adding to the shared kernel because a type is needed in two places, without asking
  whether it's genuinely one concept or two that happen to share a name.
- Naming things `Helper`, `Processor`, or `Util` — signs the real concept hasn't been
  found yet.
- Wiring one manager into another because both are already there and the second does
  most of what the first needs.
- Adding a rule to `ArchitectureTest` for something ArchUnit cannot see — it reads
  bytecode, so imports, generics, and Lombok annotations are invisible to it.
- Trusting a rule that has never been seen to fail. Break the thing it forbids, watch
  the build go red, then put it back — that's the only evidence the rule works.
- Guarding a vendor field against a value the vendor has never been observed to send,
  because a neighbouring field's guard earned its place with evidence and this one
  borrows the shape without it.
- Documenting an intention the code does not enforce.
- Reading a member with no modifier as public, which turns a narrow visibility rule into a
  rewrite of every modifier in the codebase.

Read `references/frequent-mistakes.md` before a self-review — each has a worked example,
and the guard-removal item has two look-alike cases that resolve oppositely once checked.
