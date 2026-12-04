# Paper Radar

Paper Radar is a Python program that builds a weekly reading list of new research papers. It was made for the *Big Data Analytics with Python* course at AIMS Rwanda (mini-project P06, *Data Gathering: Research paper radar*).

## Motivation and objectives

Researchers starting out want to follow their field and see what researchers at Rwandan universities publish. Checking several websites every week is tiring, and good papers slip past. Paper Radar does it automatically:

1. It finds papers published since the last run that have **at least one author at a Rwandan institution** and match **at least one of three chosen topics**. Every email has **at least 5 new papers**.
2. It keeps the important information about each paper in a CSV file, with each paper only once.
3. Every week it emails the new papers grouped by topic, with free-to-read papers first.
4. It runs once a week by itself with Linux cron.
5. A simple web page (Streamlit) shows the collected papers and lets people subscribe to the weekly email.

## Features

| Requirement | How Paper Radar does it |
|---|---|
| Three or more configurable topics | `TOPICS` in `src/paper_radar/config.py` (Artificial Intelligence, Internet of Things, Wireless Sensor Networks) |
| Papers with a Rwandan author | OpenAlex filter `authorships.institutions.country_code:RW` |
| Only new papers | Publication date from the last successful run (`outputs/last_run.txt`) to today |
| Large result sets | OpenAlex cursor paging, 100 results per page |
| Required fields | Title, first five authors, their institutions and countries, publication date, venue, DOI and link, open access, free PDF link, citation count, matched topics |
| Each paper only once | Duplicates merged by DOI and OpenAlex ID, in one run and across runs |
| Weekly email | Gmail with an App Password; grouped by topic, free papers first; no email when nothing is new |
| Weekly execution | Linux cron |
| Web interface | `app.py` (Streamlit): statistics, search, filters, paper list, subscription form |
| Subscriptions | SQLite database `outputs/subscribers.db`; each subscriber gets only their topics; unsubscribe link in every email |
| Optional: score | Topic match + citations + free to read; see the Scoring section below |

### Deviation from the assignment: OpenAlex only

The assignment lists two sources, OpenAlex and arXiv. **This project intentionally uses OpenAlex only.** Reasons:

- OpenAlex gives author institutions with country codes, citation counts and open-access status, which are needed for the Rwandan focus. arXiv has no citation counts and rarely gives affiliations.
- OpenAlex also indexes most arXiv preprints, and the assignment advises getting one source working from start to finish first.

An earlier version also collected arXiv; it was removed to keep the project simple. Preprints are still found through OpenAlex (for example Research Square, medRxiv and Zenodo), but papers that exist only on arXiv and are not yet in OpenAlex can be missed.

### Which papers are collected

For each topic, OpenAlex is asked for papers that match the topic's phrases in the title or abstract **and** have at least one author at an institution in Rwanda (`authorships.institutions.country_code:RW`). Papers on none of the topics, and papers without a Rwandan author, are not kept.

**At least 5 papers per email:** when a run finds fewer than 5 new papers (`MIN_PAPERS_PER_EMAIL`), it searches older papers, 30 days at a time and at most 12 times, until there are 5. See [docs/methodology.md](docs/methodology.md) for details.

## Project structure

