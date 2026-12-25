# Arena second opinion, 2026-12-25

Model name requested: `arena-auto` (the router answered as `arena-router`). Key
taken with `tools vault write-file` at the start, deleted at the end.

## Calls

1. Probe, `max_tokens 16`: 200 in 0.8s, `content` "ready", cost 0.000076 USD.
2. Review, `trie.py` and `csvread.py`, `max_tokens 12000`: 200 in 7.6s,
   `finish_reason: stop`, 545 completion tokens, 1,845 characters of answer,
   cost 0.0118735 USD. Total spent 0.0119495 USD, under the 25-cent guard.

## What it said, and what happened to it

1. "Capping before ranking can hide the best seller: `under()` keeps the first
   matches in traversal order, not the highest-selling ones."
   **Real, and the most serious finding.** The ranking used to collect up to the
   cap and sort afterwards, so a best seller that sat late in the walk could be
   cut before the ranking saw it. `suggest` now ranks while it walks, keeping only
   the best few in a heap (`heapq.nsmallest`), and the page does the same. Test
   added with the best seller placed last in tree order.
2. "Prices parsed through floats: malformed `1,2.00` becomes 12.00, and `NaN` or
   `inf` escapes as a raw exception."
   **Real, both halves.** The price parser now validates the thousands grouping
   before stripping it (so `1,2.00` is refused), refuses anything that is not
   digits and one decimal mark (`nan`, `inf`), and builds piastres from the digits
   instead of going through a float. Tests added for all three.
3. "Error numbers count CSV records, not physical lines."
   **Real.** The reader now uses `csv.reader.line_num`, so a quoted field holding a
   line break no longer shifts every later error. Test added.
4. "`under()` reports truncation at exactly `cap` matches."
   **Real, minor.** It now collects one past the cap and trims, so a prefix with
   exactly cap matches is not called truncated. Test added.
5. "Duplicate headers silently use the first column; distinct products with the
   same folded name and price merge even across categories."
   **Half taken.** A header naming a column twice is now refused. The merge across
   categories is the feature: two spellings of one product are one product, and the
   README says so.
6. "`depth` can raise RecursionError on a long key."
   **Real, minor.** Made iterative; test with a 5,000-character key.
7. "The complexity claim counts matches instead of visited nodes."
   **Fair nuance, not a bug.** The README already says the tree makes the finding
   free and the ranking is the cost; the wording now also says the walk still
   visits the matches.

## What it caught that the local pass missed

The cap-before-ranking hole, the float path through prices, and the record-vs-line
numbering. All three were things the code did, not things the tests covered.

## Where it was wrong

Finding 5's second half: merging two spellings is the point of the folding, not a
defect.
