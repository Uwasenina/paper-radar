import sys
from datetime import date, timedelta

from paper_radar import config, email_sender, openalex, processing, storage


def get_start_date():
    try:
        last_run = storage.read_last_run_date()
    except ValueError:
        print("ERROR:", config.LAST_RUN_FILE, "must contain a date like 2026-12-03.")
        sys.exit(1)

    if last_run is None:
        print("First run: searching papers published since", config.FIRST_RUN_START_DATE)
        return config.FIRST_RUN_START_DATE

    start_date = date.fromisoformat(last_run) - timedelta(days=config.LOOKBACK_DAYS)
    print("Last successful run:", last_run, "- searching papers published since", start_date)
    return start_date.isoformat()


def send_unsent_papers(today):
    papers = storage.get_unsent_papers()
    if not papers:
        return "no new papers, nothing sent"
    try:
        email_sender.send_report(papers, today)
    except RuntimeError as error:
        return "FAILED, will retry next run: " + str(error)
    storage.mark_all_as_emailed()
    return "sent " + str(len(papers)) + " papers"


def main():
    today = date.today().isoformat()
    start_date = get_start_date()

    print("Collecting papers from OpenAlex...")
    try:
        works = openalex.fetch_papers(start_date, today)
    except RuntimeError as error:
        print("ERROR:", error)
        print("Nothing was saved and the last run date was not changed.")
        sys.exit(1)

    papers = processing.process_works(works)
    try:
        new_count = storage.save_new_papers(papers, today)
    except (OSError, ValueError) as error:
        print("ERROR: could not save the CSV file:", error)
        print("The last run date was not changed, so the next run will try again.")
        sys.exit(1)

    email_status = send_unsent_papers(today)

    storage.save_last_run_date(today)

    print()
    print("Papers found:     ", len(works))
    print("Unique papers:    ", len(papers))
    print("New papers saved: ", new_count, "->", config.CSV_FILE)
    print("Email:            ", email_status)
    print("Last run date:    ", today)


if __name__ == "__main__":
    main()
