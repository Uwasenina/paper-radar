import sys
from datetime import date, timedelta

from paper_radar import config, email_sender, openalex, processing, storage, subscriptions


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


def collect(start_date, end_date, today):
    try:
        works = openalex.fetch_papers(start_date, end_date)
    except RuntimeError as error:
        print("ERROR:", error)
        print("The last run date was not changed, so the next run will try again.")
        sys.exit(1)

    papers = processing.process_works(works)
    try:
        new_count = storage.save_new_papers(papers, today)
    except (OSError, ValueError) as error:
        print("ERROR: could not save the CSV file:", error)
        print("The last run date was not changed, so the next run will try again.")
        sys.exit(1)
    print("  Unique Rwandan papers on the topics:", len(papers), "(" + str(new_count) + " new)")
    return new_count


def send_unsent_papers(today):
    papers = storage.get_unsent_papers()
    if not papers:
        return "no new papers, nothing sent"

    subscribers = subscriptions.get_subscribers()
    sent_count = 0
    errors = []

    # 1. The full report to EMAIL_RECIPIENTS in .env (as before)
    if config.EMAIL_RECIPIENTS or not subscribers:
        try:
            email_sender.send_report(papers, today)
            sent_count += 1
        except RuntimeError as error:
            errors.append(str(error))

    # 2. Each subscriber gets only the papers on their topics (and Rwanda preference)
    for subscriber in subscribers:
        matches = subscriptions.matching_papers(papers, subscriber)
        if not matches:
            continue
        link = subscriptions.unsubscribe_link(subscriber)
        try:
            email_sender.send_report(matches, today, subscriber["email"], link)
            sent_count += 1
        except RuntimeError as error:
            errors.append(subscriber["email"] + ": " + str(error))

    # Papers stay unsent (and are tried again next run) only when no email went out
    if sent_count == 0:
        if errors:
            return "FAILED, will retry next run: " + "; ".join(errors)
        return "no subscriber wants these papers, nothing sent"
    storage.mark_all_as_emailed()
    status = "sent " + str(len(papers)) + " papers in " + str(sent_count) + " email(s)"
    if errors:
        status += "; some emails failed: " + "; ".join(errors)
    return status


def main():
    today = date.today().isoformat()
    start_date = get_start_date()

    print("Collecting papers from OpenAlex...")
    new_count = collect(start_date, today, today)

    # Too few new papers for the email: search older papers, 30 days at a time
    steps = 0
    while (
        len(storage.get_unsent_papers()) < config.MIN_PAPERS_PER_EMAIL and steps < config.EXTRA_SEARCH_STEPS
    ):
        end_date = date.fromisoformat(start_date) - timedelta(days=1)
        start_date = (end_date - timedelta(days=config.EXTRA_SEARCH_DAYS - 1)).isoformat()
        print("Fewer than", config.MIN_PAPERS_PER_EMAIL, "new papers; searching", start_date, "to", end_date)
        new_count += collect(start_date, end_date.isoformat(), today)
        steps += 1

    email_status = send_unsent_papers(today)

    storage.save_last_run_date(today)

    print()
    print("New papers saved: ", new_count, "->", config.CSV_FILE)
    print("Email:            ", email_status)
    print("Last run date:    ", today)


if __name__ == "__main__":
    main()
