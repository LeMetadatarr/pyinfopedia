"""Offline tests for the crawl and for the sense rows of the corpus builder."""
import json
import pathlib

import requests

from pyinfopedia.client import _parse_entry_page
from pyinfopedia.corpus import entry_to_sense_rows
from pyinfopedia.crawl import crawl

FIXTURES = pathlib.Path(__file__).parent / "fixtures"
PAGE = ('<div class="QuadroDefinicao">'
        '<h1 class="dolEntrinfoEntrada">{}</h1></div>')


class _Transport:
    def __init__(self, broken=()):
        self.broken = set(broken)
        self.words = []

    def get_text(self, url, **kw):
        word = url.rsplit("/", 1)[1]
        self.words.append(word)
        if word in self.broken:
            raise requests.ConnectionError("down")
        return PAGE.format(word)


def _run(seeds, tmp_path, transport):
    return crawl(seeds, str(tmp_path / "out.jsonl"), str(tmp_path / "state.json"),
                 transport=transport, delay=0)


def _state(tmp_path):
    return json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))


def test_failed_word_is_fetched_again_and_new_seeds_are_added(tmp_path, capsys):
    first = _Transport(broken={"casa"})
    assert _run(["casa", "rio"], tmp_path, first) == 2
    assert first.words == ["casa", "rio"]
    assert _state(tmp_path) == {"seen": ["rio"], "frontier": ["casa"]}
    assert "failed 1" in capsys.readouterr().out

    second = _Transport()
    assert _run(["casa", "rio", "novo"], tmp_path, second) == 2
    assert second.words == ["casa", "novo"]
    assert _state(tmp_path) == {"seen": ["casa", "novo", "rio"], "frontier": []}


def test_each_sense_has_its_own_id_and_the_pronunciation_of_its_category():
    entry = _parse_entry_page((FIXTURES / "sede.html").read_text(encoding="utf-8"), "sede")
    rows = [r for r in entry_to_sense_rows(entry) if r["sense_number"] > 0]
    assert len(rows) == len({r["id"] for r in rows}) == sum(len(c.senses) for c in entry.categories)
    first, second = entry.pronunciations
    assert {r["pronunciation"] for r in rows} == {first, second}
    for row in rows:
        assert row["pronunciation"] == entry.categories[row["category_index"]].pronunciation
