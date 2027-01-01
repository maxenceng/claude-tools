import unittest
from unittest import mock

from support import load

detector = load()

FOUND = {
    "A.java": [
        ("class A {} // why\n", [1]),
        ("/** doc */\nclass A {\n  /* block\n   * more */\n}\n", [1, 3]),
        ('String s = """\n  // text\n  """; // why\n', [3]),
        ("char c = '\"'; // why\n", [1]),
    ],
    "a.rs": [
        ("//! crate\n/// item\nfn f() {} // why\n", [1, 2, 3]),
        ("/* a /* b */ still */ fn f() {}\n// why\n", [1, 2]),
        ("fn f<'a>(x: &'a str) {} // why\n", [1]),
        ("let c = '\"'; // why\n", [1]),
        ("// SAFETY: the pointer is valid\nunsafe {}\n", [1]),
    ],
    "a.ts": [
        ("const a = 1 // why\n", [1]),
        ("const half = total / 2 // why / not\n", [1]),
        ("const a = `x ${y /* why */} // text`\n", [1]),
        ("const a = `x ${`// ${z}`}` // why\n", [1]),
        ("i++ / 2 // why\n", [1]),
        ("const a = items! / 2 // why / so\n", [1]),
        ("const a = o.in / 2 // why / so\n", [1]),
        ("/** TSDoc */\nexport type A = <T>(x: T) => void // why\n", [1, 2]),
        ("/// <reference types=\"vite/client\" />\n", [1]),
    ],
    "a.tsx": [
        ("const v = <div>{/* why */}</div>\n", [1]),
        ("const v = (\n  <div\n    // why\n    id=\"a\"\n  />\n)\n", [3]),
        ("const v = <div onClick={() => { /* why */ }}>text</div> // why\n", [1, 1]),
        ("const v = <a href=\"x\">http://y</a>\n// why\n", [2]),
        ("const f = <T,>(x: T) => x // why\n", [1]),
        ("type F = <T>(x: T) => void // why\nconst v = <br />\n", [1]),
        ("const v = <Foo<Bar> a={1}>it's // text</Foo> // why\n", [1]),
    ],
    "a.css": [("a { color: red; } /* why */\n", [1])],
    "a.scss": [("a { b: url(http://x/y); } // why\n", [1])],
    "a.py": [
        ("x = 1  # why\n", [1]),
        ('"""Module."""\n\n\ndef f():\n    """Function."""\n    return "# text"\n', [1, 4 + 1]),
        ('A = 1\n"""what A is"""\n', [2]),
        ("# syntax=docker/dockerfile:1\n", [1]),
        ("# /// script\n# dependencies = ['b']\nimport b\n", [1, 2]),
        ("# /// script\n# we need b here\n# ///\n", [1, 2, 3]),
        ("# /// script\n# note = 'we need b here'\n# ///\n", [1, 2, 3]),
        ("# /// script\n# dependencies = 'we need b here'\n# ///\n", [1, 2, 3]),
        ("# /// script\n# ///\n", [1, 2]),
        ("# /// notes\n# dependencies = ['b']\n# ///\n", [1, 2, 3]),
        ("# /// script\n# # why\n# dependencies = ['b'] # why\n# requires-python = '>=3'\n# ///\n", [2, 3]),
        ("# why\n# /// script\n# dependencies = ['b']\n# ///\n# why\nimport b # why\n", [1, 5, 6]),
        ("# /// script\n# dependencies = []\n# ///\n\n# /// script\n# dependencies = []\n# ///\n", [1, 2, 3, 5, 6, 7]),
        ('def f():\n    x = 1\n    """not first"""\n', [3]),
        ('class A:\n    """Two\n    lines."""\n', [2]),
    ],
    "a.sh": [
        ("# syntax=docker/dockerfile:1\n# /// script\n# dependencies = []\n# ///\n", [1, 2, 3, 4]),
        ("#!/bin/sh\n# why\necho a # why\n", [2, 3]),
        ("x=$(echo a # why\n)\n", [1]),
        ("cat <<EOF # why\n# text\nEOF\n# why\n", [1, 4]),
        ("x=$(case $a in b) echo c;; esac) # why\n", [1]),
        ("echo \"$(echo 'it' \"#\")\" # why\n", [1]),
        ("echo $((1 << 2)) # why\n", [1]),
        ("let x=1<<2\n# why\n", [2]),
        ("[[ $a =~ (#b) ]] && (# why\n  c\n)\n", [1]),
        ("echo a \\\n# why\n", [2]),
    ],
    ".common.zshrc": [("# why\nalias a=b\n", [1])],
    ".bashrc": [("# why\n", [1])],
    ".profile": [("# why\n", [1])],
    "a.zsh": [
        ("a=(#b) # why\n", [1]),
    ],
    "Makefile": [
        ("# why\nA := b # why\n", [1, 2]),
        ("a:\n\t# why\n\techo b # why\n", [2, 3]),
        ("## not a target's help\n", [1]),
        ("A := b ## not a target's help\n", [1]),
        ("a: b ##\n", [1]),
        ("a:\n\techo b \\\n\t  c # why\n", [3]),
    ],
    "Dockerfile": [
        ("FROM a\n# syntax=docker/dockerfile:1\n", [2]),
        ("\n# syntax=docker/dockerfile:1\nFROM a\n", [2]),
        ("# why\n# syntax=docker/dockerfile:1\nFROM a\n", [1, 2]),
        ("# syntax=docker/dockerfile:1\n# why\nFROM a # b\n", [2]),
        ("# syntax=docker/dockerfile:1 because of heredocs\nFROM a\n", [1]),
        ("# syntax=a\n# syntax=b\nFROM a\n", [2]),
        ("# syntax is fixed\nFROM a\n", [1]),
        ("# escape=`\nFROM a\n", [1]),
        ("FROM a\nRUN b \\\n  # why\n  && c\n", [3]),
        ("RUN a # why\n", [1]),
        ("RUN <<EOF\n# text\nEOF\n# why\n", [4]),
        ("FROM a\n\n# hadolint ignore=DL3008 the base pins it\nRUN b # why\n", [4]),
    ],
    "a.yml": [
        ("# why\na: b # why\n", [1, 2]),
        ("a: it's # why\n", [1]),
        ("a: | # why\n  # text\nb: c # why\n", [1, 3]),
        ("steps:\n  - run: |\n      # text\n    # why\n  - b\n", [4]),
        ("a: [b, 'c # d'] # why\n", [1]),
        ("a: \"b\n  # text\" # why\n", [2]),
        ("- |\n  # text\n- b # why\n", [3]),
    ],
    "a.toml": [("# why\na = 'b' # why\n", [1, 2]), ('a = """\n# text""" # why\n', [2])],
    "a.sql": [
        ("-- why\nselect 1 /* why */;\n", [1, 2]),
        ("/* a /* b */ c */ select '--'; -- why\n", [1, 1]),
    ],
    "a.properties": [("# why\n! why\na=b\n", [1, 2]), ("# why \\\n# why\n", [1, 2])],
    "a.xml": [("<a>\n  <!-- why\n  more -->\n</a>\n", [2]), ("<style name='a'>\n<!-- why --></style>\n", [2])],
    "a.html": [("<p>a</p><!-- why -->\n", [1])],
}

