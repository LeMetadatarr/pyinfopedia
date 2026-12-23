# pyinfopedia
<!-- agent-hint
covers: what the client does, install, one example, links
source: pyinfopedia/__init__.py, pyinfopedia/client.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

`pyinfopedia` is a typed Python client for [Infopédia](https://www.infopedia.pt/dicionarios/lingua-portuguesa/), the European Portuguese dictionary of Porto Editora. It reads a word page into an `Entry`: pronunciations in IPA, syllables, etymology, grammatical categories with numbered senses, set phrases, forms and related words. A word with two pronunciations keeps the senses of each one apart.

## Install

Python 3.11 or later.

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow pyinfopedia
```

The extra `stealth` adds `curl_cffi`, which imitates a browser: `uv pip install --prerelease=allow "pyinfopedia[stealth]"`. The requests go through [`unblock_requests`](https://github.com/LeMetadatarr/unblock_requests).

## Example

This example sends nothing to the site. A transport of its own gives a made-up page in place of the site.

```python
from pyinfopedia import Transport, get_word


class MadeUpPage(Transport):
    def get_text(self, url, **kwargs):
        return """<div class="QuadroDefinicao">
        <h1 class="dolEntrinfoEntrada">bola</h1>
        <div class="dolEntradaVverbete"><span class="dolRegfonFonet">ˈbɔlɐ</span>
          <div class="dolDivisaoCatgram"><span class="dolCatgramTbcat">nome feminino</span>
            <div class="dolCatgramAceps"><div class="dolAcepsRow"><div class="dolAcepsRightCell">
              <span class="dolAcepsSubacep"><span class="dolSubacepTraduz">
                <span class="dolTraduzTrad">made-up sense</span></span></span>
            </div></div></div></div></div></div>"""


entry = get_word("bola", transport=MadeUpPage())
for category in entry.categories:
    print(category.pronunciation, category.pos, category.senses[0].definition)
```

```text
ˈbɔlɐ nome feminino made-up sense
```

With the site, leave out `transport`:

```py
import pyinfopedia

entry = pyinfopedia.get_word("casa")
print(entry.pronunciation)
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Lookups and models](docs/api.md) | Functions, the client and the data models |
| [Transport](docs/transport.md) | Modes, environment variables and errors |
| [Parsing](docs/parsing.md) | How a page maps to an `Entry` |
| [Datasets](docs/datasets.md) | JSONL and CSV for a word list |
| [Crawl](docs/crawling.md) | Entries for the words that the pages link to |
| [Sense corpus](docs/corpus.md) | One row for each sense, failed words and `.bad` files |

## Terms

You are responsible for the terms of the site. The dictionary text belongs to Porto Editora. This is not an official client. Keep the request rate low.

## Related projects

- [`unblock_requests`](https://github.com/LeMetadatarr/unblock_requests), the transport of this client
- [`pyportaldalingua`](https://github.com/LeMetadatarr/pyportaldalingua), another Portuguese dictionary
- [`pywiktionary`](https://github.com/LeMetadatarr/pywiktionary), a Wiktionary client

## Licence

Apache-2.0.
