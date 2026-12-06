# ideation

`/diverge` produces ideas you would not get by simply asking, and records where they came
from as a mind map you can keep expanding.

```bash
/plugin marketplace add maxenceng/claude-tools    # once per machine
/plugin install ideation@maxence-tools
```

| Command | Does |
|---|---|
| `/diverge <topic> [explorers=N] [lite]` | Charts a new map in `ideas/<slug>/` |
| `/diverge ideas/<slug> <node> [explorers=N] [lite]` | Expands one node: grows an idea, or answers an open question |
| `/diverge ideas/<slug> fog` | Sends up to 6 background researchers to the questions due one |
| `/diverge ideas/<slug> converge` | Turns the ideas that hold into attacked use cases and draft tickets |
| `/diverge` | Lists the maps here with their frontiers and how many ideas are ready |

`N` is 5 by default (range 3–10): the number of explorers with a random draw. A control
explorer with no draw always runs alongside them. Cost per run:

| Run | Subagents |
|---|---|
| Chart, or expand an idea | 6 baselines (two passes of 3, no tools) + 1 researcher + N explorers + 1 control + 1 merger + 1 checker per 8 ideas, and at most 6 background researchers: about 25 |
| `lite` chart or expansion | 3 baselines + 1 researcher + 3 explorers + 1 control + 1 merger + the checkers, no background researchers: about 12 |
| Expand a question | 1 researcher |
| `fog` | Up to 6 background researchers, over questions due one |
| `converge` | 1 attacker per use case |

The skill borrows its map from **wayfinder**, a skill in this marketplace's
`ddd-workflow` plugin that charts an effort too big for one session as a map of decision
tickets. Its **frontier** is the set of tickets you can work on next, and its research
tickets are answered by background agents. `/diverge` works the same way with ideas and
questions in place of tickets.

The skill is user-invoked only, so Claude never starts a run on its own.

---

## ELI5: like you're 5

Imagine asking a friend: *"Give me ideas for a birthday party."*

They say: pizza, balloons, cake. Ask again tomorrow: pizza, balloons, cake. Ask their
brother: pizza, balloons, cake. 🍕🎈🎂

The AI is like that friend. It always says the **most normal answers first**, because
those are the ones it saw most while learning. `/diverge` plays a game to get past that:

1. **📝 Ask three ordinary friends first.** Whatever they say ("pizza, balloons, cake") is
   written down as the boring answers. Now we know what doesn't count as new, and we
   didn't have to guess it.
2. **🔎 A helper looks things up.** What parties already exist? What problems do people
   still have with them?
3. **🎩 Everyone draws random cards from a hat.** One friend draws *"pirates"* and
   *"upside down"*, another draws *"bees"* and *"make it slower"*. They **must** use their
   cards, even when it feels silly. Silly cards take them places they'd never go alone.
4. **🙈 Friends work in separate rooms.** If they could hear each other, they'd copy each
   other. Apart, they go different ways. One friend gets **no cards**, so we can see
   whether the cards actually helped.
5. **🙅 "Only weird ones, please."** Each friend throws away any idea most people would
   say, and keeps only the unusual ones.
6. **🧐 A grown-up checks the ideas.** One calm person with a computer asks of each idea:
   is it true? Does it already exist? Could it work? Weird is fine. *False* is not.
7. **🗺️ Everything goes on a treasure map.** The topic is in the middle, and branches show
   which cards led to which ideas: great ✅, already exists ♻️, wrong ❌. Open questions ❔
   go to helpers who look them up on their own, even after you leave.
8. **🌱 Come back later** and say "grow *that* branch". The game runs again from that idea.
9. **🎯 Pick and plan.** When some ideas keep passing the checks, write down the problem
   each one solves and how you'd know it worked. A grumpy friend tries to poke holes in
   each plan. Only plans that survive the poking get a to-do list.

**In one line:** the AI is good at checking ideas but bad at surprising itself, so random
cards, separate rooms and "no boring answers" make the surprises, and a careful checker
keeps only the good ones.

**Why "diverge"?** Creativity research splits thinking in two. *Divergent* thinking
spreads out to find many different ideas. *Convergent* thinking narrows down to the one
that is true and works. The AI is weakest at spreading out, so the skill is named after
that. The checker at the end is the narrowing-down part.

**Who draws the cards?** The computer's own dice, not the AI. The AI can't pick randomly
(ask it for "a random topic" and it picks the same few every time), so `idea-map draw`
takes the cards from the operating system's random source, which the AI can't bias.

