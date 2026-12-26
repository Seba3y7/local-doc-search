import unittest

from docsearch.index import Index, Passage
from docsearch.rank import idf, score_passages, search


def make_index(texts):
    index = Index()
    for number, text in enumerate(texts):
        index.add(Passage(id=number, file="f%d.md" % number, start=1, end=1, text=text))
    return index


class RankTests(unittest.TestCase):
    def test_rare_word_scores_higher_than_common_word(self):
        index = make_index(["cache hit", "cache miss", "cache line", "unrelated words here"])
        rare = idf(index, "unrelated")
        common = idf(index, "cache")
        self.assertGreater(rare, common)

    def test_passage_with_more_matches_ranks_first(self):
        index = make_index(["sql join tables", "join join join", "python lists"])
        hits = search(index, "join", limit=3)
        self.assertEqual(hits[0].passage.text, "join join join")

    def test_only_matching_passages_are_returned(self):
        index = make_index(["sql join tables", "python lists"])
        hits = search(index, "join")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].passage.text, "sql join tables")

    def test_unknown_word_finds_nothing(self):
        index = make_index(["sql join tables"])
        self.assertEqual(search(index, "kubernetes"), [])

    def test_stopword_only_query_finds_nothing(self):
        index = make_index(["sql join tables"])
        self.assertEqual(search(index, "what is the"), [])

    def test_quoted_phrase_adds_score(self):
        index = make_index(["a dead lock happens here", "a lock and a dead end"])
        without = score_passages(index, ["lock"])
        with_phrase = score_passages(index, ["lock"], ["dead lock"])
        self.assertGreater(with_phrase[0], without[0])

    def test_limit_is_respected(self):
        index = make_index(["join one", "join two", "join three"])
        self.assertEqual(len(search(index, "join", limit=2)), 2)

    def test_scores_are_sorted_high_to_low(self):
        index = make_index(["cache", "cache cache", "cache cache cache"])
        scores = [hit.score for hit in search(index, "cache")]
        self.assertEqual(scores, sorted(scores, reverse=True))


if __name__ == "__main__":
    unittest.main()
