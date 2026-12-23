# Sense corpus
<!-- agent-hint
covers: pyinfopedia.corpus, rows, resume, failed words, .bad files
source: pyinfopedia/corpus.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: crawling.md
-->

`pyinfopedia.corpus` writes one row for each sense. It starts from a list of seed words in the module and follows the dictionary links of each page.

```bash
python -m pyinfopedia.corpus --output corpus.jsonl --max-words 2000
```

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `--output` | `infopedia_corpus.jsonl` | Output file |
| `--max-words` | `5000` | Stop at this number of words with an entry |
| `--delay` | `2.0` | Seconds between requests |
| `--no-resume` | off | Start again. This **replaces the output file** and drops the list of failed words |
| `--crawl` | off | More link discovery, every tenth word, with the `sitemapper` of LeMetadatarr. Without it, the option does nothing |

The function is `bfs_build_corpus(seeds, output, *, max_words=5000, resume=True, delay=2.0, use_crawl=True)`. It returns the number of new rows. The builder has no transport options. Set the [variables](transport.md) of the prefix `PYINFOPEDIA`.

## Rows

| Kind | `id` | `part_of_speech` |
| :--- | :--- | :--- |
| Sense | `infopedia_pt:<word>#<category>.<sense>` | Category of the page |
| Set phrase | `infopedia_pt:<word>#expr<n>` | `expressão` |
| Form | `infopedia_pt:<word>#form<n>` | `forma verbal` |

Each row also has `word`, `sense_number`, `definition`, `category_index`, `pronunciation`, `syllabification`, `synonyms` and `etymology`. A set phrase row has `expression` and `expression_domain`. A form row has `inflected_form` and `inflected_category`. A run that resumes writes no id that the file has.

The builder does not save its queue. A new run takes the seeds that have no rows. When all seeds have rows, it fetches the known words again to find their links.

## Failed words

A word fails when its request raises an error, or when the page has no entry and is not the "no entry" page of the dictionary, for example a maintenance or block page. You see one of these lines in the log:

```text
Fetch err <word>: <error>
No entry page for <word>, kept for the next run
```

The last line of the run counts them as errors. The words are in `<output>.failed.json`, a JSON list. The next run that resumes asks for these words first. No limit removes a word: while the page fails, the word stays in the list, and each run requests it again. A word leaves the list when its rows are in the corpus, or when the dictionary answers that it has no entry: HTTP 404, or its "no entry" page.

To stop the requests for a word, remove it from the file. A link on another page can bring it back into the queue.

## `.bad` files

A run that resumes can find a list that it cannot read, for example after an edit by hand. It renames the file to `<output>.failed.json.bad`, or `.bad.1`, `.bad.2` when that name is taken. The log says `Cannot read <file> (<reason>), moved to <new name>`. The run continues without those words. To fetch them first again, add its words to the list in `<output>.failed.json`, or make that file from them.

---
[← Prev](crawling.md) · [Home](index.md)
