import time

import requests

from paper_radar import config

# Only download the fields we need
FIELDS = (
    "id,doi,title,publication_date,authorships,primary_location,open_access,"
    "best_oa_location,cited_by_count,abstract_inverted_index"
)


def date_filter(start_date, end_date):
    return "from_publication_date:" + start_date + ",to_publication_date:" + end_date


def topic_filter(phrases):
    # "a"|"b" means phrase a OR phrase b in the title or abstract
    quoted_phrases = []
    for phrase in phrases:
        quoted_phrases.append('"' + phrase + '"')
    return "title_and_abstract.search:" + "|".join(quoted_phrases)


def rwanda_filter():
    return "authorships.institutions.country_code:" + config.RWANDA_COUNTRY_CODE


def get_page(params):
    headers = {"User-Agent": config.USER_AGENT}

    for attempt in range(1, config.MAX_RETRIES + 1):
        try:
            response = requests.get(config.OPENALEX_URL, params=params, headers=headers, timeout=60)
        except requests.exceptions.RequestException:
            raise RuntimeError("Could not reach OpenAlex. Check your internet connection.")

        if response.status_code == 200:
            return response.json()

        if response.status_code == 429:
            wait_seconds = 5 * attempt
            print("  OpenAlex says too many requests, waiting", wait_seconds, "seconds...")
            time.sleep(wait_seconds)
            continue

        if response.status_code in (401, 403):
            raise RuntimeError(
                "OpenAlex refused the API key. Check OPENALEX_API_KEY in .env. " + response.text[:200]
            )

        raise RuntimeError("OpenAlex error " + str(response.status_code) + ": " + response.text[:200])

    raise RuntimeError("OpenAlex is still limiting requests (daily budget may be used up). Try again later.")


def fetch_works(filter_text, max_works):
    works = []
    cursor = "*"  # "*" means first page

    while cursor and len(works) < max_works:
        params = {
            "filter": filter_text,
            "select": FIELDS,
            "per_page": config.PAGE_SIZE,
            "cursor": cursor,
            "api_key": config.OPENALEX_API_KEY,
        }
        data = get_page(params)
        results = data.get("results", [])
        works.extend(results)

        # OpenAlex gives the cursor of the next page; it is empty after the last page
        cursor = data.get("meta", {}).get("next_cursor")
        if not results:
            break
        if cursor and len(works) < max_works:
            time.sleep(config.SECONDS_BETWEEN_PAGES)

    return works[:max_works]


def fetch_papers(start_date, end_date):
    if not config.OPENALEX_API_KEY:
        raise RuntimeError("OPENALEX_API_KEY is missing in .env (needed for cursor pagination).")

    all_works = []

    # Stream 1: every paper with at least one author at a Rwandan institution
    works = fetch_works(
        rwanda_filter() + "," + date_filter(start_date, end_date), max_works=config.MAX_RWANDAN_PAPERS
    )
    for work in works:
        work["search_topic"] = ""
        work["found_by_rwanda_search"] = True
    print("  Rwandan authors (any topic):", len(works), "papers")
    all_works.extend(works)

    # Stream 2: the best-matching papers worldwide for each topic
    for topic_name, phrases in config.TOPICS.items():
        filter_text = topic_filter(phrases) + "," + date_filter(start_date, end_date)
        works = fetch_works(filter_text, max_works=config.MAX_PAPERS_PER_TOPIC)
        for work in works:
            work["search_topic"] = topic_name
        print("  " + topic_name + " (worldwide):", len(works), "papers")
        all_works.extend(works)

    return all_works
