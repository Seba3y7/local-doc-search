import unittest

from docsearch.index import Index, Passage
from docsearch.qa import answer_question, sentence_score, split_sentences


def make_index(texts):
    index = Index()
    for number, text in enumerate(texts):
        index.add(Passage(id=number, file="f%d.md" % number, start=1, end=1, text=text))
    return index


class SentenceTests(unittest.TestCase):
    def test_sentences_are_split_on_full_stops(self):
        self.assertEqual(len(split_sentences("One. Two. Three.")), 3)

    def test_offsets_point_into_the_passage(self):
        pairs = split_sentences("One. Two.")
        self.assertEqual(pairs[0][1], 0)
        self.assertEqual(pairs[1][1], 5)


class AnswerTests(unittest.TestCase):
    def test_answer_is_the_sentence_that_has_the_words(self):
        index = make_index([
            "A stack is last in first out. A queue is first in first out.",
            "SQL joins combine tables from two places.",
        ])
        found = answer_question(index, "what order does a queue use")
        self.assertIn("queue", found.sentence)
        self.assertEqual(found.file, "f0.md")

    def test_line_number_is_reported(self):
        index = Index()
        index.add(Passage(id=0, file="notes.md", start=10, end=14,
                          text="Some text.\nMore text about indexes.\nEnd."))
        found = answer_question(index, "what about indexes")
        self.assertEqual(found.file, "notes.md")
        self.assertEqual(found.line, 11)

    def test_no_match_returns_none(self):
        index = make_index(["python lists are mutable"])
        self.assertIsNone(answer_question(index, "kubernetes deployment"))

    def test_coverage_matters_more_than_one_common_word(self):
        sentence = "A database index makes lookups faster"
        weak = sentence_score(sentence, ["index", "kubernetes"], 0.0)
        strong = sentence_score(sentence, ["index", "lookups"], 0.0)
        self.assertGreater(strong, weak)


if __name__ == "__main__":
    unittest.main()
