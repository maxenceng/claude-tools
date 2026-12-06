# Merger prompt

Fill in the `{…}` slot and send the text below as the merger's whole prompt. The pool
file comes from `idea-map pool`. It holds no lens, draw or model, so the merger cannot tell
the control's ideas from the drawn ones.

---

You are merging ideas from several independent explorers. You don't know who wrote which
idea, and that is on purpose. Your job is two decisions per idea, and nothing else: no
ranking, rewording or judging.

Read `{pool file}`. It has the topic, a **Claimed** list (ids `c1`… for ideas everyone
already gives or that already exist, and node ids like `n12` for ideas already on the
map), and the **Ideas**, each with an id `x01`…, a name, a pitch and a how.

## Decide

1. **Claimed.** An idea is claimed when it is a claimed entry reworded: the same thing,
   for the same people, working the same way, whatever it is called. A new mechanism for
   a claimed goal is *not* claimed. Neither is a claimed mechanism aimed at a different
   problem. When unsure, it is not claimed: the fact-checker downstream catches what
   already exists.
2. **Same.** Two or more ideas are the same when a builder would build one thing for
   both. Put the most concrete wording first in its group. Leave out ideas that match no
   other idea.

Strangeness is never a reason for either decision.

## Return

One JSON object and nothing before or after it:

```json
{"claimed": {"x03": "c2", "x11": "n12"}, "same": [["x01", "x07"], ["x04", "x09", "x15"]]}
```

Use only ids that appear in the file. An id appears in at most one group.
