"""Paper Radar web interface. Run with: streamlit run app.py

The page only reads the collected papers (outputs/papers.csv) and saves subscriptions.
It never collects papers or sends emails: cron runs main.py once a week for that.
"""

import html
import os
import sys

import streamlit as st

# Let Python find the paper_radar package in src/ even if it is not installed
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from paper_radar import config, storage, subscriptions  # noqa: E402

STYLE = """
<style>
.block-container {padding-top: 2rem; max-width: 900px;}
.paper {border: 1px solid #e3e6ea; border-radius: 8px; padding: 0.8rem 1rem; margin-bottom: 0.6rem;}
.paper-rwanda {border-left: 4px solid #1a5fb4;}
.paper-title {font-weight: 600; font-size: 1.02rem; line-height: 1.35;}
.paper-title a {color: inherit; text-decoration: none;}
.paper-title a:hover {text-decoration: underline;}
.paper-authors {font-size: 0.88rem; margin-top: 0.3rem;}
.paper-meta {font-size: 0.82rem; color: #5f6368; margin-top: 0.3rem;}
.paper-links {font-size: 0.85rem; margin-top: 0.35rem;}
.rw {color: #1a5fb4; font-weight: 600;}
.badge {font-size: 0.72rem; font-weight: 600; padding: 0.08rem 0.45rem; border-radius: 4px;
        margin-left: 0.35rem; vertical-align: middle; white-space: nowrap;}
.badge-rwanda {background: #e8f0fb; color: #1a5fb4;}
.badge-free {background: #e6f4ea; color: #137333;}
</style>
"""


def safe_link(url):
    # Only allow normal web links in the page
    if url.startswith("http://") or url.startswith("https://"):
        return html.escape(url)
    return ""


def authors_html(paper):
    # The CSV keeps one entry per author in the same order in authors, institutions and countries
    names = paper["authors"].split("; ") if paper["authors"] else []
    institutions = paper["institutions"].split("; ")
    countries = paper["countries"].split("; ")

    parts = []
    found_rwandan = False
    for number, name in enumerate(names):
        institution = institutions[number] if number < len(institutions) else ""
        author_countries = countries[number].split(" | ") if number < len(countries) else []
        text = html.escape(name)
        if institution and institution != "Unknown":
            text += " (" + html.escape(institution) + ")"
        if config.RWANDA_COUNTRY_CODE in author_countries:
            text = "<span class='rw'>" + text + " 🇷🇼</span>"
            found_rwandan = True
        parts.append(text)

    result = " · ".join(parts) or "Unknown authors"
    # OpenAlex found a Rwandan author who is not among the first five stored authors
    if paper["rwandan_author"] == "yes" and not found_rwandan:
        result += " · <span class='rw'>+ a Rwandan co-author not listed here 🇷🇼</span>"
    return result


def paper_html(paper):
    title = html.escape(paper["title"])
    url = safe_link(paper["url"])
    if url:
        title = "<a href='" + url + "' target='_blank'>" + title + "</a>"

    badges = ""
    if paper["rwandan_author"] == "yes":
        badges += "<span class='badge badge-rwanda'>Rwanda</span>"
    if paper["is_free"] == "yes":
        badges += "<span class='badge badge-free'>Open access</span>"

    meta = [paper["publication_date"] or "No date", paper["venue"] or "Unknown venue"]
    if paper["citation_count"] != "":
        meta.append(paper["citation_count"] + " citations")
    meta.append(paper["topics"])

    links = []
    if url:
        links.append("<a href='" + url + "' target='_blank'>Paper</a>")
    if safe_link(paper["pdf_url"]):
        links.append("<a href='" + safe_link(paper["pdf_url"]) + "' target='_blank'>Free PDF</a>")

    css_class = "paper paper-rwanda" if paper["rwandan_author"] == "yes" else "paper"
    text = "<div class='" + css_class + "'>"
    text += "<div class='paper-title'>" + title + badges + "</div>"
    text += "<div class='paper-authors'>" + authors_html(paper) + "</div>"
    text += "<div class='paper-meta'>" + html.escape(" · ".join(meta)) + "</div>"
    text += "<div class='paper-links'>" + " | ".join(links) + "</div>"
    return text + "</div>"


