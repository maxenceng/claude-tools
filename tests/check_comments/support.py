import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SCRIPT = os.path.join(ROOT, "plugins", "ddd-workflow", "scripts", "check-comments.py")


def load():
    spec = importlib.util.spec_from_file_location("check_comments", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(root, *arguments):
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", root, *identity, *arguments], check=True, capture_output=True)


def write(root, path, text):
    full = os.path.join(root, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    return full


def repository(root):
    git(root, "init", "-q", "-b", "main")
    write(root, "old.sh", "# an old comment\necho old\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    git(root, "switch", "-qc", "work")


def check(root, *arguments):
    environment = {name: value for name, value in os.environ.items() if name != "CHECK_ROOT"}
    done = subprocess.run([sys.executable, SCRIPT, *arguments], cwd=root, env=environment,
                          capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def hook(event):
    done = subprocess.run([sys.executable, SCRIPT, "--hook"], input=event if isinstance(event, str) else json.dumps(event),
                          capture_output=True, text=True, check=True)
    return json.loads(done.stdout)["hookSpecificOutput"] if done.stdout else None
