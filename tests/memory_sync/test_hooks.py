import json
import os
import subprocess
import sys
import unittest

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "memory-sync")
HOOKS = os.path.join(PLUGIN, "hooks")
SECTION = "Not yet saved to memory"


def run(script, stdin=""):
    done = subprocess.run([sys.executable, os.path.join(HOOKS, script)], input=stdin, capture_output=True,
                          text=True, check=True)
    return done.stdout


def after(command):
    return run("gh_comments_reminder.py", json.dumps({"tool_input": {"command": command}}))


class FeedbackReminder(unittest.TestCase):
    def test_speaks_after_a_command_that_reads_feedback(self):
        for command in ("gh pr view 12 --comments", "gh issue view 7", "gh api repos/o/r/pulls/12/comments",
                        "ticket-tracker pr-feedback 12",
                        "/home/me/.claude/plugins/ddd/scripts/ticket-tracker pr-feedback 12 | jq .threads",
                        '"${CLAUDE_PLUGIN_ROOT}/scripts/ticket-tracker" pr-feedback 12'):
            with self.subTest(command):
                output = json.loads(after(command))["hookSpecificOutput"]
                self.assertEqual("PostToolUse", output["hookEventName"])
                self.assertIn("memory", output["additionalContext"])

    def test_stays_silent_after_any_other_command(self):
        for command in ("gh pr create --fill", "gh pr merge 12", "ticket-tracker board", "ticket-tracker ci-log 12",
                        "ticket-tracker pr-reply 12 99", "git status"):
            with self.subTest(command):
                self.assertEqual("", after(command))

    def test_stays_silent_on_input_it_cannot_read(self):
        self.assertEqual("", run("gh_comments_reminder.py", "not json"))


class CompactionReminders(unittest.TestCase):
    def test_both_halves_are_plain_text_naming_the_same_section(self):
        for script in ("precompact_reminder.py", "postcompact_reminder.py"):
            with self.subTest(script):
                output = run(script)
                self.assertIn(SECTION, output)
                self.assertFalse(output.lstrip().startswith("{"))

    def test_the_second_half_runs_only_when_a_session_resumes_from_a_compaction(self):
        with open(os.path.join(HOOKS, "hooks.json"), encoding="utf-8") as handle:
            hooks = json.load(handle)["hooks"]
        self.assertIn("precompact_reminder.py", hooks["PreCompact"][0]["hooks"][0]["command"])
        self.assertEqual(["compact"], [entry["matcher"] for entry in hooks["SessionStart"]])
        self.assertIn("postcompact_reminder.py", hooks["SessionStart"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
