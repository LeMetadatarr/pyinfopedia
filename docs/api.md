# Lookups and models
<!-- agent-hint
covers: get_word, search, word_exists, get_verb, verb_exists, Infopedia, data models, ids
source: pyinfopedia/client.py, pyinfopedia/verbs.py, pyinfopedia/models.py, pyinfopedia/ids.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: transport.md
-->

This page lists the calls and the objects that they return.

## A verb

This example sends nothing to the site. The page is made up.

```python
from pyinfopedia import Transport, get_verb


class MadeUpVerb(Transport):
    def get_text(self, url, **kwargs):
        return """<h1>jogar</h1>
        <div class="dolVerbosModoBlock"><div class="dolVerbosHeaderModo">INDICATIVO</div>
          <div class="dolVerbosTempo"><div class="dolVerbosTempoHeaderTitle">Presente</div>
            <table class="dolVerbosTempoContainer"><tr>
              <td class="dolVerbosPessoa">eu</td><td class="dolVerbosFormaVerbal">jogo</td>
            </tr></table></div></div>"""


verb = get_verb("jogar", transport=MadeUpVerb())
print(verb.first_person_singular())
print(verb.present_indicative())
print(verb.form("INDICATIVO", "Presente", "eu"))
```

```text
jogo
{'eu': 'jogo'}
jogo
```

## Functions

Each function takes the optional keyword `transport`, see [Transport](transport.md). Each call sends one request.

| Function | Returns |
| :--- | :--- |
| `get_word(word)` | `Entry`, or `None` for a page without a definition box |
| `search(prefix)` | A list of `SearchResult` |
| `word_exists(word)` | `True` when the page has an entry block |
| `get_verb(verb)` | `Conjugation`, or `None` for a page without a conjugation table |
| `verb_exists(verb)` | `True` when `get_verb` gives a result |

`search` is not an autocomplete. It reads the page of `prefix`. When that page has an entry, the result is that one word. When it has none, the result is the dictionary words that the page links to, often few.

`get_word` also returns `None` for a maintenance or block page that arrives with status 200. A status of 400 or above raises `requests.HTTPError`.

## The client

`Infopedia` keeps one transport for many lookups. It has `get_word`, `search` and `word_exists`.

```py
from pyinfopedia import Infopedia

client = Infopedia(mode="curl_cffi")
entry = client.get_word("livre")
hits = client.search("liv")
exists = client.word_exists("livre")
```

The arguments are `Infopedia(transport=None, *, mode=None, flaresolverr_url=None, flaresolverr_timeout_ms=None, wayback_fallback=None)`. With a `transport`, the other arguments have no effect. An object that is not a `Transport` is ignored without an error, so a transport of your own is a subclass.

## Models

Each model has `to_dict()`, which leaves out empty fields. It also leaves out the `etymology` of a category, and the `etymology` and `pronunciation` of an expression.

| `Entry` field | Content |
| :--- | :--- |
| `word` | Headword |
| `pronunciation` | IPA of the first reading, or `None` |
| `pronunciations` | All readings of the page |
| `syllabification` | For example `se.de`, or `None` |
| `etymology` | Origin note of the first block that has one, or `None` |
| `categories` | One `GrammaticalCategory` for each category of each reading |
| `expressions` | `Expression` objects of the first block that has them |
| `other_expressions` | `Expression` objects of the other blocks. `to_dict()` leaves it out |
| `inflected_forms` | `InflectedForm` objects |
| `audio_url` | Address of the audio of the word, or `None` |
| `relations` | Word lists of the side bar |

The keys of `relations` are `sinonimos`, `traducoes`, `rimas`, `vizinhas`, `parecidas`, `relacionadas` and `pesquisa`.

| Model | Fields |
| :--- | :--- |
| `GrammaticalCategory` | `pos` (for example `nome feminino`), `pronunciation`, `etymology` of its reading, `senses` |
| `Sense` | `number` (from 1), `definition`, `synonyms`, `subsenses` (the parser leaves it empty) |
| `Expression` | `expression`, `definition`, `domain`, and `etymology` and `pronunciation` of its reading |
| `InflectedForm` | `form`, `grammatical_category` |
| `SearchResult` | `word`, `url` |
| `Conjugation` | `verb`, `moods` (mood, tense, person, form), `audio_url` |

`Conjugation` has `form(mood, tense, person)`, `present_indicative()` and `first_person_singular()`. The forms have no IPA.

A sense that only points to another word has the definition `ver <word>`.

## Ids

`entry_id(word)` and `id_from_entry(entry)` give `infopedia_pt:<word>`. `entry_to_extra(entry)` gives a flat dictionary with the id, word, pronunciation, syllables, etymology, categories and number of senses, each key with the prefix `infopedia_`.

---
[← Prev](index.md) · [Home](index.md) · [Next →](transport.md)
