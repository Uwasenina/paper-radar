import os
import re
import secrets
import sqlite3
from datetime import date

from paper_radar import config

# Weekly email subscriptions, stored in a small SQLite database (outputs/subscribers.db)

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def connect():
    os.makedirs(os.path.dirname(config.SUBSCRIBERS_DB), exist_ok=True)
    connection = sqlite3.connect(config.SUBSCRIBERS_DB)
    connection.row_factory = sqlite3.Row  # rows can be read like dictionaries
    # The email is the primary key, so the same email can never be stored twice
    connection.execute(
        "CREATE TABLE IF NOT EXISTS subscribers ("
        "email TEXT PRIMARY KEY, topics TEXT NOT NULL, rwanda_only INTEGER NOT NULL, "
        "token TEXT NOT NULL UNIQUE, subscribed_date TEXT NOT NULL)"
    )
    return connection


def clean_email(email):
    return (email or "").strip().lower()


def is_valid_email(email):
    return re.match(EMAIL_PATTERN, clean_email(email)) is not None


def add_subscriber(email, topics, rwanda_only):
    # Returns (True, message) when saved, (False, message) when not
    email = clean_email(email)
    if not is_valid_email(email):
        return False, "Please enter a valid email address."
    topics = [topic for topic in topics if topic in config.TOPICS]
    if not topics:
        return False, "Please choose at least one topic."

    token = secrets.token_urlsafe(16)  # secret code used in the unsubscribe link
    connection = connect()
    try:
        connection.execute(
            "INSERT INTO subscribers VALUES (?, ?, ?, ?, ?)",
            (email, "; ".join(topics), 1 if rwanda_only else 0, token, date.today().isoformat()),
        )
        connection.commit()
    except sqlite3.IntegrityError:
        return False, email + " is already subscribed."
    finally:
        connection.close()
    return True, email + " is subscribed. The next weekly email will include matching papers."


def remove_subscriber(column, value):
    # column is "email" or "token" (never user input); returns True if a subscriber was removed
    connection = connect()
    try:
        cursor = connection.execute("DELETE FROM subscribers WHERE " + column + " = ?", (value,))
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


def unsubscribe_by_email(email):
    return remove_subscriber("email", clean_email(email))


def unsubscribe_by_token(token):
    return remove_subscriber("token", (token or "").strip())


def get_subscribers():
    connection = connect()
    try:
        rows = connection.execute("SELECT * FROM subscribers ORDER BY subscribed_date, email").fetchall()
    finally:
        connection.close()
    return [dict(row) for row in rows]


def matching_papers(papers, subscriber):
    # Papers on at least one of the subscriber's topics (and with a Rwandan author if asked)
    wanted_topics = subscriber["topics"].split("; ")
    matches = []
    for paper in papers:
        if subscriber["rwanda_only"] and paper["rwandan_author"] != "yes":
            continue
        if any(topic in wanted_topics for topic in paper["topics"].split("; ")):
            matches.append(paper)
    return matches


def unsubscribe_link(subscriber):
    return config.APP_URL.rstrip("/") + "/?unsubscribe=" + subscriber["token"]
