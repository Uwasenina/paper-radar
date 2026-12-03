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

# Topic name for Rwandan papers that match none of the topics above
OTHER_RWANDA_TOPIC = "Other Rwandan research"
RWANDA_COUNTRY_CODE = "RW"

# OpenAlex API
OPENALEX_URL = "https://api.openalex.org/works"
OPENALEX_API_KEY = os.getenv("OPENALEX_API_KEY", "")
PAGE_SIZE = 100  # maximum allowed by OpenAlex
MAX_PAPERS_PER_TOPIC = 100  # worldwide topic searches return thousands of papers a week
MAX_RWANDAN_PAPERS = 5000  # safety limit; a normal week has about 70
SECONDS_BETWEEN_PAGES = 1
MAX_RETRIES = 3
USER_AGENT = "PaperRadar/2.0 (AIMS Rwanda student project)"

# Dates
FIRST_RUN_START_DATE = os.getenv("FIRST_RUN_START_DATE", "2026-11-01")
LOOKBACK_DAYS = 30  # OpenAlex often adds papers weeks after their publication date

# Files made by the program
OUTPUT_FOLDER = os.path.join(PROJECT_FOLDER, "outputs")
CSV_FILE = os.path.join(OUTPUT_FOLDER, "papers.csv")
LAST_RUN_FILE = os.path.join(OUTPUT_FOLDER, "last_run.txt")

# Gmail
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
EMAIL_RECIPIENTS = os.getenv("EMAIL_RECIPIENTS", "")
