import unittest

from catalogue.normalize import display_key, fold_digits, normalise


class AlefTest(unittest.TestCase):
    def test_the_four_alefs_share_one_key(self):
        keys = {normalise(word) for word in ("أحمد", "إحمد", "آحمد", "احمد")}
        self.assertEqual(keys, {"احمد"})

    def test_a_lone_hamza_is_dropped(self):
        self.assertEqual(normalise("شيء"), "شي")

    def test_the_alef_maqsura_is_read_as_yaa(self):
        self.assertEqual(normalise("مصطفى"), normalise("مصطفي"))

    def test_the_taa_marbuta_is_read_as_haa(self):
        self.assertEqual(normalise("قهوة"), normalise("قهوه"))

    def test_the_waw_and_yaa_with_hamza_fold(self):
        self.assertEqual(normalise("مؤمن"), normalise("مومن"))
        self.assertEqual(normalise("سئل"), normalise("سيل"))


class MarksTest(unittest.TestCase):
    def test_diacritics_do_not_change_the_key(self):
        self.assertEqual(normalise("مُحَمَّد"), normalise("محمد"))

    def test_tatweel_is_dropped(self):
        self.assertEqual(normalise("سكـــر"), normalise("سكر"))


class DigitsTest(unittest.TestCase):
    def test_arabic_indic_digits_become_ascii(self):
        self.assertEqual(normalise("٥ كجم"), "5 كجم")

    def test_fold_digits_leaves_letters_alone(self):
        self.assertEqual(fold_digits("١٢٣ جنيه"), "123 جنيه")


class ShapeTest(unittest.TestCase):
    def test_latin_is_lowercased(self):
        self.assertEqual(normalise("Coffee Beans"), "coffee beans")

    def test_runs_of_space_collapse(self):
        self.assertEqual(normalise("  سكر   ناعم  "), "سكر ناعم")

    def test_an_empty_string_is_an_empty_key(self):
        self.assertEqual(normalise("   "), "")

    def test_text_that_is_not_text_is_refused(self):
        with self.assertRaises(TypeError):
            normalise(None)


class DisplayTest(unittest.TestCase):
    def test_the_shown_text_keeps_its_letters(self):
        self.assertEqual(display_key("أحمد  حسن"), "أحمد حسن")

    def test_the_shown_text_is_not_folded(self):
        self.assertNotEqual(display_key("قهوة"), normalise("قهوة"))


if __name__ == "__main__":
    unittest.main()
