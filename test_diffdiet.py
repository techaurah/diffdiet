import unittest

from diffdiet import analyze, render

LEAN = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1 +1,2 @@
 x = 1
+y = x + 1
diff --git a/tests/test_app.py b/tests/test_app.py
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -1 +1,2 @@
 def test_x(): pass
+def test_y(): assert True
"""

BLOATED = """diff --git a/package.json b/package.json
--- a/package.json
+++ b/package.json
@@ -1 +1,2 @@
 {}
+{"dependencies": {"left-pad": "1.0.0"}}
diff --git a/src/new.py b/src/new.py
new file mode 100644
--- /dev/null
+++ b/src/new.py
@@ -0,0 +1,3 @@
+# TODO: finish this later
+api_key = "PLACEHOLDER_VALUE_123456"
+class WidgetFactory:
"""


class DiffDietTests(unittest.TestCase):
    def test_lean_diff_scores_low(self):
        report = analyze(LEAN)
        self.assertEqual(report.files, 2)
        self.assertEqual(report.added, 2)
        self.assertEqual(report.test_added, 1)
        self.assertLess(report.score, 15)
        self.assertEqual(report.grade, "A")

    def test_bloat_signals_are_counted(self):
        report = analyze(BLOATED)
        self.assertEqual(report.new_files, 1)
        self.assertEqual(report.manifests_touched, ["package.json"])
        self.assertEqual(report.todos_added, 1)
        self.assertEqual(report.secret_like, 1)
        self.assertGreaterEqual(report.abstractions, 1)
        self.assertGreater(report.score, analyze(LEAN).score)

    def test_secret_value_is_never_printed(self):
        text = render(analyze(BLOATED))
        self.assertNotIn("PLACEHOLDER_VALUE", text)
        self.assertIn("secret-like", text)

    def test_roman_urdu_render(self):
        text = render(analyze(LEAN), lang="ur-roman")
        self.assertIn("mehfooz", text)

    def test_empty_diff(self):
        report = analyze("")
        self.assertEqual(report.score, 0)
        self.assertEqual(report.grade, "A")


if __name__ == "__main__":
    unittest.main()
