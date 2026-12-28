#!/usr/bin/env python3
"""PreToolUse guard: ask the human before the files that hold the rules are changed.

A failing architecture or lint rule can be silenced by editing the rule, and the build then
passes. CLAUDE.md says to fix the code instead; this makes the other choice a human's.

Shell commands are read as text, so a write that never names the file is not seen. It is a
prompt at the usual moment, not a lock.
"""
import json
import re
import sys

RULE_FILE = (
    r"(?:(?:ArchitectureTest|ModularityTest)\.java|archunit\.properties|architecture\.test\.ts"
    r"|eslint\.config\.js|(?<!node_modules/)\beslint/(?:rules/|plugin\.js)|\btsconfig\.json)"
)
SCRIPT_WRITE = re.compile(r"write_text|writeFile|\.write\(|open\([^)]*,\s*['\"][wa]")
SEGMENT_WRITES = [
    re.compile(pattern + r".*" + RULE_FILE)
    for pattern in (r"\bsed\b.*\s(?:-\w*i|--in-place)", r"\bperl\b.*\s-\w*i", r"\btee\b", r"\b(?:mv|rm|truncate)\s")
] + [
    re.compile(r"\bcp\s.*\s\S*" + RULE_FILE + r"\S*\s*\Z"),
    re.compile(r">\s*['\"]?[^\s<>]*" + RULE_FILE),
]


def changes_a_rule(tool_input):
    if "command" not in tool_input:
        return re.search(RULE_FILE, tool_input.get("file_path", ""))
    command = tool_input["command"]
    if SCRIPT_WRITE.search(command) and re.search(RULE_FILE, command):
        return True
    return any(write.search(segment) for segment in re.split(r"[;&|\n]", command) for write in SEGMENT_WRITES)


def main():
    try:
        tool_input = json.load(sys.stdin)["tool_input"]
    except (ValueError, KeyError):
        return
    if changes_a_rule(tool_input):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": "This changes a file that holds architecture or lint rules. "
                                        "If a rule failed, fix the code; weakening a rule needs an ADR.",
        }}))


if __name__ == "__main__":
    main()
