# local-doc-search

A command line tool that searches a folder of `.md` and `.txt` files, and for a question returns the sentence that answers it, with the file and line it came from.

## The problem

I keep my notes as plain text and markdown files. When I want to remember where I wrote something, I open them one by one, and Ctrl+F only helps if I remember the exact word I used. I wanted to ask a question in my own words and get the sentence back.

It is for anyone with a folder of notes who wants search that answers instead of listing files. It runs offline with no API key and no install, which matters on a laptop with nothing set up.

## How it works

Every file is cut into passages of up to 6 lines and indexed in memory, and the passages are ranked with BM25, the ranking that search engines used before embeddings. `ask` takes the best passages, splits them into sentences, and returns the sentence holding the most question words closest together.

## Features

- `index` builds the index in a `.docsearch` folder inside the folder it searched (so `index docs` writes `docs/.docsearch/index.json`), and only re-reads files whose size or modified time changed.
- `search` ranks passages and prints them with the file name, line numbers and the matching words in brackets.
- `ask` returns one sentence that answers the question, plus where it came from.
- `stats` shows how many files, passages and different words are in the index.
- A phrase in double quotes (`"last in first out"`) gets a bonus in the ranking.
- `--json` prints machine readable output, and `-n` changes the number of results.

## Run it

There is nothing to install. `docs/` in this repo has sample notes so the commands work straight away.

```bash
python3 -m docsearch index docs
python3 -m docsearch search "sql join" docs
python3 -m docsearch ask "what does a left join keep" docs
python3 -m docsearch stats docs
```

```
$ python3 -m docsearch ask "what does a left join keep" docs
A LEFT JOIN keeps every row from the left table and fills the missing right side with NULL.

  from sql-notes.md, line 10
```

## How the ranking works

Each passage gets a score for every word in the query:

```
score = idf(word) * (count * (k1 + 1)) / (count + k1 * (1 - b + b * length / average_length))
```

- `count` is how many times the word appears in the passage.
- `idf` is `log(1 + (N - df + 0.5) / (df + 0.5))`, so a word that appears in every file is worth almost nothing and a rare word is worth a lot.
- `length / average_length` stops long passages from winning just because they are long. `k1 = 1.5` and `b = 0.75` are the usual values.
- A query in double quotes (`"dead lock"`) also adds a fixed bonus to passages that contain the whole phrase.

`ask` reuses the same ranking, then scores each sentence inside the top passages on how many question words it contains. If it contains all of them, sentences that keep those words closer together score higher.

## Tests

```bash
python3 -m unittest discover -s tests
```

40 tests covering the tokenizer, the passage splitting, the index, the BM25 scoring, the answer picking and the command line itself.

## Tech stack

Python 3, standard library only (`argparse`, `json`, `math`, `re`, `unittest`). No dependencies at all.

## What I would improve next

There is no stemming and no fuzzy matching, so "indexes" does not find "index" and a misspelled word finds nothing. A stemmer and a small edit distance check would fix most of that.

Written by Ammar Elfeky.
