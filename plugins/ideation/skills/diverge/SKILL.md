---
name: diverge
description: Chart new ideas on a topic as a resumable mind map — research the landscape, send parallel explorers off the obvious answers with random lenses, fact-check under normal conditions, then expand any branch in a later session. Usage — /diverge <topic> | /diverge <map-dir> [node] | /diverge
disable-model-invocation: true
argument-hint: "<topic> [explorers=N] | <map-dir> [node] [explorers=N] | (no args: list maps)"
---

# Diverge

A model asked for ideas returns its **mode**: the handful of answers it finds most likely,
the same ones every run, the same ones every other model gives. Asking again, or asking
for "creative" ideas, lands back in the same mode. This skill gets out of it with four
levers, each independent of the others:

- **Claim the mode first.** Write the obvious answers, and what already exists, down
  before anyone explores, and filter every explorer's output against them. Explorers
  never see the list: examples shown to a generator get copied, even under orders not to.
- **Lenses chosen by `shuf`, not by you.** Your own pick of "unusual angles" is itself a
  mode. Real randomness from the shell is not.
- **Independent explorers.** Each runs in its own context, blind to the others, and on a
  rotating model: each model has its own mode.
- **Tail sampling.** Each explorer estimates how likely a typical assistant would be to
  propose each idea, and keeps only the **tail**: ideas under 10%.

Explorers defer all judgement. **Research** grounds the run before they start, and the
**checker** judges after they finish; both work under normal conditions, with no lens.

Everything lands on a **map**: a mind map of where ideas went from the starting point,
what each branch found, and which branches died and why. A map is resumable, like a
wayfinder map: its **frontier** is the open ideas and open questions, and a later session
expands one of them.

## The map

One folder per topic, `ideas/<slug>/` under the current directory, holding `map.json`
(the source of truth) and `map.md` (a Mermaid mind map with every node's detail,
re-rendered on every change). Every change goes through the `idea-map` script in this
skill's base directory, run as `python3 <base>/idea-map`, called `idea-map` below; its
`--help` gives the exact stdin shapes. Read `map.json` freely; write it only through
the script.

Node kinds, each a child of the node that produced it:

| kind | is | key fields |
|---|---|---|
| `research` | one research pass | `summary` |
| `finding` | a fact it established | `sources` |
| `question` | **fog**: a sharp question nothing has settled yet | `status`, later `answer`, `sources` |
| `lens` | one explorer's draw | `lens`, `domains`, `words`, `model`, `round` |
| `idea` | an idea, under the lens that produced it | `idea`, `probability`, `assumes`, then `verdict`, `novelty`, `viability`, `evidence`, `sources` |

An idea's verdict is one of `holds`, `partly-known`, `unverifiable`, `exists`,
`false-premise`; the last two close it as a dead end automatically, and it stays on the
map so the next session sees the branch was walked. Status is `open` (frontier),
`expanded`, `dead`, `parked`, or for a question `resolved`.

`sources` is a list of `{"title", "url"}`. Every fact recorded on the map carries one.

## Invocation

Choose by `$ARGUMENTS`:

- **Empty** → `idea-map list`, show the result with each map's frontier, and stop.
- **An existing map folder**, optionally followed by a node id → *Expand*.
- **Anything else** is a topic → *Chart*.

Either may end with `explorers=N` (default 5, range 3–10).

## Chart

### 1. Frame

Write the frame paragraph: the problem, who it is for, the hard constraints the user
stated, and what would count as *new* here (new to the world, or new to this user).
When the topic is too vague to frame — one word, no domain — ask the user one question
first. Pick a short kebab-case slug, then `idea-map init ideas/<slug>` with the topic and
frame.

Done when `map.md` exists and the frame names every hard constraint.

### 2. Claim the mode

Write the 12–15 ideas you would give if asked this directly, with no tricks, plus any the
user already mentioned. Be honest and quick: predictability is the point. Claim them with
`idea-map mode`.

Done when at least 12 are claimed, before any research runs: research must not shape
this list, since the list measures your prior.

