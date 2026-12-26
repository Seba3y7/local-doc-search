"""Turn text into tokens, and pull the useful parts out of a query."""

import re

WORD_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
PHRASE_RE = re.compile(r'"([^"]*)"')

# Very common words that carry no meaning on their own. Without this list a
# search for "what is a database" would match every file that has "a" in it.
STOPWORDS = frozenset(
    """
    a about after all also am an and any are as at be been before but by can could
    did do does for from had has have he her here him his how i if in into is it
    its just me more most my no not of on once only or other our out over same she
    should so some such than that the their them then there these they this those
    to too up us very was we were what when where which while who why will with
    would you your
    """.split()
)


def words(text):
    """Every word in the text, lowercased. Numbers count as words."""
    return WORD_RE.findall(text.lower())


def tokens(text):
    """Words that are worth indexing: lowercased, no stopwords, no single letters."""
    return [word for word in words(text) if word not in STOPWORDS and len(word) > 1]


def phrases(query):
    """The parts of a query the user put in double quotes."""
    found = [part.strip().lower() for part in PHRASE_RE.findall(query)]
    return [part for part in found if part]


def query_terms(query):
    """The scoring terms of a query, with any quoted phrase taken out.

    A quoted phrase is handled separately (see rank.py), so "dead lock" inside
    quotes should not also add "dead" and "lock" as loose terms.
    """
    return tokens(PHRASE_RE.sub(" ", query))
