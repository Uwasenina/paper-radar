"""Simple tests for Paper Radar. Run with: python tests/test_paper_radar.py

The records below are small hand-made examples shaped like OpenAlex answers.
They are test inputs, not real papers. No internet or secrets are needed.
"""

import os
import smtplib
import sys
import tempfile
import traceback
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import main  # noqa: E402
from paper_radar import (  # noqa: E402
    config,
    email_sender,
    openalex,
    processing,
    scoring,
    storage,
    subscriptions,
)

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_work(work_id, title, country="RW", doi=None, search_topic="", citations=3, is_oa=True):
    authorships = []
    for number in range(1, 7):
        authorships.append(
            {
                "author": {"display_name": "Author " + str(number)},
                "institutions": [
                    {"display_name": "University A", "country_code": "US"},
                    {"display_name": "University B", "country_code": "US"},
                ],
            }
        )
    # The 6th author (outside the first five) is the only one in `country`
    authorships[5]["institutions"] = [{"display_name": "University of Rwanda", "country_code": country}]
    return {
        "id": "https://openalex.org/" + work_id,
        "doi": doi,
        "title": title,
        "publication_date": "2026-11-20",
        "authorships": authorships,
        "primary_location": {"source": {"display_name": "Example Journal"}},
        "open_access": {"is_oa": is_oa},
        "best_oa_location": {"pdf_url": "https://example.org/paper.pdf"} if is_oa else None,
        "cited_by_count": citations,
        "abstract_inverted_index": {"We": [0], "study": [1], "sensor": [2], "networks": [3]},
        "search_topic": search_topic,
    }


def use_temporary_files():
    folder = tempfile.mkdtemp()
    config.CSV_FILE = os.path.join(folder, "outputs", "papers.csv")
    config.LAST_RUN_FILE = os.path.join(folder, "outputs", "last_run.txt")
    config.SUBSCRIBERS_DB = os.path.join(folder, "outputs", "subscribers.db")


def fake_response(status_code, answer):
    return SimpleNamespace(status_code=status_code, text=str(answer), json=lambda: answer)


def test_reconstruct_abstract():
    assert processing.reconstruct_abstract({"world": [1], "Hello": [0], "again": [3], "hello": [2]}) == (
        "Hello world hello again"
    )
    assert processing.reconstruct_abstract(None) == ""


def test_standardise_work():
    work = make_work("W1", "  Deep   learning for\n IoT ", doi="https://doi.org/10.1/ABC")
    paper = processing.standardise_work(work)
    assert paper["title"] == "Deep learning for IoT"
    assert paper["doi"] == "10.1/abc"
    assert paper["url"] == "https://doi.org/10.1/abc"
    assert paper["openalex_id"] == "W1"
    assert paper["authors"].count(";") == 4  # first five authors only
    assert paper["countries"].split("; ")[0] == "US"  # each country listed once per author
    assert paper["rwandan_author"] == "yes"  # found even as 6th author
    assert paper["venue"] == "Example Journal"
    assert paper["is_free"] == "yes" and paper["pdf_url"].endswith(".pdf")
    assert paper["citation_count"] == "3"
    # Topics come from the title and the rebuilt abstract ("sensor networks")
    assert paper["topics"] == "Artificial Intelligence; Internet of Things; Wireless Sensor Networks"


def test_missing_fields():
    paper = processing.standardise_work({"title": "Only a title"})
    assert paper["authors"] == "" and paper["doi"] == "" and paper["pdf_url"] == ""
    assert paper["citation_count"] == ""  # never invented
    assert paper["rwandan_author"] == "no"
    # Papers with over 100 authors: the Rwanda search result is trusted
    many_authors = make_work("W0", "Global burden study", country="US")
    assert processing.standardise_work(many_authors)["rwandan_author"] == "no"
    many_authors["found_by_rwanda_search"] = True
    assert processing.standardise_work(many_authors)["rwandan_author"] == "yes"


def test_topic_matching():
    assert processing.match_topics("A patriot's history") == []  # "iot" inside a word
    assert processing.match_topics("Neural networks and machine learning") == ["Artificial Intelligence"]
    work = make_work("W2", "Maternal health in Rwanda")
    work["abstract_inverted_index"] = {"Hospital": [0], "records": [1]}
    assert processing.standardise_work(work)["topics"] == ""


