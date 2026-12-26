# local-doc-search

I keep my notes as plain text and markdown files, and I got tired of opening them one by one to find where I wrote something. This is a small command line tool that searches a folder of `.md` and `.txt` files, and for a question it returns the sentence that answers it.

It runs offline and uses only the Python standard library, so there is nothing to install and no API key.

## What it does

- `index` reads every `.md` and `.txt` file under a folder, cuts each one into passages of up to 6 lines, and saves an index in `.docsearch/index.json`.
- `search` ranks the passages with BM25 and prints them with the file name, line numbers and the matching words in brackets.
- `ask` takes the best passages, splits them into sentences, and returns the sentence with the most question words closest together, plus the file and line it came from.
- `stats` shows how many files, passages and different words are in the index.

Rebuilding the index only reads files whose size or modified time changed.

## Usage

```bash
# build the index for a folder (docs/ here has some sample notes)
python3 -m docsearch index docs

# search for passages
python3 -m docsearch search "sql join" docs
python3 -m docsearch search '"last in first out"' docs

# ask a question and get one sentence back
python3 -m docsearch ask "what does a left join keep" docs
python3 -m docsearch ask "how do I create a virtual environment" docs

# what is in the index
python3 -m docsearch stats docs
```

`search` and `ask` also take `-n` to change the number of results, `--rebuild` to rebuild the index before running, and `--json` to print machine readable output.

Example output:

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

## Files

```
docsearch/tokenizer.py   lowercases text, splits it into words, drops stopwords, pulls out quoted phrases
docsearch/index.py       passage splitting, the inverted index, saving and loading it
docsearch/rank.py        BM25 scoring and the search function
docsearch/qa.py          sentence splitting and picking the answer sentence
docsearch/cli.py         the argument parser and the four commands
tests/                   unit tests for each part, and end to end tests for the CLI
docs/                    sample notes so the commands above work straight away
```

## Tests

```bash
python3 -m unittest discover -s tests
```

40 tests covering the tokenizer, passage splitting, the index, BM25 scoring, the answer picking and the command line itself.

## Limitations

- English stopword list only, and no stemming, so "indexes" and "index" are different words to it.
- No fuzzy matching: a misspelled word finds nothing.
- The whole index is kept in memory, which is fine for a few thousand files and not for a whole disk.
- `ask` only returns a sentence that already exists in the files. It does not write new text.

Written by Ammar Elfeky.
