"""Offline tests for the crawl and for the sense rows of the corpus builder."""
import json
import pathlib
import urllib.parse

import pytest
import requests

from pyinfopedia.client import _parse_entry_page
from pyinfopedia.corpus import _is_no_entry_page, bfs_build_corpus, entry_to_sense_rows
from pyinfopedia.crawl import crawl, main
from pyinfopedia.dataset import export_csv, export_jsonl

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


def test_a_resume_without_seeds_does_not_add_the_default_seed(tmp_path, monkeypatch):
    site = _Transport()
    monkeypatch.setattr("pyinfopedia.transport._DEFAULT_TRANSPORT", site)
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"seen": ["rio"], "frontier": ["mar"]}), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["crawl", "--state", str(state),
                                     "--out", str(tmp_path / "out.jsonl"), "--delay", "0"])
    main()
    assert site.words == ["mar"]


def test_an_old_corpus_file_gets_no_second_row_for_a_sense(tmp_path, monkeypatch):
    html = (FIXTURES / "sede.html").read_text(encoding="utf-8")

    class Pages:
        def get_text(self, url, **kw):
            return html if url.endswith("/sede") else "<html></html>"

    monkeypatch.setattr("pyinfopedia.corpus.default_transport", Pages)
    rows = entry_to_sense_rows(_parse_entry_page(html, "sede"))
    old = {}
    for row in rows:
        if row["category_index"] >= 0:  # the id form of an old file: no category
            row = {**row, "id": f"infopedia_pt:{row['word']}#{row['sense_number']}"}
        old.setdefault(row["id"], row)
    out = tmp_path / "corpus.jsonl"
    out.write_text("".join(json.dumps(r) + "\n" for r in old.values()), encoding="utf-8")

    bfs_build_corpus(["sede"], str(out), delay=0, use_crawl=False)

    def keys(found):
        return [(r["word"], r["category_index"], r["sense_number"], r.get("expression"),
                 r.get("inflected_form")) for r in found]

    written = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert len(written) > len(old)  # the senses that the old ids dropped
    assert sorted(map(str, keys(written))) == sorted(map(str, keys(rows)))


def _no_entry(word):
    page = (FIXTURES / "notfound.html").read_text(encoding="utf-8")
    return page.replace("casaxyzabc", word)


def test_the_corpus_builder_fetches_a_failed_word_again(tmp_path, monkeypatch):
    html = (FIXTURES / "sede.html").read_text(encoding="utf-8")
    asked, broken = [], {"rio"}

    class Pages:
        def get_text(self, url, **kw):
            word = url.rsplit("/", 1)[1]
            asked.append(word)
            if word in broken:
                raise requests.ConnectionError("down")
            return html if word == "sede" else _no_entry(word)

    monkeypatch.setattr("pyinfopedia.corpus.default_transport", Pages)
    monkeypatch.setattr("pyinfopedia.corpus._extract_word_urls_from_html", lambda page: set())
    out = tmp_path / "corpus.jsonl"
    failed = tmp_path / "corpus.jsonl.failed.json"

    def run(seeds):
        asked.clear()
        bfs_build_corpus(seeds, str(out), delay=0, use_crawl=False)
        return asked

    assert run(["sede", "rio"]) == ["sede", "rio"]
    assert json.loads(failed.read_text(encoding="utf-8")) == ["rio"]
    # the failed word comes first, and the known words are still expanded
    assert run(["sede"]) == ["rio", "sede"]
    assert json.loads(failed.read_text(encoding="utf-8")) == ["rio"]
    broken.clear()
    assert run(["sede"]) == ["rio", "sede"]
    assert not failed.exists()


def _words(monkeypatch, tmp_path, answers=None):
    """Run the corpus builder on fake pages; *answers* maps a word to an error."""
    html = (FIXTURES / "sede.html").read_text(encoding="utf-8")
    answers = {} if answers is None else answers
    asked = []

    class Pages:
        def get_text(self, url, **kw):
            word = url.rsplit("/", 1)[1]
            asked.append(word)
            word = urllib.parse.unquote(word)
            if word in answers:
                raise answers[word]
            return html if word == "sede" else _no_entry(word)

    monkeypatch.setattr("pyinfopedia.corpus.default_transport", Pages)
    monkeypatch.setattr("pyinfopedia.corpus._extract_word_urls_from_html", lambda page: set())
    out = tmp_path / "corpus.jsonl"

    def run(*seeds):
        asked.clear()
        bfs_build_corpus(list(seeds), str(out), delay=0, use_crawl=False)
        return asked

    return run, out, tmp_path / "corpus.jsonl.failed.json"


def test_a_recovered_word_stays_until_its_rows_are_written(tmp_path, monkeypatch):
    run, out, failed = _words(monkeypatch, tmp_path)
    failed.write_text('["sede"]', encoding="utf-8")

    def broken(entry):
        raise KeyError("parser")

    monkeypatch.setattr("pyinfopedia.corpus.entry_to_sense_rows", broken)
    with pytest.raises(KeyError):
        run("sede")
    assert json.loads(failed.read_text(encoding="utf-8")) == ["sede"]


