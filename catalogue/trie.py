"""The prefix tree, and nothing else.

Each node is one character. A node knows its children, whether a word ends there,
and what is attached to that word. A prefix search walks the prefix and then the
subtree under it, which is why the cost follows the prefix and the number of
matches rather than the size of the catalogue.
"""

from __future__ import annotations

from typing import Iterator, Optional


class TrieNode:
    """One character, its children, and whatever ends here."""

    __slots__ = ("children", "entries", "depth")

    def __init__(self, depth: int = 0) -> None:
        self.children: dict[str, "TrieNode"] = {}
        self.entries: list[tuple[str, object]] = []
        self.depth = depth

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<TrieNode depth={self.depth} children={len(self.children)} entries={len(self.entries)}>"

    @property
    def is_word(self) -> bool:
        return bool(self.entries)


class Trie:
    """Insert a key with a payload, find everything under a prefix, walk it sorted."""

    def __init__(self) -> None:
        self.root = TrieNode()
        self._words = 0
        self._nodes = 1
        # Set by walk_under when it stopped early because of the cap.
        self.last_truncated = False

    def __len__(self) -> int:
        return self._words

    def insert(self, key: str, payload: object) -> None:
        if not isinstance(key, str):
            raise TypeError("a key is text")
        if not key:
            raise ValueError("an empty key has nothing to index")
        node = self.root
        for character in key:
            child = node.children.get(character)
            if child is None:
                child = TrieNode(node.depth + 1)
                node.children[character] = child
                self._nodes += 1
            node = child
        node.entries.append((key, payload))
        self._words += 1

    def find(self, prefix: str) -> Optional[TrieNode]:
        """The node the prefix ends on, or None when nothing starts with it."""
        node = self.root
        for character in prefix:
            node = node.children.get(character)
            if node is None:
                return None
        return node

    def under(self, prefix: str, cap: int = 5000) -> tuple[list[tuple[str, object]], bool]:
        """Everything that starts with the prefix, and whether the cap cut it short."""
        node = self.find(prefix)
        if node is None:
            return [], False
        found: list[tuple[str, object]] = []
        stack = [node]
        while stack:
            current = stack.pop()
            if current.is_word:
                found.extend(current.entries)
                if len(found) > cap:
                    # One past the cap is how we know something was left out: a
                    # prefix with exactly cap matches is not a truncated answer.
                    return found[:cap], True
            stack.extend(current.children.values())
        return found, False

    def walk_under(self, prefix: str, cap: int = 50000) -> Iterator[tuple[str, object]]:
        """Every entry under the prefix, lazily, so a caller can rank while it walks.

        Sets last_truncated only when entries were actually left out.
        """
        self.last_truncated = False
        node = self.find(prefix)
        if node is None:
            return
        seen = 0
        stack = [node]
        while stack:
            current = stack.pop()
            if current.is_word:
                for entry in current.entries:
                    if seen >= cap:
                        self.last_truncated = True
                        return
                    seen += 1
                    yield entry
            stack.extend(current.children.values())

    def walk(self) -> Iterator[tuple[str, object]]:
        """Every word, in key order: that is what an in-order walk gives you."""
        stack: list[TrieNode] = [self.root]
        # A walk that visits each node's children in sorted order comes out in
        # sorted order, because the first character decides first.
        while stack:
            node = stack.pop()
            if node.is_word:
                for entry in sorted(node.entries, key=lambda item: item[0]):
                    yield entry
            for character in sorted(node.children, reverse=True):
                stack.append(node.children[character])

    def prefixes(self, key: str) -> Iterator[str]:
        """Every prefix of the key that is a node in the tree, shortest first."""
        node = self.root
        built: list[str] = []
        for character in key:
            node = node.children.get(character)
            if node is None:
                return
            built.append(character)
            yield "".join(built)

    @property
    def nodes(self) -> int:
        return self._nodes

    @property
    def depth(self) -> int:
        return self._deepest(self.root)

    def _deepest(self, node: TrieNode) -> int:
        # Iterative, so a key long enough to blow the recursion limit is a slow
        # answer rather than a crash.
        deepest = node.depth
        stack = [node]
        while stack:
            current = stack.pop()
            if current.depth > deepest:
                deepest = current.depth
            stack.extend(current.children.values())
        return deepest