The structure follows the [World Bank Data Lab project template](https://github.com/worldbank/template). This project is not affiliated with or endorsed by the World Bank.

```text
paper-radar/
├── main.py                    runs the whole workflow (used by cron)
├── app.py                     Streamlit web interface
├── requirements.txt           packages to install
├── .streamlit/config.toml     colours of the web interface
├── src/paper_radar/
│   ├── config.py              topics and settings
│   ├── openalex.py            downloads papers from OpenAlex (cursor paging)
│   ├── processing.py          cleans papers, matches topics, removes duplicates
│   ├── scoring.py             optional paper score
│   ├── storage.py             CSV file and last run date
│   ├── subscriptions.py       email subscriptions (SQLite)
│   └── email_sender.py        builds and sends the weekly email
├── tests/test_paper_radar.py  tests (no internet or secrets needed)
├── outputs/                   files made by the program
│   ├── papers.csv             all collected papers
│   ├── last_run.txt           date of the last successful run
│   └── subscribers.db         email subscriptions (not committed: contains emails)
├── notebooks/explore-papers.ipynb   exploration of the collected papers
├── docs/                      Jupyter Book documentation and bibliography.bib
├── data/                      input data (unused, kept from the template)
├── .github/                   GitHub Actions: tests and documentation
├── pyproject.toml             package and dependencies
├── .env.example               template for your secrets
├── .pre-commit-config.yaml    code checks before each commit
├── CITATION.cff, LICENSE
└── README.md
```

## API and packages

- **OpenAlex API** (`https://api.openalex.org/works`): free index of research papers. Needs a free API key.
- **requests**: sends the API requests.
- **pandas**: reads and writes the CSV file.
- **python-dotenv**: loads the API key and email settings from `.env`.
- **streamlit**: the web interface.
- **sqlite3** (built into Python): stores the email subscriptions.
- **smtplib** (built into Python): sends the email through Gmail.
- **matplotlib** and **jupyter** (only for the notebook).

## Installation

You need Python 3.9 or newer and git.

```bash
git clone <your-repository-url> paper-radar
cd paper-radar
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`pip install -r requirements.txt` installs the `paper_radar` package and its four dependencies (`pip install -e .` does the same). To also run the notebook, use `pip install -e ".[notebooks]"`.

## Configuration

1. Copy the template: `cp .env.example .env`
2. Fill in `.env`:

| Setting | Value |
|---|---|
| `OPENALEX_API_KEY` | Free key from <https://openalex.org/settings/api> (required) |
| `GMAIL_ADDRESS` | Gmail address that sends the report |
| `GMAIL_APP_PASSWORD` | A 16-letter Gmail **App Password** (<https://myaccount.google.com/apppasswords>), not your normal password. 2-Step Verification must be on. Write it without spaces. |
| `EMAIL_RECIPIENTS` | Who receives the report; separate several addresses with commas |
| `APP_URL` | Address of the web interface, used in the unsubscribe link of subscriber emails (default `http://localhost:8501`) |
| `FIRST_RUN_START_DATE` | Publication date to start from on the first run, for example `2026-11-01` |

`.env` is listed in `.gitignore`, so your secrets never go to GitHub.

To change the topics, edit `TOPICS` in `src/paper_radar/config.py`. Each topic has a list of phrases that are searched in titles and abstracts.

## Running

```bash
source .venv/bin/activate
python main.py
```

Example output (real run, email not configured):

```text
Last successful run: 2026-12-03 - searching papers published since 2026-11-03
Collecting papers from OpenAlex...
  Artificial Intelligence (Rwandan authors): 29 papers
  Artificial Intelligence (worldwide): 100 papers
  Internet of Things (worldwide): 100 papers
  Wireless Sensor Networks (worldwide): 100 papers

Papers found:      594
Unique papers:     594
New papers saved:  565 -> .../outputs/papers.csv
Email:             FAILED, will retry next run: Set GMAIL_ADDRESS, GMAIL_APP_PASSWORD and EMAIL_RECIPIENTS in .env.
Last run date:     2026-12-03
```

Run the tests (no internet or secrets needed):

```bash
python tests/test_paper_radar.py
```

### What happens when something fails

- **OpenAlex fails** (no internet, wrong or missing key): the program stops, saves nothing and does not change `last_run.txt`. The next run searches the same period again. "Too many requests" answers are retried up to 3 times.
- **The CSV cannot be saved**: the program stops without changing `last_run.txt`. The CSV is written to a temporary file first, so it is never left half-written. Old rows are never deleted.
- **The email fails**: papers stay `emailed = no` and are sent with the next successful email.

## CSV output

`outputs/papers.csv` (UTF-8, every cell in quotes) has one row per paper:

| Column | Meaning |
|---|---|
| `title` | Paper title |
| `authors` | First five authors, separated by `;` |
| `institutions` | One entry per author, separated by `;`; several institutions of one author separated by a vertical bar |
| `countries` | Country codes of those institutions, in the same layout |
| `publication_date` | When the paper was published |
| `venue` | Journal, conference or repository |
| `doi`, `openalex_id` | Identifiers |
| `url` | Link to the paper |
| `is_free`, `pdf_url` | Free to read (`yes`/`no`) and the free PDF link, if any |
| `citation_count` | Citations in OpenAlex |
| `topics` | Matched topics, separated by `;` |
| `rwandan_author` | `yes` if at least one author is at a Rwandan institution |
| `score` | Optional score (see below) |
| `collected_date` | When Paper Radar found the paper (not the publication date) |
| `emailed` | Whether the paper was sent by email |

Open it in LibreOffice Calc or Excel (separator: comma, string delimiter: `"`), or with pandas:

```python
import pandas as pd

papers = pd.read_csv("outputs/papers.csv", encoding="utf-8-sig")
```

The notebook `notebooks/explore-papers.ipynb` explores the data with charts.

## Web interface

Start it with:

```bash
streamlit run app.py
```

It opens at <http://localhost:8501>. One page shows:

1. **Header**: what Paper Radar collects and the date of the last update.
2. **Statistics**: total papers, Rwanda-affiliated papers and open-access papers, counted from `outputs/papers.csv`.
3. **Filters**: a search box (title, author, institution or venue), topics, and "only papers with an author at a Rwandan institution".
4. **Research papers**: title (linked), authors with their institutions, publication date, venue, citations, topics, open-access badge, and links to the paper and free PDF.
5. **Rwanda research**: papers with a Rwandan author have a blue edge and a *Rwanda* badge. Each author affiliated with a Rwandan institution is shown in blue with 🇷🇼, using the country codes OpenAlex gives for that author's institutions. When the Rwandan author is not among the five stored authors (OpenAlex found them through its Rwanda filter), the card says "+ a Rwandan co-author not listed here".
6. **Weekly email**: email address, topics, a Rwanda-only checkbox and a Subscribe button. An email address can only subscribe once. The *Unsubscribe* section removes an address.

The page only reads the CSV and saves subscriptions. It never downloads papers and never sends email; that stays the job of `main.py` and cron. Currently every collected paper has a Rwandan author (see "Which papers are collected"), so the Rwanda filter and checkbox change nothing yet; they will matter if papers without a Rwandan author are ever collected.

### Subscriptions and the weekly email

Subscriptions are stored in `outputs/subscribers.db` (SQLite: email, topics, Rwanda-only, a secret unsubscribe code and the date). When cron runs `main.py`:

- `EMAIL_RECIPIENTS` from `.env` still receive the full report, as before (it can be left empty if there are subscribers).
- Each subscriber receives only the new papers on their topics (and, if they asked, only papers with a Rwandan author). Nobody is emailed when no new paper matches.
- Every subscriber email ends with an **Unsubscribe** link (`APP_URL/?unsubscribe=<secret code>`). Opening it on the web page removes the subscriber. The link only works while the web interface is running at `APP_URL`; otherwise, remove the address in the *Unsubscribe* section.
- Papers are marked as emailed when at least one email was sent. If every email fails (for example a wrong Gmail password), they are tried again next run.

## Scoring (optional enhancement)

Each paper gets a simple score; a higher score means "read this first".

| Part | Points |
|---|---|
| Each matched topic | +2 |
| A phrase of that topic appears in the title | +1 per topic |
| Citations: 1–4 / 5–19 / 20 or more | +1 / +2 / +3 |
| Free to read | +2 |
| Free PDF link available | +1 |

Example: a free paper with a PDF link, matching AI and IoT (both in the title) with 7 citations scores 2+2+1+1+2+2+1 = 11. In the email, papers are sorted free first, then by score, then newest first.

## Weekly execution with cron

1. Open your crontab: `crontab -e`
2. Add this line to run every **Monday at 07:00** (change the folder to yours):

```text
0 7 * * 1 cd /home/yvonne/Desktop/paper-radar && .venv/bin/python main.py >> cron.log 2>&1
```

The five fields mean: minute 0, hour 7, any day of the month, any month, day of the week 1 (Monday). The output of each run is added to `cron.log`.

3. Check it with `crontab -l`.

Cron was chosen because it is built into Linux and needs no extra service. The computer must be on at 07:00 on Monday; if a run is missed, the next run still collects the missed papers because it starts from the last *successful* run date.

## Documentation

The Jupyter Book (this README, the methodology and the notebook) can be built with:

```bash
pip install -e ".[docs]"
jupyter-book build . --config docs/_config.yml --toc docs/_toc.yml
```

The GitHub Actions workflow `.github/workflows/gh-pages.yml` publishes it to GitHub Pages; `.github/workflows/tests.yml` runs the code checks and tests on every push.

## Limitations

- **OpenAlex only**: no arXiv (see the deviation above).
- **Only papers with a Rwandan author are kept**: papers on the topics by authors elsewhere are not collected.
- **Topic matching is phrase matching** in titles and abstracts; it does not understand meaning.
- **Late papers**: a paper added to OpenAlex more than 30 days after its publication date can be missed (`LOOKBACK_DAYS`).
- **Missing data**: some OpenAlex records have no authors, venue or DOI; these cells stay empty.
- **Citations** of new papers are almost always 0, so the score mostly reflects topic match and open access.
- **Institution countries** are only stored for the first five authors.
- The co-author network (optional in the assignment) is not implemented.

## Licence and citation

MIT License (see `LICENSE`). To cite this project, use `CITATION.cff`. The folder structure and configuration files are adapted from the [World Bank Data Lab project template](https://github.com/worldbank/template) (MIT License, Copyright 2026 World Bank); this project is not affiliated with or endorsed by the World Bank.
