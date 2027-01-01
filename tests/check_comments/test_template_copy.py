import os
import unittest

from support import ROOT, SCRIPT


class TheTemplateCopy(unittest.TestCase):
    def test_is_the_plugins_script(self):
        copy = os.path.join(ROOT, "templates", "spring-ddd", "scripts", "check-comments.py")
        with open(SCRIPT, encoding="utf-8") as ours, open(copy, encoding="utf-8") as theirs:
            self.assertEqual(ours.read(), theirs.read(), "copy %s over %s" % (SCRIPT, copy))
