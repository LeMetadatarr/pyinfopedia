# Datasets
<!-- agent-hint
covers: export_jsonl, export_csv, build_corpus, attribution
source: pyinfopedia/dataset.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: corpus.md
-->

`pyinfopedia.dataset` writes a file for a word list. Each word costs one request.

```py
from pyinfopedia import Transport
from pyinfopedia.dataset import export_csv, export_jsonl

words = ["casa", "sede"]
transport = Transport(mode="curl_cffi")
export_jsonl(words, "out/infopedia.jsonl", transport=transport)
export_csv(words, "out/infopedia.csv", transport=transport)
```

[examples/build_dataset.py](../examples/build_dataset.py) does both for a file with one word on each line.

## JSONL

`export_jsonl(words, path, *, append=True, transport=None)` writes one line for each entry: `id` and the fields of `Entry.to_dict()`, without `audio_url`. It returns the number of new lines. With `append=True` it keeps the file and writes no line for an id that the file has. It still requests each word. `append=False` replaces the file at its first new line, and keeps the earlier file as `<name>.old`, or `.old.1`, `.old.2` when that name is taken.

`build_corpus(words, path, transport=None)` calls `export_jsonl` with `append=True` and returns `{"written": n}`.

## CSV

`export_csv(words, path, *, transport=None, dedup=True)` writes one row for each grammatical category, with the columns `word`, `ipa`, `pos`, `syllabification`, `etymology`, `definition` and `audio_url`. The definitions of the senses are joined with `; `. `dedup` removes rows with the same word, IPA and category. The function replaces the file at its first row, and keeps the earlier file as `<name>.old`, or `.old.1`, `.old.2` when that name is taken.

## Errors

A page without an entry gives no line. HTTP 404 for an unknown word logs a warning, and the export goes on. Any other request that fails stops the export with its error. The lines written before it stay. A run that writes no line leaves the earlier file as it was.

## Attribution

The text belongs to Porto Editora. A published dataset names the source.

---
[← Prev](parsing.md) · [Home](index.md) · [Next →](crawling.md)
