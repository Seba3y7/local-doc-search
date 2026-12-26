"""Build, save and load the search index.

The index is one JSON file inside a .docsearch folder at the top of the folder
being indexed. It holds three things: the passages (chunks of text with their
file and line numbers), an inverted index (term -> passage -> count) and the
size and modified time of every file, so a rebuild can skip files that did not
change.
"""

import json
import os
from dataclasses import dataclass, field

from .tokenizer import tokens

TEXT_SUFFIXES = (".md", ".txt")
INDEX_DIR = ".docsearch"
INDEX_FILE = "index.json"
MAX_LINES = 6


@dataclass
class Passage:
    """A few lines of one file, the unit the index searches over."""

    id: int
    file: str
    start: int
    end: int
    text: str
    length: int = 0


@dataclass
class Index:
    root: str = "."
    passages: list = field(default_factory=list)
    postings: dict = field(default_factory=dict)
    doc_freq: dict = field(default_factory=dict)
    files: dict = field(default_factory=dict)

    def add(self, passage):
        """Add one passage and update the inverted index."""
        counts = {}
        for term in tokens(passage.text):
            counts[term] = counts.get(term, 0) + 1
        passage.length = sum(counts.values())
        self.passages.append(passage)
        for term, count in counts.items():
            self.postings.setdefault(term, {})[passage.id] = count
            self.doc_freq[term] = self.doc_freq.get(term, 0) + 1

    def average_length(self):
        if not self.passages:
            return 0.0
        return sum(p.length for p in self.passages) / len(self.passages)

    def passage(self, passage_id):
        return self.passages[passage_id]

    @property
    def term_count(self):
        return len(self.postings)

    def save(self, path):
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        data = {
            "version": 1,
            "root": self.root,
            "passages": [vars(p) for p in self.passages],
            "postings": self.postings,
            "doc_freq": self.doc_freq,
            "files": self.files,
        }
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        index = cls(root=data.get("root", "."))
        index.passages = [Passage(**item) for item in data.get("passages", [])]
        index.postings = {
            term: {int(passage_id): count for passage_id, count in counts.items()}
            for term, counts in data.get("postings", {}).items()
        }
        index.doc_freq = data.get("doc_freq", {})
        index.files = data.get("files", {})
        return index


def index_path(root):
    return os.path.join(root, INDEX_DIR, INDEX_FILE)


def find_files(root):
    """Every .md and .txt file under root, relative to root, sorted."""
    found = []
    for folder, folders, names in os.walk(root):
        folders[:] = sorted(name for name in folders if not name.startswith("."))
        for name in sorted(names):
            if name.lower().endswith(TEXT_SUFFIXES):
                full = os.path.join(folder, name)
                found.append(os.path.relpath(full, root))
    return found


def split_passages(text, max_lines=MAX_LINES):
    """Cut a file into passages of up to max_lines non-empty lines.

    A blank line always starts a new passage, and a paragraph longer than
    max_lines is cut so that no passage gets much bigger than the others.
    Returns (start line, end line, text) with line numbers starting at 1.
    """
    passages = []
    block = []

    def flush():
        if block:
            start = block[0][0]
            end = block[-1][0]
            passages.append((start, end, "\n".join(line for _, line in block)))
            del block[:]

    for number, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            block.append((number, line))
            if len(block) >= max_lines:
                flush()
        else:
            flush()
    flush()
    return passages


def build_index(root=".", previous=None):
    """Index every text file under root.

    If a previous index is given, files whose size and modified time are
    unchanged keep their stored text instead of being read again.
    """
    root = os.path.abspath(root)
    old = previous or Index(root=root)
    index = Index(root=root)
    next_id = 0

    for rel in find_files(root):
        full = os.path.join(root, rel)
        info = os.stat(full)
        stamp = {"mtime": info.st_mtime, "size": info.st_size}
        cached = old.files.get(rel)
        if cached and cached.get("mtime") == stamp["mtime"] and cached.get("size") == stamp["size"]:
            chunks = cached.get("passages", [])
        else:
            with open(full, encoding="utf-8", errors="replace") as handle:
                chunks = split_passages(handle.read())

        for start, end, text in chunks:
            index.add(Passage(id=next_id, file=rel, start=start, end=end, text=text))
            next_id += 1

        stamp["passages"] = chunks
        index.files[rel] = stamp

    return index
