from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import requests

from pyinfopedia.client import get_word, is_unknown_word
from pyinfopedia.ids import id_from_entry
from pyinfopedia.models import Entry
from pyinfopedia.transport import Transport


logger = logging.getLogger("pyinfopedia.dataset")


def free_path(path: Path, suffix: str) -> Path:
    """``<path><suffix>``, or ``<path><suffix>.1``, ``.2``, ... that no file has."""
    aside, n = path.with_name(path.name + suffix), 0
    while aside.exists():
        n += 1
        aside = path.with_name(f"{path.name}{suffix}.{n}")
    return aside


def end_last_line(path: Path) -> None:
    """Make *path* safe to append to after a run that stopped in a row: a last
    line without its newline gets one, or is cut when it is not a whole row."""
    if not path.is_file():
        return
    with open(path, "rb+") as fh:
        start = end = fh.seek(0, os.SEEK_END)
        tail = b""
        while start and b"\n" not in tail:  # back from the end, not the whole file
            step = min(start, 65536)
            start -= step
            fh.seek(start)
            tail = fh.read(step) + tail
        tail = tail[tail.rfind(b"\n") + 1:]
        if not tail:
            return
        try:
            json.loads(tail)
            fh.seek(end)
            fh.write(b"\n")
        except ValueError:
            logger.warning("Cut an unfinished line at the end of %s", path)
            fh.truncate(end - len(tail))


class LazyOutput:
    """A text file that opens at the first write. Without *append* the earlier
    file then becomes ``<name>.old`` (``kept``), so a run that gets nothing
    leaves it. Only a file with content moves: a pipe stays, and so does a link."""

    def __init__(self, path: Path, append: bool, newline: Optional[str] = None):
        self.path, self.append, self.newline = path, append, newline
        self._fh = None
        self.kept: Optional[Path] = None

    def write(self, text: str) -> int:
        if self._fh is None:
            path = self.path
            if not self.append and path.is_file() and path.stat().st_size:
                path = path.resolve()
                self.kept = free_path(path, ".old")
                path.replace(self.kept)
            self._fh = open(path, "a" if self.append else "w", encoding="utf-8", newline=self.newline)
        return self._fh.write(text)

    def flush(self) -> None:
        if self._fh is not None:
            self._fh.flush()

    def __enter__(self) -> "LazyOutput":
        return self

    def __exit__(self, exc_type, *_) -> None:
        if self._fh is not None:
            self._fh.close()
        elif exc_type is None and not self.path.exists():
            self.path.touch()


def _entry(word: str, transport: Optional[Transport]) -> Optional[Entry]:
    """:func:`get_word`, with ``None`` and a warning for an unknown word."""
    try:
        return get_word(word, transport=transport)
    except requests.HTTPError as exc:
        if not is_unknown_word(exc):
            raise
        logger.warning("No entry for %s: %s", word, exc)
        return None


def to_row(entry: Entry) -> dict:
    row = {"id": id_from_entry(entry)}
    d = entry.to_dict()
    d.pop("audio_url", None)
    row.update(d)
    return row


def _read_ids(path: Path) -> set:
    ids: set = set()
    if path.exists():
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    ids.add(json.loads(line).get("id"))
                except json.JSONDecodeError:
                    continue
    return ids


def export_jsonl(words: Iterable[str], path: str, *,
                 append: bool = True,
                 transport: Optional[Transport] = None) -> int:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if append:
        end_last_line(out)
    seen = _read_ids(out) if append else set()
    n = 0
    with LazyOutput(out, append=append) as fh:
        for word in words:
            entry = _entry(word, transport)
            if entry is None:
                continue
            row = to_row(entry)
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def build_corpus(words: Iterable[str], path: str, *,
                 transport: Optional[Transport] = None) -> Dict[str, int]:
    written = export_jsonl(words, path, append=True, transport=transport)
    return {"written": written}


# ── flat CSV export (one row per pronunciation/POS reading) ───────────────────
CSV_FIELDS = ["word", "ipa", "pos", "syllabification", "etymology",
              "definition", "audio_url"]


def to_csv_rows(entry: Entry) -> List[dict]:
    """Flatten an Entry to one row per grammatical category (= per reading).

    Each row carries the IPA of the homograph entry that POS belongs to, so a
    heterophone like ``colher`` yields both ``kuˈʎɛr`` (nome) and ``kuˈʎer``
    (verbo). Words with a single reading yield one row per POS.
    """
    base = {"word": entry.word,
            "syllabification": entry.syllabification or "",
            "etymology": entry.etymology or "",
            "audio_url": entry.audio_url or ""}
    rows: List[dict] = []
    if entry.categories:
        for cat in entry.categories:
            defs = "; ".join(s.definition for s in cat.senses if s.definition)
            etymology = base["etymology"] if cat.etymology is None else cat.etymology
            rows.append({**base, "pos": cat.pos, "etymology": etymology,
                         "ipa": cat.pronunciation or entry.pronunciation or "",
                         "definition": defs})
    else:
        rows.append({**base, "pos": "", "ipa": entry.pronunciation or "",
                     "definition": ""})
    return rows


def export_csv(words: Iterable[str], path: str, *,
               transport: Optional[Transport] = None, dedup: bool = True) -> int:
    """Write a flat CSV with full dictionary data, one row per (word, ipa, pos).

    Suitable as a publishable dataset and as an IPA source for downstream
    packages (e.g. bifonia).
    """
    import csv as _csv
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    seen: set = set()
    n = 0
    with LazyOutput(out, append=False, newline="") as fh:
        writer = _csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        for word in words:
            entry = _entry(word, transport)
            if entry is None:
                continue
            for row in to_csv_rows(entry):
                key = (row["word"], row["ipa"], row["pos"])
                if dedup and key in seen:
                    continue
                seen.add(key)
                if not n:
                    writer.writeheader()
                writer.writerow(row)
                n += 1
    if not n and not out.stat().st_size:
        out.write_text(",".join(CSV_FIELDS) + "\r\n", encoding="utf-8", newline="")
    return n
