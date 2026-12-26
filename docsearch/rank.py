"""Score passages against a query with BM25.

BM25 is the ranking formula most search engines used before machine learning.
For every query term it looks at how often the term appears in a passage (tf),
how rare the term is across the whole index (idf), and how long the passage is
compared with the average, so long passages do not win just by being long.
"""

import math

from .tokenizer import phrases, query_terms

K1 = 1.5   # how fast repeated terms stop adding score
B = 0.75   # how strongly passage length is normalised
PHRASE_BONUS = 2.0


class Hit:
    def __init__(self, passage, score):
        self.passage = passage
        self.score = score

    def __repr__(self):
        return "Hit(%s:%s, %.3f)" % (self.passage.file, self.passage.start, self.score)


def idf(index, term):
    total = len(index.passages)
    freq = index.doc_freq.get(term, 0)
    if freq == 0:
        return 0.0
    return math.log(1 + (total - freq + 0.5) / (freq + 0.5))


def score_passages(index, terms, phrase_list=(), k1=K1, b=B):
    """Return {passage id: score} for the given terms and quoted phrases."""
    scores = {}
    if not index.passages:
        return scores
    average = index.average_length() or 1.0

    for term in terms:
        postings = index.postings.get(term)
        if not postings:
            continue
        weight = idf(index, term)
        for passage_id, count in postings.items():
            length = index.passages[passage_id].length
            normaliser = count + k1 * (1 - b + b * length / average)
            scores[passage_id] = scores.get(passage_id, 0.0) + weight * count * (k1 + 1) / normaliser

    for phrase in phrase_list:
        needle = phrase.lower()
        for passage in index.passages:
            hits = passage.text.lower().count(needle)
            if hits:
                scores[passage.id] = scores.get(passage.id, 0.0) + PHRASE_BONUS * hits

    return scores


def search(index, query, limit=5, k1=K1, b=B):
    """The best passages for a query, highest score first."""
    terms = query_terms(query)
    phrase_list = phrases(query)
    if not terms and not phrase_list:
        return []
    scores = score_passages(index, terms, phrase_list, k1=k1, b=b)
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [Hit(index.passages[passage_id], value) for passage_id, value in ranked[:limit]]
