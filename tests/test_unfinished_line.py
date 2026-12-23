"""A run that stops in the middle of a row loses no row (offline)."""
import errno
import json
import tracemalloc

import pytest

import pyinfopedia.corpus as corpus
from pyinfopedia.dataset import LazyOutput, end_last_line, export_jsonl
from pyinfopedia.models import Entry, InflectedForm


class _Transport:
    def get_text(self, url, **kw):
        return url.rsplit("/", 1)[1]


def _entry(word):
    return Entry(word=word, inflected_forms=[
        InflectedForm(form=word + s, grammatical_category="x") for s in "abc"])


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setattr(corpus, "default_transport", _Transport)
    monkeypatch.setattr(corpus, "_parse_entry", lambda html, word: _entry(word))


def _run(out, seeds):
    corpus.bfs_build_corpus(seeds, str(out), delay=0, use_crawl=False)


def _forms(out):
    return [json.loads(line)["inflected_form"] for line in out.read_text(encoding="utf-8").splitlines()]


def test_a_full_disk_in_a_word_loses_no_row(tmp_path, monkeypatch, site):
    out, real = tmp_path / "c.jsonl", LazyOutput.write

    def full(self, text):
        real(self, text[:len(text) // 2])  # one row and a part of the next
        self.flush()
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(LazyOutput, "write", full)
    with pytest.raises(OSError):
        _run(out, ["casa"])
    assert json.loads((tmp_path / "c.jsonl.failed.json").read_text()) == ["casa"]
    monkeypatch.setattr(LazyOutput, "write", real)
    _run(out, ["rio"])
    assert _forms(out) == ["casaa", "casab", "casac", "rioa", "riob", "rioc"]
    assert not (tmp_path / "c.jsonl.failed.json").exists()


@pytest.mark.parametrize("tail, kept", [
    (b'{"id": "y", "inflected_form": "s\xc3', []),  # cut in a letter
    (b'{"id": "y", "inflected_form": "ya"}', ["ya"]),  # whole, without its newline
])
def test_a_run_that_resumes_ends_or_cuts_the_last_line(tmp_path, site, tail, kept):
    out = tmp_path / "c.jsonl"
    out.write_bytes(b'{"id": "x", "word": "x", "inflected_form": "xa"}\n' + tail)
    assert corpus.resume_info(str(out))["rows"] == 1 + len(kept)
    _run(out, ["rio"])
    assert _forms(out) == ["xa", *kept, "rioa", "riob", "rioc"]


def test_an_export_that_appends_cuts_the_unfinished_line(tmp_path, monkeypatch):
    monkeypatch.setattr("pyinfopedia.dataset.get_word", lambda word, transport=None: _entry(word))
    out = tmp_path / "e.jsonl"
    out.write_bytes(b'{"id": "x"}\n{"id": "y", "wo')
    assert export_jsonl(["rio"], str(out)) == 1
    assert [json.loads(line).get("word") for line in out.read_text().splitlines()] == [None, "rio"]


def test_an_output_without_a_place_for_the_list_still_gets_its_rows(tmp_path, monkeypatch, site):
    def refuse(path, failed):
        if failed:
            raise PermissionError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(corpus, "_save_failed", refuse)  # as for /dev/stdout
    _run(tmp_path / "c.jsonl", ["rio"])
    assert _forms(tmp_path / "c.jsonl") == ["rioa", "riob", "rioc"]


@pytest.mark.parametrize("code", [errno.ENOSPC, errno.EDQUOT])
def test_a_disk_that_is_full_at_the_failed_list_gets_no_part_of_a_word(tmp_path, monkeypatch, site, code):
    out, write, save = tmp_path / "c.jsonl", LazyOutput.write, corpus._save_failed

    def no_space(*args):
        raise OSError(code, "No space left on device")

    def half(self, text):  # a part of the rows still fits
        write(self, text[:len(text) // 2])
        self.flush()
        no_space()

    monkeypatch.setattr(corpus, "_save_failed", lambda path, failed: no_space() if failed else save(path, failed))
    monkeypatch.setattr(LazyOutput, "write", half)
    with pytest.raises(OSError):
        _run(out, ["casa"])
    monkeypatch.setattr(corpus, "_save_failed", save)
    monkeypatch.setattr(LazyOutput, "write", write)
    _run(out, ["casa", "rio"])
    assert _forms(out) == ["casaa", "casab", "casac", "rioa", "riob", "rioc"]


def test_the_last_line_is_found_without_reading_the_whole_file(tmp_path):
    out = tmp_path / "c.jsonl"
    row = b'{"word": "' + b"a" * 1000 + b'"}\n'
    out.write_bytes(row * 20000 + b'{"word": "' + b"b" * 200000)  # 20 MB, a cut line of 200 kB
    tracemalloc.start()
    end_last_line(out)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert out.stat().st_size == len(row) * 20000 and peak < 2_000_000
