"""The catalogue on top of the tree: build it, ask it for suggestions, save it.

Ranking is what makes the box useful: the first suggestion is the one people
actually buy, not the one that happens to sit first in the file. Ties are broken
by name, so the same query always answers the same way.
"""

from __future__ import annotations

import heapq
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .csvread import CatalogueError, Product, read_catalogue
from .normalize import normalise
from .trie import Trie


@dataclass
class Suggestion:
    """One answer: the product, and the key it was found under."""

    product: Product
    key: str

    @property
    def name(self) -> str:
        return self.product.name

    @property
    def price_text(self) -> str:
        return self.product.price_text


class Catalogue:
    """Products, indexed by their normalised name, ranked by how often they sell."""

    def __init__(self, products: Sequence[Product], cap: int = 50000) -> None:
        if cap < 1:
            raise ValueError("a cap below one would never answer")
        self.cap = cap
        self.last_cut = False
        self.products: list[Product] = list(products)
        self.trie = Trie()
        for product in self.products:
            self.trie.insert(normalise(product.name), product)

    def __len__(self) -> int:
        return len(self.products)

    def suggest(self, prefix: str, limit: int = 8) -> list[Suggestion]:
        """The best matches for what has been typed so far."""
        if limit < 1:
            raise ValueError("a limit below one asks for nothing")
        key = normalise(prefix)
        if not key:
            return []
        # Rank while walking, keeping only the best `limit`. Collecting every
        # match first and sorting afterwards would let the cap throw away the best
        # seller before the ranking ever saw it.
        best = heapq.nsmallest(
            limit,
            self.trie.walk_under(key, cap=self.cap),
            key=lambda item: (-item[1].hits, item[0]),
        )
        self.last_cut = self.trie.last_truncated
        return [Suggestion(product=payload, key=key_text) for key_text, payload in best]

    def walk(self) -> list[str]:
        """Every product name, in key order: the in-order walk of the tree."""
        return [payload.name for _, payload in self.trie.walk()]

    def save(self, path: str | Path) -> None:
        rows = [
            {"name": p.name, "category": p.category, "price": p.price, "hits": p.hits}
            for p in self.products
        ]
        Path(path).write_text(
            json.dumps({"version": 1, "cap": self.cap, "products": rows}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> "Catalogue":
        raw = Path(path).read_text(encoding="utf-8")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as error:
            raise ValueError(f"{path} is not a catalogue index: {error.msg}") from None
        rows = data.get("products")
        if not isinstance(rows, list):
            raise ValueError(f"{path} has no products list")
        # The cap is part of the index: a build with --cap 50 has to keep it,
        # otherwise a later suggest ranks more than the build was told to.
        try:
            cap = int(data.get("cap", 50000))
        except (TypeError, ValueError):
            raise ValueError(f"{path} has a cap that is not a number") from None
        products = [
            Product(
                name=str(row["name"]),
                category=str(row.get("category", "")),
                price=int(row["price"]),
                hits=int(row.get("hits", 0)),
            )
            for row in rows
        ]
        return cls(products, cap=cap)

    def stats(self) -> dict:
        return {
            "products": len(self.products),
            "nodes": self.trie.nodes,
            "depth": self.trie.depth,
            "cap": self.cap,
        }


def build_from_file(path: str | Path, cap: int = 50000) -> Catalogue:
    file = Path(path)
    if not file.exists():
        raise CatalogueError(f"{path} does not exist")
    if file.is_dir():
        raise CatalogueError(f"{path} is a folder, not a catalogue")
    try:
        data = file.read_bytes()
    except OSError as error:
        raise CatalogueError(f"{path} cannot be read: {error.strerror or error}") from None
    return Catalogue(read_catalogue(data), cap=cap)
