import unittest

from docsearch.tokenizer import phrases, query_terms, tokens, words


class TokenizerTests(unittest.TestCase):
    def test_words_are_lowercased(self):
        self.assertEqual(words("Hello WORLD"), ["hello", "world"])

    def test_numbers_are_kept(self):
        self.assertEqual(words("Python 3 is out"), ["python", "3", "is", "out"])

    def test_stopwords_are_dropped(self):
        self.assertEqual(tokens("what is the database"), ["database"])

    def test_single_letters_are_dropped(self):
        self.assertEqual(tokens("a b tree"), ["tree"])

    def test_phrases_are_pulled_out(self):
        self.assertEqual(phrases('find "dead lock" here'), ["dead lock"])

    def test_empty_phrase_is_ignored(self):
        self.assertEqual(phrases('nothing "" here'), [])

    def test_quoted_phrase_is_removed_from_the_terms(self):
        self.assertEqual(query_terms('"dead lock" in sql'), ["sql"])

    def test_unquoted_words_are_terms(self):
        self.assertEqual(query_terms("binary search sorted"), ["binary", "search", "sorted"])


if __name__ == "__main__":
    unittest.main()
