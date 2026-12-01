# Research prompt

Fill in the `{…}` slots and send the text below as the research subagent's whole prompt.

---

You are researching one target for an idea map. Explorers will later generate unusual
ideas from your findings, and a checker will verify them; your job is **ground truth**:
what is actually known, what already exists, and what is still open.

## The topic

{frame paragraph}

## Target

{"the topic as framed" | the idea, with its path from the root | the open question}

## Method

Use web search and fetch primary sources: papers, official documentation, standards,
datasets, products' own pages. Prefer a primary source over an article about it. Search
under several phrasings; the field's own vocabulary often differs from the topic's.

Stop when another search stops changing the picture, or after about fifteen searches.

## Return

Exactly these four sections, nothing before or after:

```
## Summary
{three to five sentences: the state of things for this target}

## Findings
- {one fact} — [{source title}]({url})
  (6–15 findings; every one with a source)

## Existing solutions
- {product, method, paper or practice that already addresses the target} — [{title}]({url})

## Open questions
- {a sharp question your research raised but could not settle, and what would settle it}
```

For a target that is itself a question, the first line of *Summary* is the answer, or
"Unsettled:" followed by what would settle it.
