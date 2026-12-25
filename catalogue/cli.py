"""Command line: build an index from a catalogue, ask it, walk it, time it.

Exit codes: 0 when the command did what it said, 1 when a file could not be read
or a query was refused, 2 for a usage mistake.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from time import perf_counter

from .csvread import CatalogueError
from .index import Catalogue, build_from_file
from .normalize import normalise


def _load(path: str) -> Catalogue:
    file = Path(path)
    if not file.exists():
        raise CatalogueError(f"{path} does not exist")
    if file.is_dir():
        raise CatalogueError(f"{path} is a folder, not an index")
    try:
        return Catalogue.load(file)
    except (ValueError, KeyError, TypeError) as error:
        raise CatalogueError(f"{path}: {error}") from None


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_catalogue.py",
        description="Suggest products from a catalogue as the customer types, using a prefix tree.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="read a catalogue CSV and write the index")
    build.add_argument("file")
    build.add_argument("--out", required=True)
    build.add_argument("--cap", type=int, default=50000, help="most matches to examine under one prefix")

    suggest = sub.add_parser("suggest", help="what the box would offer for a prefix")
    suggest.add_argument("index")
    suggest.add_argument("prefix")
    suggest.add_argument("--limit", type=int, default=8)

    walk = sub.add_parser("walk", help="every product in key order, which is the sorted order")
    walk.add_argument("index")
    walk.add_argument("--limit", type=int, default=None)

    bench = sub.add_parser("bench", help="time the tree against a scan of the whole catalogue")
    bench.add_argument("index")
    bench.add_argument("prefix")
    bench.add_argument("--repeats", type=int, default=200)

    return parser


def _do_build(args: argparse.Namespace) -> int:
    catalogue = build_from_file(args.file, cap=args.cap)
    catalogue.save(args.out)
    stats = catalogue.stats()
    print(
        f"{stats['products']} products, {stats['nodes']} nodes, deepest key {stats['depth']} characters"
    )
    print(f"wrote {args.out}")
    return 0


def _do_suggest(args: argparse.Namespace) -> int:
    catalogue = _load(args.index)
    answers = catalogue.suggest(args.prefix, limit=args.limit)
    if not answers:
        print(f"nothing starts with {args.prefix!r}")
        return 0
    for number, answer in enumerate(answers, 1):
        product = answer.product
        print(f"{number}. {product.name}  {answer.price_text}  {product.category}  ({product.hits} sold)")
    if catalogue.last_cut:
        print(f"note: more than {catalogue.cap} products start with that; the ranking saw the first {catalogue.cap}")
    return 0


def _do_walk(args: argparse.Namespace) -> int:
    catalogue = _load(args.index)
    names = catalogue.walk()
    shown = names if args.limit is None else names[: args.limit]
    for name in shown:
        print(name)
    if args.limit is not None and len(names) > args.limit:
        print(f"... and {len(names) - args.limit} more")
    return 0


def _do_bench(args: argparse.Namespace) -> int:
    catalogue = _load(args.index)
    if args.repeats < 1:
        raise CatalogueError("a measurement needs at least one repeat")
    key = normalise(args.prefix)

    started = perf_counter()
    for _ in range(args.repeats):
        catalogue.suggest(args.prefix, limit=8)
    tree_us = (perf_counter() - started) / args.repeats * 1e6

    started = perf_counter()
    for _ in range(args.repeats):
        matches = [p for p in catalogue.products if normalise(p.name).startswith(key)]
        matches.sort(key=lambda p: (-p.hits, p.name))
        matches[:8]
    scan_us = (perf_counter() - started) / args.repeats * 1e6

    ratio = scan_us / tree_us if tree_us else 0.0
    print(f"products: {len(catalogue)}   prefix: {args.prefix!r} -> {key!r}")
    print(f"  tree  {tree_us:9.1f} us per query")
    print(f"  scan  {scan_us:9.1f} us per query")
    print(f"  the tree answered {ratio:.1f}x faster")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            return _do_build(args)
        if args.command == "suggest":
            return _do_suggest(args)
        if args.command == "walk":
            return _do_walk(args)
        return _do_bench(args)
    except (CatalogueError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
