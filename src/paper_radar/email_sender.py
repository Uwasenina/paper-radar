import html
import smtplib
from email.message import EmailMessage

from paper_radar import config


def group_by_topic(papers):
    groups = {}
    for paper in papers:
        for topic in paper["topics"].split("; "):
            if topic not in groups:
                groups[topic] = []
            groups[topic].append(paper)

    # Sort newest first, then free papers first and the highest score first
    for topic_papers in groups.values():
        topic_papers.sort(key=lambda paper: paper["publication_date"], reverse=True)
        topic_papers.sort(key=lambda paper: (paper["is_free"] != "yes", -int(paper["score"] or 0)))
    return groups


def topic_order(groups):
    # Our topics first, in the order of config.TOPICS, then any other group
    ordered = [topic for topic in config.TOPICS if topic in groups]
    for topic in groups:
        if topic not in ordered:
            ordered.append(topic)
    return ordered


def paper_to_html(paper):
    # html.escape stops special characters like < or & from breaking the email
    title = html.escape(paper["title"])
    details = paper["publication_date"] + " | " + (paper["venue"] or "Unknown venue")
    details += " | cited " + (paper["citation_count"] or "?") + " times | score " + paper["score"]

    text = "<li><b>" + title + "</b>"
    if paper["is_free"] == "yes":
        text += " <b style='color:green'>[FREE]</b>"
    if paper["rwandan_author"] == "yes":
        text += " <b style='color:#1a5fb4'>[Rwanda]</b>"
    text += "<br>" + html.escape(paper["authors"]) + "<br><small>" + html.escape(details) + "</small><br>"
    text += "<a href='" + html.escape(paper["url"]) + "'>Paper</a>"
    if paper["pdf_url"]:
        text += " | <a href='" + html.escape(paper["pdf_url"]) + "'>PDF</a>"
    text += "</li><br>"
    return text


def build_email_html(papers, unsubscribe_url=""):
    groups = group_by_topic(papers)
    text = "<h2>Paper Radar: " + str(len(papers)) + " new papers</h2>"
    text += (
        "<p>Free papers first, then by score. [Rwanda] = at least one author at a Rwandan institution.</p>"
    )
    for topic in topic_order(groups):
        text += "<h3>" + html.escape(topic) + " (" + str(len(groups[topic])) + ")</h3><ul>"
        for paper in groups[topic]:
            text += paper_to_html(paper)
        text += "</ul>"
    if unsubscribe_url:
        text += "<hr><small>You subscribed to Paper Radar. "
        text += "<a href='" + html.escape(unsubscribe_url) + "'>Unsubscribe</a></small>"
    return text


def send_report(papers, report_date, recipients=None, unsubscribe_url=""):
    # Without recipients the report goes to EMAIL_RECIPIENTS from .env
    if recipients is None:
        recipients = config.EMAIL_RECIPIENTS
    if not config.GMAIL_ADDRESS or not config.GMAIL_APP_PASSWORD or not recipients:
        raise RuntimeError("Set GMAIL_ADDRESS, GMAIL_APP_PASSWORD and EMAIL_RECIPIENTS in .env.")

    message = EmailMessage()
    message["Subject"] = "Paper Radar: " + str(len(papers)) + " new papers (" + report_date + ")"
    message["From"] = config.GMAIL_ADDRESS
    message["To"] = recipients
    if unsubscribe_url:
        message["List-Unsubscribe"] = "<" + unsubscribe_url + ">"
    message.set_content("Please open this email in an HTML-capable email program.")
    message.add_alternative(build_email_html(papers, unsubscribe_url), subtype="html")

    try:
        with smtplib.SMTP_SSL(config.SMTP_SERVER, config.SMTP_PORT, timeout=60) as server:
            server.login(config.GMAIL_ADDRESS, config.GMAIL_APP_PASSWORD)
            refused_recipients = server.send_message(message)
        if refused_recipients:
            raise RuntimeError("Gmail refused these recipients: " + ", ".join(refused_recipients))
    except (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected):
        raise RuntimeError(
            "Gmail refused the login. Use a 16-letter Gmail App Password in GMAIL_APP_PASSWORD."
        )
    except (smtplib.SMTPException, OSError) as error:
        raise RuntimeError("Email could not be sent: " + str(error))
