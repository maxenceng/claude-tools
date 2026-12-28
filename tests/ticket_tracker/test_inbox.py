import os
import unittest

from support import TrackerCase, issue

IN_REVIEW = ["status:in-review", "type:fix", "context:board"]


def feedback(body, threads=(), ci="SUCCESS"):
    return {"data": {"repository": {"pullRequest": {
        "body": body, "updatedAt": "2026-10-28T09:00:00Z",
        "reviewThreads": {"nodes": list(threads)}, "comments": {"nodes": []}, "reviews": {"nodes": []},
        "commits": {"nodes": [{"commit": {"statusCheckRollup": {"state": ci}}}]}}}}}


def thread(resolved):
    return {"isResolved": resolved, "path": "a.py", "line": 1,
            "comments": {"nodes": [{"databaseId": 1, "author": {"login": "h"}, "body": "why?", "diffHunk": "+x"}]}}


class Inbox(TrackerCase):
    def test_an_open_pull_request_says_what_it_waits_on(self):
        self.update(open_prs=[{"number": 7, "title": "Fix it", "url": "u", "isDraft": False}],
                    graphql=feedback("## Open\n\n- Which name?\n\n## Criteria\n\nmet\n\nCloses #50",
                                     [thread(False), thread(True)], "FAILURE"))
        self.assertEqual(self.ok("inbox")["pullRequests"],
                         [{"number": 7, "title": "Fix it", "url": "u", "draft": False, "tickets": [50], "ci": "FAILURE",
                           "unresolvedThreads": 1, "comments": 0, "reviews": 0, "open": "- Which name?"}])

    def test_a_section_that_says_nothing_is_open_leaves_nothing_to_ask(self):
        footer = "\n\n\U0001f916 Generated with [Claude Code](https://claude.com/claude-code)\n\nRefs #50"
        for said, expected in (("Nothing.", ""), ("None", ""), ("- None of the names fit?", "- None of the names fit?")):
            with self.subTest(said):
                self.update(open_prs=[{"number": 7, "title": "t", "url": "u", "isDraft": False}],
                            graphql=feedback("## Open\n\n" + said + footer))
                self.assertEqual(self.ok("inbox")["pullRequests"][0]["open"], expected)

    def test_a_merged_ticket_is_listed_until_done_has_removed_its_status(self):
        self.given(issue(50, title="merged", labels=IN_REVIEW, state="CLOSED", reason="COMPLETED"),
                   issue(51, labels=["type:fix"], state="CLOSED", reason="COMPLETED"),
                   issue(52, labels=IN_REVIEW, state="CLOSED", reason="NOT_PLANNED"),
                   issue(53, labels=IN_REVIEW))
        self.assertEqual(self.ok("inbox"), {"pullRequests": [], "notClosedOut": [{"number": 50, "title": "merged"}]})


class PluginIssue(TrackerCase):
    def body(self, text):
        path = os.path.join(self.dir, "body.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_it_goes_to_the_plugins_repository_and_not_to_the_project(self):
        self.assertEqual(self.ok("plugin-issue", "--title", "run stops", "--body-file", self.body("What happened")),
                         {"url": "https://github.com/p/r/issues/1"})
        state = self.load()
        self.assertEqual(state["plugin_issues"][0]["repo"], "maxenceng/claude-tools")
        self.assertEqual(state["issues"], {})

    def test_a_fault_already_reported_is_refused_with_its_address(self):
        self.update(plugin_issues=[{"title": "Run stops", "url": "https://github.com/p/r/issues/9"}])
        self.refused("plugin-issue", "--title", "run stops", "--body-file", self.body("x"), why="issues/9")
        self.assertEqual(self.writes(), [])

    def test_an_empty_report_is_refused(self):
        self.refused("plugin-issue", "--title", "run stops", "--body-file", self.body(" \n"), why="no body")


if __name__ == "__main__":
    unittest.main()
