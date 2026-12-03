import csv
import os
from datetime import date

import pandas as pd

from paper_radar import config, processing, scoring

CSV_COLUMNS = [
    "title", "authors", "institutions", "countries", "publication_date", "venue",
    "doi", "openalex_id", "url", "is_free", "pdf_url", "citation_count", "topics",
    "rwandan_author", "score", "collected_date", "emailed",
]  # fmt: skip


def read_last_run_date():
    # Returns None on the first run
    if not os.path.exists(config.LAST_RUN_FILE):
        return None
    with open(config.LAST_RUN_FILE, encoding="utf-8") as file:
        saved_date = file.read().strip()
    if not saved_date:
        return None
    date.fromisoformat(saved_date)  # raises ValueError if the date is not like 2026-12-03
    return saved_date


def save_last_run_date(run_date):
    os.makedirs(os.path.dirname(config.LAST_RUN_FILE), exist_ok=True)
    with open(config.LAST_RUN_FILE, "w", encoding="utf-8") as file:
        file.write(run_date)


def load_papers():
    if not os.path.exists(config.CSV_FILE):
        return pd.DataFrame(columns=CSV_COLUMNS)
    # Read every cell as text and keep empty cells as ""
    table = pd.read_csv(config.CSV_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    for column in CSV_COLUMNS:
        if column not in table.columns:
            table[column] = ""  # a CSV from an older version may miss a column
    return table[CSV_COLUMNS]


def write_papers(table):
    os.makedirs(os.path.dirname(config.CSV_FILE), exist_ok=True)
    # Write a temporary file first so a crash never leaves a half-written CSV.
    # Every cell is quoted so spreadsheets never split a cell into several columns.
    temporary_file = config.CSV_FILE + ".tmp"
    table.to_csv(temporary_file, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)
    os.replace(temporary_file, config.CSV_FILE)


def save_new_papers(papers, collected_date):
    rows = load_papers().to_dict("records")

    position_by_key = {}
    for position, row in enumerate(rows):
        for key in processing.paper_keys(row):
            position_by_key[key] = position

    new_count = 0
    for paper in papers:
        position = processing.find_match(paper, position_by_key)
        if position is None:
            row = dict(paper)
            row["collected_date"] = collected_date
            row["emailed"] = "no"
            rows.append(row)
            position = len(rows) - 1
            new_count += 1
        else:
            processing.merge_papers(rows[position], paper)  # already saved: improve it

        for key in processing.paper_keys(rows[position]):
            position_by_key[key] = position

    for row in rows:
        row["score"] = scoring.score_paper(row)

    write_papers(pd.DataFrame(rows, columns=CSV_COLUMNS))
    return new_count


def get_unsent_papers():
    table = load_papers()
    unsent = table[table["emailed"] != "yes"]
    return unsent.to_dict("records")


def mark_all_as_emailed():
    table = load_papers()
    table["emailed"] = "yes"
    write_papers(table)