def test_the_rows_are_on_disk_when_the_word_leaves_the_file(tmp_path, monkeypatch):
    run, out, failed = _words(monkeypatch, tmp_path)
    failed.write_text('["sede"]', encoding="utf-8")
    remove, seen = pathlib.Path.unlink, []

    def unlink(path, *a, **kw):
        if path == failed:
            seen.append(out.stat().st_size)
        return remove(path, *a, **kw)

    monkeypatch.setattr(pathlib.Path, "unlink", unlink)
    run("sede")
    assert seen == [out.stat().st_size] and seen[0] > 0


def test_a_word_with_rows_that_is_still_in_the_file_is_fetched_again(tmp_path, monkeypatch):
    run, out, failed = _words(monkeypatch, tmp_path)
    run("sede")
    rows = out.read_text(encoding="utf-8")
    failed.write_text('["sede"]', encoding="utf-8")  # a kill before the removal
    assert run("outro") == ["sede", "outro"]
    assert not failed.exists()
    assert out.read_text(encoding="utf-8") == rows


def test_a_failed_write_keeps_the_old_list(tmp_path, monkeypatch):
    run, out, failed = _words(monkeypatch, tmp_path,
                              {"mar": requests.ConnectionError("down")})
    failed.write_text('["mar"]', encoding="utf-8")
    write = pathlib.Path.write_text

    def cut(path, text, **kw):
        write(path, text[:3], **kw)
        raise OSError("disk full")

    monkeypatch.setattr(pathlib.Path, "write_text", cut)
    with pytest.raises(OSError):
        run("sede")
    assert failed.read_bytes() == b'["mar"]'


@pytest.mark.parametrize("damage", [b'["ri', b"\xff", b"5"])
def test_a_damaged_list_is_put_aside(tmp_path, monkeypatch, caplog, damage):
    run, out, failed = _words(monkeypatch, tmp_path)
    failed.write_bytes(damage)
    assert run("sede") == ["sede"]
    assert (tmp_path / "corpus.jsonl.failed.json.bad").read_bytes() == damage
    assert "corpus.jsonl.failed.json" in caplog.text
    assert not failed.exists()


@pytest.mark.parametrize("address, left", [
    ("https://www.infopedia.pt/x", None), ("http://127.0.0.1:8191/v1", ["rio"]),
])
def test_a_404_of_the_dictionary_is_an_answer(tmp_path, monkeypatch, address, left):
    response = requests.Response()
    response.status_code, response.url = 404, address
    run, out, failed = _words(monkeypatch, tmp_path,
                              {"rio": requests.HTTPError("404", response=response)})
    failed.write_text('["rio"]', encoding="utf-8")
    run("sede")
    assert (json.loads(failed.read_text()) if failed.exists() else None) == left


MAINTENANCE = "<html><body><h1>Em manutenção</h1></body></html>"


@pytest.mark.parametrize("page", ["", MAINTENANCE, _no_entry("outra")])
@pytest.mark.parametrize("listed", [["rio"], []], ids=["recovered", "fresh"])
def test_only_the_no_entry_page_answers_for_a_word(tmp_path, monkeypatch, caplog, page, listed):
    run, out, failed = _words(monkeypatch, tmp_path)

    class Pages:
        def get_text(self, url, **kw):
            return page

    monkeypatch.setattr("pyinfopedia.corpus.default_transport", Pages)
    if listed:
        failed.write_text(json.dumps(listed), encoding="utf-8")
    run("rio")
    assert json.loads(failed.read_text(encoding="utf-8")) == ["rio"]
    assert [r.getMessage() for r in caplog.records if r.levelname == "WARNING"] == [
        "No entry page for rio, kept for the next run"]


def test_the_no_entry_page_takes_a_word_out(tmp_path, monkeypatch):
    run, out, failed = _words(monkeypatch, tmp_path)
    failed.write_text('["maçã"]', encoding="utf-8")
    assert run("rio") == ["ma%C3%A7%C3%A3", "rio"]
    assert not failed.exists()


def test_a_second_damaged_list_keeps_the_first(tmp_path, monkeypatch):
    run, out, failed = _words(monkeypatch, tmp_path)
    for damage in (b"first", b"second", b"third"):
        failed.write_bytes(damage)
        run("sede")
    assert [(tmp_path / f"corpus.jsonl.failed.json.{n}").read_bytes()
            for n in ("bad", "bad.1", "bad.2")] == [b"first", b"second", b"third"]


@pytest.mark.parametrize("word, link", [
    ("Deus", "deus"),
    ("deus", "Deus"),
    ("À", "%C3%A0"),
    ("cão de água", "c%C3%A3o+de+%C3%A1gua"),
    ("cão de água", "c%C3%A3o%20de%20%C3%A1gua"),
    ("cão+de+água", "c%C3%A3o%20de%20%C3%A1gua"),
    ("cão", "ca%CC%83o"),
    ("ca\u0303o", "c%C3%A3o"),
])
def test_the_no_entry_page_is_known_in_each_form_of_the_address(word, link):
    assert _is_no_entry_page(_no_entry(link), word)


