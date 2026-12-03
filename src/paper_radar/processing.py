import re

from paper_radar import config

MAX_AUTHORS = 5


def clean_text(text):
    # Remove extra spaces and line breaks; missing text becomes ""
    if not text:
        return ""
    return " ".join(str(text).split())


def clean_doi(doi):
    # "https://doi.org/10.1/ABC" -> "10.1/abc"
    return clean_text(doi).lower().replace("https://doi.org/", "")


def reconstruct_abstract(inverted_index):
    # OpenAlex stores {word: [positions]}; put each word back at its positions
    if not inverted_index:
        return ""
    words_by_position = {}
    for word, positions in inverted_index.items():
        for position in positions:
            words_by_position[position] = word
    return " ".join(words_by_position[position] for position in sorted(words_by_position))


def phrase_in_text(phrase, text):
    # Whole words only ("iot" must not match "patriot"); a plural "s" is allowed
    pattern = r"\b" + re.escape(phrase.lower()) + r"s?\b"
    return re.search(pattern, text.lower()) is not None


def match_topics(text):
    matched = []
    for topic_name, phrases in config.TOPICS.items():
        for phrase in phrases:
            if phrase_in_text(phrase, text):
                matched.append(topic_name)
                break
    return matched


def has_rwandan_author(work):
    # OpenAlex's Rwanda filter checks all authors, but lists show at most 100 authors
    if work.get("found_by_rwanda_search"):
        return True
    for authorship in work.get("authorships") or []:
        for institution in authorship.get("institutions") or []:
            if institution.get("country_code") == config.RWANDA_COUNTRY_CODE:
                return True
    return False


def get_authors(work):
    names = []
    institutions = []
    countries = []

    for authorship in (work.get("authorships") or [])[:MAX_AUTHORS]:
        author = authorship.get("author") or {}
        names.append(clean_text(author.get("display_name")) or "Unknown")

        institution_names = []
        country_codes = []
        for institution in authorship.get("institutions") or []:
            institution_names.append(clean_text(institution.get("display_name")))
            country_code = institution.get("country_code")
            if country_code and country_code not in country_codes:
                country_codes.append(country_code)

        # One entry per author; " | " separates several institutions of one author
        institutions.append(" | ".join(institution_names) or "Unknown")
        countries.append(" | ".join(country_codes) or "Unknown")

    return names, institutions, countries


def get_topics(work, title, abstract, rwandan):
    topics = []
    if work.get("search_topic"):
        topics.append(work["search_topic"])
    for topic in match_topics(title + " " + abstract):
        if topic not in topics:
            topics.append(topic)
    if not topics and rwandan:
        topics.append(config.OTHER_RWANDA_TOPIC)
    return topics


def standardise_work(work):
    names, institutions, countries = get_authors(work)
    location = work.get("primary_location") or {}
    source = location.get("source") or {}
    open_access = work.get("open_access") or {}
    best_free_copy = work.get("best_oa_location") or {}

    title = clean_text(work.get("title"))
    abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
    rwandan = has_rwandan_author(work)
    doi = clean_doi(work.get("doi"))
    openalex_id = clean_text(work.get("id")).replace("https://openalex.org/", "")

    # Paper link: the DOI link if there is one, otherwise the publisher page or OpenAlex page
    if doi:
        url = "https://doi.org/" + doi
    else:
        url = location.get("landing_page_url") or work.get("id") or ""

    # Leave the citation count empty when OpenAlex does not give one
    citation_count = work.get("cited_by_count")
    if citation_count is None:
        citation_count = ""

    return {
        "title": title,
        "authors": "; ".join(names),
        "institutions": "; ".join(institutions),
        "countries": "; ".join(countries),
        "publication_date": clean_text(work.get("publication_date")),
        "venue": clean_text(source.get("display_name")),
        "doi": doi,
        "openalex_id": openalex_id,
        "url": url,
        "is_free": "yes" if open_access.get("is_oa") else "no",
        "pdf_url": best_free_copy.get("pdf_url") or "",
        "citation_count": str(citation_count),
        "topics": "; ".join(get_topics(work, title, abstract, rwandan)),
        "rwandan_author": "yes" if rwandan else "no",
    }


def paper_keys(paper):
    # A paper is identified by its DOI and by its OpenAlex ID
    keys = []
    if paper.get("doi"):
        keys.append("doi:" + paper["doi"])
    if paper.get("openalex_id"):
        keys.append("openalex:" + paper["openalex_id"])
    return keys


def find_match(paper, position_by_key):
    for key in paper_keys(paper):
        if key in position_by_key:
            return position_by_key[key]
    return None


def is_missing(text):
    # "" and texts like "Unknown; Unknown" count as missing
    return str(text).replace("Unknown", "").replace(";", "").replace("|", "").strip() == ""


def merge_papers(saved_paper, new_paper):
    # Keep the most complete information of two copies of the same paper
    for field in new_paper:
        if field == "topics":
            topics = saved_paper["topics"].split("; ")
            for topic in new_paper["topics"].split("; "):
                if topic not in topics:
                    topics.append(topic)
            if len(topics) > 1 and config.OTHER_RWANDA_TOPIC in topics:
                topics.remove(config.OTHER_RWANDA_TOPIC)
            saved_paper["topics"] = "; ".join(topics)
        elif field == "citation_count" and new_paper[field] != "":
            saved_paper[field] = new_paper[field]  # the newest count is the most up to date
        elif field in ("is_free", "rwandan_author"):
            if new_paper[field] == "yes":
                saved_paper[field] = "yes"
        elif is_missing(saved_paper.get(field, "")) and not is_missing(new_paper[field]):
            saved_paper[field] = new_paper[field]


def remove_duplicates(papers):
    unique_papers = []
    position_by_key = {}

    for paper in papers:
        position = find_match(paper, position_by_key)
        if position is None:
            unique_papers.append(paper)
            position = len(unique_papers) - 1
        else:
            merge_papers(unique_papers[position], paper)

        for key in paper_keys(unique_papers[position]):
            position_by_key[key] = position

    return unique_papers


def process_works(works):
    papers = []
    for work in works:
        paper = standardise_work(work)
        if paper["title"]:  # skip records without a title
            papers.append(paper)
    return remove_duplicates(papers)
