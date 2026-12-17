# arXiv Author Rank

[简体中文](README.md) · **English** · [View the math ranking](examples/math-2026-08/summary.md) · [MIT](LICENSE) · Python 3.11+ · [![Tests](https://github.com/Song-Lifu/arxiv-author-rank/actions/workflows/test.yml/badge.svg)](https://github.com/Song-Lifu/arxiv-author-rank/actions/workflows/test.yml)

**Who posted the most arXiv preprints in your field during a given period?** Generate a Top N author ranking, compare solo papers, subject categories and monthly counts, and follow each entry back to the papers behind it.

## Why check each author's affiliation?

In the [September 1 to December 14, 2026 math snapshot](examples/math-2026/README.md), the same 33,374 papers produce two different leaders.

| How we group papers | What happens to the ranking |
| --- | --- |
| By name alone | Lei Zhang leads with 51 papers, followed by Juncheng Wei with 50. |
| By name and affiliation on each paper | Juncheng Wei (Chinese University of Hong Kong) leads with 50. The Lei Zhang papers split across several groups, including University of Florida (17) and Peking University (11). |

The tool first identifies potential leaders by name. It then uses **name + affiliation on the paper** to distinguish authors who share a name. The ranking measures authors’ preprint counts. Affiliation helps identify the author. Two people at the same institution can still share a name, and one person who moves can appear in multiple groups. These counts say nothing about research quality.

## Where does an LLM help?

**Every command runs without a model or an API key.** The judgment call is matching each author to the right affiliation in the paper. You can read the paper yourself or ask an external large language model (LLM) to help at that step.

| Goal | What the tool does | Your part |
| --- | --- | --- |
| Reproduce a math ranking | Recalculate from archived metadata and affiliation labels | Run offline without downloading PDFs |
| Explore a new field | Fetch arXiv metadata and rank names | Watch for shared names |
| Separate authors who share a name | Select candidate papers and optionally download PDFs and extract clues | Check affiliations manually or with LLM assistance, fill in the sheet and rerank |

There is no built-in LLM client. The tool never uploads PDFs. **An OpenAI LLM helped produce the math labels using scripts and extracted PDF text. They have had no independent human review.** Affiliations were recorded for 705/718 name–paper combinations (98.19%) in the September-start sample and 825/838 (98.45%) in the August-start sample. These percentages measure coverage. Accuracy has yet to be measured.

## Reproduce and compare both rankings offline

Clone or unzip the repository. Run the commands from its root with Python 3.11 or later. The examples use only the standard library.

```bash
python -m arxiv_rank rank examples/math-2026 --top 20 --out runs/names
python -m arxiv_rank rank examples/math-2026 --review examples/math-2026/reviewed.csv --top 20 --out runs/math
```

Compare `runs/names/summary.md` and `runs/math/summary.md`. The second command reads the [affiliation sheet](examples/math-2026/reviewed.csv) and should produce [20 ranked rows](examples/math-2026/expected.csv) and 473 author–paper links. The archived institution names and report text are in Chinese. 香港中文大学 means Chinese University of Hong Kong. Start on August 1 instead with the second snapshot below. Its 40,388 papers yield 23 rows because of ties at the cutoff.

```bash
python -m arxiv_rank rank examples/math-2026-08 --review examples/math-2026-08/reviewed.csv --top 20 --out runs/aug
```

## Build your own ranking

### 1. Choose a field and dates

This query ranks the top three names for one day in computational linguistics. Open `runs/nlp/summary.md`. If a name ranking is enough, you can stop here.

```bash
python -m arxiv_rank fetch --cat cs.CL --start 2026-09-01 --end 2026-09-01 --top 3 --out runs/nlp
```

Choose any [arXiv category](https://arxiv.org/category_taxonomy), such as `--cat 'math.*'`. Multiple codes such as `--cat cs.LG math.OC` form a union. Add `--aliases` to include cs.IT and math-ph in a math query. Repeat `--keyword` to require every term somewhere in the title or abstract. Matching uses case-insensitive substrings.

### 2. Download only papers that could affect the ranking

arXiv metadata usually lists authors in order, but affiliations are often missing. To separate namesakes, check the papers themselves. Install `curl` and Poppler’s `pdftotext` (on Ubuntu, `sudo apt install curl poppler-utils`), then run the following command.

```bash
python -m arxiv_rank prepare runs/nlp --top 3 --pdf-cache cache/pdf --out runs/nlp-review
```

The tool starts at the name ranking cutoff, includes ties and deduplicates papers by ID. It caches PDFs and text in `cache/pdf/`, runs `pdftotext -layout` and searches the first two and last three pages for affiliation keywords. The `Hints` column in `runs/nlp-review/review.csv` contains text clues. The software leaves the affiliation assignment to you.

Omit `--pdf-cache cache/pdf` to generate just the sheet and open the `PDF` links yourself. Inspect the original if downloading fails, the paper is scanned or the layout is garbled. There is no built-in OCR. An older version can supply evidence if the byline clearly matches the author. Record the actual `Evidence version` and `PDF` link.

### 3. Match each author to their affiliation

Open `review.csv` as UTF-8 and keep `arXiv ID` as text. Check author order, superscripts and affiliation addresses. Acknowledgments and correspondence addresses alone are insufficient evidence.

**This is the optional LLM step.** Give an external model the author and affiliation lines with superscripts intact. Ask for each author’s institution, supporting text and any uncertainties. Remove unnecessary personal details such as email addresses. Check suggestions against the paper before entering them, especially for shared names, multiple affiliations and authors near the cutoff.

| Column | What to enter |
| --- | --- |
| `Institution` | Use consistent university or independent institution names. Duplicate the row for each additional explicit affiliation. |
| `Status` | Leave unreviewed rows `pending`. Mark processed rows `checked`. If still uncertain after inspection, leave the institution blank and mark `checked`. |
| `Review method` | Use `manual` for human review or `ai-assisted` for model assistance. `checked` only means processed. |

### 4. Rerank by name and affiliation

```bash
python -m arxiv_rank rank runs/nlp --review runs/nlp-review/review.csv --top 3 --out runs/nlp-ranked
```

Separating namesakes can lower the cutoff. If the Nth entry has K papers, any name with at least K papers could qualify. The tool stops if required reviews are missing. Generate the next sheet in a fresh directory, finish it and rerun the ranking command with the new `--review` path. Repeat as needed.

```bash
python -m arxiv_rank prepare runs/nlp --top 3 --review runs/nlp-review/review.csv --pdf-cache cache/pdf --out runs/nlp-review2
```

You can reuse processed rows across time windows when normalized name, paper ID and metadata version match. Replace `--top 3` with `--min-count 2` to choose a manual review threshold. Legacy sheets without `Status` are treated as processed. Unknown affiliations are excluded from the paired ranking and could change the results.

## Audit the results

| Output | Contents |
| --- | --- |
| `summary.md` | Ranking, monthly and category breakdowns, data checks |
| `author_ranking.csv` | Top N with ties, solo papers, average coauthors, fractional and monthly counts |
| `top_authors_papers.csv` | Each ranked author's papers, first submission dates, categories, links and credits |
| `identity_audit.csv` | Name variants and coauthor clues for the name ranking |
| `all_pairs.csv`, `unknown.csv` | Name and institution pairs, upper bounds including unresolved papers and unknown affiliations |
| `snapshot.json`, `papers.jsonl.gz` | Query settings, pagination checks, checksums and compact metadata |

- Dates include both endpoints in UTC and use first submission. Authors, titles and categories reflect the version visible at query time. Cross-listings count. Each paper ID counts once across versions and categories. Announcement delays limit snapshots to papers indexed at collection time.
- Names use Unicode NFC, case folding and normalized whitespace. Accents and initials are retained. Initials and full names stay separate. Whole paper counts determine rank, including all ties at the cutoff. Average coauthors is the mean of author count minus one across papers.
- Each of n author positions earns 1/n. The name ranking adds the shares of identical names on one paper while counting the paper once. Each name and institution pair gets one paper and 1/n credit per paper. Adding across affiliations can double-count papers.

## Caching, limits and development

The [arXiv Atom API](https://info.arxiv.org/help/api/user-manual.html) is queried by week with up to 1,500 results per page. At 30,000 results the tool splits by day and stops if a day still reaches the limit. It rechecks shard boundaries, pagination, duplicates, categories, dates and totals. Requests run serially at least 3.2 seconds apart with backoff on failure. Avoid concurrent fetches. PDF downloads pause between batches of up to four papers following [arXiv guidance](https://info.arxiv.org/help/bulk_data.html#play-nice).

Rerun `fetch` after interruption to reuse cached responses. Use `rank` offline on a saved snapshot. To refresh the index, change both paths, for example `--cache cache/refresh --out runs/refresh`. Check historical categories separately. Long periods can be inspected year by year to reduce memory use.

Optionally install with `python -m pip install .` to use `arxiv-rank` in place of `python -m arxiv_rank`. Run help and offline tests with the following commands.

```bash
python -m arxiv_rank --help
python -m unittest discover -v
```

Include commands and query settings when [reporting issues](https://github.com/Song-Lifu/arxiv-author-rank/issues). Keep PDFs, raw responses, email addresses and unreviewed text clues out of commits. [MIT](LICENSE) covers the code. Papers retain their original copyrights. Follow the [arXiv terms](https://info.arxiv.org/help/api/tou.html).
