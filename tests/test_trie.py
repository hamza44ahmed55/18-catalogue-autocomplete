import unittest

from catalogue.trie import Trie


def filled(*words):
    trie = Trie()
    for word in words:
        trie.insert(word, word.upper())
    return trie


class InsertTest(unittest.TestCase):
    def test_a_word_can_be_found_again(self):
        trie = filled("سكر")
        self.assertIsNotNone(trie.find("سكر"))

    def test_a_prefix_that_is_not_there_finds_nothing(self):
        self.assertIsNone(filled("سكر").find("شا"))

    def test_the_empty_key_is_refused(self):
        with self.assertRaises(ValueError):
            Trie().insert("", 1)

    def test_a_key_that_is_not_text_is_refused(self):
        with self.assertRaises(TypeError):
            Trie().insert(5, 1)

    def test_the_same_word_twice_keeps_both_entries(self):
        trie = Trie()
        trie.insert("سكر", "first")
        trie.insert("سكر", "second")
        found, _ = trie.under("سكر")
        self.assertEqual(len(found), 2)

    def test_the_length_counts_words_not_nodes(self):
        trie = filled("سكر", "سكرة")
        self.assertEqual(len(trie), 2)
        self.assertGreater(trie.nodes, 2)


class PrefixTest(unittest.TestCase):
    def test_everything_under_a_prefix_comes_back(self):
        trie = filled("سكر ناعم", "سكر خشن", "شاي")
        found, cut = trie.under("سكر")
        self.assertEqual(sorted(key for key, _ in found), ["سكر خشن", "سكر ناعم"])
        self.assertFalse(cut)

    def test_a_prefix_that_matches_nothing_is_empty(self):
        found, cut = filled("سكر").under("ز")
        self.assertEqual(found, [])
        self.assertFalse(cut)

    def test_the_cap_stops_the_walk_and_says_so(self):
        trie = filled(*[f"صنف{i}" for i in range(50)])
        found, cut = trie.under("صنف", cap=5)
        self.assertEqual(len(found), 5)
        self.assertTrue(cut)

    def test_a_prefix_that_is_also_a_word_includes_itself(self):
        trie = filled("سكر", "سكرة")
        found, _ = trie.under("سكر")
        self.assertIn("سكر", [key for key, _ in found])


class CapTest(unittest.TestCase):
    def test_exactly_the_cap_is_not_a_truncated_answer(self):
        trie = filled("سكر", "سكرة")
        found, cut = trie.under("سكر", cap=2)
        self.assertEqual(len(found), 2)
        self.assertFalse(cut)

    def test_one_more_than_the_cap_is(self):
        trie = filled("سكر", "سكرة", "سكرتي")
        found, cut = trie.under("سكر", cap=2)
        self.assertEqual(len(found), 2)
        self.assertTrue(cut)


class WalkUnderTest(unittest.TestCase):
    def test_it_yields_everything_under_the_prefix(self):
        trie = filled("سكر ناعم", "سكر خشن", "شاي")
        found = list(trie.walk_under("سكر"))
        self.assertEqual(sorted(key for key, _ in found), ["سكر خشن", "سكر ناعم"])
        self.assertFalse(trie.last_truncated)

    def test_it_says_when_it_stopped_early(self):
        trie = filled(*[f"سكر {i}" for i in range(10)])
        list(trie.walk_under("سكر", cap=3))
        self.assertTrue(trie.last_truncated)

    def test_a_prefix_with_no_matches_yields_nothing(self):
        self.assertEqual(list(filled("سكر").walk_under("ز")), [])


class WalkTest(unittest.TestCase):
    def test_the_walk_comes_out_sorted(self):
        trie = filled("شاي", "أرز", "سكر", "بن")
        keys = [key for key, _ in trie.walk()]
        self.assertEqual(keys, sorted(keys))

    def test_the_walk_holds_every_word(self):
        words = ["شاي", "أرز", "سكر", "بن", "قهوة"]
        keys = [key for key, _ in filled(*words).walk()]
        self.assertEqual(sorted(keys), sorted(words))

    def test_an_empty_tree_walks_to_nothing(self):
        self.assertEqual(list(Trie().walk()), [])

    def test_the_payload_survives_the_walk(self):
        pairs = dict(filled("سكر").walk())
        self.assertEqual(pairs["سكر"], "سكر".upper())


class ShapeTest(unittest.TestCase):
    def test_the_depth_is_the_longest_key(self):
        trie = filled("سكر", "سكر ناعم")
        self.assertEqual(trie.depth, len("سكر ناعم"))

    def test_an_empty_tree_has_depth_zero(self):
        self.assertEqual(Trie().depth, 0)

    def test_prefixes_stop_where_the_tree_stops(self):
        trie = filled("سكر")
        self.assertEqual(list(trie.prefixes("سكر ناعم")), ["س", "سك", "سكر"])

    def test_a_key_long_enough_to_break_recursion_still_has_a_depth(self):
        trie = filled("س" * 5000)
        self.assertEqual(trie.depth, 5000)

    def test_shared_starts_share_nodes(self):
        one = filled("سكر")
        two = filled("سكر", "سكرة")
        self.assertEqual(two.nodes, one.nodes + 1)


if __name__ == "__main__":
    unittest.main()
