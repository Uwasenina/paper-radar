import os

from dotenv import load_dotenv

# This file is in src/paper_radar/, so the project folder is two levels up
PACKAGE_FOLDER = os.path.dirname(os.path.abspath(__file__))
PROJECT_FOLDER = os.path.dirname(os.path.dirname(PACKAGE_FOLDER))
load_dotenv(os.path.join(PROJECT_FOLDER, ".env"))

# Research topics: topic name -> phrases searched in titles and abstracts
TOPICS = {
    "Artificial Intelligence": ["artificial intelligence", "machine learning", "deep learning"],
    "Internet of Things": ["internet of things", "iot"],
    "Wireless Sensor Networks": ["wireless sensor network", "sensor network"],
}

# Only papers with at least one author at a Rwandan institution AND at least one topic are kept
RWANDA_COUNTRY_CODE = "RW"

# OpenAlex API
OPENALEX_URL = "https://api.openalex.org/works"
OPENALEX_API_KEY = os.getenv("OPENALEX_API_KEY", "")
PAGE_SIZE = 100  # maximum allowed by OpenAlex
MAX_PAPERS_PER_TOPIC = 2000  # safety limit per topic and search window
SECONDS_BETWEEN_PAGES = 1
MAX_RETRIES = 3
USER_AGENT = "PaperRadar/2.0 (AIMS Rwanda student project)"

# Dates
FIRST_RUN_START_DATE = os.getenv("FIRST_RUN_START_DATE", "2026-11-01")
LOOKBACK_DAYS = 30  # OpenAlex often adds papers weeks after their publication date

# Every email has at least this many new papers: when a run finds fewer,
# older papers are searched, EXTRA_SEARCH_DAYS at a time, at most EXTRA_SEARCH_STEPS times
MIN_PAPERS_PER_EMAIL = 5
EXTRA_SEARCH_DAYS = 30
EXTRA_SEARCH_STEPS = 12

# Files made by the program
OUTPUT_FOLDER = os.path.join(PROJECT_FOLDER, "outputs")
CSV_FILE = os.path.join(OUTPUT_FOLDER, "papers.csv")
LAST_RUN_FILE = os.path.join(OUTPUT_FOLDER, "last_run.txt")
SUBSCRIBERS_DB = os.path.join(OUTPUT_FOLDER, "subscribers.db")  # weekly email subscriptions

# Address of the Streamlit app, used in the unsubscribe link of each subscriber email
APP_URL = os.getenv("APP_URL", "http://localhost:8501")

# Gmail
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
EMAIL_RECIPIENTS = os.getenv("EMAIL_RECIPIENTS", "")