LOOK_ALIKES = {
    "A.java": ['String a = "http://b"; char c = \'/\'; int d = e / f / g;\n', 'String a = "\\"// b"; String c = """\n  /* d */\n  """;\n'],
    "a.rs": ['let a = "http://b"; let c = r#"// "d" /* "#; let e = br"//";\n', "let a = '/'; let b = '\\''; let r#fn = \"//\";\n",
             "#![allow(dead_code, reason = \"why\")]\n", 'let a = "one \\\n  // two";\n'],
    "a.ts": ["const a = 'http://b', c = /\\/\\/.*$/, d = /[/*]/g, e = `// ${f} /* `\n", "return /\\/* x/.test(a)\n"],
    "a.tsx": ["const v = <p>http://a /* b */ it's {c}</p>\n", "const v = <><a href='//b' /> // text</>\n"],
    "a.css": ["a { background: url(//b/c); content: '/* d */'; }\n", "a { background: url(/b/*.png); }\n"],
    "a.scss": ["a { background: url(//b/c); content: '// d'; }\n"],
    "a.py": ["a = '# b'\nc = f'{d} # e'\nf = '''\n# g\n'''\n"],
    "a.sh": ["#!/usr/bin/env bash\necho $# ${#a} ${b#c} ${d##*/} e#f '# g' \"# h\" \\# $'# \\' i'\n",
             "cat <<'EOF'\n# a\nEOF\ncat <<-B\n\t# c\n\tB\n", "echo $((16#ff)) \"${a:-# b}\"\n",
             "[[ \"$a\" =~ ^[[:space:]]*(#.*)?$ ]] && b\n", "[[ $a =~ ^(;|#) ]]\n", "[[ $a == @(b|#*) ]]\n",
             "echo \"$(basename case)\" \"a # b\"\n"],
    "Makefile": ["help: ## Show targets\nci: a b ## Run all\nA := \\# $(shell echo '#')\n\techo $$# '# a'\n",
                 "a:\n\techo \"$$(grep -v \"b # c\" d)\"\n"],
    "Dockerfile": ["FROM a\nLABEL b=\"# c\" d=e#f\nRUN echo '# g'\nCOPY <<EOF /h\n# i\nEOF\n",
                   "FROM a\n\n# hadolint ignore=DL3008 the base pins it\nRUN <<EOF\n# text\nEOF\n"],
    "a.yml": ["a: b#c\nd: 'e # f'\ng: \"h # i\"\nj: |\n  # k\n\n  # l\nm: >-\n  # n\n", "a: http://b/#c\n"],
    "a.toml": ["a = 'b # c'\nd = \"e # \\\" f\"\ng = '''\n# h\n'''\n"],
    "a.sql": ["select '-- a', \"/* b */\", 'it''s -- c', d - -1;\n", "do $x$ -- a\n$x$; select $$ -- b $$, e'\\'-- c';\n"],
    "a.properties": ["a=b # c\nd=e\\\n  #f\n"],
    "a.xml": ["<a><![CDATA[<!-- b -->]]> # c // d</a>\n"],
    "a.html": ["<script>const a = '<!-- b -->'</script>\n"],
    "Dockerfile.dockerignore": ["# a\n"],
    "foo.profile": ["# a\n"],
    "a.json": ['{"a": "// b"}\n'],
    "a.md": ["# Title\n<!-- a -->\n"],
}