@pytest.mark.parametrize("word, link", [("cão", "cao"), ("cão de água", "c%C3%A3odeagua"), ("Deus", "deusa")])
def test_the_page_of_another_word_is_not_its_own(word, link):
    assert not _is_no_entry_page(_no_entry(link), word)


NO_ENTRY = (FIXTURES / "notfound.html").read_text(encoding="utf-8")
MAINTENANCE = "<html><body><h1>Em manutenção</h1></body></html>"


class _Pages:
    """One answer per word: a page, or an HTTP status."""

    def __init__(self, **pages):
        self.pages, self.words = pages, []

    def get_text(self, url, **kw):
        word = urllib.parse.unquote(url.rsplit("/", 1)[1])
        self.words.append(word)
        page = self.pages.get(word, PAGE.format(word))
        if isinstance(page, int):
            response = requests.Response()
            response.status_code, response.url = page, url
            raise requests.HTTPError(str(page), response=response)
        return page


def test_a_page_that_is_no_entry_page_stays_in_the_frontier(tmp_path, capsys):
    site = _Pages(casa=MAINTENANCE)
    assert _run(["casa", "rio"], tmp_path, site) == 2
    assert site.words == ["casa", "rio"]
    assert _state(tmp_path) == {"seen": ["rio"], "frontier": ["casa"]}
    assert capsys.readouterr().out.count("! casa") == 1


def test_a_word_that_has_no_entry_is_not_asked_again(tmp_path):
    word = "xyzzyqwerty"
    assert _is_no_entry_page(NO_ENTRY, word)
    _run([word, "nada"], tmp_path, _Pages(**{word: NO_ENTRY, "nada": 404}))
    assert _state(tmp_path) == {"seen": ["nada", word], "frontier": []}


def _build(tmp_path, monkeypatch, site, seeds, **kw):
    monkeypatch.setattr("pyinfopedia.corpus.default_transport", lambda: site)
    return bfs_build_corpus(seeds, str(tmp_path / "c.jsonl"), delay=0, use_crawl=False, **kw)


def test_the_failed_words_are_asked_when_max_words_is_reached(tmp_path, monkeypatch):
    html = (FIXTURES / "sede.html").read_text(encoding="utf-8")
    (tmp_path / "c.jsonl").write_text('{"id": "x", "word": "rio"}\n', encoding="utf-8")
    (tmp_path / "c.jsonl.failed.json").write_text('["sede"]', encoding="utf-8")
    site = _Pages(sede=html)
    assert _build(tmp_path, monkeypatch, site, ["rio", "mar"], max_words=1) > 0
    assert site.words == ["sede"]
    assert not (tmp_path / "c.jsonl.failed.json").exists()


def test_a_new_run_with_the_site_down_keeps_the_earlier_file(tmp_path, monkeypatch):
    out = tmp_path / "c.jsonl"
    out.write_text("earlier\n", encoding="utf-8")
    assert _build(tmp_path, monkeypatch, _Pages(mar=500), ["mar"], resume=False) == 0
    assert out.read_text(encoding="utf-8") == "earlier\n"
    html = (FIXTURES / "sede.html").read_text(encoding="utf-8")
    assert _build(tmp_path, monkeypatch, _Pages(sede=html), ["sede"], resume=False, max_words=1) > 0
    assert (tmp_path / "c.jsonl.old").read_text(encoding="utf-8") == "earlier\n"
    assert "earlier" not in out.read_text(encoding="utf-8")


@pytest.mark.parametrize("export, kw", [(export_jsonl, {"append": False}), (export_csv, {})])
def test_an_export_with_the_site_down_keeps_the_earlier_file(tmp_path, export, kw):
    out = tmp_path / "out"
    out.write_text("earlier\n", encoding="utf-8")
    with pytest.raises(requests.HTTPError):
        export(["mar"], str(out), transport=_Pages(mar=500), **kw)
    assert out.read_text(encoding="utf-8") == "earlier\n"
    assert export(["casa"], str(out), transport=_Pages(), **kw) == 1
    assert (tmp_path / "out.old").read_text(encoding="utf-8") == "earlier\n"
    assert "casa" in out.read_text(encoding="utf-8")


@pytest.mark.parametrize("export", [export_jsonl, export_csv])
def test_an_unknown_word_does_not_end_an_export(tmp_path, export, caplog):
    out = tmp_path / "out"
    assert export(["nada", "casa"], str(out), transport=_Pages(nada=404)) == 1
    assert [r.levelname for r in caplog.records] == ["WARNING"]


def test_an_export_without_rows_still_makes_its_file(tmp_path):
    assert export_jsonl([], str(tmp_path / "a.jsonl")) == 0
    assert export_csv([], str(tmp_path / "a.csv")) == 0
    assert (tmp_path / "a.jsonl").read_text(encoding="utf-8") == ""
    assert (tmp_path / "a.csv").read_text(encoding="utf-8").startswith("word,ipa,pos")
