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
| `--max-words` | `5000` | Stop at this number of words with an entry. The words that the file already has count too |
| `--delay` | `2.0` | Seconds between requests |
| `--no-resume` | off | Start again. The first new row replaces the output file, and the earlier file stays as `<output>.old`, or `.old.1`, `.old.2` when that name is taken. Its list of failed words moves to `<output>.old.failed.json`. A run without a row leaves the file as it was, and adds its failed words to the list. A pipe or a symbolic link as output stays one |
| `--crawl` | off | More link discovery, every tenth word, with the `sitemapper` of LeMetadatarr. Without it, the option does nothing |

The function is `bfs_build_corpus(seeds, output, *, max_words=5000, resume=True, delay=2.0, use_crawl=True)`. It returns the number of new rows. The builder has no transport options. Set the [variables](transport.md) of the prefix `PYINFOPEDIA`.

## Rows

| Kind | `id` | `part_of_speech` |
| :--- | :--- | :--- |
| Sense | `infopedia_pt:<word>#<category>.<sense>` | Category of the page |
| Set phrase | `infopedia_pt:<word>#expr<n>` | `expressão` |
| Form | `infopedia_pt:<word>#form<n>` | `forma verbal` |

Each row also has `word`, `sense_number`, `definition`, `category_index`, `pronunciation`, `syllabification`, `synonyms` and `etymology`. A set phrase row has `expression` and `expression_domain`. A form row has `inflected_form` and `inflected_category`. A run that resumes writes no id that the file has.

The builder does not save its queue. A new run takes the seeds that have no rows. When all seeds have rows, it fetches the known words again to find their links. Those words count towards `--max-words` again, so give a higher number to get new words.

## Failed words

A word fails when its request raises an error other than a 404 of the dictionary, or when the page has no entry and is not the "no entry" page of the dictionary, for example a maintenance or block page. You see one of these lines in the log:

```text
Fetch err <word>: <error>
No entry page for <word>, kept for the next run
```

The last line of the run counts them as errors. The words are in `<output>.failed.json`, a JSON list. An HTTP 404 of the dictionary also gives a `Fetch err` line and counts as an error, but the word is not kept, because the dictionary has answered. The next run that resumes asks for these words first, also when the file already has `--max-words` words. No limit removes a word: while the page fails, the word stays in the list. A word leaves the list when its rows are in the corpus, or when the dictionary answers that it has no entry: HTTP 404, or its "no entry" page.

To stop the requests for a word, remove it from the file. A link on another page can bring it back into the queue. A seed word without rows is also requested in each run that is below the limit.

A corpus that an earlier version built can have the etymology of another reading on a row. To correct it, build it again with `--no-resume`.

## A run that stops in a row

A full disk or a kill can cut the last row of the output. The next run that resumes cuts that line, or ends it when the row is whole. The word of the row is in `<output>.failed.json`, so the run asks for it again and writes the rows that the file does not have. When the disk has no room for the list, the run stops before it writes a row of the word.

## `.bad` files

A run that resumes can find a list that it cannot read, for example after an edit by hand. It renames the file to `<output>.failed.json.bad`, or `.bad.1`, `.bad.2` when that name is taken. The log says `Cannot read <file> (<reason>), moved to <new name>`. The run continues without those words. To fetch them first again, add its words to the list in `<output>.failed.json`, or make that file from them.

---
[← Prev](crawling.md) · [Home](index.md)
