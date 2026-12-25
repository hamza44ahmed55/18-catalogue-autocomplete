"""Reading the catalogue file, and naming the line when it cannot be read.

The file is what a shop actually exports: a header row, quoted fields that hold
commas and line breaks, prices with a currency word in them, a byte order mark
from Excel, and Windows line endings. A row that cannot be read stops the import
with its physical line number instead of quietly disappearing from the shop's
search.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Union

from .normalize import fold_digits, normalise


class CatalogueError(ValueError):
    """A catalogue that cannot be read, with the line it went wrong on."""

    def __init__(self, message: str, line: int | None = None) -> None:
        self.message = message
        self.line = line
        super().__init__(f"line {line}: {message}" if line else message)


@dataclass
class Product:
    """One product. The price is in piastres, because money is not a float."""

    name: str
    category: str
    price: int
    hits: int = 0

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise CatalogueError("a product needs a name")
        if self.price < 0:
            raise CatalogueError(f"{self.name}: a price cannot be negative")
        if self.hits < 0:
            raise CatalogueError(f"{self.name}: hits cannot be negative")

    @property
    def price_text(self) -> str:
        pounds, piastres = divmod(self.price, 100)
        return f"E£ {pounds}.{piastres:02d}"


def _price(text: str, line: int, name: str) -> int:
    """Read a price the way shops write them: 45.00, E£ 45, 1,250.00, 45,00.

    The comma is the hard part: "1,250" is one thousand two hundred and fifty and
    "45,00" is forty-five. The rule is the one the digits give: when both marks
    appear the last one is the decimal point, and when only a comma appears it is
    a decimal point unless exactly three digits follow it. A thousands mark has to
    group in threes, so "1,2.00" is refused instead of being read as twelve.
    """
    cleaned = fold_digits(text.strip())
    for word in ("E£", "EGP", "ج.م", "جنيه", "£", " ", "\u00a0"):
        cleaned = cleaned.replace(word, "")
    if not cleaned:
        raise CatalogueError(f"{name}: a price is missing", line)

    last_dot = cleaned.rfind(".")
    last_comma = cleaned.rfind(",")
    if last_dot >= 0 and last_comma >= 0:
        decimal = "." if last_dot > last_comma else ","
        thousands = "," if decimal == "." else "."
    elif last_comma >= 0:
        tail = cleaned[last_comma + 1:]
        thousands_only = len(tail) == 3 and cleaned.count(",") == 1 and last_comma > 0
        decimal = "" if thousands_only else ","
        thousands = "," if thousands_only else ""
    else:
        decimal = "."
        thousands = ""

    if decimal and decimal in cleaned:
        whole, _, fraction = cleaned.partition(decimal)
    else:
        whole, fraction = cleaned, ""
    if thousands:
        groups = whole.split(thousands)
        if not groups[0].isdigit() or any(len(group) != 3 or not group.isdigit() for group in groups[1:]):
            raise CatalogueError(f"{name}: {text.strip()!r} is not a price", line)
        whole = "".join(groups)
    if not whole.isdigit() or (fraction and not fraction.isdigit()):
        raise CatalogueError(f"{name}: {text.strip()!r} is not a price", line)
    if fraction:
        # Anything past the piastre is rounded half up, so 0.005 is five piastres
        # and a shop's odd third decimal cannot turn into a free product.
        extra = fraction[2:]
        piastres = int(whole) * 100 + int((fraction + "00")[:2])
        if extra and extra[0] >= "5":
            piastres += 1
    else:
        piastres = int(whole) * 100
    return piastres


def read_catalogue(data: Union[str, bytes]) -> list[Product]:
    """Read the rows, merge repeats of the same name, and refuse a contradiction."""
    if isinstance(data, bytes):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise CatalogueError("the file is not UTF-8 text") from None
    else:
        text = data.lstrip("\ufeff")
    if not text.strip():
        raise CatalogueError("the catalogue is empty")

    reader = csv.reader(io.StringIO(text))
    try:
        header = [cell.strip().lower() for cell in next(reader)]
    except StopIteration:
        raise CatalogueError("the catalogue is empty") from None
    for required in ("name", "price"):
        if required not in header:
            raise CatalogueError(f"the header needs a {required} column, and the file has {header}")
    if len(set(header)) != len(header):
        raise CatalogueError(f"the header names a column twice: {header}")
    column = {name: header.index(name) for name in header}
    width = len(header)

    # Keyed by the normalised name: "أرز" and "ارز" are the same product spelled
    # two ways, and a shop that lists both wants one suggestion, not two.
    products: dict[str, Product] = {}
    while True:
        previous = reader.line_num
        try:
            row = next(reader)
        except StopIteration:
            break
        except csv.Error as error:
            raise CatalogueError(f"the row cannot be read: {error}", previous + 1) from None
        # A quoted field may hold a line break, so the record starts on the line
        # after the last one read, not on its own index in the record list.
        number = previous + 1
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != width:
            raise CatalogueError(f"expected {width} columns and found {len(row)}", number)
        name = " ".join(row[column["name"]].split())
        if not name:
            raise CatalogueError("a row has no product name", number)
        price = _price(row[column["price"]], number, name)
        category = " ".join(row[column["category"]].split()) if "category" in column else ""
        hits_text = row[column["hits"]].strip() if "hits" in column else "0"
        try:
            hits = int(hits_text or 0)
        except ValueError:
            raise CatalogueError(f"{name}: {hits_text!r} is not a whole number of hits", number) from None
        if hits < 0:
            raise CatalogueError(f"{name}: hits cannot be negative", number)

        key = normalise(name)
        seen = products.get(key)
        if seen is None:
            products[key] = Product(name=name, category=category, price=price, hits=hits)
            continue
        # The same product twice is a data problem the shop has to fix, unless
        # the rows agree on the price: then the hits add up.
        if seen.price != price:
            raise CatalogueError(
                f"{name} appears twice with two prices ({seen.price_text} and {price / 100:.2f})", number
            )
        seen.hits += hits
    if not products:
        raise CatalogueError("the catalogue has a header and no products")
    return list(products.values())
