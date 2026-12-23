# Crawl
<!-- agent-hint
covers: pyinfopedia.crawl, state file, failed words, options
source: pyinfopedia/crawl.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: corpus.md
-->

Infopédia publishes no word list, so `pyinfopedia.crawl` starts from seed words and follows the word lists of each page: `sinonimos`, `vizinhas`, `parecidas`, `relacionadas`, `rimas` and `pesquisa`. It does not follow `traducoes`. It takes only single words of 40 characters at most, in lower case. It stops when no word is left.

```bash
python -m pyinfopedia.crawl --seeds casa,tempo --out crawl/entries.jsonl --state crawl/state.json --delay 1.0
```

```py
from pyinfopedia.crawl import crawl

crawl(["casa", "tempo"], "crawl/entries.jsonl", "crawl/state.json", delay=1.0)
```

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `--seeds` | `casa` for a new state | Words, separated by commas |
| `--out` | `crawl/entries.jsonl` | One entry on each line, with `id` |
| `--state` | `crawl/state.json` | Visited words and words still to fetch. Its folder must exist |
| `--mode` | none | Transport mode |
| `--flaresolverr-url` | none | Server of FlareSolverr |
| `--delay` | `1.0` | Seconds between requests |
| `--max-pages` | none | Stop after this number of pages in this run |

`crawl()` also takes `transport=` and `checkpoint_every=25`. It returns the number of pages that the run fetched. It takes over `SIGINT` and `SIGTERM`, so call it from the main thread.

## Stop and continue

The crawl saves the state every 25 pages and at its end, also after `SIGINT` or `SIGTERM`. The same `--state` and `--out` continue it. New entries are added to the file. A run that is killed in another way can write some entries two times, so remove repeated `id` values. A seed that the state does not have is added. A run without `--seeds` adds no word to an existing state.

## Failed words

A request that raises an error prints `! <word>: <error>`. The word stays in the list to fetch, and the next run fetches it again. The last line of a run gives the number of failed words.

A page without an entry counts as visited, also a maintenance or block page with status 200. The crawl does not fetch it again. To fetch it again, remove the word from `seen` in the state file and give it in `--seeds`.

---
[← Prev](datasets.md) · [Home](index.md) · [Next →](corpus.md)
