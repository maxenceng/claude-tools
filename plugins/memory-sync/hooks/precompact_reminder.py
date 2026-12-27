#!/usr/bin/env python3
"""PreCompact hook: have the compaction summary carry what memory has not saved yet.

Claude Code hands this hook's stdout to the summary as instructions, so nothing here can
ask Claude to write a file: the summariser cannot. It lists what is unsaved instead, and
`postcompact_reminder.py` asks Claude to save the list once the session resumes.
"""

print(
    'Include a section headed "Not yet saved to memory". List each user correction, '
    "confirmed non-obvious decision and new convention from this conversation that was not "
    "written to a memory file, in the user's own words where they matter, with the reason "
    "given for it. Leave out anything already saved, and anything the repository or its "
    'history records. When nothing qualifies, write "none" under the heading.'
)