def test_only_rwandan_papers_on_topics():
    no_topic = make_work("W10", "Maternal health in Rwanda")
    no_topic["abstract_inverted_index"] = {"Hospital": [0], "records": [1]}
    not_rwandan = make_work("W11", "Deep learning for crops", country="KE")
    wanted = make_work("W12", "Deep learning for crops")
    papers = processing.process_works([no_topic, not_rwandan, wanted])
    assert [paper["openalex_id"] for paper in papers] == ["W12"]


def test_remove_duplicates():
    rwandan_copy = make_work("W3", "Maternal health in Rwanda", doi="10.5/x")
    rwandan_copy["abstract_inverted_index"] = None
    topic_copy = make_work("W3", "Maternal health in Rwanda", doi="10.5/x", search_topic="Internet of Things")
    other = make_work("W4", "Another paper", search_topic="Internet of Things")
    papers = processing.process_works([rwandan_copy, topic_copy, other])
    assert papers[0]["topics"] == "Internet of Things; Wireless Sensor Networks"
    assert len(papers) == 2 and papers[1]["openalex_id"] == "W4"


def test_scoring():
    paper = {
        "title": "Deep learning on IoT devices",
        "topics": "Artificial Intelligence; Internet of Things",
        "citation_count": "7",
        "is_free": "yes",
        "pdf_url": "https://example.org/a.pdf",
    }
    # topics 2+2, both in the title +1+1, citations 5-19 = 2, free 2 + pdf 1
    assert scoring.score_paper(paper) == 11
    paper = {
        "title": "x",
        "topics": "",
        "citation_count": "",
        "is_free": "no",
        "pdf_url": "",
    }
    assert scoring.score_paper(paper) == 0


def test_csv_and_dates():
    use_temporary_files()
    assert storage.read_last_run_date() is None
    first = processing.process_works([make_work("W5", "First paper", citations=0)])
    assert storage.save_new_papers(first, "2026-12-01") == 1
    storage.mark_all_as_emailed()

    # Next week: same paper with more citations, plus a new paper
    again = processing.process_works(
        [make_work("W5", "First paper", citations=25, search_topic="Internet of Things"),
         make_work("W6", "Second paper")]
    )  # fmt: skip
    assert storage.save_new_papers(again, "2026-12-08") == 1

    rows = storage.load_papers().to_dict("records")
    assert len(rows) == 2
    assert rows[0]["collected_date"] == "2026-12-01" and rows[0]["emailed"] == "yes"
    assert rows[0]["citation_count"] == "25"  # updated
    assert "Internet of Things" in rows[0]["topics"]
    assert len(storage.get_unsent_papers()) == 1
    storage.save_last_run_date("2026-12-08")
    assert storage.read_last_run_date() == "2026-12-08"


def test_cursor_pagination():
    pages = {
        "*": fake_response(200, {"results": [{"id": "W1"}, {"id": "W2"}], "meta": {"next_cursor": "c2"}}),
        "c2": fake_response(200, {"results": [{"id": "W3"}], "meta": {"next_cursor": None}}),
    }
    asked = []

    def stand_in_get(url, params, headers, timeout):
        asked.append(params["cursor"])
        return pages[params["cursor"]]

    original_get, original_wait = openalex.requests.get, config.SECONDS_BETWEEN_PAGES
    openalex.requests.get, config.SECONDS_BETWEEN_PAGES = stand_in_get, 0
    try:
        works = openalex.fetch_works("some filter", max_works=10)
        capped = openalex.fetch_works("some filter", max_works=2)
    finally:
        openalex.requests.get, config.SECONDS_BETWEEN_PAGES = original_get, original_wait
    assert [work["id"] for work in works] == ["W1", "W2", "W3"]
    assert asked == ["*", "c2", "*"]  # the capped search stopped after page 1
    assert len(capped) == 2


def test_api_errors():
    answers = [fake_response(429, "slow down"), fake_response(200, {"results": []})]
    original_get, original_sleep = openalex.requests.get, openalex.time.sleep
    openalex.time.sleep = lambda seconds: None
    try:
        openalex.requests.get = lambda url, params, headers, timeout: answers.pop(0)
        assert openalex.get_page({}) == {"results": []}  # retried after 429

        openalex.requests.get = lambda url, params, headers, timeout: fake_response(401, "Invalid key")
        try:
            openalex.get_page({})
            raise AssertionError("401 must raise")
        except RuntimeError as error:
            assert "API key" in str(error)
    finally:
        openalex.requests.get, openalex.time.sleep = original_get, original_sleep

    original_key = config.OPENALEX_API_KEY
    config.OPENALEX_API_KEY = ""
    try:
        openalex.fetch_papers("2026-11-01", "2026-12-01")
        raise AssertionError("missing key must raise")
    except RuntimeError as error:
        assert "OPENALEX_API_KEY" in str(error)
    finally:
        config.OPENALEX_API_KEY = original_key


