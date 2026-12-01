"""idea-map is the only writer of a /diverge map, so its refusals are what keep map.json sane."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "..", "plugins", "ideation", "skills", "diverge", "idea-map")


class IdeaMapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "ideas", "food-waste")
        self.run_ok("init", self.dir, stdin={"topic": "Reduce food waste", "frame": "At home."})

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *args, stdin=None):
        return subprocess.run(
            [sys.executable, SCRIPT, *args],
            input=json.dumps(stdin) if stdin is not None else "",
            capture_output=True, text=True,
        )

    def run_ok(self, *args, stdin=None):
        r = self.run_cmd(*args, stdin=stdin)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def load(self):
        with open(os.path.join(self.dir, "map.json"), encoding="utf-8") as f:
            return json.load(f)

    def map_md(self):
        with open(os.path.join(self.dir, "map.md"), encoding="utf-8") as f:
            return f.read()

    def add_branch(self):
        return json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "lens", "kind": "lens", "title": "Inversion x mycology", "parent": "n0"},
            {"ref": "idea", "kind": "idea", "title": "Mould as a timer", "parent": "lens"},
        ]))

    def test_init_refuses_to_overwrite_a_map(self):
        r = self.run_cmd("init", self.dir, stdin={"topic": "Again"})
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.load()["topic"], "Reduce food waste")

    def test_a_batch_wires_parents_through_refs(self):
        refs = self.add_branch()
        nodes = self.load()["nodes"]
        self.assertEqual(nodes[refs["idea"]]["parent"], refs["lens"])
        self.assertEqual(nodes[refs["idea"]]["status"], "open")

    def test_a_bad_node_writes_nothing_from_its_batch(self):
        r = self.run_cmd("add", self.dir, stdin=[
            {"kind": "lens", "title": "fine", "parent": "n0"},
            {"kind": "idea", "title": "orphan", "parent": "nope"},
        ])
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(list(self.load()["nodes"]), ["n0"])

    def test_unknown_kind_and_verdict_are_refused(self):
        self.assertNotEqual(self.run_cmd("add", self.dir, stdin=[{"kind": "x", "title": "t", "parent": "n0"}]).returncode, 0)
        idea = self.add_branch()["idea"]
        self.assertNotEqual(self.run_cmd("update", self.dir, idea, stdin={"verdict": "great"}).returncode, 0)

    def test_only_ideas_take_a_verdict(self):
        lens = self.add_branch()["lens"]
        self.assertNotEqual(self.run_cmd("update", self.dir, lens, stdin={"verdict": "holds"}).returncode, 0)

    def test_a_closing_verdict_leaves_the_idea_on_the_map_as_a_dead_end(self):
        idea = self.add_branch()["idea"]
        self.run_ok("update", self.dir, idea, stdin={"verdict": "exists"})
        self.assertEqual(self.load()["nodes"][idea]["status"], "dead")
        self.assertNotIn(idea, self.run_ok("frontier", self.dir))
        self.assertIn("♻️", self.map_md())

    def test_parent_cannot_be_moved(self):
        idea = self.add_branch()["idea"]
        self.assertNotEqual(self.run_cmd("update", self.dir, idea, stdin={"parent": "n0"}).returncode, 0)

    def test_frontier_ranks_ideas_by_novelty_before_questions(self):
        refs = self.add_branch()
        more = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "q", "kind": "question", "title": "Is it safe?", "parent": refs["idea"]},
            {"ref": "b", "kind": "idea", "title": "Better", "parent": refs["lens"]},
        ]))
        self.run_ok("update", self.dir, refs["idea"], stdin={"verdict": "holds", "novelty": 2})
        self.run_ok("update", self.dir, more["b"], stdin={"verdict": "holds", "novelty": 5})
        order = [line.split("\t")[0] for line in self.run_ok("frontier", self.dir).splitlines()]
        self.assertEqual(order, [more["b"], refs["idea"], more["q"]])

    def test_mode_claims_are_deduplicated(self):
        self.run_ok("mode", self.dir, stdin=["Meal planner", "meal planner ", "Fridge camera"])
        self.assertEqual(self.load()["mode"], ["Meal planner", "Fridge camera"])

    def test_labels_that_would_break_mermaid_are_cleaned(self):
        self.run_ok("add", self.dir, stdin=[{"kind": "finding", "title": 'Waste is (30%) "high" [FAO]', "parent": "n0"}])
        block = self.map_md().split("```mermaid")[1].split("```")[0]
        self.assertIn("n1(Waste is 30% high FAO)", block)

    def test_rendered_map_nests_by_parent(self):
        self.add_branch()
        block = self.map_md().split("```mermaid")[1].split("```")[0].splitlines()
        self.assertIn("    n1{{🎲 Inversion x mycology}}", block)
        self.assertIn("      n2[⏳ n2 Mould as a timer]", block)

    def test_concurrent_writers_lose_nothing(self):
        # Background researchers record into one map at once; without the lock, the last
        # read-modify-write wins and the others' findings vanish.
        procs = [
            subprocess.Popen([sys.executable, SCRIPT, "add", self.dir], stdin=subprocess.PIPE,
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            for _ in range(12)
        ]
        for i, p in enumerate(procs):
            p.stdin.write(json.dumps([{"kind": "finding", "title": f"f{i}", "parent": "n0"}]))
            p.stdin.close()
        for p in procs:
            self.assertEqual(p.wait(), 0, p.stderr.read())
        titles = {n["title"] for n in self.load()["nodes"].values()}
        self.assertEqual({f"f{i}" for i in range(12)}, titles - {"Reduce food waste"})
        self.assertEqual(len(self.load()["nodes"]), 13)

    def test_a_research_report_renders_as_a_link(self):
        q = json.loads(self.run_ok("add", self.dir, stdin=[{"ref": "q", "kind": "question", "title": "Safe?", "parent": "n0"}]))["q"]
        self.run_ok("update", self.dir, q, stdin={"report": f"research/{q}.md", "answer": "Yes", "status": "resolved"})
        self.assertIn(f"[research/{q}.md](research/{q}.md)", self.map_md())
        self.assertNotIn(q, self.run_ok("frontier", self.dir))

    def test_web_sourced_text_cannot_inject_markdown_or_html(self):
        # Researchers copy titles and links from fetched pages into the map, and map.md
        # is opened in previewers that render HTML and follow links.
        self.run_ok("add", self.dir, stdin=[{
            "kind": "finding", "parent": "n0",
            "title": "ok\n\n## Injected heading <img src=x onerror=alert(1)>",
            "sources": [
                {"title": "click](javascript:alert(1)) [x", "url": "javascript:alert(1)"},
                {"title": "Real", "url": "https://example.org/a_(b)"},
            ],
        }])
        md = self.map_md().split("## Nodes")[1]
        self.assertNotIn("<img", md)
        self.assertNotIn("\n## Injected", md)
        self.assertNotRegex(md, r"(?<!\\)\]\(javascript:")
        self.assertIn("[Real](https://example.org/a_%28b%29)", md)

    def test_help_after_a_command_never_creates_a_folder(self):
        # `idea-map add --help` used to take "--help" as the map folder and lock it into existence.
        cwd = self.tmp.name
        for cmd in ("add", "mode", "update", "stats"):
            r = subprocess.run([sys.executable, SCRIPT, cmd, "--help"], cwd=cwd, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("idea-map", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(cwd, "--help")))

    def add_explorers(self):
        """A drawn lens and the control, each with one idea, as a merge leaves them."""
        return json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "drawn", "kind": "lens", "title": "Inversion", "parent": "n0", "model": "opus"},
            {"ref": "control", "kind": "lens", "title": "Control (no draw)", "parent": "n0",
             "control": True, "model": "opus"},
            {"ref": "a", "kind": "idea", "title": "Drawn only", "parent": "drawn"},
            {"ref": "b", "kind": "idea", "title": "Both reached it", "parent": "drawn", "also_from": ["control"]},
            {"ref": "c", "kind": "idea", "title": "Control only", "parent": "control"},
        ]))

    def test_also_from_resolves_refs_and_must_name_a_lens(self):
        refs = self.add_explorers()
        self.assertEqual(self.load()["nodes"][refs["b"]]["also_from"], [refs["control"]])
        bad = self.run_cmd("add", self.dir, stdin=[
            {"kind": "idea", "title": "x", "parent": refs["drawn"], "also_from": [refs["a"]]}])
        self.assertNotEqual(bad.returncode, 0)

    def test_dropped_and_control_are_lens_fields_with_a_fixed_shape(self):
        refs = self.add_explorers()
        self.run_ok("update", self.dir, refs["drawn"], stdin={"dropped": {"claimed": 2, "duplicate": 1}})
        for patch in ({"dropped": {"claimed": -1}}, {"dropped": {"rewords": 1}}, {"dropped": 3},
                      {"control": "yes"}):
            self.assertNotEqual(self.run_cmd("update", self.dir, refs["drawn"], stdin=patch).returncode, 0, patch)
        self.assertNotEqual(self.run_cmd("update", self.dir, refs["a"], stdin={"dropped": {"claimed": 1}}).returncode, 0)

    def test_the_control_renders_apart_from_drawn_lenses(self):
        refs = self.add_explorers()
        block = self.map_md().split("```mermaid")[1].split("```")[0]
        self.assertIn(f"{refs['control']}{{{{⚖️ Control no draw}}}}", block)
        self.assertIn(f"{refs['drawn']}{{{{🎲 Inversion}}}}", block)

    def test_stats_compares_control_with_drawn_explorers(self):
        refs = self.add_explorers()
        self.run_ok("update", self.dir, refs["drawn"], stdin={"dropped": {"claimed": 2, "duplicate": 0}})
        self.run_ok("update", self.dir, refs["control"], stdin={"dropped": {"claimed": 3, "duplicate": 0}})
        self.run_ok("update", self.dir, refs["a"], stdin={"verdict": "holds", "novelty": 4})
        self.run_ok("update", self.dir, refs["b"], stdin={"verdict": "exists", "novelty": 1})
        self.run_ok("update", self.dir, refs["c"], stdin={"verdict": "partly-known", "novelty": 2})
        rows = {line.split()[0]: line.split() for line in self.run_ok("stats", self.dir).splitlines()
                if line.strip().startswith(("control ", "drawn "))}
        # drawn: 2 kept + 2 claimed returned; 1 of 2 checked survives; the control reached 1 of 2.
        self.assertEqual(rows["drawn"][1:], ["1", "4", "2", "50%", "50%", "50%", "2.5", "50%"])
        # control: 1 kept + 3 claimed returned.
        self.assertEqual(rows["control"][1:], ["1", "4", "1", "75%", "100%", "0%", "2.0"])

    def test_stats_pools_several_maps(self):
        self.add_explorers()
        other = os.path.join(self.tmp.name, "ideas", "other")
        self.run_ok("init", other, stdin={"topic": "Other"})
        self.run_ok("add", other, stdin=[{"kind": "lens", "title": "L", "parent": "n0"}])
        out = self.run_ok("stats", self.dir, other)
        self.assertIn("pooled over 2 maps", out)
        self.assertIn("no control explorer on this map", out)

    def test_fog_lists_only_questions_due_a_researcher_oldest_first(self):
        refs = self.add_branch()
        dead = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "dead", "kind": "idea", "title": "Gone", "parent": refs["lens"]}]))["dead"]
        self.run_ok("update", self.dir, dead, stdin={"verdict": "exists"})
        q = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "old", "kind": "question", "title": "Oldest", "parent": "n0"},
            {"ref": "new", "kind": "question", "title": "Newer", "parent": refs["idea"]},
            {"ref": "done", "kind": "question", "title": "Researched", "parent": "n0"},
            {"ref": "parked", "kind": "question", "title": "Raised by a researcher", "parent": "n0", "status": "parked"},
            {"ref": "orphaned", "kind": "question", "title": "About a dead idea", "parent": dead},
        ]))
        self.run_ok("update", self.dir, q["done"], stdin={"report": f"research/{q['done']}.md", "status": "open"})
        due = [line.split("\t")[0] for line in self.run_ok("fog", self.dir).splitlines()]
        self.assertEqual(due, [q["old"], q["new"]])
        self.assertEqual(self.run_ok("fog", self.dir, "1").split("\t")[0], q["old"])
        self.assertNotEqual(self.run_cmd("fog", self.dir, "lots").returncode, 0)

    def test_parked_questions_render_apart_from_the_frontier(self):
        q = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "p", "kind": "question", "title": "Later maybe", "parent": "n0", "status": "parked"}]))["p"]
        self.assertNotIn(q, self.run_ok("frontier", self.dir))
        frontier = self.map_md().split("## Frontier")[1].split("## Nodes")[0]
        self.assertIn("Parked questions", frontier)
        self.assertIn(f"`{q}` Later maybe", frontier)

    def test_searches_is_a_count(self):
        idea = self.add_branch()["idea"]
        self.run_ok("update", self.dir, idea, stdin={"verdict": "holds", "searches": 3})
        for bad in (-1, "two", True):
            self.assertNotEqual(self.run_cmd("update", self.dir, idea, stdin={"searches": bad}).returncode, 0, bad)

    def test_a_report_outside_the_research_folder_is_not_linked(self):
        self.run_ok("add", self.dir, stdin=[{"kind": "research", "title": "R", "parent": "n0", "report": "../../etc/passwd"}])
        self.assertNotIn("](../../etc/passwd)", self.map_md())


if __name__ == "__main__":
    unittest.main()
