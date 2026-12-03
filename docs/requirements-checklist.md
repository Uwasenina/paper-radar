# Requirements checklist

Status of every requirement on **3 December 2026**, checked against the AIMS assignment (P06, *Data Gathering: Research paper radar*) and the World Bank project template.

**PASS** = implemented and tested. **PARTIAL** = implemented but limited, or not fully tested. **FAIL** = not done.

## Summary

| | PASS | PARTIAL | FAIL | Not done (optional) |
|---|---|---|---|---|
| Items | 54 | 5 | 2 | 1 |

The two FAIL items: arXiv (intentionally removed) and the slide deck (not made yet). The optional co-author network was not requested.

## 1. Data collection

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 1.1 | At least three configurable topics | PASS | `TOPICS` in `src/paper_radar/config.py`: Artificial Intelligence, Internet of Things, Wireless Sensor Networks |
| 1.2 | Papers published since the previous successful run | PASS | Start date = `outputs/last_run.txt` minus 30 days (`LOOKBACK_DAYS`); first run uses `FIRST_RUN_START_DATE`. Tested in `test_main_workflow` and live runs |
| 1.3 | Papers with at least one author at a Rwandan institution | PASS | Filter `authorships.institutions.country_code:RW`. Live: 380 papers since 1 Nov, same as OpenAlex's own count; papers with over 100 authors handled (`test_missing_fields`) |
| 1.4 | Topic papers worldwide ("plus" in the assignment) | PARTIAL | Collected, but capped at the 100 best matches per topic per run (`MAX_PAPERS_PER_TOPIC`): AI alone had 11,437 papers in one week |
| 1.5 | OpenAlex API with a key from `.env` | PASS | Live runs with the key; missing key and wrong key give clear errors (`test_api_errors`) |
| 1.6 | Cursor pagination | PASS | Live: 380 Rwandan papers over 4 pages of 100, no repeats; `test_cursor_pagination` |
| 1.7 | Respect API limits | PASS | 1 second between pages; HTTP 429 retried up to 3 times (`test_api_errors`); descriptive User-Agent |
| 1.8 | Handle API failures | PASS | No internet, 401/403, 429 and other errors stop the run cleanly with exit code 1 (`test_api_failure_keeps_data`) |
| 1.9 | Second source: arXiv | FAIL (intentional) | Removed on purpose; documented in README "Deviation from the assignment" |

## 2. Required paper information

| # | Field | Status | CSV column |
|---|---|---|---|
| 2.1 | Title | PASS | `title` (0 empty of 599) |
| 2.2 | First five authors | PASS | `authors` (20 papers have no authors in OpenAlex itself) |
| 2.3 | Institutions of those authors | PASS | `institutions` |
| 2.4 | Countries of those institutions | PASS | `countries` (ISO codes, once per author) |
| 2.5 | Publication date | PASS | `publication_date` |
| 2.6 | Journal, conference or repository | PASS | `venue` (27 empty in OpenAlex) |
| 2.7 | DOI or identifier, and link | PASS | `doi` (23 papers have none) and `openalex_id` for every paper; `url` |
| 2.8 | Free to read | PASS | `is_free` |
| 2.9 | Free PDF link if available | PASS | `pdf_url` (282 free papers have only a web page, no PDF link) |
| 2.10 | Citation count | PASS | `citation_count`; left empty, never invented, when missing |
| 2.11 | Matched topics | PASS | `topics` |
| 2.12 | Abstracts rebuilt from the inverted index | PASS | `reconstruct_abstract()`, used for topic matching (`test_reconstruct_abstract`) |
| 2.13 | Missing fields handled safely | PASS | `test_missing_fields`: a record with only a title does not crash |

## 3. Processing

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 3.1 | Clean and standardise records | PASS | Spaces, DOIs and IDs cleaned; one dictionary layout (`test_standardise_work`) |
| 3.2 | Remove duplicates with reliable identifiers | PASS | DOI and OpenAlex ID; 599 rows, 599 unique identifiers |
| 3.3 | Keep multiple topic matches | PASS | 55 papers have several topics (`test_remove_duplicates`) |
| 3.4 | Keep the most complete information | PASS | Empty fields filled, newest citation count kept (`test_csv_and_dates`) |
| 3.5 | No duplicates across runs | PASS | Second live run: 29 already-saved papers merged, 0 duplicated |

## 4. Storage

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 4.1 | Save in CSV format | PASS | `outputs/papers.csv`, UTF-8, every cell quoted |
| 4.2 | Keep previous records | PASS | Rows are only added or improved, never deleted |
| 4.3 | Store the last successful run date | PASS | `outputs/last_run.txt`, written only after collecting and saving succeed |
| 4.4 | No data loss when the API fails | PASS | `test_api_failure_keeps_data` |
| 4.5 | No data loss when saving fails | PASS | Read-only folder test on a copy of the real CSV: 599 rows kept, date unchanged, exit code 1 |
| 4.6 | No data loss when the email fails | PASS | Papers stay `emailed = no` until an email succeeds (`test_main_workflow`) |

