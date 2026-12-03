from paper_radar import config, processing

# Optional enhancement: a simple score to sort papers (higher = read first)


def topic_points(paper):
    points = 0
    for topic in paper["topics"].split("; "):
        if topic not in config.TOPICS:
            continue  # "Other Rwandan research" is not one of our topics
        points += 2
        for phrase in config.TOPICS[topic]:
            if processing.phrase_in_text(phrase, paper["title"]):
                points += 1  # extra point when the topic is in the title
                break
    return points


def citation_points(citation_count):
    if citation_count == "":
        return 0
    count = int(citation_count)
    if count >= 20:
        return 3
    if count >= 5:
        return 2
    if count >= 1:
        return 1
    return 0


def free_points(paper):
    points = 0
    if paper["is_free"] == "yes":
        points += 2
    if paper["pdf_url"]:
        points += 1
    return points


def score_paper(paper):
    return topic_points(paper) + citation_points(paper["citation_count"]) + free_points(paper)
