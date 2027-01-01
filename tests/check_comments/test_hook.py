import json
import os
import tempfile
import unittest

from support import ROOT, hook, write


class TheHook(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        os.mkdir(os.path.join(self.root, ".git"))

    def write(self, path, content):
        return hook({"tool_name": "Write", "tool_input": {"file_path": os.path.join(self.root, path), "content": content}})

    def edit(self, path, old, new, **more):
        return hook({"tool_name": "Edit", "tool_input": {
            "file_path": os.path.join(self.root, path), "old_string": old, "new_string": new, **more}})

    def assert_refused(self, answer):
        self.assertEqual("deny", answer["permissionDecision"])
        for home in ("a name", "a test", "an ADR", "the ticket"):
            self.assertIn(home, answer["permissionDecisionReason"])

    def test_refuses_a_new_file_with_a_comment(self):
        self.assert_refused(self.write("a.sh", "# why\necho a\n"))

    def test_allows_a_new_file_without_one(self):
        self.assertIsNone(self.write("a.sh", "#!/bin/sh\necho a\n"))

    def test_refuses_an_edit_that_adds_or_rewords_a_comment(self):
        write(self.root, "a.sh", "# old\necho a\n")
        self.assert_refused(self.edit("a.sh", "echo a", "echo a # why"))
        self.assert_refused(self.edit("a.sh", "# old", "# new"))
        self.assert_refused(self.edit("a.sh", "echo a", "# old\necho a"))

    def test_judges_an_edit_by_the_whole_file(self):
        write(self.root, "a.sh", "cat <<EOF\ntext\nEOF\n")
        self.assertIsNone(self.edit("a.sh", "text", "# text"))

    def test_sees_every_replacement(self):
        write(self.root, "a.sh", "echo a\necho a\n")
        self.assertIn("2 comment(s)", self.edit("a.sh", "echo a", "echo a # b", replace_all=True)["permissionDecisionReason"])

    def test_allows_an_edit_beside_old_comments_and_asks_for_the_whole_file(self):
        write(self.root, "a.sh", "# one\necho a\n# two\n")
        for answer in (self.edit("a.sh", "echo a", "  echo b"), self.write("a.sh", "echo b\n# two\n")):
            self.assertNotIn("permissionDecision", answer)
            self.assertIn("clear the whole file", answer["additionalContext"])

    def test_allows_a_change_on_the_line_of_an_old_docstring(self):
        write(self.root, "a.py", 'def f(): """é doc"""\n')
        self.assertNotIn("permissionDecision", self.edit("a.py", "def f", "def g"))

    def test_says_nothing_once_the_last_comment_is_gone(self):
        write(self.root, "a.sh", "# one\r\necho a\r\n")
        self.assertIsNone(self.edit("a.sh", "# one\necho a\n", "echo a\n"))

    def test_refuses_a_lint_exception_without_a_reason(self):
        self.assert_refused(self.write("a.py", "import a  # noqa: F401\n"))
        self.assertIsNone(self.write("a.py", "import a  # noqa: F401 re-exported\n"))

    def test_a_file_in_the_project_turns_it_off_there_only(self):
        write(self.root, ".claude/allow-comments", "")
        self.assertIsNone(self.write("deep/er/a.sh", "# why\n"))
        nested = os.path.join(self.root, "nested")
        os.makedirs(os.path.join(nested, ".git"))
        self.assert_refused(self.write("nested/a.sh", "# why\n"))

    def test_leaves_what_it_cannot_judge(self):
        self.assertIsNone(self.write("a.md", "<!-- why -->\n"))
        self.assertIsNone(self.write("a.py", "def (: # why\n"))
        self.assertIsNone(hook("not json"))
        self.assertIsNone(hook({"tool_name": "Read", "tool_input": {"file_path": "/a.sh"}}))

    def test_the_plugin_runs_it_before_each_edit_and_write(self):
        with open(os.path.join(ROOT, "plugins", "ddd-workflow", "hooks", "hooks.json"), encoding="utf-8") as handle:
            entry, = json.load(handle)["hooks"]["PreToolUse"]
        self.assertEqual("Edit|Write", entry["matcher"])
        self.assertIn("/scripts/check-comments.py\" --hook", entry["hooks"][0]["command"])