## 5. Email

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 5.1 | New papers grouped by topic | PASS | `test_email_order` |
| 5.2 | Free-to-read papers first | PASS | `test_email_order`; then by score, then newest |
| 5.3 | Paper details and links | PASS | Title, authors, date, venue, citations, score, paper and PDF links |
| 5.4 | Gmail SMTP with an App Password | PARTIAL | A real Gmail send was accepted on 3 Dec with the previous version. The current version was tested with a stand-in server only; arrival in the recipients' inboxes was not confirmed |
| 5.5 | Credentials from `.env` | PASS | Loaded in `config.py`; checked in a minimal cron-like environment |
| 5.6 | No empty reports | PASS | `test_main_workflow` (second run sends nothing) |

## 6. Scheduling

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 6.1 | Weekly execution with cron | PARTIAL | Works from any folder and in a minimal environment, but no cron job is installed on this computer yet (`crontab -l`: none) |
| 6.2 | Cron instructions in README | PASS | README "Weekly execution with cron" with the exact line |

## 7. Optional enhancement: scoring

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 7.1 | Simple score from topic match, citations and free to read | PASS | `src/paper_radar/scoring.py` (`test_scoring`) |
| 7.2 | Papers sorted by score | PASS | In the email after free-first; top 10 in the notebook |
| 7.3 | Formula explained | PASS | README "Scoring" and `docs/methodology.md` |
| 7.4 | Co-author network (optional) | Not done | Optional, not requested |

## 8. World Bank template

| # | Component | Status | Evidence |
|---|---|---|---|
| 8.1 | README.md | PASS | Motivation, features, structure, installation, configuration, running, CSV, scoring, cron, limitations |
| 8.2 | `src/` package | PASS | `src/paper_radar/`, pip-installable |
| 8.3 | `data/`, `notebooks/`, `docs/` | PASS | `data/.gitkeep`; outputs in `outputs/` as the assignment suggests |
| 8.4 | `docs/bibliography.bib` | PASS | 6 entries, all cited in `docs/methodology.md` |
| 8.5 | CITATION.cff and LICENSE | PASS | MIT. The World Bank IGO Rider is not used because it only applies to the World Bank as licensor |
| 8.6 | pyproject.toml | PASS | `pip install -e .` tested in a fresh environment |
| 8.7 | .gitignore | PASS | `.env`, `.venv`, `last_run.txt` and build folders ignored; `outputs/papers.csv` kept as a deliverable |
| 8.8 | .pre-commit-config.yaml | PASS | `pre-commit run --all-files`: all 10 hooks passed; hook installed for every commit |
| 8.9 | `.github/` workflows | PARTIAL | `tests.yml`, `gh-pages.yml` and Dependabot written; they run once the project is on GitHub |
| 8.10 | Jupyter Book documentation | PASS | Built locally with no warnings; citations and notebook charts render |
| 8.11 | No World Bank endorsement implied | PASS | No World Bank logo or disclaimer; README says the project is not affiliated or endorsed |

## 9. Deliverables

| # | Deliverable | Status | Evidence |
|---|---|---|---|
| 9.1 | Python scripts | PASS | `main.py` and `src/paper_radar/` |
| 9.2 | Output files made by the script | PASS | `outputs/papers.csv`: 599 real papers (299 with a Rwandan author) |
| 9.3 | Works on another computer | PASS | Fresh copy without `.venv` or `last_run.txt`, set up following the README: install, 12/12 tests and a live run all worked. Simulated on the same computer |
| 9.4 | Exploration notebook | PASS | `notebooks/explore-papers.ipynb`: runs without errors, 4 charts, findings match the data |
| 9.5 | Slide deck | FAIL | Not made yet |
| 9.6 | Project in a GitHub repository | PARTIAL | Local git repository with the first commit; not yet pushed to GitHub |

## 10. Testing and quality

| Check | Result |
|---|---|
| `python tests/test_paper_radar.py` | 12 of 12 passed (in the project environment and in a fresh environment) |
| Live OpenAlex: key, topic searches, Rwandan filter, pagination | Passed on 3 Dec 2026 |
| `ruff check`, `ruff format --check`, `codespell` | All clean |
| Python syntax of every file | All compile |
| Jupyter Book build | Succeeded, no warnings |

## Still to do

1. Make the slide deck.
2. Push the local git repository to GitHub (`.env` is already excluded).
3. Install the cron job: `crontab -e`, then add the line from the README.
4. On the next run, 565 papers waiting to be emailed will be sent in one email. Confirm that they arrive.
5. Check the author name in `LICENSE`, `CITATION.cff` and `pyproject.toml`, and add teammates if it is group work.
