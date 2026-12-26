import json
import os
import subprocess
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    return subprocess.run(
        [sys.executable, "-m", "docsearch"] + list(args),
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        with open(os.path.join(self.folder, "notes.md"), "w", encoding="utf-8") as handle:
            handle.write("# Notes\n\nA LEFT JOIN keeps every row from the left table.\n")

    def test_index_command_writes_the_index_file(self):
        result = run("index", self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Indexed 1 files", result.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.folder, ".docsearch", "index.json")))

    def test_search_command_finds_the_file(self):
        run("index", self.folder)
        result = run("search", "left join", self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("notes.md", result.stdout)

    def test_search_returns_one_when_nothing_matches(self):
        run("index", self.folder)
        result = run("search", "kubernetes", self.folder)
        self.assertEqual(result.returncode, 1)

    def test_search_json_output_can_be_parsed(self):
        run("index", self.folder)
        result = run("search", "join", self.folder, "--json")
        rows = json.loads(result.stdout)
        self.assertEqual(rows[0]["file"], "notes.md")
        self.assertIn("start_line", rows[0])

    def test_ask_command_prints_the_answer_and_the_source(self):
        run("index", self.folder)
        result = run("ask", "what does a left join keep", self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("keeps every row", result.stdout)
        self.assertIn("notes.md", result.stdout)

    def test_ask_json_output_can_be_parsed(self):
        run("index", self.folder)
        result = run("ask", "what does a left join keep", self.folder, "--json")
        answer = json.loads(result.stdout)
        self.assertEqual(answer["file"], "notes.md")
        self.assertGreater(answer["score"], 0)

    def test_stats_command_reports_counts(self):
        run("index", self.folder)
        result = run("stats", self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Files:    1", result.stdout)

    def test_no_command_prints_help(self):
        result = run()
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage", result.stdout)


if __name__ == "__main__":
    unittest.main()