def filter_papers(table, search, topics, rwanda_only):
    if search:
        text = table["title"] + " " + table["authors"] + " " + table["institutions"] + " " + table["venue"]
        table = table[text.str.contains(search, case=False, regex=False)]
    if topics:
        # Keep papers that match at least one chosen topic
        table = table[table["topics"].apply(lambda value: any(t in value.split("; ") for t in topics))]
    if rwanda_only:
        table = table[table["rwandan_author"] == "yes"]
    return table.sort_values("publication_date", ascending=False)


def handle_unsubscribe_link():
    # Links in the weekly email look like http://localhost:8501/?unsubscribe=<secret code>
    token = st.query_params.get("unsubscribe")
    if not token:
        return
    if subscriptions.unsubscribe_by_token(token):
        st.session_state["notice"] = "You are unsubscribed and will not receive more emails."
    else:
        st.session_state["notice"] = "This unsubscribe link was already used or is not valid."
    del st.query_params["unsubscribe"]


def show_subscription_form():
    st.subheader("Weekly email")
    st.caption("Once a week, get the new papers on your topics. Emails are sent by the weekly cron job.")

    with st.form("subscribe_form"):
        email = st.text_input("Email address", placeholder="name@example.com")
        topics = st.multiselect("Topics", list(config.TOPICS), default=list(config.TOPICS))
        rwanda_only = st.checkbox("Only papers with an author at a Rwandan institution", value=True)
        if st.form_submit_button("Subscribe", type="primary"):
            saved, message = subscriptions.add_subscriber(email, topics, rwanda_only)
            if saved:
                st.success(message)
            else:
                st.error(message)

    with st.expander("Unsubscribe"):
        st.caption("Each email also has an unsubscribe link.")
        with st.form("unsubscribe_form"):
            email = st.text_input("Email address to remove")
            if st.form_submit_button("Unsubscribe"):
                if subscriptions.unsubscribe_by_email(email):
                    st.success("Unsubscribed.")
                else:
                    st.info("This email address is not subscribed.")


def main():
    st.set_page_config(page_title="Paper Radar", page_icon="📡", layout="centered")
    st.markdown(STYLE, unsafe_allow_html=True)
    handle_unsubscribe_link()

    # 1. Header
    st.title("📡 Paper Radar")
    last_run = storage.read_last_run_date()
    st.caption(
        "New research papers from OpenAlex on " + ", ".join(config.TOPICS) + ", "
        "with at least one author at a Rwandan institution. "
        + ("Last update: " + last_run + "." if last_run else "No papers collected yet: run main.py.")
    )
    if "notice" in st.session_state:
        st.info(st.session_state.pop("notice"))

    # 2. Statistics from the collected papers
    papers = storage.load_papers()
    total, rwanda, free = st.columns(3)
    total.metric("Total papers", len(papers))
    rwanda.metric("Rwanda-affiliated", int((papers["rwandan_author"] == "yes").sum()))
    free.metric("Open access", int((papers["is_free"] == "yes").sum()))

    # 3. Filters
    st.subheader("Research papers")
    search_column, topic_column = st.columns([1, 1])
    search = search_column.text_input("Search", placeholder="Title, author, institution or venue")
    topics = topic_column.multiselect("Topics", list(config.TOPICS), placeholder="All topics")
    rwanda_only = st.checkbox("Only papers with an author at a Rwandan institution 🇷🇼")

    # 4. and 5. Paper list; Rwandan papers and authors are marked in blue
    shown = filter_papers(papers, search.strip(), topics, rwanda_only)
    st.caption(
        "Showing " + str(len(shown)) + " of " + str(len(papers)) + " papers, newest first. "
        "🇷🇼 = author affiliated with a Rwandan institution."
    )
    if shown.empty:
        st.write("No papers match these filters.")
    for paper in shown.to_dict("records"):
        st.markdown(paper_html(paper), unsafe_allow_html=True)

    # 6. Subscription
    st.divider()
    show_subscription_form()


main()