def test_email_order():
    rows = [
        {"title": "Closed", "is_free": "no", "score": "9", "topics": "Internet of Things"},
        {"title": "Free low", "is_free": "yes", "score": "2", "topics": "Internet of Things"},
        {"title": "Free high", "is_free": "yes", "score": "5", "topics": "Internet of Things; Other"},
    ]
    for row in rows:
        row.update({"publication_date": "2026-11-20", "authors": "A", "venue": "", "citation_count": "",
                    "url": "https://example.org", "pdf_url": "", "rwandan_author": "no"})  # fmt: skip
    groups = email_sender.group_by_topic(rows)
    assert [paper["title"] for paper in groups["Internet of Things"]] == ["Free high", "Free low", "Closed"]
    assert email_sender.topic_order(groups) == ["Internet of Things", "Other"]
    assert "<b>Free high</b>" in email_sender.build_email_html(rows)


def run_main_with_stand_ins(works, sent_emails):
    original_fetch, original_smtp = openalex.fetch_papers, smtplib.SMTP_SSL

    class StandInServer:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def login(self, user, password):
            pass

        def send_message(self, message):
            sent_emails.append(message)
            return {}

    openalex.fetch_papers = lambda start_date, end_date: works
    smtplib.SMTP_SSL = StandInServer
    try:
        main.main()
    finally:
        openalex.fetch_papers, smtplib.SMTP_SSL = original_fetch, original_smtp


def test_main_workflow():
    use_temporary_files()
    config.GMAIL_ADDRESS, config.GMAIL_APP_PASSWORD, config.EMAIL_RECIPIENTS = "a@b.c", "x", "a@b.c"
    sent = []
    run_main_with_stand_ins([make_work("W7", "A paper")], sent)
    assert len(sent) == 1 and storage.read_last_run_date() is not None
    run_main_with_stand_ins([make_work("W7", "A paper")], sent)
    assert len(sent) == 1  # nothing new: no empty email

    # Email failure: the paper stays unsent and nothing is lost
    config.GMAIL_APP_PASSWORD = ""
    run_main_with_stand_ins([make_work("W8", "Another paper")], sent)
    assert len(storage.get_unsent_papers()) == 1 and len(storage.load_papers()) == 2


def test_at_least_five_papers():
    use_temporary_files()
    config.GMAIL_ADDRESS, config.GMAIL_APP_PASSWORD, config.EMAIL_RECIPIENTS = "a@b.c", "x", "a@b.c"
    windows = []

    def stand_in_fetch(start_date, end_date):
        # 2 papers in the normal window, then 2 more in each older window
        number = len(windows)
        windows.append((start_date, end_date))
        return [make_work("W" + str(100 + 2 * number + extra), "Paper " + str(number)) for extra in range(2)]

    original_fetch, original_send = openalex.fetch_papers, email_sender.send_report
    sent = []
    openalex.fetch_papers = stand_in_fetch
    email_sender.send_report = lambda papers, report_date: sent.append(len(papers))
    try:
        main.main()
    finally:
        openalex.fetch_papers, email_sender.send_report = original_fetch, original_send
    assert len(windows) == 3 and sent == [6]  # searched twice further back, then sent 6
    assert windows[1][1] < windows[0][0]  # older window ends before the first one starts


def test_api_failure_keeps_data():
    use_temporary_files()
    storage.save_new_papers(processing.process_works([make_work("W9", "Saved paper")]), "2026-12-01")
    storage.save_last_run_date("2026-12-01")

    def failing_fetch(start_date, end_date):
        raise RuntimeError("Could not reach OpenAlex.")

    original_fetch = openalex.fetch_papers
    openalex.fetch_papers = failing_fetch
    try:
        main.main()
        raise AssertionError("main must stop")
    except SystemExit as stop:
        assert stop.code == 1
    finally:
        openalex.fetch_papers = original_fetch
    assert len(storage.load_papers()) == 1 and storage.read_last_run_date() == "2026-12-01"


