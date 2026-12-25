import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from catalogue.cli import main

SAMPLE = """name,category,price,hits
سكر ناعم ١ كجم,بقالة,45.00,120
"قهوة تركي، مطحونة",بقالة,88.50,64
أرز مصري ٥ كجم,بقالة,210,41
ارز مصري ٥ كجم,بقالة,210,9
شاي عالي الجودة,مشروبات,74.25,87
"""


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dir = Path(self.folder.name)
        self.csv = self.dir / "catalogue.csv"
        self.csv.write_text(SAMPLE, encoding="utf-8")
        self.index = self.dir / "index.json"

    def build(self):
        code, out, err = run("build", str(self.csv), "--out", str(self.index))
        self.assertEqual(code, 0, err)
        return out


class BuildTest(Base):
    def test_build_says_how_much_it_read(self):
        out = self.build()
        self.assertIn("4 products", out)

    def test_build_writes_the_index(self):
        self.build()
        self.assertTrue(self.index.exists())
        data = json.loads(self.index.read_text(encoding="utf-8"))
        self.assertEqual(len(data["products"]), 4)

    def test_a_missing_catalogue_is_an_error_not_a_crash(self):
        code, _, err = run("build", str(self.dir / "nope.csv"), "--out", str(self.index))
        self.assertEqual(code, 1)
        self.assertIn("does not exist", err)

    def test_a_folder_is_not_a_catalogue(self):
        code, _, err = run("build", str(self.dir), "--out", str(self.index))
        self.assertEqual(code, 1)
        self.assertIn("folder", err)


class SuggestTest(Base):
    def setUp(self):
        super().setUp()
        self.build()

    def test_suggest_prints_the_ranked_answers(self):
        code, out, _ = run("suggest", str(self.index), "سكر")
        self.assertEqual(code, 0)
        self.assertIn("سكر ناعم", out)
        self.assertIn("E£ 45.00", out)

    def test_the_most_sold_product_is_first(self):
        _, out, _ = run("suggest", str(self.index), "ا")
        self.assertIn("1.", out)

    def test_the_limit_is_respected(self):
        _, out, _ = run("suggest", str(self.index), "ا", "--limit", "1")
        self.assertEqual(len([line for line in out.splitlines() if line.strip()]), 1)

    def test_nothing_matching_says_so_without_failing(self):
        code, out, _ = run("suggest", str(self.index), "ززز")
        self.assertEqual(code, 0)
        self.assertIn("nothing starts with", out)

    def test_the_two_spellings_of_the_alef_find_the_same_row(self):
        _, one, _ = run("suggest", str(self.index), "أرز")
        _, two, _ = run("suggest", str(self.index), "ارز")
        self.assertEqual(one, two)

    def test_an_answer_cut_by_the_cap_is_reported(self):
        twice = self.dir / "twice.csv"
        twice.write_text(
            "name,category,price,hits\nسكر ناعم,بقالة,45,10\nسكر خشن,بقالة,42,9\nشاي,مشروبات,74,3\n",
            encoding="utf-8",
        )
        capped = self.dir / "capped.json"
        code, _, err = run("build", str(twice), "--out", str(capped), "--cap", "1")
        self.assertEqual(code, 0, err)
        _, out, _ = run("suggest", str(capped), "سكر")
        self.assertIn("the ranking saw the first 1", out)

    def test_a_broken_index_is_an_error(self):
        broken = self.dir / "broken.json"
        broken.write_text("{not json", encoding="utf-8")
        code, _, err = run("suggest", str(broken), "سكر")
        self.assertEqual(code, 1)
        self.assertIn("error:", err)


class WalkTest(Base):
    def setUp(self):
        super().setUp()
        self.build()

    def test_walk_prints_every_product(self):
        code, out, _ = run("walk", str(self.index))
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 4)

    def test_walk_is_in_key_order(self):
        _, out, _ = run("walk", str(self.index))
        lines = out.strip().splitlines()
        self.assertEqual(lines, sorted(lines, key=lambda name: name))

    def test_the_limit_says_how_much_it_left(self):
        _, out, _ = run("walk", str(self.index), "--limit", "2")
        self.assertIn("... and 2 more", out)


class BenchTest(Base):
    def setUp(self):
        super().setUp()
        self.build()

    def test_bench_reports_both_numbers(self):
        code, out, _ = run("bench", str(self.index), "سكر", "--repeats", "20")
        self.assertEqual(code, 0)
        self.assertIn("tree", out)
        self.assertIn("scan", out)

    def test_no_repeats_is_an_error(self):
        code, _, err = run("bench", str(self.index), "سكر", "--repeats", "0")
        self.assertEqual(code, 1)
        self.assertIn("repeat", err)


class UsageTest(unittest.TestCase):
    def test_no_command_is_a_usage_mistake(self):
        with self.assertRaises(SystemExit) as caught:
            run()
        self.assertEqual(caught.exception.code, 2)

    def test_build_needs_an_output_path(self):
        with self.assertRaises(SystemExit) as caught:
            run("build", "somewhere.csv")
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
