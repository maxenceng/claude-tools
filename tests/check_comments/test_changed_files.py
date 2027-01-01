import os
import tempfile
import unittest

from support import check, git, repository, write


class ChangedFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        repository(self.root)

    def fails_with(self, *expected):
        status, output = check(self.root)
        self.assertEqual(1, status, output)
        for line in expected:
            self.assertIn(line, output)

    def passes(self):
        status, output = check(self.root)
        self.assertEqual(0, status, output)
        return output

    def commit(self):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "change")

    def test_leaves_an_unchanged_file_with_an_old_comment(self):
        write(self.root, "new.sh", "echo new\n")
        self.assertIn("1 code and config file(s)", self.passes())

    def test_names_the_file_and_line_of_a_committed_change(self):
        write(self.root, "old.sh", "# an old comment\necho new\n")
        self.commit()
        self.fails_with("old.sh:1: comment: # an old comment")

    def test_counts_an_uncommitted_change(self):
        write(self.root, "old.sh", "# an old comment\necho new\n")
        self.fails_with("old.sh:1:")

    def test_counts_an_untracked_file(self):
        write(self.root, "a b/é.sh", "echo a\n# why\n")
        self.fails_with("a b/é.sh:2:")

    def test_counts_a_renamed_file(self):
        git(self.root, "mv", "old.sh", "renamed.sh")
        self.commit()
        self.fails_with("renamed.sh:1:")

    def test_leaves_a_deleted_file(self):
        os.remove(os.path.join(self.root, "old.sh"))
        self.passes()

    def test_leaves_a_file_listed_as_generated(self):
        write(self.root, ".gitattributes", "generated/** linguist-generated\n")
        write(self.root, "generated/a.ts", "// written by a tool\n")
        self.passes()

    def test_covers_the_folder_it_runs_in(self):
        write(self.root, "inside/a.sh", "# why\n")
        write(self.root, "outside/b.sh", "# why\n")
        status, output = check(os.path.join(self.root, "inside"))
        self.assertEqual(1, status)
        self.assertIn("a.sh:1:", output)
        self.assertNotIn("b.sh", output)

    def test_fails_on_a_file_it_cannot_read(self):
        with open(os.path.join(self.root, "a.sh"), "wb") as handle:
            handle.write(b"echo \xff\n")
        write(self.root, "b.py", "def (:\n")
        self.fails_with("a.sh: cannot be read:", "b.py: cannot be read:")

    def test_fails_without_a_main_branch(self):
        git(self.root, "branch", "-D", "main")
        self.fails_with("cannot tell which files changed: none of origin/main, main exists here")

    def test_fails_in_a_shallow_clone(self):
        write(self.root, "a.sh", "echo a\n")
        self.commit()
        git(self.root, "switch", "-q", "main")
        write(self.root, "b.sh", "echo b\n")
        self.commit()
        with tempfile.TemporaryDirectory() as clone:
            git(clone, "clone", "-q", "--depth", "1", "--no-single-branch", "--branch", "work", "file://" + self.root, ".")
            status, output = check(clone)
        self.assertEqual(1, status)
        self.assertIn("no common commit", output)

    def test_fails_outside_a_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(1, check(folder)[0])

    def test_compares_with_the_branch_it_is_given(self):
        write(self.root, "a.sh", "# why\n")
        self.commit()
        self.assertEqual(0, check(self.root, "--base", "work")[0])

    def test_lists_the_comments_of_a_named_file(self):
        status, output = check(self.root, "--files", "old.sh")
        self.assertEqual((1, "old.sh:1: comment: # an old comment\n"), (status, output))
