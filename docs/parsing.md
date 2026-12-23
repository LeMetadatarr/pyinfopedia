# Parsing
<!-- agent-hint
covers: page structure, readings with their own IPA, parser rules, IPA notation
source: pyinfopedia/client.py, tests/fixtures/sede.html, tests/fixtures/corte.html
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

The parser reads the page of a word, `/dicionarios/lingua-portuguesa/<word>`.

| Part of the page | Field |
| :--- | :--- |
| `div.QuadroDefinicao` (the first one) | `Entry` |
| `h1.dolEntrinfoEntrada` | `word` |
| `div.dolEntradaVverbete`, one for each reading | The pronunciation and its categories |
| `span.dolRegfonFonet` | IPA of that block |
| `div.dolDivisaoCatgram`, `span.dolCatgramTbcat` | `GrammaticalCategory`, `pos` |
| `div.dolAcepsRow`, `div.dolAcepsNum`, `div.dolAcepsRightCell` | `Sense`, its number, definition and synonyms |
| `span.dolSilab` | `syllabification` |
| `div.dolVverbeteEtim` | `etymology` |
| `div.dolVverbeteLexeger` | `expressions` |
| `div.QuadroAnamorfs` | `inflected_forms` |
| `div.dolRelacoes` | `relations` |

## Words with two pronunciations

The site gives one block for each pronunciation, and each category has the `pronunciation` of its block. For example, `sede` has `ˈsɛd(ə)` (a seat) and `ˈsed(ə)` (thirst). `corte` has `ˈkɔrt(ə)` and `ˈkort(ə)`.

One pronunciation can have several categories: `ˈkɔrt(ə)` of `corte` has masculine and feminine nouns. Collect them into a list for each pronunciation, so a later one does not replace an earlier one.

```py
by_pronunciation = {}
for category in entry.categories:
    by_pronunciation.setdefault(category.pronunciation, []).append(category)
```

## Rules of the parser

- A sense without a number takes its position in the list, as in `dobro`.
- A sense that has only a link to another word gets the definition `ver <word>`.

## IPA notation

The site can write `ʀ` for the uvular trill, `ɡ` (script g), `(ə)` for an optional final vowel and `r` for the tap. To compare with another IPA source, map these sounds and apply Unicode NFC, because a nasal vowel such as `ẽ` can be one character or two.

```python
import unicodedata


def normalise(ipa):
    text = unicodedata.normalize("NFC", ipa).lower()
    table = {"ˈ": "", "ˌ": "", "ʀ": "ʁ", "ɡ": "g", "ə": "i", "ɨ": "i",
             "ɐ": "a", "ɫ": "l", "r": "ɾ", "(": "", ")": "", " ": ""}
    for old, new in table.items():
        text = text.replace(old, new)
    return text


print(normalise("ˈsɛd(ə)"))
```

```text
sɛdi
```

---
[← Prev](transport.md) · [Home](index.md) · [Next →](datasets.md)
