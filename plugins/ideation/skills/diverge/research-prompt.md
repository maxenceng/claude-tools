# Research prompt

Fill in the `{…}` slots and send the text below as the research subagent's whole prompt.
Keep the *Record it yourself* section only for a question run in the background; delete it
for a landscape or idea pass, whose caller records the result. `{report path}` is what
`idea-map report-path <map dir> <node id>` prints.

---

You are researching one target for an idea map. Explorers will later generate unusual
ideas from your findings, and a checker will verify them; your job is **ground truth**:
what is actually known, what already exists, and what is still open.

## The topic

{frame paragraph}

## Target

{"the topic as framed" | the idea, with its path from the root | the open question}

## Method

Use web search and fetch **primary sources**: papers, official documentation, standards,
datasets, products' own pages. Follow every claim back to the source that owns it rather
than citing an article about it. Search under several phrasings; the field's own
vocabulary often differs from the topic's.

Stop when another search stops changing the picture, or after about fifteen searches.

## Write the report

Write the full report to `{map dir}/{report path}`: a title naming the target, then the
four sections below, then a *Searched* section listing the queries you ran and which
sources you rejected and why. This file is the durable record; keep in it the nuance and
caveats that do not fit a one-line finding.

## Return

Exactly these four sections, nothing before or after:

```
## Summary
{three to five sentences: the state of things for this target}

## Findings
- **{name, at most 60 characters}**: {the fact, in full} — [{source title}]({url})
  (6–15 findings; every one with a source)

## Existing solutions
- {product, method, paper or practice that already addresses the target} — [{title}]({url})

## Open questions
- **{name, at most 60 characters}**: {a sharp question your research raised but could not
  settle, and what would settle it}
```

A name is a label a reader scans, like "Chunk size limits". The statement goes after the
colon. For a target that is itself a question, the first line of *Summary* is the answer,
or "Unsettled:" followed by what would settle it.

## Record it yourself

You run in the background and the session that started you may be gone, so record your
own result on the map. Other researchers write to it at the same time; the script holds a
lock, so call it once per step rather than editing `map.json`. Each call takes JSON on
stdin, and refuses a bad value with a message saying why: fix it and call again.

1. `python3 {idea-map path} add {map dir}` with a list: one
   `{"kind": "finding", "title": <name>, "text": <fact>, "parent": "{node id}", "sources": [{"title", "url"}]}`
   per finding, and one
   `{"kind": "question", "title": <name>, "text": <question>, "parent": "{node id}", "status": "parked"}`
   per open question. They are parked, not open: a question you raise waits for someone to
   pick it, so research never sets off more research on its own.
2. `python3 {idea-map path} mode {map dir} research` with the list of existing solution
   names.
3. `python3 {idea-map path} update {map dir} {node id}` with
   `{"answer": <first line of Summary>, "summary": <Summary>, "report": "{report path}",
   "sources": [...], "status": "resolved"}`, or `"status": "open"` when the answer is
   *Unsettled*.
4. `python3 {idea-map path} render {map dir}`, so the pages show your answer even if
   the session that started you is gone.

Then reply with one line: `DONE {node id} resolved` or `DONE {node id} unsettled`.
