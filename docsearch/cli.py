"""The command line interface: index, search, ask and stats."""

import argparse
import json
import os
import re
import sys

from . import __version__
from .index import Index, build_index, index_path
from .qa import answer_question
from .rank import search
from .tokenizer import query_terms


def load_or_build(root, rebuild=False):
    """Open the saved index, or build a new one if there is none or it is stale."""
    path = index_path(root)
    if not os.path.exists(path):
        print("No index found in %s, building one now." % root, file=sys.stderr)
        return build_and_save(root, None)
    saved = Index.load(path)
    if rebuild:
        return build_and_save(root, saved)
    return saved


def build_and_save(root, previous):
    index = build_index(root, previous=previous)
    index.save(index_path(root))
    return index


def highlight(text, terms):
    """Put square brackets around the query words inside a snippet."""
    if not terms:
        return text
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(term) for term in sorted(terms, key=len, reverse=True)) + r")\b",
        re.IGNORECASE)
    return pattern.sub(r"[\1]", text)


def snippet(passage, terms, width=220):
    """A short piece of the passage around the first matching word."""
    text = " ".join(passage.text.split())
    if len(text) <= width:
        return highlight(text, terms)
    lower = text.lower()
    first = -1
    for term in terms:
        position = lower.find(term)
        if position != -1 and (first == -1 or position < first):
            first = position
    if first == -1:
        return highlight(text[:width], terms) + "..."
    start = max(0, first - width // 3)
    end = min(len(text), start + width)
    piece = text[start:end]
    if start > 0:
        piece = "..." + piece
    if end < len(text):
        piece = piece + "..."
    return highlight(piece, terms)


def command_index(args):
    index = build_and_save(args.root, None)
    print("Indexed %d files into %d passages (%d different words)." % (
        len(index.files), len(index.passages), index.term_count))
    print("Index saved to %s" % index_path(args.root))
    return 0


def command_search(args):
    index = load_or_build(args.root, rebuild=args.rebuild)
    terms = query_terms(args.query)
    hits = search(index, args.query, limit=args.limit)
    if args.json:
        print(json.dumps([{
            "file": hit.passage.file,
            "start_line": hit.passage.start,
            "end_line": hit.passage.end,
            "score": round(hit.score, 3),
            "text": " ".join(hit.passage.text.split()),
        } for hit in hits], indent=2))
        return 0 if hits else 1
    if not hits:
        print("Nothing found for: %s" % args.query)
        return 1
    for number, hit in enumerate(hits, start=1):
        where = "%s:%d-%d" % (hit.passage.file, hit.passage.start, hit.passage.end)
        print("%d. %s  (score %.2f)" % (number, where, hit.score))
        print("   %s" % snippet(hit.passage, terms))
        print()
    return 0


def command_ask(args):
    index = load_or_build(args.root, rebuild=args.rebuild)
    found = answer_question(index, args.question, limit=args.limit)
    if args.json:
        if not found:
            print(json.dumps(None))
            return 1
        print(json.dumps({
            "answer": found.sentence,
            "file": found.file,
            "line": found.line,
            "score": round(found.score, 3),
        }, indent=2))
        return 0
    if not found:
        print("I could not find an answer to that in %s." % args.root)
        return 1
    print(found.sentence)
    print()
    print("  from %s, line %d" % (found.file, found.line))
    return 0


def command_stats(args):
    index = load_or_build(args.root, rebuild=args.rebuild)
    files = len(index.files)
    passages = len(index.passages)
    average = index.average_length()
    print("Folder:   %s" % os.path.abspath(args.root))
    print("Files:    %d" % files)
    print("Passages: %d" % passages)
    print("Words:    %d different terms in the index" % index.term_count)
    print("Average passage length: %.1f words" % average)
    if args.json:
        print(json.dumps({
            "root": os.path.abspath(args.root),
            "files": files,
            "passages": passages,
            "terms": index.term_count,
            "average_passage_length": round(average, 2),
        }, indent=2))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="docsearch",
        description="Search a folder of text and markdown files and answer questions from it.")
    parser.add_argument("--version", action="version", version="docsearch " + __version__)
    subparsers = parser.add_subparsers(dest="command")

    index_parser = subparsers.add_parser("index", help="build the index for a folder")
    index_parser.add_argument("root", nargs="?", default=".", help="folder to index (default: .)")
    index_parser.set_defaults(func=command_index)

    search_parser = subparsers.add_parser("search", help="show the passages that match a query")
    search_parser.add_argument("query", help="words to search for, \"quoted phrases\" allowed")
    search_parser.add_argument("root", nargs="?", default=".", help="indexed folder (default: .)")
    search_parser.add_argument("-n", "--limit", type=int, default=5, help="how many results (default: 5)")
    search_parser.add_argument("--rebuild", action="store_true", help="rebuild the index first")
    search_parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    search_parser.set_defaults(func=command_search)

    ask_parser = subparsers.add_parser("ask", help="answer a question with one sentence from the files")
    ask_parser.add_argument("question", help="the question to answer")
    ask_parser.add_argument("root", nargs="?", default=".", help="indexed folder (default: .)")
    ask_parser.add_argument("-n", "--limit", type=int, default=5, help="how many passages to read (default: 5)")
    ask_parser.add_argument("--rebuild", action="store_true", help="rebuild the index first")
    ask_parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    ask_parser.set_defaults(func=command_ask)

    stats_parser = subparsers.add_parser("stats", help="show what is in the index")
    stats_parser.add_argument("root", nargs="?", default=".", help="indexed folder (default: .)")
    stats_parser.add_argument("--rebuild", action="store_true", help="rebuild the index first")
    stats_parser.add_argument("--json", action="store_true", help="also print JSON")
    stats_parser.set_defaults(func=command_stats)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
