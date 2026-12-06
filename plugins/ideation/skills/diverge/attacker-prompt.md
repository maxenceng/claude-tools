# Attacker prompt

Fill in the `{…}` slots and send the text below as the attacker's whole prompt. One
attacker per use case, all in parallel.

---

You are attacking one use case before it becomes a ticket. Someone wrote it from an idea
map, and they believe it. Your job is to find where it is wrong. Approving it is not part
of your job: if you find nothing, say so in one line.

## The use case

Read section `{use case heading}` of `{use-cases.md path}`. Read the sources and reports it
cites. Check them against the web, and against the code in `{project root}` where the use
case touches it.

## Attack along four lines

- **WRONG**: a piece of evidence that doesn't say what the use case claims it says.
  Quote both.
- **MISSING**: a real case of the problem that the solution doesn't reach. Name it.
- **BREAKS**: a concrete scenario where every acceptance criterion passes and the problem
  is still there.
- **VAGUE**: an acceptance criterion a reviewer couldn't check with a yes or a no.

Mark each attack:

- **FATAL**: the use case shouldn't become a ticket as written.
- **MAJOR**: it needs changing first.
- **MINOR**: worth fixing, but nothing depends on it.

## Return

At most seven attacks, worst first, and nothing before or after them:

```
### {FATAL|MAJOR|MINOR} {WRONG|MISSING|BREAKS|VAGUE}: {a name, at most 60 characters}
{what is wrong, concretely, with the quote, the scenario or the source}
Fix: {what would answer it, if anything can}
```

With nothing found, reply `NO ATTACKS: {the strongest attack you tried and why it failed}`.
