/* The page's copy of the catalogue, written to follow the same rules as the
   Python package: the same normalisation, the same tree, the same ranking, and
   the same sorted walk. The node test checks it against those rules. */

const LETTERS = {
  "أ": "ا",
  "إ": "ا",
  "آ": "ا",
  "ٱ": "ا",
  "ة": "ه",
  "ى": "ي",
  "ؤ": "و",
  "ئ": "ي",
  "ء": "",
};

const DROP = new Set([
  ...Array.from({ length: 8 }, (_, index) => 0x064b + index), // the diacritics
  0x0670, // dagger alef
  0x0640, // tatweel
]);

const DIGITS = {};
for (let digit = 0; digit < 10; digit += 1) {
  DIGITS[String.fromCharCode(0x0660 + digit)] = String(digit);
  DIGITS[String.fromCharCode(0x06f0 + digit)] = String(digit);
}

export function normalise(text) {
  if (typeof text !== "string") throw new TypeError("normalise takes text");
  let out = "";
  for (const character of text.normalize("NFC")) {
    const code = character.codePointAt(0);
    if (DROP.has(code)) continue;
    out += DIGITS[character] ?? LETTERS[character] ?? character;
  }
  return out.toLowerCase().split(/\s+/).filter(Boolean).join(" ");
}

class TrieNode {
  constructor(depth = 0) {
    this.children = new Map();
    this.entries = [];
    this.depth = depth;
  }

  get isWord() {
    return this.entries.length > 0;
  }
}

export class Trie {
  constructor() {
    this.root = new TrieNode();
    this.words = 0;
    this.nodeCount = 1;
    this.lastTruncated = false;
  }

  get size() {
    return this.words;
  }

  get nodes() {
    return this.nodeCount;
  }

  insert(key, payload) {
    if (typeof key !== "string") throw new TypeError("a key is text");
    if (!key) throw new RangeError("an empty key has nothing to index");
    let node = this.root;
    for (const character of key) {
      let child = node.children.get(character);
      if (!child) {
        child = new TrieNode(node.depth + 1);
        node.children.set(character, child);
        this.nodeCount += 1;
      }
      node = child;
    }
    node.entries.push({ key, payload });
    this.words += 1;
  }

  find(prefix) {
    let node = this.root;
    for (const character of prefix) {
      node = node.children.get(character);
      if (!node) return null;
    }
    return node;
  }

  under(prefix, cap = 50000) {
    const node = this.find(prefix);
    if (!node) return { found: [], cut: false };
    const found = [];
    const stack = [node];
    while (stack.length) {
      const current = stack.pop();
      if (current.isWord) {
        found.push(...current.entries);
        // One past the cap is how we know something was left out: a prefix with
        // exactly cap matches is not a truncated answer.
        if (found.length > cap) return { found: found.slice(0, cap), cut: true };
      }
      for (const child of current.children.values()) stack.push(child);
    }
    return { found, cut: false };
  }

  *walkUnder(prefix, cap = 50000) {
    this.lastTruncated = false;
    const node = this.find(prefix);
    if (!node) return;
    let seen = 0;
    const stack = [node];
    while (stack.length) {
      const current = stack.pop();
      if (current.isWord) {
        for (const entry of current.entries) {
          if (seen >= cap) {
            this.lastTruncated = true;
            return;
          }
          seen += 1;
          yield entry;
        }
      }
      for (const child of current.children.values()) stack.push(child);
    }
  }

  *walk() {
    const stack = [this.root];
    while (stack.length) {
      const node = stack.pop();
      if (node.isWord) {
        for (const entry of [...node.entries].sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0))) {
          yield entry;
        }
      }
      for (const character of [...node.children.keys()].sort().reverse()) {
        stack.push(node.children.get(character));
      }
    }
  }

  get depth() {
    const deepest = (node) => {
      if (!node.children.size) return node.depth;
      return Math.max(...[...node.children.values()].map(deepest));
    };
    return deepest(this.root);
  }
}

export class Catalogue {
  constructor(products, cap = 50000) {
    if (cap < 1) throw new RangeError("a cap below one would never answer");
    this.cap = cap;
    this.products = [...products];
    this.trie = new Trie();
    for (const product of this.products) this.trie.insert(normalise(product.name), product);
  }

  get size() {
    return this.products.length;
  }

  suggest(prefix, limit = 8) {
    if (limit < 1) throw new RangeError("a limit below one asks for nothing");
    const key = normalise(prefix);
    if (!key) return [];
    // Rank while walking and keep only the best `limit`, so the cap cannot throw
    // away the best seller before the ranking sees it.
    const better = (a, b) => a.payload.hits > b.payload.hits
      || (a.payload.hits === b.payload.hits && a.key < b.key);
    const best = [];
    for (const entry of this.trie.walkUnder(key, this.cap)) {
      if (best.length < limit) {
        best.push(entry);
        best.sort((a, b) => (better(a, b) ? -1 : better(b, a) ? 1 : 0));
      } else if (better(entry, best[best.length - 1])) {
        best[best.length - 1] = entry;
        best.sort((a, b) => (better(a, b) ? -1 : better(b, a) ? 1 : 0));
      }
    }
    this.lastCut = this.trie.lastTruncated;
    return best.map((entry) => ({ product: entry.payload, key: entry.key }));
  }

  walk() {
    return [...this.trie.walk()].map((entry) => entry.payload.name);
  }

  stats() {
    return { products: this.products.length, nodes: this.trie.nodes, depth: this.trie.depth };
  }
}

export function priceText(piastres) {
  const pounds = Math.floor(piastres / 100);
  const rest = piastres % 100;
  return `E£ ${pounds}.${String(rest).padStart(2, "0")}`;
}
