# البحث في الكتالوج · Catalogue autocomplete

A shop's search box is the busiest thing on the site. Type `سك` and the page reads
all two thousand rows, normalises every name, checks the start of each one, sorts
the matches and throws away all but six. Then you type `ر` and it does the whole
thing again. At two thousand products nobody notices. At two hundred thousand the
box lags behind the typing, and the fix people reach for is a bigger server.

**The idea:** a prefix is a path, not a filter. Index the catalogue in a tree where
every node is one character, and the three letters you typed take you to a node;
everything under that node is the answer. The work follows the length of what you
typed, not the size of the catalogue. The same shape is behind a phone's contact
search, an IDE's file jump, and the type-ahead in every address bar.

Live page: https://hamza44ahmed55.github.io/18-catalogue-autocomplete/

## What it does

```bash
python3 run_catalogue.py build catalogue.csv --out index.json
python3 run_catalogue.py suggest index.json "سكر" --limit 5
python3 run_catalogue.py walk index.json --limit 20
python3 run_catalogue.py bench index.json "سكر" --repeats 200
```

`build` reads the shop's CSV and writes the index. `suggest` is what the box would
offer, ranked by how often the product sells. `walk` prints the whole catalogue in
key order, which is what the tree gives you for free. `bench` measures the tree
against a scan of every row on your own machine.

## What it does with a real catalogue

- **The CSV a shop actually exports.** A header row, quoted fields holding commas,
  prices written as `45.00`, `E£ 45.00`, `1,250.00`, `45,00`, `1.250,00` or with
  Arabic-Indic digits, a byte order mark from Excel, Windows line endings, blank
  lines. All of it is read.
- **Arabic is indexed the way people type it.** `أحمد`, `احمد`, `آحمد` and `إحمد`
  are one key; the taa marbuta is read as a haa; the alef maqsura as a yaa;
  diacritics and tatweel are dropped; Arabic-Indic digits become ASCII. The page
  keeps showing the name exactly as the shop wrote it.
- **Two spellings of one product are one product.** `أرز مصري` and `ارز مصري` merge,
  and their sales add up. If the two rows disagree about the price it is an error
  with the line number, because that is a data bug and not something to guess at.
- **A row that cannot be read is named, with its physical line.** A price that is
  not a number, a row with the wrong number of columns, a missing header column, a
  header that names a column twice: each is an error with the line it starts on,
  counted the way a text editor counts them even when a quoted field holds a line
  break.
- **A comma in a price is read from the digits, not guessed.** A separator with
  exactly three digits after it is a thousands mark (`1,250`), anything else is
  the decimal point (`45,00`), and when both separators appear the last one is the
  decimal. A thousands mark that does not group in threes (`1,2.00`) is refused
  rather than read as twelve, and `nan` is not a price. Every one of those is a test.
- **Money is held in piastres, not in a float.** `E£ 45.00` is the integer 4500, so
  a price cannot drift by a piastre after a round trip through the index file.

## Why a tree, not a scan of every row

`python3 run_catalogue.py bench` on a 2,000-product catalogue, on the machine this
was written on. The run quoted here is saved in `.reviews/tests-2026-12-25.txt`
beside the tests:

```
products: 2000   prefix: 'سك' -> 'سك'
  tree       59.7 us per query
  scan     3611.8 us per query
  the tree answered 60.5x faster

products: 2000   prefix: 'سكر ن' -> 'سكر ن'
  tree       10.5 us per query
  scan     3558.7 us per query
  the tree answered 337.9x faster
```

The scan does not care how much you typed: it pays for all two thousand rows every
time. The tree pays for the letters, and then for the matches it has to rank. That
is why the two-letter prefix is the slower of the two here: `سك` matches a lot of
products and the ranking is the cost, while `سكر ن` matches a handful. A tree does
not make the ranking free, it makes the *finding* free.

The walk is the other half of the lesson: visiting each node's children in sorted
order comes out in sorted order, because the first character decides first. `walk`
sorts nothing, and the page's list is in order for the same reason.

## What this does not do

- **Ranking still touches every match.** The tree finds the matches; the ranking
  reads them. It keeps the best few while it walks instead of collecting them all
  and sorting afterwards, so the answer is the best sellers under the prefix and
  not just the best of the first few found. There is still a cap of 50,000 matches
  examined under one prefix; past that the walk stops and says so (`last_cut`, and
  the CLI prints a note). A shop that hits that cap keeps the top few answers at
  each node instead, which costs memory on every build.
- **No typo tolerance.** `سكؤ` finds nothing. Fuzzy matching is a different index.
- **No phrase search.** It matches from the start of the name, which is what a
  search box does, not what a search page does.
- **It does not touch the shop.** It reads a CSV and answers questions about it.

## Tests

```bash
python3 -m unittest discover -s tests -t .     # 111 tests
node tests/test_autocomplete_js.js              # the page's copy, 22 checks
```

The Python tests cover the folding (every alef, the taa marbuta, diacritics,
tatweel, Arabic-Indic digits), the tree (prefix, cap, sorted walk, shared starts,
the empty key), the catalogue (ranking, ties, the cap, save and load), the CSV
(quoting, BOM, CRLF, merging two spellings, and every error with its line) and the
CLI (exit codes, limits, a broken index). The node test holds the page's copy to
the same rules, because a page that disagrees with the code it demonstrates is a
demo of nothing.

## Errors and exit codes

`0` when the command did what it said, `1` when a file could not be read or a
query was refused (with the reason on stderr), `2` for a usage mistake.

## Layout

```
catalogue/normalize.py  the key a name is indexed under
catalogue/trie.py       the tree, and nothing else
catalogue/csvread.py    the shop's CSV, with line numbers on every error
catalogue/index.py      build, rank, save, load
catalogue/cli.py        build, suggest, walk, bench
docs/                   the page: the same tree in JavaScript
tests/                  the Python tests and the node test
```

## License

MIT.
