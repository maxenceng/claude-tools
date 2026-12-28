import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "..", "..", "templates", "spring-ddd", "scripts", "guard-rule-files.py")


def decision(stdin):
    done = subprocess.run([sys.executable, GUARD], input=stdin, capture_output=True, text=True, check=True)
    return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] if done.stdout else None


class TheRuleFileGuard(unittest.TestCase):
    def test_asks_before_a_file_tool_changes_a_rule(self):
        for path in ("/p/src/test/java/com/acme/ArchitectureTest.java", "/p/src/test/java/com/acme/ModularityTest.java",
                     "/p/src/test/resources/archunit.properties", "/p/frontend/src/architecture.test.ts",
                     "/p/frontend/eslint.config.js", "/p/frontend/eslint/rules/copy-literals.js",
                     "/p/frontend/eslint/plugin.js", "/p/frontend/tsconfig.json"):
            with self.subTest(path):
                self.assertEqual("ask", decision(json.dumps({"tool_input": {"file_path": path}})))

    def test_leaves_other_files_alone(self):
        for path in ("/p/src/test/java/com/acme/CourseTest.java", "/p/frontend/src/App.tsx",
                     "/p/frontend/node_modules/eslint/rules/x.js"):
            with self.subTest(path):
                self.assertIsNone(decision(json.dumps({"tool_input": {"file_path": path}})))

    def test_asks_before_a_shell_command_changes_a_rule(self):
        for command in ("sed -i 's/error/off/' frontend/eslint.config.js",
                        "cd frontend && sed -i.bak s/a/b/ eslint.config.js",
                        "perl -pi -e s/a/b/ src/test/java/com/acme/ArchitectureTest.java",
                        "echo x > frontend/tsconfig.json", "cat >> \"src/test/resources/archunit.properties\" <<E\nx\nE",
                        "echo x | tee frontend/eslint.config.js", "rm src/test/java/com/acme/ModularityTest.java",
                        "cp /tmp/new.js frontend/eslint/rules/copy-literals.js",
                        "python3 - <<'E'\np='frontend/eslint.config.js'\nopen(p,'w').write('')\nE"):
            with self.subTest(command):
                self.assertEqual("ask", decision(json.dumps({"tool_input": {"command": command}})))

    def test_leaves_reading_and_running_the_rules_alone(self):
        for command in ("make test-one T=ArchitectureTest > /tmp/log 2>&1", "cat frontend/eslint.config.js",
                        "grep -n rule src/test/java/com/acme/ArchitectureTest.java > /tmp/out",
                        "sed -n 1,20p frontend/tsconfig.json", "cp frontend/tsconfig.json /tmp/kept.json",
                        "rm /tmp/log; cat frontend/tsconfig.json", "git add frontend/eslint.config.js",
                        "git checkout HEAD -- frontend/eslint.config.js", "sed -i s/a/b/ frontend/src/App.tsx"):
            with self.subTest(command):
                self.assertIsNone(decision(json.dumps({"tool_input": {"command": command}})))

    def test_says_nothing_about_input_it_cannot_read(self):
        self.assertIsNone(decision("not json"))


if __name__ == "__main__":
    unittest.main()
