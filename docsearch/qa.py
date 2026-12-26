"""Answer a question by returning the sentence that best matches it.

There is no language model here. The tool finds the passages that match the
question (rank.py), splits them into sentences, and scores each sentence on how
many question words it contains and how close together those words are. The
winning sentence is the answer, with its file and line number as a citation.
"""

import re

from .rank import search
from .tokenizer import query_terms, tokens

SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


class Answer:
    def __init__(self, sentence, file, line, score):
        self.sentence = sentence
        self.file = file
        self.line = line
        self.score = score

    def __repr__(self):
        return "Answer(%s:%s, %.3f)" % (self.file, self.line, self.score)


def split_sentences(text):
    """Split text into (sentence, offset) pairs, keeping the offset in the passage."""
    out = []
    position = 0
    for piece in SENTENCE_RE.split(text):
        sentence = " ".join(piece.split())
        if sentence:
            out.append((sentence, position))
        position += len(piece) + 1
    return out


def sentence_score(sentence, terms, passage_score):
    """How well one sentence answers the question, between 0 and about 2."""
    if not terms:
        return 0.0
    words = tokens(sentence)
    if not words:
        return 0.0
    wanted = set(terms)
    found = wanted.intersection(words)
    if not found:
        return 0.0
    coverage = len(found) / len(wanted)
    score = coverage + 0.1 * passage_score
    if len(found) == len(wanted):
        # All the question words are here: reward the sentence that keeps them
        # closest together, because that is usually the one that answers it.
        positions = [words.index(term) for term in wanted if term in words]
        span = max(positions) - min(positions) + 1
        score += 1.0 / span
    return score


def answer_question(index, question, limit=5):
    """The best sentence for the question, or None if nothing matches."""
    terms = query_terms(question) or tokens(question)
    hits = search(index, question, limit=limit)
    best = None
    for hit in hits:
        for sentence, offset in split_sentences(hit.passage.text):
            value = sentence_score(sentence, terms, hit.score)
            if value <= 0:
                continue
            line = hit.passage.start + hit.passage.text[:offset].count("\n")
            candidate = Answer(sentence, hit.passage.file, line, value)
            if best is None or candidate.score > best.score:
                best = candidate
    return best
