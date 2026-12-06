---
name: diverge
description: Chart new ideas on a topic as a resumable mind map — research the landscape, send parallel explorers off the obvious answers with random lenses, fact-check under normal conditions, clear open questions with background researchers, expand any branch in a later session, then converge the ideas that hold into attacked use cases and draft tickets. Usage — /diverge <topic> [lite] | /diverge <map-dir> [node|fog|converge] [lite] | /diverge
disable-model-invocation: true
argument-hint: "<topic> [explorers=N] [lite] | <map-dir> [node|fog|converge] [explorers=N] [lite] | (no args: list maps)"
---

# Diverge

A model asked for ideas returns its **mode**: the handful of answers it finds most likely,
the same ones every run, the same ones every other model gives. Asking again, or asking
for "creative" ideas, lands back in the same mode. This skill gets out of it with four
levers, each independent of the others:

- **Sample the mode first.** Plain baseline agents, one per model, answer the topic with
  no tricks, twice: once before research (the **prior**) and once with the findings the
  explorers will get (the **informed** pass), so an idea that merely follows from the
  research doesn't count as new. Their answers, plus what already exists, are the
  **claimed** list, and every explorer's output is filtered against it. The mode is
  measured, not guessed: your own list of "the obvious ideas" is one model's guess at its
  own habits. Explorers never see the list: examples shown to a generator get copied,
  even under orders not to.
- **Draws from the OS random source, not from you.** Your own pick of "unusual angles" is
  itself a mode. `idea-map draw` samples them with `random.SystemRandom`.
- **Independent explorers.** Each runs in its own context, blind to the others, and on a
  rotating model: each model has its own mode.
- **Tail sampling.** Each explorer estimates how likely a typical assistant would be to
  propose each idea, and keeps only the **tail**: ideas under 10%. The estimate pushes
  the explorer outward; it is not a measurement. The claimed list is the measurement.

One explorer, the **control**, gets the same research and method but no draw. It tests
the draw itself: if drawn explorers land in the claimed list as often as the control
does, or the control keeps reaching their ideas, the draw is not earning its cost.
`idea-map stats` compares the two, on one map or across many. Read the comparison off its
`matched` row, the drawn explorers on the control's model, so the draw is the only
difference.

You, the session running the skill, know which explorer is the control, so you never
decide which ideas are claimed or duplicates: a **blind merger** does, from a pool with
the lens, draw and model stripped. Explorers write their ideas to files, so their text
never passes through you before the merge.

Explorers defer all judgement. **Research** grounds the run before they start, and the
**checker** judges after they finish; both work under normal conditions, with no lens.

Everything lands on a **map**: a mind map of where ideas went from the starting point,
what each branch found, and which branches died and why. A map is resumable, like a
wayfinder map: its **frontier** is the open ideas and open questions. Open questions are
**fog**, and like wayfinder's research tickets they are cleared by background
researchers, without waiting for a session; ideas wait for a human to pick which branch
to grow. The fog is bounded: at most six researchers per run, and the questions
researchers raise themselves arrive **parked**, researched only when someone names them,
so research never sets off more research on its own.

A map never ends by itself: every check adds questions. **Converge** is the way out: the
ideas that hold become use cases, each attacked by an agent looking for where it is wrong,
then draft tickets.

## Agents

| Role | Subagent type | Model | Why |
|---|---|---|---|
| baseline, explorer, merger | `ideation:diverge-thinker` | set per spawn | no web, shell or MCP, never reads the map: stays independent |
| researcher, checker, attacker | general-purpose | no override | needs web search, and the shell to record on the map |

## The map

One folder per topic, `ideas/<slug>/` under the current directory. `map.json` is the
source of truth. Every change goes through the `idea-map` script in this skill's base
directory, run as `python3 <base>/idea-map`, called `idea-map` below; its `--help` gives
the exact stdin shapes. Read `map.json` freely; write it only through the script, which
holds a lock so background agents can write at the same time.

