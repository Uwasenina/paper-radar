# Methodology

This page explains how Paper Radar collects, cleans, scores and reports papers, and why.

## Data source

Paper Radar uses the OpenAlex API {cite}`openalexdocs`. OpenAlex is a free and open index of scholarly works, authors, institutions and sources {cite}`priem2022openalex`. Each author is linked to institutions with a country code, so Rwandan affiliations can be found reliably. Since February 2026, OpenAlex needs a free API key, and paging past the first page of results (cursor paging) only works with a key.

The project layout follows the World Bank Data Lab project template {cite}`worldbanktemplate`. This is a student project; it is not affiliated with or endorsed by the World Bank.

## Two collection streams

The assignment asks for papers on at least three chosen topics *plus* papers with at least one author at a Rwandan institution. A real one-week test (26 November to 3 December 2026) returned:

| Search | Papers in one week |
|---|---|
| Artificial Intelligence, worldwide | 11,437 |
| Internet of Things, worldwide | 1,031 |
| Wireless Sensor Networks, worldwide | 118 |
| At least one Rwandan author, any topic | 72 |

A reading list of 12,000 papers a week is not usable, so the program keeps only papers that are on one of the topics **and** have at least one author at an institution whose country code is `RW`. For each topic, OpenAlex is searched with the topic's phrases in the title or abstract and the Rwanda filter together.

If a run finds fewer than 5 new papers (`MIN_PAPERS_PER_EMAIL`), older papers are searched, 30 days at a time and at most 12 times, so every email has at least 5 papers.

The searches use the publication date range from the last successful run (minus 30 days, to catch papers that OpenAlex adds late) to today, and cursor paging with 100 results per page.

## Cleaning and topic matching

- Text is stripped of extra spaces and line breaks; DOIs are lower-cased without the `https://doi.org/` prefix.
- Abstracts are rebuilt from OpenAlex's inverted index (each word with its positions). They are used only for topic matching and are not saved.
- A paper matches a topic when one of the topic's phrases appears as whole words in its title or abstract (`iot` does not match `patriot`). Papers found by a topic search always keep that topic.
- `rwandan_author` is `yes` when any author (not only the first five) has a Rwandan institution. OpenAlex lists at most 100 authors per paper in search results, so papers found by the Rwandan search are always marked `yes`.

## Duplicates

A paper is identified by its DOI and its OpenAlex ID. When two records share an identifier, within one run or across runs, they are merged:

- topics are combined;
- empty fields are filled from the other copy;
- the newest citation count is kept;
- `is_free` and `rwandan_author` become `yes` if either copy says `yes`.

## Scoring (optional enhancement)

The assignment suggests an optional score based on topic match, citations and free availability. The score is a sum of simple points:

| Part | Points |
|---|---|
| Each matched topic | +2 |
| A phrase of that topic is in the title | +1 per topic |
| Citations: 1–4 / 5–19 / 20 or more | +1 / +2 / +3 |
| Free to read | +2 |
| Free PDF link available | +1 |

In the email, papers are listed free-to-read first (as required), then by score, then newest first. On 3 December 2026, 588 of 599 papers had no citations yet, so for new papers the score mostly reflects topic match and open access.

## Software

Python with requests {cite}`requests` for the API, pandas {cite}`mckinney2010pandas` for the CSV file, python-dotenv for secrets and matplotlib {cite}`hunter2007matplotlib` for the charts in the notebook. Email uses Python's built-in `smtplib` with Gmail and an App Password.

## References

```{bibliography}
```
