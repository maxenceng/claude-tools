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

    def page(self, name):
        if name not in ("map.md", ".pool.md"):
            self.run_ok("render", self.dir)
        with open(os.path.join(self.dir, name), encoding="utf-8") as f:
            return f.read()

    def map_md(self):
        return self.page("map.md")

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
        self.assertEqual([e["text"] for e in self.load()["mode"]], ["Meal planner", "Fridge camera"])

    def test_mode_records_where_a_claim_came_from(self):
        self.run_ok("mode", self.dir, "prior", stdin=["Meal planner"])
        self.run_ok("mode", self.dir, "informed", stdin=["Fridge camera"])
        self.assertEqual([e["from"] for e in self.load()["mode"]], ["prior", "informed"])
        self.assertNotEqual(self.run_cmd("mode", self.dir, "vibes", stdin=["x"]).returncode, 0)

    def test_labels_that_would_break_mermaid_are_cleaned(self):
        self.run_ok("add", self.dir, stdin=[
            {"ref": "l", "kind": "lens", "title": "L", "parent": "n0"},
            {"kind": "idea", "title": 'Waste is (30%) "high" [FAO]', "parent": "l"}])
        block = self.map_md().split("```mermaid")[1].split("```")[0]
        self.assertIn("n2[⏳ n2 Waste is 30% high FAO]", block)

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
        self.assertIn(f"[research/{q}.md](research/{q}.md)", self.page("questions.md"))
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
        md = self.page("research.md")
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
                if line.strip().startswith(("control ", "drawn ", "matched "))}
        # drawn: 2 kept + 2 claimed returned; 1 of 2 checked survives; the control reached 1 of 2.
        self.assertEqual(rows["drawn"][1:], ["1", "4", "2", "50%", "50%", "50%", "2.5", "50%"])
        # The one drawn explorer is on the control's model, so matched is the same row.
        self.assertEqual(rows["matched"][1:], rows["drawn"][1:])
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
        self.assertIn("1 parked", self.map_md())
        parked = self.page("questions.md").split("## Parked")[1]
        self.assertIn(f"`{q}` Later maybe", parked)

    def test_searches_is_a_count(self):
        idea = self.add_branch()["idea"]
        self.run_ok("update", self.dir, idea, stdin={"verdict": "holds", "searches": 3})
        for bad in (-1, "two", True):
            self.assertNotEqual(self.run_cmd("update", self.dir, idea, stdin={"searches": bad}).returncode, 0, bad)

    def test_a_report_outside_the_research_folder_is_not_linked(self):
        self.run_ok("add", self.dir, stdin=[{"kind": "research", "title": "R", "parent": "n0", "report": "../../etc/passwd"}])
        self.assertNotIn("](../../etc/passwd)", self.page("research.md"))

    def test_the_merge_records_which_claim_each_drop_hit(self):
        self.run_ok("mode", self.dir, "prior", stdin=["Meal planner"])
        lenses = self.draw(1)
        self.write_explorer(lenses[0]["id"], [("Planner again", "Plans meals.")])
        self.write_explorer(lenses[1]["id"], [("Something new", "New.")])
        pool = self.pool_ideas()
        mine = next(x for x, v in pool["ideas"].items() if v["name"] == "Planner again")
        self.run_ok("merge", self.dir, stdin={"claimed": {mine: "c1"}, "same": []})
        self.assertEqual(self.load()["mode"][0]["hits"], 1)
        self.assertIn("prior 1 hits from 1 entries", self.run_ok("stats", self.dir))

    def test_matched_compares_the_control_only_with_drawn_explorers_on_its_model(self):
        refs = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "o", "kind": "lens", "title": "On opus", "parent": "n0", "model": "opus"},
            {"ref": "s", "kind": "lens", "title": "On sonnet", "parent": "n0", "model": "sonnet"},
            {"ref": "c", "kind": "lens", "title": "Control", "parent": "n0", "model": "opus", "control": True},
            {"kind": "idea", "title": "A", "parent": "o"},
            {"kind": "idea", "title": "B", "parent": "s"},
            {"kind": "idea", "title": "C", "parent": "s"},
        ]))
        out = self.run_ok("stats", self.dir)
        rows = {line.split()[0]: line.split() for line in out.splitlines()
                if line.strip().startswith(("drawn ", "matched "))}
        self.assertEqual(rows["drawn"][1:4], ["2", "3", "3"])
        self.assertEqual(rows["matched"][1:4], ["1", "1", "1"])
        self.assertIn("matched rests on 1 explorer", out)

    # --- titles, novelty, tickets ---------------------------------------------------------

    def test_a_title_is_a_name_of_at_most_60_characters(self):
        long = "x" * 61
        self.assertNotEqual(self.run_cmd("add", self.dir, stdin=[{"kind": "finding", "title": long, "parent": "n0"}]).returncode, 0)
        idea = self.add_branch()["idea"]
        self.assertNotEqual(self.run_cmd("update", self.dir, idea, stdin={"title": long}).returncode, 0)

    def test_an_old_long_title_does_not_block_other_updates(self):
        # Maps from 1.1.0 have sentence titles; they must stay editable.
        idea = self.add_branch()["idea"]
        m = self.load()
        m["nodes"][idea]["title"] = "y" * 120
        with open(os.path.join(self.dir, "map.json"), "w", encoding="utf-8") as f:
            json.dump(m, f)
        self.run_ok("update", self.dir, idea, stdin={"verdict": "holds"})

    def test_novelty_is_a_whole_number_from_1_to_5(self):
        idea = self.add_branch()["idea"]
        self.run_ok("update", self.dir, idea, stdin={"novelty": 5})
        for bad in (0, 6, 2.5, "3", "<b>4</b>", True):
            self.assertNotEqual(self.run_cmd("update", self.dir, idea, stdin={"novelty": bad}).returncode, 0, bad)

    def test_a_ticketed_idea_leaves_the_frontier_and_ready_and_needs_its_key(self):
        idea = self.add_branch()["idea"]
        self.run_ok("update", self.dir, idea, stdin={"verdict": "holds", "novelty": 4})
        self.assertIn(idea, self.run_ok("ready", self.dir))
        self.assertNotEqual(self.run_cmd("update", self.dir, idea, stdin={"status": "ticketed"}).returncode, 0)
        self.run_ok("update", self.dir, idea, stdin={"status": "ticketed", "ticket": "#42"})
        self.assertNotIn(idea, self.run_ok("ready", self.dir))
        self.assertNotIn(idea, self.run_ok("frontier", self.dir))
        self.assertIn("🎫", self.map_md())

    def test_ready_ranks_holds_first_and_skips_ideas_with_open_questions(self):
        refs = self.add_branch()
        more = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "p", "kind": "idea", "title": "Partly", "parent": refs["lens"]},
            {"ref": "h", "kind": "idea", "title": "Holds", "parent": refs["lens"]},
            {"ref": "u", "kind": "idea", "title": "Unsure", "parent": refs["lens"]},
            {"ref": "q", "kind": "question", "title": "Open?", "parent": refs["idea"]},
        ]))
        self.run_ok("update", self.dir, refs["idea"], stdin={"verdict": "holds", "novelty": 5})
        self.run_ok("update", self.dir, more["p"], stdin={"verdict": "partly-known", "novelty": 5})
        self.run_ok("update", self.dir, more["h"], stdin={"verdict": "holds", "novelty": 3})
        self.run_ok("update", self.dir, more["u"], stdin={"verdict": "unverifiable", "novelty": 5})
        order = [line.split("\t")[0] for line in self.run_ok("ready", self.dir).splitlines()]
        self.assertEqual(order, [more["h"], more["p"]])
        self.run_ok("update", self.dir, more["q"], stdin={"status": "resolved", "answer": "Yes"})
        order = [line.split("\t")[0] for line in self.run_ok("ready", self.dir).splitlines()]
        self.assertEqual(order, [refs["idea"], more["h"], more["p"]])

    def test_unchecked_lists_live_ideas_with_no_verdict(self):
        refs = self.add_branch()
        self.assertIn(refs["idea"], self.run_ok("unchecked", self.dir))
        self.run_ok("update", self.dir, refs["idea"], stdin={"verdict": "holds"})
        self.assertEqual(self.run_ok("unchecked", self.dir), "")

    # --- pages ----------------------------------------------------------------------------

    def test_each_idea_gets_its_own_page_and_a_rename_removes_the_old_one(self):
        idea = self.add_branch()["idea"]
        self.run_ok("update", self.dir, idea, stdin={"pitch": "Stickers that show spoilage.", "how": "Mould grows."})
        old = os.path.join(self.dir, "ideas", f"{idea}-mould-as-a-timer.md")
        self.assertIn("Stickers that show spoilage.", self.page(os.path.join("ideas", f"{idea}-mould-as-a-timer.md")))
        self.run_ok("update", self.dir, idea, stdin={"title": "Spoilage stickers"})
        self.run_ok("render", self.dir)
        self.assertFalse(os.path.exists(old))
        self.assertTrue(os.path.exists(os.path.join(self.dir, "ideas", f"{idea}-spoilage-stickers.md")))
        self.assertIn(f"(ideas/{idea}-spoilage-stickers.md)", self.map_md())

    def test_a_write_renders_map_md_only_and_render_builds_the_rest(self):
        idea = self.add_branch()["idea"]
        self.assertIn(idea, self.map_md())
        page = os.path.join(self.dir, "ideas", f"{idea}-mould-as-a-timer.md")
        self.assertFalse(os.path.exists(page))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "research.md")))
        self.run_ok("render", self.dir)
        self.assertTrue(os.path.exists(page))
        self.assertIn("as of the last `idea-map render` (", self.map_md())

    def test_the_mind_map_holds_research_counts_not_findings(self):
        refs = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "r", "kind": "research", "title": "Landscape", "parent": "n0"},
            {"kind": "finding", "title": "F1", "text": "A fact.", "parent": "r"},
            {"kind": "finding", "title": "F2", "parent": "r"},
            {"kind": "question", "title": "Q1", "parent": "r"},
        ]))
        block = self.map_md().split("```mermaid")[1].split("```")[0]
        self.assertIn(f"{refs['r']}[🔎 Landscape · 2 findings · 1 questions]", block)
        self.assertNotIn("F1", block)
        self.assertIn("**F1**: A fact.", self.page("research.md"))

    def test_report_paths_are_named_after_their_node(self):
        r = json.loads(self.run_ok("add", self.dir, stdin=[
            {"ref": "r", "kind": "research", "title": "Chunk size limits?", "parent": "n0"}]))["r"]
        path = self.run_ok("report-path", self.dir, r).strip()
        self.assertEqual(path, f"research/{r}-chunk-size-limits.md")
        self.run_ok("update", self.dir, r, stdin={"report": path})
        self.assertIn(f"[{path}]({path})", self.page("research.md"))

    def test_local_sources_show_as_a_file_and_line_never_a_link(self):
        self.run_ok("add", self.dir, stdin=[{"kind": "finding", "title": "F", "parent": "n0", "sources": [
            {"title": "", "url": "/home/someone/repo/src/chunkers.py:240"},
            {"title": "Range", "url": "/repo/a.py#L12-L30"},
        ]}])
        md = self.page("research.md")
        self.assertIn("chunkers.py, line 240;", md)
        self.assertIn("Range (a.py, lines 12–30)", md)
        self.assertNotIn("](/home", md)
        self.assertNotIn("](/repo", md)

    # --- draw, pool, merge ----------------------------------------------------------------

    def draw(self, n, parent="n0", round_=1):
        return json.loads(self.run_ok("draw", self.dir, parent, str(n), str(round_)))

    def write_explorer(self, lid, ideas, raw=None):
        path = os.path.join(self.dir, ".explore", f"{lid}.md")
        with open(path, "w", encoding="utf-8") as f:
            if raw is not None:
                f.write(raw)
                return
            for name, pitch in ideas:
                f.write(f"### {name}\nPitch: {pitch}\nHow: Somehow.\nFrom: the lens\nProbability: 3%\n"
                        f"Assumes: one\n- two\n\n")

    def pool_ideas(self):
        self.run_ok("pool", self.dir)
        with open(os.path.join(self.dir, ".pool.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_draw_adds_drawn_lenses_round_robin_and_a_control_on_opus(self):
        lenses = self.draw(4)
        self.assertEqual([lv["model"] for lv in lenses], ["opus", "sonnet", "haiku", "opus", "opus"])
        self.assertTrue(lenses[-1]["control"])
        self.assertNotIn("lens", lenses[-1])
        for lv in lenses[:-1]:
            self.assertEqual((len(lv["domains"]), len(lv["words"])), (2, 3))
        nodes = self.load()["nodes"]
        self.assertTrue(all(nodes[lv["id"]]["kind"] == "lens" and nodes[lv["id"]]["round"] == 1 for lv in lenses))
        self.assertTrue(lenses[0]["file"].endswith(os.path.join(".explore", lenses[0]["id"] + ".md")))
        self.assertNotEqual(self.run_cmd("draw", self.dir, lenses[0]["id"], "3", "1").returncode, 0)

    def test_the_pool_hides_lens_draw_and_model_from_the_merger(self):
        lenses = self.draw(1)
        self.write_explorer(lenses[0]["id"], [("Spore clock", "A clock.")])
        self.write_explorer(lenses[1]["id"], [("Plain list", "A list.")])
        out = self.run_ok("pool", self.dir)
        self.assertNotIn("A clock", out)
        pool_md = self.page(".pool.md")
        self.assertIn("x01", pool_md)
        self.assertIn("Spore clock", pool_md)
        for hidden in ("opus", "the lens", "3%", lenses[0]["lens"], lenses[0]["id"]):
            self.assertNotIn(hidden, pool_md)

    def test_merge_places_ideas_counts_drops_and_cleans_up(self):
        lenses = self.draw(2)
        a, b, control = (lv["id"] for lv in lenses)
        self.write_explorer(a, [("Spore clock", "A clock."), ("Dup in a", "Twice.")])
        self.write_explorer(b, [("Spore timer", "A timer.")])
        self.write_explorer(control, [("Spore watch", "Watch."), ("Control only", "Alone.")])
        pool = self.pool_ideas()
        by_name = {v["name"]: x for x, v in pool["ideas"].items()}
        # The merger lists the control's wording first; the idea still goes under a drawn lens.
        same = [[by_name["Spore watch"], by_name["Spore timer"], by_name["Spore clock"]]]
        self.run_ok("merge", self.dir, stdin={"claimed": {}, "same": same})
        nodes = self.load()["nodes"]
        ideas = {v["title"]: v for v in nodes.values() if v["kind"] == "idea"}
        self.assertEqual(set(ideas), {"Spore timer", "Dup in a", "Control only"})
        self.assertEqual(ideas["Spore timer"]["parent"], b)
        self.assertEqual(ideas["Spore timer"]["also_from"], [a, control])
        self.assertEqual(ideas["Spore timer"]["assumes"], ["one", "two"])
        self.assertEqual(ideas["Control only"]["parent"], control)
        self.assertEqual(nodes[a]["dropped"], {"claimed": 0, "duplicate": 1})
        self.assertEqual(nodes[control]["dropped"], {"claimed": 0, "duplicate": 1})
        self.assertFalse(os.path.exists(os.path.join(self.dir, ".pool.md")))
        self.assertEqual(os.listdir(os.path.join(self.dir, ".explore")), [])

    def test_an_idea_matching_a_claimed_idea_drops_its_whole_group(self):
        lenses = self.draw(1)
        self.write_explorer(lenses[0]["id"], [("Old idea again", "Same.")])
        self.write_explorer(lenses[1]["id"], [("Old idea too", "Same.")])
        existing = self.add_branch()["idea"]
        pool = self.pool_ideas()
        xs = sorted(pool["ideas"])
        self.run_ok("merge", self.dir, stdin={"claimed": {xs[0]: existing}, "same": [xs]})
        nodes = self.load()["nodes"]
        self.assertEqual([v["title"] for v in nodes.values() if v["kind"] == "idea"], ["Mould as a timer"])
        self.assertEqual(nodes[lenses[0]["id"]]["dropped"]["claimed"], 1)
        self.assertEqual(self.load()["map_hits"], 1)

    def test_a_missing_or_broken_explorer_file_fails_that_explorer_only(self):
        lenses = self.draw(2)
        a, b, control = (lv["id"] for lv in lenses)
        self.write_explorer(a, [("Fine", "Fine.")])
        self.write_explorer(b, None, raw="### " + "z" * 70 + "\nPitch: p\nHow: h\n")
        out = self.run_ok("pool", self.dir)
        self.assertIn(f"{b}\tfailed\t.explore/{b}.md line 1", out)
        self.assertIn(f"{control}\tfailed\tno file", out)
        xs = list(self.pool_ideas()["ideas"])
        self.run_ok("merge", self.dir, stdin={"claimed": {}, "same": []})
        nodes = self.load()["nodes"]
        self.assertTrue(nodes[b]["failed"] and nodes[control]["failed"])
        self.assertEqual(len(xs), 1)
        self.assertIn("(failed)", self.map_md())

    def test_merge_refuses_ids_not_in_the_pool_and_writes_nothing(self):
        lenses = self.draw(1)
        for lv in lenses:
            self.write_explorer(lv["id"], [("Idea " + lv["id"], "P.")])
        pool = self.pool_ideas()
        before = self.load()
        for bad in ({"claimed": {"x99": "c1"}}, {"claimed": {sorted(pool["ideas"])[0]: "c7"}},
                    {"same": [[sorted(pool["ideas"])[0]], [sorted(pool["ideas"])[0]]]}):
            self.assertNotEqual(self.run_cmd("merge", self.dir, stdin=bad).returncode, 0, bad)
        self.assertEqual(self.load()["nodes"], before["nodes"])

    def test_pool_never_waits_on_an_open_stdin(self):
        # An agent's shell leaves stdin open; reading it unasked hung the run.
        lenses = self.draw(1)
        for lv in lenses:
            self.write_explorer(lv["id"], [("Idea " + lv["id"], "P.")])
        p = subprocess.Popen([sys.executable, SCRIPT, "pool", self.dir], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            p.wait(timeout=10)
        finally:
            p.stdin.close()
            p.stdout.close()
            p.stderr.close()
        self.assertEqual(p.returncode, 0)

    def test_pool_reads_json_on_stdin_too(self):
        lenses = self.draw(1)
        self.run_ok("pool", self.dir, "-", stdin={
            lenses[0]["id"]: [{"name": "From stdin", "pitch": "P", "how": "H", "assumes": ["a", "b"]}],
            lenses[1]["id"]: [{"name": "Control idea", "pitch": "P", "how": "H"}],
        })
        self.run_ok("merge", self.dir, stdin={"claimed": {}, "same": []})
        ideas = {v["title"]: v for v in self.load()["nodes"].values() if v["kind"] == "idea"}
        self.assertEqual(ideas["From stdin"]["assumes"], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
