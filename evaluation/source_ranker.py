
import re
from datetime import datetime, timezone
from urllib.parse import urlparse


SOURCE_WEIGHTS = {
    "relevance": 0.35,
    "credibility": 0.20,
    "primary_source": 0.15,
    "recency": 0.10,
    "completeness": 0.20
}


TRUSTED_DOMAINS = {
    "pubmed.ncbi.nlm.nih.gov": 95,
    "ncbi.nlm.nih.gov": 95,
    "who.int": 95,
    "nih.gov": 95,
    "cdc.gov": 95,
    "nature.com": 90,
    "science.org": 90,
    "nejm.org": 95,
    "thelancet.com": 95,
    "jamanetwork.com": 90,
    "ieee.org": 90,
    "acm.org": 90,
    "arxiv.org": 80,
    "edu": 80,
    "gov": 85
}


def get_keywords(text):
    words = re.findall(
        r"\b[a-zA-Z0-9]+\b",
        str(text).lower()
    )

    stop_words = {
        "the", "and", "for", "with", "from", "that",
        "this", "are", "was", "were", "has", "have",
        "had", "into", "their", "they", "them", "its",
        "can", "could", "would", "should", "will",
        "what", "when", "where", "which", "who",
        "how", "why", "does", "did", "been"
    }

    return {
        word for word in words
        if len(word) > 2 and word not in stop_words
    }


def calculate_relevance(source, query=None):
    if not query:
        return 50.0

    query_keywords = get_keywords(query)

    source_text = " ".join([
        str(source.get("title", "")),
        str(source.get("content", ""))
    ])

    source_keywords = get_keywords(source_text)

    if not query_keywords:
        return 50.0

    overlap = len(query_keywords.intersection(source_keywords))

    return round(
        (overlap / len(query_keywords)) * 100,
        2
    )


def calculate_credibility(source):
    url = source.get("url", "")

    if not url:
        return 65.0 if source.get("source_type") == "Document" else 40.0

    domain = urlparse(url).hostname or ""
    domain = domain.lower().removeprefix("www.")

    for trusted_domain, score in TRUSTED_DOMAINS.items():
        if domain == trusted_domain or domain.endswith("." + trusted_domain):
            return float(score)

    if domain.endswith(".gov"):
        return 85.0

    if domain.endswith(".edu"):
        return 80.0

    return 50.0


def calculate_primary_source(source):
    source_type = str(source.get("source_type", "")).lower()
    title = str(source.get("title", "")).lower()
    url = str(source.get("url", "")).lower()

    if source_type == "document":
        return 70.0

    primary_indicators = [
        "research article",
        "clinical trial",
        "official report",
        "annual report",
        "original study",
        "research paper"
    ]

    if any(
        indicator in title
        for indicator in primary_indicators
    ):
        return 85.0

    if any(
        domain in url
        for domain in [
            "pubmed.ncbi.nlm.nih.gov",
            "clinicaltrials.gov",
            "who.int",
            "cdc.gov",
            "nih.gov"
        ]
    ):
        return 90.0

    return 45.0


def calculate_recency(source):
    published_date = source.get("published_date")

    if not published_date:
        return 40.0

    try:
        if isinstance(published_date, (int, float)):
            published = datetime.fromtimestamp(
                published_date,
                tz=timezone.utc
            )
        else:
            date_text = str(published_date).strip()
            published = datetime.fromisoformat(
                date_text.replace("Z", "+00:00")
            )

            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)

        age_days = (
            datetime.now(timezone.utc) - published
        ).days

        if age_days < 0:
            return 30.0

        if age_days <= 365:
            return 100.0

        if age_days <= 730:
            return 80.0

        if age_days <= 1825:
            return 60.0

        return 40.0

    except (ValueError, TypeError, OverflowError, OSError):
        return 40.0


def calculate_completeness(source):
    content = str(source.get("content", "")).strip()

    if not content:
        return 0.0

    content_length = len(content)

    if content_length >= 2000:
        return 100.0

    if content_length >= 1000:
        return 80.0

    if content_length >= 500:
        return 60.0

    if content_length >= 200:
        return 40.0

    return 20.0


def calculate_source_score(source):
    factors = {
        "relevance": source.get("relevance", 50),
        "credibility": source.get("credibility", 50),
        "primary_source": source.get("primary_source", 50),
        "recency": source.get("recency", 40),
        "completeness": source.get("completeness", 0)
    }

    return round(
        sum(
            max(0, min(100, float(factors[factor]))) * weight
            for factor, weight in SOURCE_WEIGHTS.items()
        ),
        2
    )


def get_source_quality(score):
    if score >= 80:
        return "High"

    if score >= 60:
        return "Good"

    if score >= 40:
        return "Low"

    return "Very Low"


def rank_sources(sources, query=None):
    ranked_sources = []

    for source in sources:
        ranked_source = source.copy()

        ranked_source["relevance"] = calculate_relevance(
            ranked_source,
            query
        )

        ranked_source["credibility"] = calculate_credibility(
            ranked_source
        )

        ranked_source["primary_source"] = calculate_primary_source(
            ranked_source
        )

        ranked_source["recency"] = calculate_recency(
            ranked_source
        )

        ranked_source["completeness"] = calculate_completeness(
            ranked_source
        )

        score = calculate_source_score(ranked_source)

        ranked_source["quality_score"] = score
        ranked_source["quality_label"] = get_source_quality(score)

        ranked_sources.append(ranked_source)

    return sorted(
        ranked_sources,
        key=lambda source: source["quality_score"],
        reverse=True
    )
