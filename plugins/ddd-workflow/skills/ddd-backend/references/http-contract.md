# The HTTP contract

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