READ_BY_A_TOOL = {
    "a.sh": ["#!/bin/sh\n", "# shellcheck source=bin/lib.sh\n", "# shellcheck shell=bash\n",
             "# shellcheck disable=SC2034  # read by the caller\n"],
    "a.ts": ["// eslint-disable-next-line no-console -- the command prints\n", "/* eslint-disable a, b -- generated shape */\n",
             "// @ts-expect-error the library types this wrong\n"],
    "a.tsx": ["const v = <p>{/* eslint-disable-next-line a -- the copy is fixed */}</p>\n"],
    "a.css": ["/* stylelint-disable a -- the vendor needs it */\n"],
    "a.py": ["import a  # noqa: E402 the path is set above\n", "a = b  # type: ignore[c]  # untyped library\n",
             "#!/usr/bin/env -S uv run --script\n# /// script\n# requires-python = '>=3.11'\n# dependencies = ['b#c']\n#\n"
             "# [tool.uv]\n# exclude-newer = '2026-01-01T00:00:00Z'\n# ///\nimport b\n"],
    "A.java": ["int a; // NOPMD the framework reads it\n"],
    "a.yml": ["# yamllint disable-line rule:line-length the key is one word\na: b\n"],
    "Dockerfile": ["# hadolint ignore=DL3008 the base image pins it\nRUN a\n", "# syntax=docker/dockerfile:1\nFROM a\n",
                   "#SYNTAX = docker/dockerfile:1\n\nFROM a\n"],
}