Every write re-renders `map.md` (one screen: counts, live ideas, a mind map of research,
explorers and ideas, the frontier, each explorer's drops). The other pages,
`ideas/<id>-<name>.md` (one per idea), `research.md`, `questions.md`, `dead-ends.md` and
`claimed.md`, are rebuilt only by `idea-map render <dir>`: rebuilding them on every write
made background researchers queue on the lock. Run `render` before you present anything
that links to them: in every report, after the last researcher of a `fog` run is back, and
at the end of *Converge*. Every
research pass writes its full report to the path `idea-map report-path <dir> <id>` prints,
e.g. `research/n98-chunk-size-limits.md`; the node's `report` field links it.

Node kinds, each a child of the node that produced it:

| kind | is | key fields |
|---|---|---|
| `research` | one research pass | `summary`, `report` |
| `finding` | a fact it established | `text`, `sources` |
| `question` | **fog**: a sharp question nothing has settled yet | `text`, `status`, later `answer`, `summary`, `report`, `sources` |
| `lens` | one explorer's draw; the control's has `control: true` and no draw | `lens`, `domains`, `words`, `model`, `round`, then `dropped` or `failed` |
| `idea` | an idea, under the lens that produced it | `pitch`, `how`, `from`, `probability`, `assumes`, `also_from`, then `verdict`, `novelty`, `viability`, `searches`, `evidence`, `sources`, later `ticket` |

A **title** is a name of at most 60 characters; the script refuses a longer one. The full
statement goes in `text`, `pitch` and `how`, or `summary`. An idea's analogy goes in
`from`, never in its title or pitch.

`dropped` is `{"claimed": n, "duplicate": n}`: what the merge removed from that explorer's
return. `also_from` lists the ids of the other lens nodes whose explorers reached the same
idea. `novelty` is a whole number from 1 to 5.

An idea's verdict is one of `holds`, `partly-known`, `unverifiable`, `exists`,
`false-premise`; the last two close it as a dead end automatically, and it stays on the
map so the next session sees the branch was walked. Status is `open` (frontier),
`expanded`, `dead`, `parked`, `ticketed` (needs `ticket`), or for a question `resolved`.
A parked question stays on the map, listed under the frontier, but no researcher takes it
until it is named. A ticketed idea leaves the frontier for good.

`sources` is a list of `{"title", "url"}`. Every fact recorded on the map carries one.

## Invocation

Choose by `$ARGUMENTS`:

- **Empty** → `idea-map list`, show the result with each map's frontier and ready count,
  and stop.
- **An existing map folder** followed by `fog` → *Clear the fog* with a budget of six,
  over every question due a researcher, then report which researchers are running. When
  they are all back, `idea-map render <dir>` and *Take a break*.
- **An existing map folder** followed by `converge` → *Converge*.
- **An existing map folder**, optionally followed by a node id → *Expand*.
- **Anything else** is a topic → *Chart*.

Any of them may end with `explorers=N` (default 5, range 3–10): the number of drawn
explorers. The control is always added on top.

`lite` makes a run cheaper, about 12 subagents instead of about 25: 3 drawn explorers
(`explorers=N` is ignored), the informed baseline pass only, and no background
researchers. Every question waits for a later `fog` run.

## Chart

### 1. Frame

Write the frame paragraph: the problem, who it is for, the hard constraints the user
stated, and what would count as *new* here (new to the world, or new to this user).
When the topic is too vague to frame — one word, no domain — ask the user one question
first. Pick a short kebab-case slug, then `idea-map init ideas/<slug>` with the topic and
frame. Claim any idea the user already mentioned with `idea-map mode <dir> user`.

Done when `map.md` exists and the frame names every hard constraint.

### 2. Sample the prior

Unless `lite`, follow *Sample the mode* below, prior pass, with the topic as the start.

Done before any research runs: research must not shape this list, since it measures the
models' prior.

### 3. Research the landscape

Add a `research` node *Landscape* under `n0` first, so the report has an id to be filed
under. Spawn one research subagent with [`research-prompt.md`](research-prompt.md), target:
the topic as framed, and wait for it: the explorers need its findings. Record its return:
`update` the research node with `summary` and `report`, then one `idea-map add` batch with
a `finding` per finding and a `question` per open question, all under it, each with its
name as `title` and its statement as `text`. Claim every existing solution it names with
`idea-map mode <dir> research`.

Done when every finding has a source, every existing solution is claimed, and the report
exists.

### 4. Sample the informed mode

Follow *Sample the mode*, informed pass, with the topic as the start.

### 5. Clear the landscape fog

Unless `lite`, follow *Clear the fog* below with a budget of three, over the questions
step 3 added. They run in the background while the explorers work, and the checker waits
for them.

### 6. Explore

Follow *Explore a node* below with `n0` as the node, round 1.

### 7. Clear the fog

Unless `lite`, follow *Clear the fog* below over the questions the check added, with what
is left of the run's budget of six.

### 8. Report

`idea-map render <dir>`, then present to the user, from the map:

1. The path to `map.md`.
2. **Surviving ideas**, best first, novelty then viability. For each: id, name, the pitch,
   the lens and model that produced it, the verdict with sources.
3. **Already exists**, with links, and **failed the check**, with the fact that broke it.
4. **The frontier** (`idea-map frontier`): the ideas a next session could expand, with
   the command to do it, `/diverge ideas/<slug> <id>`; and the questions, each marked as
   being researched in the background or left in the fog for `/diverge ideas/<slug> fog`.
5. Run stats: baselines returned and ideas they claimed; explorers spawned, returned and
   failed; ideas raw → merged (dropped as claimed, dropped as duplicate) → surviving. Then
   the output of `idea-map stats ideas/<slug>`, with one sentence on what it shows for this
   run, read off the `control` and `matched` rows: whether the drawn explorers landed in
   the claimed list less often than the control, how many of their ideas the control also
   reached, and how their verdicts and novelty compare. When `stats` says the matched row
   rests on too few explorers, say the comparison can't be read from this run. Add which
   part of the claimed list the drops hit (`claimed by`). One run is one data point; say
   so, and point to `idea-map stats ideas/*` for the pooled picture across maps.

Then *Take a break*.

## Expand

One expansion per invocation; the background researchers *Clear the fog* fires are the
exception, as research tickets are in wayfinder.

1. `idea-map show <dir>` to load the map at low resolution. The node is the one named, or
   else the top of `idea-map frontier`. Show the user its path from the root.
2. **A question** → one question researcher as in *Clear the fog*, run in the foreground
   since it is the whole job. Report its answer, then stop.
   A parked question can be named this way; that is how it leaves the parking.
3. **An idea** → as *Chart* steps 2 to 7, with the idea and its path from the root as the
   start: the prior pass, then research with a `research` node under the idea and the idea
   as target (what it would take, what is near it, what is unsolved around it), the
   informed pass, the fog of that research with a budget of three, then *Explore a node*
   with this idea, round = its lens's round + 1. `update` the idea to `status: expanded`,
   clear the fog the check added with what is left of the budget of six, and report as in
   *Chart* step 8, then *Take a break*.

Done when the node's status has moved and `map.md` shows the new branch.

## Sample the mode

Shared by *Chart* and *Expand*. The **start** is the topic, or the idea being grown with
its path from the root. A pass is **prior** (before research) or **informed** (with what
research found).

Spawn three baselines in a single message: `ideation:diverge-thinker`, one each with
model `opus`, `sonnet` and `haiku`, the prompt in [`baseline-prompt.md`](baseline-prompt.md)
filled in with the frame and the start. The informed pass also gets the findings and open
questions on the start's path, exactly as the explorers will, and never the existing
solutions. Nothing else goes in: no draw, no hint that their answers will be filtered
against.

Pool their lists, merge exact duplicates, and claim the rest with
`idea-map mode <dir> prior` or `informed`. Do not add ideas of your own: the point is that
the claimed list is sampled, not written by the session that will judge against it. A
baseline that fails is reported, not retried.

Done when every returned baseline idea is claimed.

## Explore a node

Shared by *Chart* and *Expand*. The **start** is the node being explored: the topic
for `n0`, or an idea with its path from the root.

### Draw

`idea-map draw <dir> <start id> <N> <round>`. It adds one lens node per drawn explorer and
one for the control, and prints each with its lens, domains, words, model and the file its
explorer writes to. Use what it returns, even when a draw looks useless here: a lens that
forces a stretch is doing its job, and swapping it for a fitting one puts you back in the
mode.

### Send

Spawn every explorer, the control included, in a single message, so they run in parallel
and blind to each other: `ideation:diverge-thinker`, its model set, the prompt in
[`explorer-prompt.md`](explorer-prompt.md) filled in with its draw and its file. The
control gets the same prompt with the changes that file lists for it, and the same
research. Each replies `DONE <lens id> <count>`. An explorer that fails is reported, not
retried.

### Merge

1. `idea-map pool <dir>`. It reads every explorer's file and prints only counts per
   explorer and the path of the pool file. An explorer whose file is missing or can't be
   parsed is listed as failed with the file and line. You may send that explorer back once
   (`SendMessage`) to fix its file, quoting the error, then run `pool` again.
2. Spawn one merger: `ideation:diverge-thinker`, model `opus`, the prompt in
   [`merger-prompt.md`](merger-prompt.md) with the pool file's path. Don't open the pool
   file yourself.
3. Pipe its JSON to `idea-map merge <dir>`. It places each idea under its lens with
   `also_from`, records each lens's drops and the claimed entries they hit, marks failed
   explorers, and deletes the files it pooled. If it refuses the merger's answer, send the
   error back to the merger once.

Two blind explorers converging is a signal; say so in the report. A drawn explorer whose
claimed share is no lower than the control's did not get away from the mode; the report
says so.

Done when `merge` has printed the new idea ids.

### Check

First wait for the background researchers this run fired before exploring. Their answers
are exactly what the checker needs, and a verdict given without them goes stale the moment
they land. Each records its own answer; one that failed to record is handled as in *Clear
the fog*.

Then split the new ideas into batches of at most eight, in id order, and spawn one checker
per batch, all in a single message: general-purpose, no model override, the prompt in
[`checker-prompt.md`](checker-prompt.md) filled in with the frame, the start, what
research settled (every finding and every answered question on the start's path, with
sources), the batch's ids, and the absolute paths of `idea-map` and the map folder. A small
batch is what lets each idea get its two prior-art searches; one checker facing thirty
ideas runs out of budget and its "holds" starts to mean "nothing found quickly". Checkers
get no lens, domain or word: they are the normal-conditions pass.

Each checker records its verdicts and questions on the map itself and replies one line per
idea. When they are back, `idea-map unchecked <dir>`: respawn one checker, once, for any
of this run's ideas still listed.

Done when every new idea has a verdict on the map.

## Clear the fog

Shared by *Chart*, *Expand* and `fog`. The questions in scope are the ones the calling
step names, or for `fog` the whole map. A question is due a researcher when it is open,
has no `report` yet, and does not hang off a dead idea; `idea-map fog <dir> <budget>` lists
the ones due, oldest first. Take the ones in scope from that list, up to the budget the
calling step gives; the rest stay in the fog for a later `fog`. A run never spends more
than six researchers across all its fog steps. Spawn one
research subagent per question, all in a single message and **in the background**:
general-purpose type, no model override, [`research-prompt.md`](research-prompt.md) with
the question as target and its *Record it yourself* section kept, filled in with the
absolute path of `idea-map`, of the map folder, and the question's report path. Each
records its own findings, new questions and answer on the map through the locked script,
so nothing waits on them and the session may end before they do. The questions they raise
arrive parked.

Done when every researcher is spawned. When one later returns while the session is still
open, check its question on the map: if it carries no `report`, the researcher failed to
record, so record its return yourself as in *Chart* step 3 and say so.

## Take a break

The last step of every run that reports: a chart, an expansion, or a `fog` run once all
its researchers are back. Run `idea-map ready <dir>`. If it lists nothing, stop.

Otherwise ask with `AskUserQuestion`, naming the top five ready ideas by id and name:

- **Converge now**: recommended when two or more `holds` ideas are ready, or when most of
  this run's ideas came back claimed, `exists` or `false-premise`, since more exploring is
  finding less.
- **Keep exploring**: name the frontier idea you would expand next and why.
- **Stop here**: the map keeps; `/diverge <dir> converge` picks it up later.

Never converge without the answer.

## Converge

Runs no explorers or researchers. Its output is a written problem, not a list of ideas.

1. **Pick.** `idea-map ready <dir>`. With the user's answer from *Take a break*, take what
   they named, else the ready ideas. Read each one's page, the reports it links, and the
   answered questions under it.
2. **Write the use cases.** Write `use-cases.md` in the map folder, one section per
   **problem**, not per idea: several ideas often attack one problem, and one idea can
   serve two. Each section has:
   - the problem and who hits it;
   - evidence, with node ids and report links;
   - the solution, with the conditions the checks added;
   - acceptance criteria, each one a reviewer can answer with yes or no;
   - what is still open.

   End the file with the ready ideas left out, and why.
3. **Attack.** Spawn one attacker per use case, all in a single message: general-purpose,
   no model override, [`attacker-prompt.md`](attacker-prompt.md). Check each attack
   yourself against its sources, then fix the use case or rebut the attack with evidence.
   Give each section an **Attacks** list marking every attack *fixed*, *rebutted* (with
   the evidence) or *standing*. You wrote the use case, so you are not the judge of your
   own rebuttals: the user sees every one.
4. **Draft tickets.** Follow the project's own tracker and conventions: its CLAUDE.md,
   the conventions of a ticket or wayfinder skill if the project has one (read its
   `SKILL.md`, don't invoke it), and a few existing tickets as examples. With none of
   those, draft in Markdown, in `use-cases.md` under each section. A use case with a
   FATAL attack standing gets no draft: offer a spike, or a question for the map, instead.
   Show the user every rebuttal and every standing attack next to the drafts.
5. **Create, only on OK.** Never write to a tracker without the user's explicit OK for
   those tickets. For each ticket created, `idea-map update <dir> <id>` with
   `{"status": "ticketed", "ticket": "<key or URL>"}` on every idea it covers.
6. **Hand off.** `idea-map render <dir>`, then say where `use-cases.md` is, the tickets created, and the commands to come
   back: `/diverge <dir>` to grow what's left, `/diverge <dir> fog` for open questions.
