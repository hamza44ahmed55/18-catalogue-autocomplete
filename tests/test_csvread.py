import unittest

from catalogue.csvread import CatalogueError, Product, read_catalogue

HEADER = "name,category,price,hits\n"


class ReadTest(unittest.TestCase):
    def test_a_row_becomes_a_product(self):
        rows = read_catalogue(HEADER + "سكر ناعم,بقالة,45.00,120\n")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].name, "سكر ناعم")
        self.assertEqual(rows[0].price, 4500)
        self.assertEqual(rows[0].hits, 120)

    def test_the_price_is_held_in_piastres(self):
        self.assertEqual(read_catalogue(HEADER + "x,,88.50,0\n")[0].price, 8850)

    def test_a_price_with_a_currency_word_is_read(self):
        self.assertEqual(read_catalogue(HEADER + "x,,E£ 12.00,0\n")[0].price, 1200)

    def test_a_price_with_arabic_indic_digits_is_read(self):
        self.assertEqual(read_catalogue(HEADER + "x,,١٢.٥٠,0\n")[0].price, 1250)

    def test_a_comma_with_three_digits_after_it_is_thousands(self):
        self.assertEqual(read_catalogue(HEADER + 'x,,"1,250",0\n')[0].price, 125000)

    def test_a_comma_with_two_digits_after_it_is_a_decimal_point(self):
        self.assertEqual(read_catalogue(HEADER + 'x,,"45,00",0\n')[0].price, 4500)

    def test_both_separators_are_read_the_way_they_are_written(self):
        self.assertEqual(read_catalogue(HEADER + 'x,,"1,250.00",0\n')[0].price, 125000)
        self.assertEqual(read_catalogue(HEADER + 'x,,"1.250,00",0\n')[0].price, 125000)

    def test_a_quoted_field_may_hold_a_comma(self):
        rows = read_catalogue(HEADER + '"قهوة تركي، مطحونة",بقالة,88.50,3\n')
        self.assertEqual(rows[0].name, "قهوة تركي، مطحونة")

    def test_bytes_with_a_byte_order_mark_are_read(self):
        rows = read_catalogue(("\ufeff" + HEADER + "سكر,,10,1\n").encode("utf-8"))
        self.assertEqual(len(rows), 1)

    def test_windows_line_endings_are_read(self):
        rows = read_catalogue((HEADER + "سكر,,10,1\r\n").replace("\n", "\r\n"))
        self.assertEqual(len(rows), 1)

    def test_blank_lines_are_skipped(self):
        rows = read_catalogue(HEADER + "سكر,,10,1\n\n\nشاي,,20,2\n")
        self.assertEqual(len(rows), 2)

    def test_the_category_and_hits_columns_are_optional(self):
        rows = read_catalogue("name,price\nسكر,10\n")
        self.assertEqual((rows[0].category, rows[0].hits), ("", 0))


class PriceShapeTest(unittest.TestCase):
    def test_a_thousands_mark_that_does_not_group_in_threes_is_refused(self):
        with self.assertRaises(CatalogueError):
            read_catalogue(HEADER + 'x,,"1,2.00",0\n')

    def test_nan_is_not_a_price(self):
        with self.assertRaises(CatalogueError):
            read_catalogue(HEADER + "x,,nan,0\n")

    def test_infinity_is_not_a_price(self):
        with self.assertRaises(CatalogueError):
            read_catalogue(HEADER + "x,,inf,0\n")

    def test_a_third_decimal_rounds_to_the_piastre(self):
        self.assertEqual(read_catalogue(HEADER + "x,,45.005,0\n")[0].price, 4501)
        self.assertEqual(read_catalogue(HEADER + "x,,45.004,0\n")[0].price, 4500)


class LineTest(unittest.TestCase):
    def test_a_line_break_inside_a_quoted_field_does_not_shift_the_line_numbers(self):
        text = HEADER + '"قهوة\nتركي",بقالة,88.50,1\nسكر,بقالة,غالي,1\n'
        with self.assertRaises(CatalogueError) as caught:
            read_catalogue(text)
        self.assertEqual(caught.exception.line, 4)

    def test_a_header_that_names_a_column_twice_is_refused(self):
        with self.assertRaises(CatalogueError):
            read_catalogue("name,price,price\nسكر,45,50\n")


class MergeTest(unittest.TestCase):
    def test_two_spellings_of_one_product_become_one(self):
        rows = read_catalogue(HEADER + "أرز مصري,بقالة,210,41\nارز مصري,بقالة,210,9\n")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].hits, 50)

    def test_the_first_spelling_is_the_one_that_is_shown(self):
        rows = read_catalogue(HEADER + "أرز مصري,بقالة,210,1\nارز مصري,بقالة,210,1\n")
        self.assertEqual(rows[0].name, "أرز مصري")

    def test_the_same_product_at_two_prices_is_refused_with_its_line(self):
        with self.assertRaises(CatalogueError) as caught:
            read_catalogue(HEADER + "سكر,بقالة,45,1\nسكر,بقالة,50,1\n")
        self.assertEqual(caught.exception.line, 3)


class ErrorTest(unittest.TestCase):
    def test_a_missing_name_column_is_reported(self):
        with self.assertRaises(CatalogueError):
            read_catalogue("price,hits\n10,1\n")

    def test_a_missing_price_column_is_reported(self):
        with self.assertRaises(CatalogueError):
            read_catalogue("name,hits\nسكر,1\n")

    def test_a_row_with_the_wrong_number_of_columns_names_its_line(self):
        with self.assertRaises(CatalogueError) as caught:
            read_catalogue(HEADER + "سكر,بقالة,45\n")
        self.assertEqual(caught.exception.line, 2)

    def test_a_price_that_is_not_a_number_names_its_line(self):
        with self.assertRaises(CatalogueError) as caught:
            read_catalogue(HEADER + "سكر,بقالة,غالي,1\n")
        self.assertEqual(caught.exception.line, 2)

    def test_a_negative_price_is_refused(self):
        with self.assertRaises(CatalogueError):
            read_catalogue(HEADER + "سكر,بقالة,-5,1\n")

    def test_a_row_with_no_name_is_refused(self):
        with self.assertRaises(CatalogueError):
            read_catalogue(HEADER + ",بقالة,45,1\n")

    def test_hits_that_are_not_a_number_name_their_line(self):
        with self.assertRaises(CatalogueError) as caught:
            read_catalogue(HEADER + "سكر,بقالة,45,كثير\n")
        self.assertEqual(caught.exception.line, 2)

    def test_an_empty_file_is_refused(self):
        with self.assertRaises(CatalogueError):
            read_catalogue("")

    def test_a_header_with_no_products_is_refused(self):
        with self.assertRaises(CatalogueError):
            read_catalogue(HEADER)

    def test_bytes_that_are_not_utf8_are_refused(self):
        with self.assertRaises(CatalogueError):
            read_catalogue(b"\xff\xfe\x00bad")


class ProductTest(unittest.TestCase):
    def test_a_product_needs_a_name(self):
        with self.assertRaises(CatalogueError):
            Product(name="  ", category="", price=100)

    def test_a_price_cannot_be_negative(self):
        with self.assertRaises(CatalogueError):
            Product(name="x", category="", price=-1)

    def test_the_price_reads_like_a_price(self):
        self.assertEqual(Product(name="x", category="", price=4500).price_text, "E£ 45.00")


if __name__ == "__main__":
    unittest.main()