def test_subscriptions():
    use_temporary_files()
    saved, message = subscriptions.add_subscriber(" Ana@Example.com ", ["Internet of Things"], True)
    assert saved, message
    saved, message = subscriptions.add_subscriber("ana@example.com", ["Artificial Intelligence"], False)
    assert not saved and "already subscribed" in message  # no duplicate emails
    assert not subscriptions.add_subscriber("not-an-email", ["Internet of Things"], True)[0]
    assert not subscriptions.add_subscriber("bob@example.com", [], True)[0]  # a topic is needed
    assert [row["email"] for row in subscriptions.get_subscribers()] == ["ana@example.com"]

    papers = [
        {"title": "IoT", "topics": "Internet of Things", "rwandan_author": "yes"},
        {"title": "IoT abroad", "topics": "Internet of Things", "rwandan_author": "no"},
        {"title": "AI", "topics": "Artificial Intelligence", "rwandan_author": "yes"},
    ]
    subscriber = subscriptions.get_subscribers()[0]
    assert [paper["title"] for paper in subscriptions.matching_papers(papers, subscriber)] == ["IoT"]
    subscriber["rwanda_only"] = 0
    assert len(subscriptions.matching_papers(papers, subscriber)) == 2

    # Unsubscribe with the secret link code, then with the email address
    assert subscriptions.unsubscribe_link(subscriber).endswith("?unsubscribe=" + subscriber["token"])
    assert subscriptions.unsubscribe_by_token(subscriber["token"])
    assert not subscriptions.unsubscribe_by_token(subscriber["token"])  # already used
    assert subscriptions.add_subscriber("ana@example.com", ["Internet of Things"], True)[0]
    assert subscriptions.unsubscribe_by_email("ANA@example.com")
    assert subscriptions.get_subscribers() == []


def test_subscriber_emails():
    use_temporary_files()
    config.GMAIL_ADDRESS, config.GMAIL_APP_PASSWORD, config.EMAIL_RECIPIENTS = "a@b.c", "x", ""
    subscriptions.add_subscriber("iot@example.com", ["Internet of Things"], True)
    subscriptions.add_subscriber("ai@example.com", ["Artificial Intelligence"], True)
    iot_paper = make_work("W20", "Smart farming with IoT", search_topic="Internet of Things")
    iot_paper["abstract_inverted_index"] = None
    sent = []
    run_main_with_stand_ins([iot_paper], sent)
    # Only the IoT subscriber gets an email, with their own unsubscribe link
    assert [message["To"] for message in sent] == ["iot@example.com"]
    assert "?unsubscribe=" in message_html(sent[0]) and "?unsubscribe=" in sent[0]["List-Unsubscribe"]
    assert storage.get_unsent_papers() == []


def message_html(message):
    return message.get_body(preferencelist=("html",)).get_content()


def test_app():
    from streamlit.testing.v1 import AppTest

    use_temporary_files()
    papers = processing.process_works(
        [make_work("W30", "Deep learning for crops"), make_work("W31", "Sensor networks", is_oa=False)]
    )
    storage.save_new_papers(papers, "2026-12-01")
    config.GMAIL_APP_PASSWORD = "x"
    sent = []
    original_smtp = smtplib.SMTP_SSL
    smtplib.SMTP_SSL = lambda *args, **kwargs: sent.append("email")  # the page must never send emails
    try:
        app = AppTest.from_file(os.path.join(PROJECT_FOLDER, "app.py")).run()
        assert not app.exception
        assert [metric.value for metric in app.metric] == ["2", "2", "1"]
        assert "Showing 2 of 2 papers" in app.caption[1].value

        app.text_input[0].input("crops").run()
        assert "Showing 1 of 2 papers" in app.caption[1].value

        app.text_input[1].input("new@example.com")  # form fields are sent when Subscribe is clicked
        app.button[0].click().run()
        assert "is subscribed" in app.success[0].value
        app.text_input[1].input("new@example.com")  # form fields are sent when Subscribe is clicked
        app.button[0].click().run()
        assert "already subscribed" in app.error[0].value
    finally:
        smtplib.SMTP_SSL = original_smtp
    assert len(subscriptions.get_subscribers()) == 1 and sent == []

    # Opening the unsubscribe link from the email removes the subscriber
    token = subscriptions.get_subscribers()[0]["token"]
    app = AppTest.from_file(os.path.join(PROJECT_FOLDER, "app.py"))
    app.query_params["unsubscribe"] = token
    app.run()
    assert "unsubscribed" in app.info[0].value and subscriptions.get_subscribers() == []


if __name__ == "__main__":
    tests = [value for name, value in list(globals().items()) if name.startswith("test_")]
    failed = 0
    for test in tests:
        try:
            test()
            print("PASS", test.__name__)
        except Exception:
            failed += 1
            print("FAIL", test.__name__)
            traceback.print_exc()
    print()
    print(len(tests) - failed, "of", len(tests), "tests passed")
    if failed:
        sys.exit(1)
