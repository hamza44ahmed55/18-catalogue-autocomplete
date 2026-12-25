"""Catalogue autocomplete built on a prefix tree.

Typing three letters into a search box should not walk the whole catalogue. It
should walk three nodes. This package builds a trie from a catalogue file, keeps
the matches at each node ranked by how often the product actually sells, and
answers a prefix in time proportional to the prefix, not to the catalogue.

It also normalises Arabic before it indexes, because the same word is typed four
ways in Egypt (أحمد, احمد, آحمد) and a customer who types it the other way should
still find the product.
"""

from .normalize import normalise, display_key
from .csvread import Product, CatalogueError, read_catalogue
from .trie import Trie, TrieNode
from .index import Catalogue, Suggestion, build_from_file

__all__ = [
    "normalise",
    "display_key",
    "Product",
    "CatalogueError",
    "read_catalogue",
    "Trie",
    "TrieNode",
    "Catalogue",
    "Suggestion",
    "build_from_file",
]
