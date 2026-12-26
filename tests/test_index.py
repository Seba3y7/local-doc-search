import os
import tempfile
import unittest

from docsearch.index import Index, build_index, find_files, index_path, split_passages


class SplitPassageTests(unittest.TestCase):
    def test_blank_line_starts_a_new_passage(self):
        chunks = split_passages("one\ntwo\n\nthree")
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0], (1, 2, "one\ntwo"))
        self.assertEqual(chunks[1], (4, 4, "three"))

    def test_long_paragraph_is_cut(self):
        text = "\n".join("line %d" % number for number in range(1, 14))
        chunks = split_passages(text, max_lines=6)
        self.assertEqual(len(chunks), 3)
        self.assertEqual(chunks[0][0], 1)
        self.assertEqual(chunks[0][1], 6)
        self.assertEqual(chunks[1][0], 7)

    def test_empty_text_has_no_passages(self):
        self.assertEqual(split_passages("   \n\n"), [])


class BuildIndexTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.write("a.md", "python lists are mutable\n")
        self.write("b.txt", "sql joins combine tables\n")
        self.write("notes.pdf", "this file is ignored\n")

    def write(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_only_text_files_are_indexed(self):
        self.assertEqual(find_files(self.folder), ["a.md", "b.txt"])

    def test_passages_are_indexed(self):
        index = build_index(self.folder)
        self.assertEqual(len(index.passages), 2)
        self.assertIn("python", index.postings)
        self.assertEqual(index.doc_freq["python"], 1)

    def test_term_frequency_is_counted(self):
        self.write("c.md", "cache cache cache\n")
        index = build_index(self.folder)
        self.assertEqual(index.postings["cache"][2], 3)

    def test_hidden_folders_are_skipped(self):
        os.makedirs(os.path.join(self.folder, ".docsearch"))
        self.write(os.path.join(".docsearch", "old.txt"), "should not be indexed\n")
        self.assertEqual(find_files(self.folder), ["a.md", "b.txt"])

    def test_save_and_load_keeps_the_same_data(self):
        index = build_index(self.folder)
        index.save(index_path(self.folder))
        loaded = Index.load(index_path(self.folder))
        self.assertEqual(len(loaded.passages), len(index.passages))
        self.assertEqual(loaded.postings, index.postings)
        self.assertEqual(loaded.doc_freq, index.doc_freq)

    def test_unchanged_file_keeps_its_stored_text(self):
        first = build_index(self.folder)
        second = build_index(self.folder, previous=first)
        self.assertEqual(second.files["a.md"]["passages"], first.files["a.md"]["passages"])

    def test_changed_file_is_read_again(self):
        first = build_index(self.folder)
        self.write("a.md", "rust ownership rules\n")
        os.utime(os.path.join(self.folder, "a.md"), (0, 0))
        second = build_index(self.folder, previous=first)
        self.assertIn("rust", second.postings)
        self.assertNotIn("mutable", second.postings)


if __name__ == "__main__":
    unittest.main()
