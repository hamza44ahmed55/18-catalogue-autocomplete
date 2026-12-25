import json
import tempfile
import unittest
from pathlib import Path

from catalogue.csvread import Product
from catalogue.index import Catalogue


def product(name, price=1000, hits=0, category="بقالة"):
    return Product(name=name, category=category, price=price, hits=hits)


def catalogue(*products):
    return Catalogue(list(products))


class SuggestTest(unittest.TestCase):
    def test_a_prefix_finds_the_products(self):
        shop = catalogue(product("سكر ناعم"), product("سكر خشن"), product("شاي"))
        self.assertEqual({s.name for s in shop.suggest("سكر")}, {"سكر ناعم", "سكر خشن"})

    def test_the_one_that_sells_most_comes_first(self):
        shop = catalogue(product("سكر ناعم", hits=10), product("سكر خشن", hits=99))
        self.assertEqual(shop.suggest("سكر")[0].name, "سكر خشن")

    def test_a_tie_is_broken_by_the_name_so_the_answer_is_stable(self):
        shop = catalogue(product("سكر ناعم", hits=5), product("سكر خشن", hits=5))
        self.assertEqual([s.name for s in shop.suggest("سكر")], ["سكر خشن", "سكر ناعم"])

    def test_the_other_spelling_of_the_alef_finds_the_same_products(self):
        shop = catalogue(product("أرز مصري", hits=1))
        self.assertEqual(len(shop.suggest("ارز")), 1)

    def test_a_prefix_with_no_matches_answers_nothing(self):
        self.assertEqual(catalogue(product("سكر")).suggest("ز"), [])

    def test_an_empty_prefix_answers_nothing(self):
        self.assertEqual(catalogue(product("سكر")).suggest("   "), [])

    def test_the_limit_is_respected(self):
        shop = catalogue(*[product(f"سكر {i}") for i in range(10)])
        self.assertEqual(len(shop.suggest("سكر", limit=3)), 3)

    def test_a_limit_below_one_is_refused(self):
        with self.assertRaises(ValueError):
            catalogue(product("سكر")).suggest("س", limit=0)

    def test_the_suggestion_carries_the_price_and_the_category(self):
        shop = catalogue(product("سكر ناعم", price=4500))
        answer = shop.suggest("سكر")[0]
        self.assertEqual(answer.price_text, "E£ 45.00")
        self.assertEqual(answer.product.category, "بقالة")

    def test_a_best_seller_late_in_the_tree_is_still_first(self):
        # The best seller is the last entry in tree order, so collecting the first
        # few matches and sorting them afterwards would have lost it.
        shop = catalogue(
            product("سكر أ", hits=1),
            product("سكر ب", hits=2),
            product("سكر ج", hits=3),
            product("سكر د", hits=999),
        )
        self.assertEqual(shop.suggest("سكر", limit=2)[0].name, "سكر د")

    def test_a_small_answer_is_not_reported_as_cut(self):
        shop = catalogue(product("سكر ناعم"))
        shop.suggest("سكر")
        self.assertFalse(shop.last_cut)

    def test_an_answer_cut_by_the_cap_says_so(self):
        shop = Catalogue([product(f"سكر {i}") for i in range(10)], cap=3)
        shop.suggest("سكر")
        self.assertTrue(shop.last_cut)

    def test_the_cap_below_one_is_refused(self):
        with self.assertRaises(ValueError):
            Catalogue([product("سكر")], cap=0)


class WalkTest(unittest.TestCase):
    def test_the_walk_comes_out_in_key_order(self):
        shop = catalogue(product("شاي"), product("أرز"), product("سكر"))
        names = shop.walk()
        self.assertEqual(len(names), 3)
        self.assertEqual(names[0], "أرز")

    def test_the_walk_holds_every_product(self):
        shop = catalogue(*[product(f"صنف {i}") for i in range(20)])
        self.assertEqual(len(shop.walk()), 20)


class FileTest(unittest.TestCase):
    def test_an_index_survives_a_round_trip(self):
        shop = catalogue(product("سكر ناعم", price=4500, hits=7))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.json"
            shop.save(path)
            again = Catalogue.load(path)
        self.assertEqual(again.walk(), shop.walk())
        self.assertEqual(again.suggest("سكر")[0].price_text, "E£ 45.00")
        self.assertEqual(again.suggest("سكر")[0].product.hits, 7)

    def test_a_file_that_is_not_json_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.json"
            path.write_text("this is not json", encoding="utf-8")
            with self.assertRaises(ValueError):
                Catalogue.load(path)

    def test_a_json_file_with_no_products_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.json"
            path.write_text(json.dumps({"version": 1}), encoding="utf-8")
            with self.assertRaises(ValueError):
                Catalogue.load(path)

    def test_the_saved_file_is_utf8_so_the_names_survive(self):
        shop = catalogue(product("قهوة تركي"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.json"
            shop.save(path)
            self.assertIn("قهوة", path.read_text(encoding="utf-8"))


class StatsTest(unittest.TestCase):
    def test_the_stats_count_products_nodes_and_depth(self):
        stats = catalogue(product("سكر"), product("سكر ناعم")).stats()
        self.assertEqual(stats["products"], 2)
        self.assertGreater(stats["nodes"], 2)
        self.assertEqual(stats["depth"], len("سكر ناعم"))


if __name__ == "__main__":
    unittest.main()
