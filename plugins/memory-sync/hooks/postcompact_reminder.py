#!/usr/bin/env python3
"""SessionStart(compact) hook: ask Claude to save what the compaction summary listed.

The other half of `precompact_reminder.py`, which has the summary list what memory was
still missing. SessionStart is the first event after a compaction whose output Claude reads.
"""

print(
    'The conversation was just compacted. If its summary has a "Not yet saved to memory" '
    "section with entries, save each one to memory now, per the auto-memory instructions: "
    "check for an existing memory that covers it first, and skip what does not belong there. "
    "Date any claim about the code and name its commit, since the code will move on. "
    "Then carry on with the task. If the section is missing or says none, do nothing about it."
)