### 3. Research the landscape

Spawn one research subagent (general-purpose type, no model override) with
[`research-prompt.md`](research-prompt.md), target: the topic as framed. Record its
return in one `idea-map add` batch: a `research` node *Landscape* under `n0`, a `finding`
per finding under it, a `question` per open question. Claim every existing solution it
names with `idea-map mode`.

Done when every finding has a source and every existing solution is claimed.

### 4. Explore

Follow *Explore a node* below with `n0` as the node, round 1.

### 5. Report

Present to the user, from the map:

1. The path to `map.md`.
2. **Surviving ideas**, best first, novelty then viability. For each: id, idea, the
   mechanism in a sentence, the lens and model that produced it, the verdict with sources.
3. **Already exists**, with links, and **failed the check**, with the fact that broke it.
4. **The frontier** (`idea-map frontier`): what a next session could expand, ideas and
   questions both, with the command to do it: `/diverge ideas/<slug> <id>`.
5. One line of run stats: explorers spawned and returned; ideas raw → merged (dropped as
   claimed, dropped as duplicate) → surviving.

## Expand

One expansion per invocation.

1. `idea-map show <dir>` to load the map at low resolution. The node is the one named, or
   else the top of `idea-map frontier`. Show the user its path from the root.
2. **A question** → spawn one research subagent with
   [`research-prompt.md`](research-prompt.md), target: that question. Record its findings
   as children of the question, `update` the question with `answer`, `sources` and
   `status: resolved` (or leave it `open` with what would settle it if the research could
   not). New questions it raises become `question` children. Report, then stop.
3. **An idea** → research it first: a research subagent targeting the idea itself — what
   it would take, what is near it, what is unsolved around it. Record a `research` node
   under the idea with its findings and questions, and claim the existing solutions.
   Then *Explore a node* with this idea, round = its lens's round + 1, and `update` the
   idea to `status: expanded`. Report as in *Chart* step 5.

Done when the node's status has moved and `map.md` shows the new branch.

## Explore a node

Shared by *Chart* and *Expand*. The **start** is the node being explored: the topic
for `n0`, or an idea with its path from the root.

### Draw

Run, from this skill's base directory:

```bash
shuf -n "$N" lenses.txt
shuf -n "$((N * 2))" domains.txt
shuf -n "$((N * 3))" words.txt
```

Explorer *i* gets lens *i*, domains *2i-1* and *2i*, words *3i-2* to *3i*. Use what `shuf`
returns, even when a draw looks useless here: a lens that forces a stretch is doing its
job, and swapping it for a fitting one puts you back in the mode. Models go round-robin
through `opus`, `sonnet`, `haiku`, starting with `opus`.

Add one `lens` node per explorer under the start, with its draw, model and round.

### Send

Spawn every explorer in a single message, so they run in parallel and blind to each
other: general-purpose subagent type, its model set, the prompt in
[`explorer-prompt.md`](explorer-prompt.md) filled in. An explorer that fails is reported,
not retried.

### Merge

Pool every returned idea, then:

- Merge near-duplicates, keeping the more concrete wording; the merged idea sits under
  the first lens that reached it, with `also_from` naming the others. Two blind explorers
  converging is a signal; say so in the report.
- Drop an idea that rewords a **claimed** one: the map's mode plus every idea already on
  the map, so an expansion never rediscovers its own branch. Count these drops; a high
  share means the draw was too weak, and the report says so.
- Keep wild ideas. Strangeness is never a reason to drop at this step.

Add the merged ideas under their lens nodes in one `idea-map add` batch.

Done when every returned idea is on the map or named in the report with its drop reason.

### Check

Spawn one checker: general-purpose subagent type, no model override, the prompt in
[`checker-prompt.md`](checker-prompt.md) filled in with the frame, the start and the new
ideas with their ids. It gets no lens, domain or word: it is the normal-conditions pass.
`update` each idea with its verdict, novelty, viability, evidence and sources, and add
each open question it raises as a `question` child of its idea.

Done when every new idea has a verdict on the map.
