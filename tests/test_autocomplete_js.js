/* The page's catalogue has to follow the same rules as the Python one. */

import assert from "node:assert/strict";
import { Catalogue, Trie, normalise, priceText } from "../docs/autocomplete.js";

let passed = 0;
function check(name, fn) {
  try {
    fn();
    passed += 1;
  } catch (error) {
    console.error(`FAIL ${name}: ${error.message}`);
    process.exitCode = 1;
  }
}

const product = (name, hits = 0, price = 1000, category = "بقالة") => ({ name, hits, price, category });
const shop = (...items) => new Catalogue(items);

check("the four alefs share one key", () => {
  const keys = new Set(["أحمد", "إحمد", "آحمد", "احمد"].map(normalise));
  assert.equal(keys.size, 1);
});

check("the taa marbuta and the haa share a key", () => {
  assert.equal(normalise("قهوة"), normalise("قهوه"));
});

check("diacritics do not change the key", () => {
  assert.equal(normalise("مُحَمَّد"), normalise("محمد"));
});

check("arabic digits become ascii", () => {
  assert.equal(normalise("٥ كجم"), "5 كجم");
});

check("a prefix finds the products", () => {
  assert.deepEqual(shop(product("سكر ناعم"), product("سكر خشن")).suggest("سكر").map((s) => s.product.name).sort(), [
    "سكر خشن",
    "سكر ناعم",
  ]);
});

check("the one that sells most comes first", () => {
  const answers = shop(product("سكر ناعم", 10), product("سكر خشن", 99)).suggest("سكر");
  assert.equal(answers[0].product.name, "سكر خشن");
});

check("a tie is broken by the name", () => {
  const answers = shop(product("سكر ناعم", 5), product("سكر خشن", 5)).suggest("سكر");
  assert.deepEqual(answers.map((s) => s.product.name), ["سكر خشن", "سكر ناعم"]);
});

check("the other spelling of the alef finds the same product", () => {
  assert.equal(shop(product("أرز مصري")).suggest("ارز").length, 1);
});

check("an empty prefix answers nothing", () => {
  assert.deepEqual(shop(product("سكر")).suggest("   "), []);
});

check("a best seller late in the tree is still first", () => {
  const answers = shop(product("سكر أ", 1), product("سكر ب", 2), product("سكر د", 999)).suggest("سكر", 2);
  assert.equal(answers[0].product.name, "سكر د");
});

check("exactly the cap is not a truncated answer", () => {
  const trie = new Trie();
  trie.insert("سكر", 1);
  trie.insert("سكرة", 2);
  const result = trie.under("سكر", 2);
  assert.equal(result.found.length, 2);
  assert.equal(result.cut, false);
});

check("a prefix with no matches answers nothing", () => {
  assert.deepEqual(shop(product("سكر")).suggest("زز"), []);
});

check("the limit is respected", () => {
  const items = Array.from({ length: 10 }, (_, index) => product(`سكر ${index}`));
  assert.equal(shop(...items).suggest("سكر", 3).length, 3);
});

check("a limit below one is refused", () => {
  assert.throws(() => shop(product("سكر")).suggest("س", 0), RangeError);
});

check("the walk comes out sorted", () => {
  const names = shop(product("شاي"), product("أرز"), product("سكر")).walk();
  assert.deepEqual(names, [...names].sort());
});

check("the walk holds every product", () => {
  const items = Array.from({ length: 20 }, (_, index) => product(`صنف ${index}`));
  assert.equal(shop(...items).walk().length, 20);
});

check("the tree counts its nodes", () => {
  const trie = new Trie();
  trie.insert("سكر", 1);
  const one = trie.nodes;
  trie.insert("سكرة", 2);
  assert.equal(trie.nodes, one + 1);
});

check("the cap stops the walk and says so", () => {
  const trie = new Trie();
  for (let index = 0; index < 20; index += 1) trie.insert(`صنف${index}`, index);
  const result = trie.under("صنف", 4);
  assert.equal(result.found.length, 4);
  assert.equal(result.cut, true);
});

check("the same word twice keeps both entries", () => {
  const trie = new Trie();
  trie.insert("سكر", "a");
  trie.insert("سكر", "b");
  assert.equal(trie.under("سكر").found.length, 2);
});

check("an empty key is refused", () => {
  assert.throws(() => new Trie().insert("", 1), RangeError);
});

check("prices read like a shop", () => {
  assert.equal(priceText(4500), "E£ 45.00");
  assert.equal(priceText(1205), "E£ 12.05");
});

check("the stats count products and nodes", () => {
  const stats = shop(product("سكر"), product("سكر ناعم")).stats();
  assert.equal(stats.products, 2);
  assert.ok(stats.nodes > 2);
});

console.log(`browser engine: ${passed} checks passed`);
if (process.exitCode) console.error("some checks failed");