---

## Contents

1. [How a run works](#1-how-a-run-works)
2. [The map](#2-the-map)
3. [Why: the problem this attacks](#3-why-the-problem-this-attacks)
4. [Why each lever should help: models and evidence](#4-why-each-lever-should-help-models-and-evidence)
5. [What is not proven](#5-what-is-not-proven)
6. [Measuring it yourself](#6-measuring-it-yourself)
7. [Files](#7-files)
8. [References](#8-references)

---

## 1. How a run works

A chart run is one straight line. Each step finishes before the next starts:

```mermaid
flowchart TD
    A["1 · Frame the topic"]
    B["2 · Sample the prior<br/>3 plain baselines, one per model, before any research"]
    C["3 · Research the landscape<br/>facts, existing solutions, open questions"]
    C2["4 · Sample the informed mode<br/>3 baselines again, given the findings"]
    D["5 · Landscape fog<br/>up to 3 background researchers start on its questions"]
    E["6 · Draw<br/>the OS random source picks a lens, 2 domains, 3 words per explorer"]
    F["7 · Explore<br/>N blind explorers + 1 control with no draw, each writes a file"]
    G["8 · Blind merge<br/>a merger sees anonymous ideas only: claimed? duplicates?"]
    H["9 · Check<br/>waits for step 5, then batches of 8 ideas in parallel"]
    I["10 · Clear the fog<br/>the checkers' questions, within 6 researchers per run"]
    J["11 · Report, then take a break?"]
    A --> B --> C --> C2 --> D --> E --> F --> G --> H --> I --> J
```

What each step reads and writes:

| Step | Who | Uses | Adds to the map |
|---|---|---|---|
| 2 · Prior | 3 baselines, no tools, opus/sonnet/haiku | the frame only | the claimed list (`prior`) |
| 3 · Research | 1 researcher, web | the frame | 🔎 research node, findings, ❔ questions, `research/<id>-<name>.md`; existing solutions join the claimed list |
| 4 · Informed | 3 baselines, no tools | the frame and the findings, never the existing solutions | the claimed list (`informed`) |
| 5 · Landscape fog | up to 3 researchers, web, **background** | one open question each | findings, an answer and a report under each question |
| 6–7 · Explore | N explorers, no tools, models rotating opus/sonnet/haiku, plus 1 control on opus | the frame, research findings, their own draw (the control: none) | 🎲 one lens node each, ⚖️ one for the control; ideas go to `.explore/<lens id>.md` |
| 8 · Merge | 1 blind merger, no tools but its pool file | anonymous ideas and the claimed list | idea nodes under their lens; each lens's drop counts; hits on the claimed list |
| 9 · Check | 1 checker per 8 ideas, web, in parallel, recording on the map | a batch of idea ids, plus everything research settled | a verdict, novelty and search count on each idea, ❔ questions |
| 10 · Fog | the rest of the 6, web, **background** | one open question each | as step 5 |

Baselines, explorers and the merger run as `diverge-thinker`, an agent with no web, shell
or MCP access, told never to read the map. Explorers never see the claimed list: it is
applied at merge time (see §4.5). With `lite`, step 2 and the background researchers are
skipped and only 3 explorers run.

**Later sessions** start from the map, not from scratch:

```mermaid
flowchart TD
    subgraph S1["/diverge ideas/slug n5 · grow an idea"]
        direction TB
        P0["Sample the mode for the idea"] --> P1["Research the idea"] --> P1b["Fog: its questions"] --> P2["Draw + explore from it"] --> P3["Merge + check"] --> P4["Fog: the checkers' questions"]
    end
    subgraph S2["/diverge ideas/slug n3 · answer a question"]
        direction TB
        Q1["Research the question"] --> Q2["Record the answer"]
    end
    subgraph S3["/diverge ideas/slug fog · clear open questions"]
        direction TB
        R1["Up to 6 background researchers"] --> R2["Each records its own answer"]
    end
```

Two phases, kept apart on purpose:

- **Variation**: explorers with no tools, each with a random draw, blind to one another,
  keeping only ideas they estimate a typical assistant would rarely suggest. The control
  explorer does the same without a draw.
- **Selection**: researchers before them, the checker after them. All have web access,
  no lens, and the default model. This is the "normal conditions" pass.

### Take a break, then converge

A map never ends by itself: every check adds questions, so the frontier keeps growing. On
one long test run a single expansion added 23 questions, while a `fog` run clears six.
So every run that reports ends by asking whether to stop exploring.

`idea-map ready` lists the ideas ready to write up: verdict `holds` or `partly-known`,
still open or expanded, no ticket yet, and no open question directly under them. If any
are ready, the skill asks: **converge now**, **keep exploring** or **stop here**. It
recommends converging when two or more `holds` ideas are ready, or when most of the run's
ideas came back claimed or dead, since more exploring is finding less. It never converges
without your answer.

Converging (`/diverge ideas/<slug> converge`) runs no explorers or researchers:

1. It reads the ready ideas' pages, reports and answered questions.
2. It writes `use-cases.md`, one section per **problem** rather than per idea: who hits
   it, the evidence with node ids, the solution with the conditions the checks added,
   acceptance criteria a reviewer can answer yes or no, and what's still open.
3. One attacker per use case looks for where it is wrong: evidence that doesn't say what
   is claimed (WRONG), a case the solution misses (MISSING), a scenario that passes every
   criterion with the problem still there (BREAKS), or a criterion nobody could check
   (VAGUE). Each attack is fixed, rebutted with evidence or left standing, and you see
   every rebuttal, since the session that wrote the use case is not a neutral judge.
4. It drafts tickets in your project's own format. A use case with a FATAL attack still
   standing gets no ticket, only an offer of a spike or a question for the map.
5. Nothing is written to a tracker without your OK. A created ticket marks its ideas 🎫
   `ticketed`, which takes them off the frontier for good.

The attack step comes from [arena-skill](https://github.com/Jakeschincariol/arena-skill),
which pits sub-agents against each other in a tournament. Its goal is the opposite of
`/diverge`'s, one best answer rather than many unusual ones, and it runs every competitor
on the same model, so only the idea of a hostile pass before committing was taken.

### Background research, as in wayfinder

Wayfinder fires its research tickets as parallel background agents when it charts the
map, and they are the one exception to its one-ticket-per-session rule. `/diverge`
handles open questions the same way:

- A run spends at most six researchers. Up to three take the landscape questions as soon
  as research has raised them, so they work while the explorers do. The rest take the
  questions the checkers raise. Any left over wait for `/diverge ideas/<slug> fog`.
- The checkers wait for the landscape researchers. In the first test run they didn't, and
  two verdicts were wrong by the time the answers landed: one idea "held" although a
  researcher had meanwhile explained the problem it targeted.
- Each researcher writes its full report to `research/<question id>-<name>.md` and records its
  findings, new questions and answer on the map itself. You can close the session; the
  map fills in as they finish.
- Several researchers write to the same map at once. `idea-map` takes a file lock
  (`.map.lock`) around every write, so none of their results are lost.
- Researchers don't spawn more researchers, and the questions they raise arrive
  **parked**: listed on the map, but never picked up by a run or by `fog`. In the first
  test run, 12 researched questions raised 46 new ones, so an unparked queue grows faster
  than it clears. Name a parked question (`/diverge ideas/<slug> n42`) to research it.
- Questions about a dead idea are parked too, since they block nothing.
  `idea-map fog ideas/<slug>` lists the questions that are due a researcher.

This mirrors what wayfinder gets from the research skill in `mattpocock-skills` (primary
sources, a Markdown report per question, run in the background). Those rules are written
into `research-prompt.md` rather than loaded as a dependency, following this repo's rule
about outside skills.

## 2. The map

Each topic gets a folder, `ideas/<slug>/`:

- `map.json` is the source of truth. It changes only through the `idea-map` script.
- Every change re-renders `map.md`. The other pages are rebuilt from `map.json` by
  `idea-map render`, which a run calls before it reports and each background researcher
  calls when it finishes. Rebuilding ~150 idea pages for every recorded finding made
  researchers queue on the write lock. `map.md` says when the pages were last rendered.

| File | Holds |
|---|---|
| `map.md` | One screen: counts, a table of live ideas (verdict, novelty, pitch, link), a mind map of research, explorers and ideas, the frontier, each explorer's drops |
| `ideas/<id>-<name>.md` | One page per idea: pitch, how it works, what it rests on, the check, its questions, where it came from |
| `research.md` | Every research pass with its summary and findings |
| `questions.md` | Open and answered questions in full, with their findings; parked ones one line each |
| `dead-ends.md`, `claimed.md` | Dead ideas with what killed them; the claimed list, where each entry came from and how often the merge hit it |

- `research/<id>-<name>.md` holds one full report per research pass, linked from its node.
- `use-cases.md` is written by `converge`.
- `.map.lock` is the write lock. It's harmless to delete when nothing is running.
  `.explore/` and `.pool.*` hold a run's explorer files between the explore and the
  merge, and `merge` deletes them.

A title is a name of at most 60 characters, and the script refuses a longer one. In 1.1.0
titles were often whole sentences and everything went into one `map.md`: on one 450-node
map that file was 5,104 lines, with a Mermaid block most editors couldn't render. Findings
and questions are left out of the mind map and shown as counts on their research node.
Only `http(s)` links and the map's own reports are clickable; a local source reads as
`chunkers.py, line 240`.

```mermaid
mindmap
  n0((Reduce food waste at home))
    n1[🔎 Landscape · 12 findings · 5 questions]
    n4{{🎲 Inversion × mycology}}
      n5[✅ n5 Mould-indicator stickers 🌱]
        n9[🔎 Research: indicator stickers]
        n10{{🎲 Market × pawn shops}}
          n11[🟡 n11 Neighbour swap shelf]
      n6[♻️ n6 Leftover subscription]
    n7{{🎲 Make it slower × tea ceremony}}
      n8[❌ n8 Slow-thaw drawer]
```

*(Illustrative example, not real output.)*

| Kind | Shape | Meaning |
|---|---|---|
| research | 🔎 square | One research pass, with its count of findings and questions |
| finding | on `research.md` | A sourced fact |
| question | on `questions.md` | **Fog**: a sharp question nothing has settled yet. It sits on the frontier. |
| lens | 🎲 hexagon | One explorer's random draw and model, and how many of its ideas the merge dropped |
| control | ⚖️ hexagon | The explorer with no draw, kept for comparison |
| idea | square | ✅ holds · 🟡 partly known · ❓ unverifiable · ♻️ exists · ❌ false premise · ⏳ unchecked · 🌱 expanded · 🎫 ticketed |

Ideas marked ♻️ or ❌ stay on the map as dead ends, so a later session can see that branch
was already explored. The **frontier** lists the open ideas (by novelty) and the open
questions. `/diverge ideas/<slug> n5` grows one idea: it researches it, sends fresh
explorers with fresh draws down from it, checks their ideas, and adds the result as a new
branch. Questions are usually answered in the background before you ever pick one.

## 3. Why: the problem this attacks

Language models asked for ideas suffer from **mode collapse**: they return a narrow,
repetitive set of the most typical answers. Every claim below comes from the cited
paper's own results.

- **One model repeats itself at scale.** Si, Yang and Hashimoto had an LLM agent generate
  4,000 seed research ideas. Only about 200 (≈5%) were non-duplicates at a 0.8
  embedding-similarity threshold, and the number of unique ideas levels off as generation
  continues [1].
- **Diversity is lost in alignment.** RLHF significantly reduces output diversity compared
  with supervised fine-tuning, across syntactic, semantic and logical measures [2]. Zhang
  et al. trace one cause to the data: *typicality bias*, raters preferring familiar text,
  which pushes preference-tuned models toward their mode [3].
- **Idea pools are narrower than human ones.** Unprompted GPT-4 idea pools were less
  diverse than pools from groups of people. Prompting strategies, chain-of-thought in
  particular, closed much of the gap [4].
- **Different models share a mode.** LLM answers to standard creativity tests (Alternative
  Uses, Forward Flow, Divergent Association) are much more similar to each other than human
  answers are, even when each answer alone scores well [5]. *Artificial Hivemind* reports
  repetition within one model and strong homogeneity across models on 26K open-ended
  queries [6]. A 2026 re-analysis argues that its headline evidence is weaker than
  claimed, though a residual effect survives a stricter null [7].
- **The effect spreads to the people using it.** Writers given GPT-4 ideas wrote stories
  rated more creative, but those stories were more similar to each other than stories
  written without AI [8].

**Why not raise the temperature?** In a controlled story-writing study, temperature was
only weakly correlated with novelty and moderately correlated with incoherence [9]. Claude
Code's Agent tool also exposes no temperature setting. The levers below rely on prompts and
orchestration instead.

## 4. Why each lever should help: models and evidence

This section contains formal arguments, not a proof that `/diverge` produces better ideas
(see §5). Each lever is a mechanism with a mathematical model or experimental support
behind it.

### 4.1 Random lenses add diversity the model cannot collapse

Let *X* be the idea an explorer produces and *L* its draw (lens, domains, words). For any
joint distribution, entropy decomposes as

$$H(X) \;=\; H(X \mid L) \;+\; I(X;L), \qquad I(X;L) \;\le\; H(L).$$

- $H(X \mid L)$ is the diversity one conditioned prompt still has. Mode collapse makes this
  small, and §3 says no prompt trick fully restores it.
- $I(X;L)$ is the diversity *added by varying the conditioning*. It is zero only if the
  output ignores the draw. Each explorer prompt requires every idea to use the lens, at
  least two ideas from the domains' own mechanisms, and every word to seed one idea.
- The ceiling $H(L)$ is set by **where the randomness comes from**. If the model chose its
  own "unusual angle", $L$ would itself be mode-collapsed and $H(L)$ small. That is §3
  happening again one level up. `idea-map draw` draws uniformly from the OS random source
instead:

| Draw | Choices | Entropy |
|---|---|---|
| lens | 60 | log₂ 60 = 5.9 bits |
| 2 domains | C(199, 2) = 19,701 | 14.3 bits |
| 3 words | C(479, 3) = 18,202,479 | 24.1 bits |
| **per explorer** | | **≈ 44.3 bits** |

A uniform external draw of about 44 bits gives the lever a large ceiling. How much of it
becomes $I(X;L)$ depends on how strictly explorers follow the draw. The design pushes that
up, but no formula fixes it. Zhang et al. make a related point: different prompts collapse
to different modes [3]. Varying the prompt changes which mode you land in. A random
prompt picks the mode at random.

### 4.2 Tail sampling: asking directly for low-probability ideas

If an idea region has probability *p* under the model's distribution, the chance that *n*
independent samples ever reach it is $1-(1-p)^n$:

| p \\ n | 5 | 30 | 100 | 300 |
|---|---|---|---|---|
| 1% | 0.05 | 0.26 | 0.63 | 0.95 |
| 5% | 0.23 | 0.79 | 0.99 | 1.00 |

Sampling more is a slow way to reach the tail, and Si et al.'s plateau [1] is that slowness
measured. **Verbalized sampling** has the model write out candidates together with their
probabilities, which significantly improved diversity in creative writing [3]. `/diverge`
uses a variant: each explorer drafts at least 15 ideas, estimates for each the probability
that a typical assistant would suggest it, and keeps only those under 10%. That works like
rejection sampling into the tail. Each kept idea comes from the region resampling would
take hundreds of tries to reach. How well it works depends on how well the model estimates
its own probabilities (§5).

### 4.3 Independence: blind, parallel explorers

- **Nominal groups beat interacting groups.** In brainstorming, people who work alone and
  pool their ideas afterwards produce more than groups that talk. Diehl and Stroebe found
  *production blocking* explains most of the loss [10]. Explorers run in parallel and
  never see each other's output, as in a nominal group.
- **Seeing other answers causes convergence.** Liang et al. describe
  *degeneration-of-thought*: once a model is confident, self-reflection stops producing
  new thoughts. Separate agents with opposed positions produce more divergent thinking
  [11]. Explorers never refine on each other's output.
- **Diversity can beat ability.** Hong and Page give a computational result and a theorem
  in which a group of diverse problem solvers outperforms a group of the individually
  best ones, under stated conditions [12]. "Diverse" there means different problem
  representations, which is what distinct lenses provide. The result is disputed: other
  analyses find ability wins in other parts of the parameter space [12a]. Treat it as a
  model of why the lever *can* pay off, not a guarantee.
- **Model rotation is the weakest lever.** Because of inter-model homogeneity [5, 6],
  rotating opus, sonnet and haiku adds little diversity. It costs nothing, so it stays.
  The random draw does most of the work.

When two blind explorers reach the same idea anyway, the report flags it. Under
independence that convergence is evidence the idea is strong, not just likely.

### 4.4 Separating generation from judgement

- **Blind variation and selective retention.** Campbell's BVSR model, developed by
  Simonton, treats creative thought as generate-and-test: variation produced without
  foresight of which variants will work, then selection [13]. Explorers are the variation.
  The checker is the selection.
- **Novelty and coherence trade off.** Settings that raise novelty also raise incoherence
  [9]. So the explorers' output has to be judged by a different process with different
  conditions. Explorers are told to leave all judgement to the checker, and the checker
  runs with no lens and with web access.
- **Verification works better in a separate context.** In Chain-of-Verification, the
  *factored* variant answers verification questions without seeing the draft, which
  avoids repeating its hallucinations. It improved over the joint variant on all three
  tasks tested [14]. The checker is a separate subagent that sees only the ideas and
  their stated assumptions, not the explorer's reasoning. It cuts ideas for a false
  premise or existing prior art, not for being strange.
- **A checker needs room to search.** Checkers take at most eight ideas each and run in
  parallel. An idea needs at least two prior-art searches under different phrasings to
  be judged `holds`; with fewer it is `unverifiable`, and every verdict records its
  search count. In the first test run a single checker took 35 ideas and averaged about
  1.5 searches each, so "holds" meant "nothing found quickly".

### 4.5 Why explorers never see the obvious answers

An earlier draft gave explorers the obvious ideas as "already taken". Research on design
fixation shows that can backfire. Designers shown example solutions repeat the examples'
features [15], ideas conform to examples seen beforehand [16], and in some studies the
repetition persisted even when participants were told to avoid those features [15]. A
prompt that names the obvious ideas plants them in context.

So the claimed list (the model's prior plus every existing solution research found) is
applied **afterwards**, as a filter at merge time. Explorers avoid the mode by tail
sampling (§4.2), not by reading a list. Research findings and open problems do reach
explorers. Existing solutions do not.

The mode list is **sampled**, not written. Three baseline subagents, one each on opus,
sonnet and haiku, get only the frame and a plain request for ideas, before research runs.
An earlier version had the orchestrating session write the obvious ideas down itself.
That is one model guessing at its own habits, the same self-estimate §5 distrusts, and it
is written by the session that later judges against it. Sampling plain answers from three
models measures the mode across the models that also do the exploring. The share of each
explorer's ideas the list filters out is recorded on its lens node.

The baselines answer twice. The **prior** pass runs before research. The **informed**
pass gets the same findings the explorers get, but never the existing solutions. Without
it, an idea that merely follows from a finding counts as new, though any model handed the
finding would have said it. Each claimed entry records which pass it came from and how
often the merge dropped an idea for rewording it, so `stats` shows whether the second pass
earns its three agents.

**The merge is blind.** The session that ran the explorers knows which one was the
control, so if it decided what is claimed or duplicate it could favour the draw without
meaning to. Instead `idea-map pool` shuffles every explorer's ideas under anonymous ids,
strips the lens, draw and model, and a separate merger agent decides. The session never
reads the ideas before the merge: explorers write them to files and reply with one line.

### 4.6 The control: testing the draw inside every run

The levers above argue the draw *should* help. A control explorer checks whether it *did*.
It gets the same frame, research, model (opus) and method as the drawn explorers, and runs
blind with them, but has no lens, domains or words. Drawn explorers rotate through three
models, though, so `stats` adds a **matched** row: only the drawn explorers on the
control's model. Between the control and that row only the draw differs, so the
differences are attributable to the draw. With five explorers only two are on opus, so
the row warns when it rests on fewer than three; pool maps to read it.

- **Claimed share.** The draw is meant to pull explorers off the mode. If drawn explorers
  land in the claimed list as often as the control, it didn't.
- **Control also reached.** A drawn idea the control found without a draw didn't need the
  draw.
- **Verdicts and novelty.** Strange is not the same as good (§5). If drawn ideas survive
  the check less often, or score no higher on novelty, the draw adds noise.

`idea-map stats ideas/<slug>` prints these for one map, and `idea-map stats ideas/*` pools
them across maps. One run is one control against N drawn explorers, so a single map is an
anecdote; the pooled table across topics is the evidence.

## 5. What is not proven

- **No end-to-end evaluation.** Each lever rests on the evidence above, but `/diverge` as a
  whole has not been measured against a baseline. The studies used other models, tasks and
  metrics. §6 gives a protocol to measure it.
- **Self-estimated probabilities are approximate.** The 10% tail cut-off relies on the model
  judging what is typical for itself. Over-estimating keeps ordinary ideas. Under-estimating
  throws good ones away. In the first full test run every kept idea was rated 3–9%, and
  some of them still matched the claimed list, so the estimate pushes explorers outward
  but measures nothing. The sampled mode list (§4.5) is the measurement.
- **The control is one explorer.** Per run it is one sample against N, on one model, so a
  difference on a single map may be chance. Pool `stats` across several maps before
  concluding the draw helps or doesn't. The baselines and the control also miss the mode
  of what *people* would suggest; only a human-rated comparison (§6) covers that.
- **I(X;L) is not guaranteed.** An explorer can satisfy the draw on the surface and still
  write a typical idea. The merge drop count is the warning sign.
- **The checker can be wrong.** Prior-art search misses things described in other
  vocabulary, and "unverifiable" is often the honest answer. Two searches is a floor, not
  proof of absence. Every verdict links its sources and records how many searches it
  rests on, so you can check it.
- **Strange is not the same as good.** Novelty and viability are scored separately because
  they trade off [1, 9]. Si et al.'s follow-up found that LLM ideas rated novel lost more
  of their score than human ideas once they were actually carried out [17].
- **Converge hasn't been through a real run yet.** The use cases, attacks and ticket
  drafts are covered by the script's tests and nothing more. The blind merge and the
  explorers' files are new in 1.2.0 too.
- **Novelty is still a judgement.** The checker scores it against an anchored scale (a
  definition per score, based on what its searches found). Before that, on one large map,
  99 of 113 scored ideas got a 2 or a 3. Anchors make scores comparable; they don't make
  them measurements.
- **Disputed foundations.** Hong–Page [12, 12a] and the size of the inter-model hivemind
  effect [6, 7] are contested. They are used here as supporting models, not as load-bearing
  facts.

## 6. Measuring it yourself

Every run measures part of this already: `idea-map stats` compares the drawn explorers
with the control (§4.6). That isolates the draw, but not the rest of the pipeline, against
plainly asking. For that, compare at an **equal number of ideas**:

1. **Baseline**: ask the same model for *k* ideas in one plain prompt, repeated until you
   have as many as `/diverge` produced.
2. Embed every idea with any sentence-embedding model.
3. **Unique ideas**: greedy dedupe at cosine similarity 0.8, the threshold Si et al. used
   [1]. Report unique/total.
4. **Spread**: mean pairwise cosine distance (1 − similarity), as in Meincke et al. [4].
5. **Quality**: blind-rate a sample from both pools for novelty and feasibility, or use the
   checker's verdict mix.

The prediction this README makes is falsifiable: `/diverge` should give a higher
unique/total ratio and a larger mean pairwise distance than the baseline at the same *n*,
with no worse a share of `holds` verdicts.

## 7. Files

```
skills/diverge/
  SKILL.md              the procedure: chart, expand, explore a node, converge
  idea-map              the map's only writer; JSON on stdin, file-locked, renders the
                        pages; `draw` the explorers, `pool` and `merge` blind, `stats`
                        control vs drawn vs matched, `fog`, `unchecked`, `ready`
  baseline-prompt.md    baseline: a plain request for ideas, prior or informed
  research-prompt.md    researcher: report file, findings, existing solutions, open
                        questions; records its own result when run in the background
  explorer-prompt.md    explorer: the draw, tail sampling, the idea file; the control's
                        changes
  merger-prompt.md      blind merger: claimed or not, same or not, as JSON
  checker-prompt.md     checker: assumptions, prior art (two searches minimum),
                        viability, verdict, anchored novelty; records on the map
  attacker-prompt.md    attacker: WRONG, MISSING, BREAKS, VAGUE against one use case
  lenses.txt            60 lenses       ┐
  domains.txt           199 domains     ├ drawn by idea-map draw
  words.txt             479 seed words  ┘
agents/
  diverge-thinker.md    baselines, explorers, merger: Read and Write only
```

### Extending the lists

The draw is only as diverse as these lists, so extend them freely: one entry per line,
appended to the file. A longer list raises the entropy ceiling in §4.1, but each doubling
adds only about 1 bit for lenses, 2 for domains and 3 for words. **Variety matters more
than count.** The lists were written by a model, so they carry its own habits. Entries
from your own life, work and reading break those habits better than more of the same.

- **Lenses** are instructions that force a different way of solving: invert something,
  remove something, move it, change who does it. Keep each one actionable in one sentence.
- **Domains** are fields with their own *mechanisms*, not just their own vocabulary. "Bee
  dances" works because bees have a real method for sharing where food is.
- **Words** are concrete nouns and vivid verbs. Abstract words ("innovation", "synergy")
  give the explorer nothing to grab.

A duplicate line counts twice in the draw, so check after editing:
`sort lenses.txt | uniq -d`.

`tests/idea_map/` covers the script's refusals, rendering, the draw, the blind pool and
merge, and concurrent writers, and `scripts/verify-plugin.sh` runs them.

## 8. References

1. Si, C., Yang, D., Hashimoto, T. (2025). *Can LLMs Generate Novel Research Ideas? A Large-Scale Human Study with 100+ NLP Researchers.* ICLR 2025. [arXiv:2409.04109](https://arxiv.org/abs/2409.04109)
2. Kirk, R., et al. (2024). *Understanding the Effects of RLHF on LLM Generalisation and Diversity.* ICLR 2024. [arXiv:2310.06452](https://arxiv.org/abs/2310.06452)
3. Zhang, J., Yu, S., Chong, D., Sicilia, A., Tomz, M. R., Manning, C. D., Shi, W. (2026). *Verbalized Sampling: How to Mitigate Mode Collapse and Unlock LLM Diversity.* ICML 2026. [arXiv:2510.01171](https://arxiv.org/abs/2510.01171)
4. Meincke, L., Mollick, E., Terwiesch, C. (2024). *Prompting Diverse Ideas: Increasing AI Idea Variance.* [arXiv:2402.01727](https://arxiv.org/abs/2402.01727)
5. Wenger, E., Kenett, Y. (2026). *Large language models are homogeneously creative.* PNAS Nexus. Preprint: *We're Different, We're the Same: Creative Homogeneity Across LLMs*, [arXiv:2501.19361](https://arxiv.org/abs/2501.19361)
6. Jiang, L., et al. (2025). *Artificial Hivemind: The Open-Ended Homogeneity of Language Models (and Beyond).* NeurIPS 2025 Datasets & Benchmarks. [arXiv:2510.22954](https://arxiv.org/abs/2510.22954)
7. Schaeffer, R., et al. (2026). *How Strong Is the Evidence for the Artificial Hivemind?* [arXiv:2609.33936](https://arxiv.org/abs/2609.33936)
8. Doshi, A. R., Hauser, O. P. (2024). *Generative AI enhances individual creativity but reduces the collective diversity of novel content.* Science Advances 10(28), eadn5290. [doi:10.1126/sciadv.adn5290](https://doi.org/10.1126/sciadv.adn5290)
9. Peeperkorn, M., Kouwenhoven, T., Brown, D., Jordanous, A. (2024). *Is Temperature the Creativity Parameter of Large Language Models?* ICCC 2024. [arXiv:2405.00492](https://arxiv.org/abs/2405.00492)
10. Diehl, M., Stroebe, W. (1987). *Productivity Loss in Brainstorming Groups: Toward the Solution of a Riddle.* Journal of Personality and Social Psychology 53, 497–509.
11. Liang, T., et al. (2024). *Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate.* EMNLP 2024. [arXiv:2305.19118](https://arxiv.org/abs/2305.19118)
12. Hong, L., Page, S. E. (2004). *Groups of diverse problem solvers can outperform groups of high-ability problem solvers.* PNAS 101(46), 16385–16389. [PMC528939](https://pmc.ncbi.nlm.nih.gov/articles/PMC528939/)
    12a. Grim, P., et al. *Expertise versus Diversity across Epistemic Landscapes*: a re-examination in which ability beats diversity in other regions of the model. [PDF](https://faculty.washington.edu/conormw/Teaching/Files/FEW_2017/Grim_et_al-Expertise_versus_Diversity_across_Epistemic_Landscapes.pdf)
13. Campbell, D. T. (1960). *Blind variation and selective retention in creative thought as in other knowledge processes.* Psychological Review 67(6), 380–400. Simonton, D. K. (2022). *The Blind-Variation and Selective-Retention Theory of Creativity: Recent Developments and Current Status of BVSR.* Creativity Research Journal. [doi:10.1080/10400419.2022.2059919](https://doi.org/10.1080/10400419.2022.2059919)
14. Dhuliawala, S., et al. (2024). *Chain-of-Verification Reduces Hallucination in Large Language Models.* Findings of ACL 2024. [arXiv:2309.11495](https://arxiv.org/abs/2309.11495)
15. Jansson, D. G., Smith, S. M. (1991). *Design fixation.* Design Studies 12(1).
16. Smith, S. M., Ward, T. B., Schumacher, J. S. (1993). *Constraining effects of examples in a creative generation task.* Memory & Cognition 21, 837–845. [doi:10.3758/BF03202751](https://doi.org/10.3758/BF03202751)
17. Si, C., et al. (2025). *The Ideation–Execution Gap: Execution Outcomes of LLM-Generated versus Human Research Ideas.* [arXiv:2506.20803](https://arxiv.org/abs/2506.20803)
