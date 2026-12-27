#!/usr/bin/env python3
"""PostToolUse(Bash) hook: after a command that reads PR/issue feedback, remind
Claude to check whether anything in it is worth saving to memory once addressed.

Fires narrowly - only on commands that plausibly fetched review comments or
discussion, through `gh` or through `/ticket respond`'s `ticket-tracker pr-feedback` - not on
every call, so a `gh pr create` or a `ticket-tracker board` stays silent.
"""
import json
import re
import sys

TRIGGER = re.compile(
    r"\bgh\s+(api\s+\S*/(comments|reviews|issues)\b|api\s+graphql\b.*\breviewThreads\b"
    r"|pr\s+(view|diff)\b|issue\s+view\b)"
    r"|\bticket-tracker[\"']?\s+pr-feedback\b",
    re.DOTALL,
)


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, TypeError):
        return

    command = payload.get("tool_input", {}).get("command", "")
    if not TRIGGER.search(command):
        return

    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "additionalContext": (
                        "This command read PR/issue feedback. Once you've addressed it, check "
                        "whether any of it is a correction, a confirmed non-obvious decision, or "
                        "a new convention worth saving to memory (per the auto-memory system "
                        "prompt) - not just the comments' content, but how this human reviews and "
                        "what they push back on. Date any claim about the code and name its commit."
                    ),
                }
            }
        )
    )


if __name__ == "__main__":
    main()
