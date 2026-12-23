"""What a run without resume keeps of the earlier output (offline)."""
import json
import os
import threading

import pytest
import requests

import pyinfopedia.corpus as corpus
from pyinfopedia.client import is_unknown_word
from pyinfopedia.dataset import LazyOutput


def _write(path, text):
    with LazyOutput(path, append=False) as fh:
        fh.write(text)


def test_an_earlier_old_file_is_never_overwritten(tmp_path):
    out = tmp_path / "c.jsonl"
    for text in ("good", "short", "again"):
        _write(out, text)
    assert out.read_text() == "again"
    assert (tmp_path / "c.jsonl.old").read_text() == "good"
    assert (tmp_path / "c.jsonl.old.1").read_text() == "short"


def test_a_symbolic_link_stays_a_link(tmp_path):
    real, link = tmp_path / "real", tmp_path / "link"
    real.write_text("good")
    link.symlink_to(real)
    _write(link, "new")
    assert link.is_symlink() and real.read_text() == "new"
    assert (tmp_path / "real.old").read_text() == "good"


@pytest.mark.parametrize("linked", [False, True])
def test_a_named_pipe_gets_the_rows(tmp_path, linked):
    pipe = tmp_path / "pipe"
    os.mkfifo(pipe)
    out = pipe
    if linked:  # as /dev/stdout is
        out = tmp_path / "stdout"
        out.symlink_to(pipe)
    got = []
    reader = threading.Thread(target=lambda: got.append(pipe.read_text()), daemon=True)
    reader.start()
    _write(out, "row")
    reader.join(10)
    assert got == ["row"] and pipe.is_fifo()


class _Transport:
    """Answers the pages of *ok*; every other word fails."""

    def __init__(self, ok=()):
        self.ok = ok

    def get_text(self, url, **kw):
        word = url.rsplit("/", 1)[1]
        if word not in self.ok:
            raise RuntimeError("outage")
        return word


def _run(monkeypatch, out, seeds, ok=()):
    from pyinfopedia.models import Entry, InflectedForm

    monkeypatch.setattr(corpus, "default_transport", lambda: _Transport(ok))
    monkeypatch.setattr(corpus, "_parse_entry", lambda html, word: Entry(word=word, inflected_forms=[
        InflectedForm(form=word + s, grammatical_category="x") for s in "abc"]))
    corpus.bfs_build_corpus(seeds, str(out), resume=False, delay=0, use_crawl=False)


def _list(path):
    return json.loads(path.read_text())


def test_an_outage_without_resume_keeps_the_old_list_and_adds_to_it(tmp_path, monkeypatch):
    out, failed = tmp_path / "c.jsonl", tmp_path / "c.jsonl.failed.json"
    out.write_text("good\n")
    failed.write_text('["old"]')
    _run(monkeypatch, out, ["new"])
    assert out.read_text() == "good\n" and _list(failed) == ["old", "new"]


def test_the_old_list_moves_aside_with_the_old_corpus(tmp_path, monkeypatch):
    out = tmp_path / "c.jsonl"
    out.write_text("good\n")
    (tmp_path / "c.jsonl.failed.json").write_text('["old"]')
    _run(monkeypatch, out, ["bad", "fine", "worse"], ok=["fine"])
    assert (tmp_path / "c.jsonl.old").read_text() == "good\n"
    assert _list(tmp_path / "c.jsonl.old.failed.json") == ["old"]
    assert _list(tmp_path / "c.jsonl.failed.json") == ["bad", "worse"]


def test_the_rows_of_a_word_are_written_in_one_call(tmp_path, monkeypatch):
    calls = []
    real = LazyOutput.write
    monkeypatch.setattr(LazyOutput, "write", lambda self, text: calls.append(text) or real(self, text))
    _run(monkeypatch, tmp_path / "c.jsonl", ["fine"], ok=["fine"])
    assert [text.count("\n") for text in calls] == [3]


def test_a_404_without_an_address_is_not_an_unknown_word():
    response = requests.Response()
    response.status_code = 404
    assert is_unknown_word(requests.HTTPError(response=response)) is False