WITHOUT_A_REASON_BEHIND_ANOTHER_DIRECTIVE = {
    "a.sh": ["# shellcheck source=/dev/null disable=SC1091\n", "# shellcheck disable=SC1091 enable=all\n"],
    "a.py": ["a = b  # type: ignore[c]  # noqa: E501\n", "import a  # noqa: F401 # type: ignore\n"],
}

WITHOUT_A_REASON = {
    "a.sh": "# shellcheck disable=SC2034\n",
    "a.ts": "// eslint-disable-next-line no-console\n",
    "a.tsx": "// @ts-ignore\n",
    "a.css": "/* stylelint-disable a */\n",
    "a.py": "import a  # noqa: E402\n",
    "A.java": "int a; // NOPMD\n",
    "a.yml": "# yamllint disable\n",
    "Dockerfile": "# hadolint ignore=DL3008\nRUN a\n",
}


class Detection(unittest.TestCase):
    def test_finds_each_comment_on_its_line(self):
        for path, cases in FOUND.items():
            for text, lines in cases:
                with self.subTest(path=path, text=text):
                    self.assertEqual(lines, [comment.line for comment in detector.comments_in(path, text)])

    def test_leaves_what_only_looks_like_a_comment(self):
        for path, cases in LOOK_ALIKES.items():
            for text in cases:
                with self.subTest(path=path, text=text):
                    self.assertEqual([], detector.comments_in(path, text))

    def test_keeps_a_line_a_tool_reads(self):
        for path, cases in READ_BY_A_TOOL.items():
            for text in cases:
                with self.subTest(path=path, text=text):
                    self.assertEqual([], detector.comments_in(path, text))

    def test_refuses_a_lint_exception_without_a_reason(self):
        for path, text in WITHOUT_A_REASON.items():
            with self.subTest(path=path):
                self.assertEqual([detector.NO_REASON], [c.problem for c in detector.comments_in(path, text)])

    def test_a_second_directive_is_no_reason(self):
        for path, cases in WITHOUT_A_REASON_BEHIND_ANOTHER_DIRECTIVE.items():
            for text in cases:
                with self.subTest(path=path, text=text):
                    self.assertEqual([detector.NO_REASON], [c.problem for c in detector.comments_in(path, text)])

    def test_a_directive_look_alike_is_a_comment(self):
        for path, text in (("a.ts", "// eslint-disabled for now -- later\n"), ("a.sh", "# shellcheck is happy\n")):
            with self.subTest(path=path):
                self.assertEqual([detector.COMMENT], [c.problem for c in detector.comments_in(path, text)])

    def test_every_language_has_a_comment_and_a_look_alike(self):
        languages = {name: {detector.language_of(path, "") for path in cases}
                     for name, cases in (("found", FOUND), ("look-alikes", LOOK_ALIKES))}
        for name, covered in languages.items():
            with self.subTest(name):
                self.assertEqual(set(), set(detector.SCANNERS) - covered)

    def test_a_script_without_a_suffix_is_known_by_its_shebang(self):
        self.assertEqual([2], [c.line for c in detector.comments_in("bin/run", "#!/usr/bin/env python3\n# why\n")])
        self.assertEqual([], detector.comments_in("LICENSE", "# why\n"))

    def test_says_so_when_this_python_cannot_read_a_script_block(self):
        with mock.patch.object(detector, "tomllib", None):
            self.assertEqual([], detector.comments_in("a.py", "import a\n"))
            with self.assertRaisesRegex(detector.Unreadable, "needs Python 3.11"):
                detector.comments_in("a.py", "# /// script\n# dependencies = []\n# ///\n")

    def test_windows_line_endings_keep_the_line_numbers(self):
        self.assertEqual([2], [c.line for c in detector.comments_in("a.sh", "echo a\r\n# why\r\n")])
