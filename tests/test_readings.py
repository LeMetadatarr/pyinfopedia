"""Each row of a homograph carries the data of its own reading."""
import pathlib

import pytest
from bs4 import BeautifulSoup

from pyinfopedia.client import _parse_entry_page
from pyinfopedia.corpus import entry_to_sense_rows
from pyinfopedia.dataset import to_csv_rows

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def page(word):
    html = (FIXTURES / f"{word}.html").read_text(encoding="utf-8")
    return _parse_entry_page(html, word), BeautifulSoup(html, "html.parser").select(
        "div.QuadroDefinicao div.dolEntradaVverbete")


def origin(block):
    """A word that only the etymology of this block holds, read from the page."""
    return block.select_one("div.dolVverbeteEtim").get_text(" ", strip=True).split(":", 1)[1].strip()[:12]


@pytest.mark.parametrize("word, origins", [
    ("sede", ["Do latim sed", "Do latim sit"]),
    ("corte", ["Derivação re", "Do latim coh", "Do inglês (t", "Do latim vul"]),
])
def test_each_sense_row_has_the_etymology_of_its_reading(word, origins):
    entry, blocks = page(word)
    assert [origin(b) for b in blocks] == origins
    rows = [r for r in entry_to_sense_rows(entry) if r["sense_number"] > 0]
    assert [r["etymology"][:12] for r in rows] == [origins[r["category_index"]] for r in rows]
    assert [r["etymology"][:12] for r in to_csv_rows(entry)] == origins


@pytest.mark.parametrize("word, expressions", [
    ("sede", [("sede vacante", "Do latim sed", "ˈsɛd(ə)"), ("fazer sede", "Do latim sit", "ˈsed(ə)"),
              ("matar a sede", "Do latim sit", "ˈsed(ə)"), ("ter sede a (alguém)", "Do latim sit", "ˈsed(ə)")]),
    ("corte", [("andar no corte", "Derivação re", "ˈkɔrt(ə)"), ("fazer a corte a", "Do latim vul", "ˈkort(ə)")]),
])
def test_the_expressions_of_each_reading_have_a_row(word, expressions):
    entry, _ = page(word)
    rows = [r for r in entry_to_sense_rows(entry) if "expression" in r]
    assert [(r["expression"], r["etymology"][:12], r["pronunciation"]) for r in rows] == expressions
    assert [r["id"] for r in rows] == [f"infopedia_pt:{entry.word}#expr{i}" for i in range(len(expressions))]
    assert [e.expression for e in entry.expressions] == [expressions[0][0]]
