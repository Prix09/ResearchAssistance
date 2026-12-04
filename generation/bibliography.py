
from urllib.parse import urlsplit, urlunsplit


def normalize_url(url):
    if not url:
        return ""

    try:
        parsed = urlsplit(url.strip())

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/"),
            parsed.query,
            ""
        ))

    except ValueError:
        return url.strip()


def generate_bibliography(sources):
    bibliography = []
    seen_documents = set()
    seen_urls = set()

    for source in sources:
        source_type = source.get(
            "source_type",
            "Web"
        )

        if source_type == "Document":
            identity = (
                source.get("document_id")
                or source.get("source")
                or source.get("title")
            )

            if not identity or identity in seen_documents:
                continue

            seen_documents.add(identity)

        else:
            url = normalize_url(
                source.get("url", "")
            )

            if not url or url in seen_urls:
                continue

            seen_urls.add(url)

        bibliography.append({
            "number": len(bibliography) + 1,
            "source_id": source.get("source_id", ""),
            "title": source.get("title", "Untitled Source"),
            "url": source.get("url", ""),
            "source_type": source_type,
            "date": source.get("published_date", "")
        })

    return bibliography


def format_bibliography(bibliography):
    entries = []

    for item in bibliography:
        entry = (
            f"[{item['number']}] "
            f"{item['title']} "
            f"[{item['source_id']}]"
        )

        if item["url"]:
            entry += f" - {item['url']}"

        if item["date"]:
            entry += f" (Published: {item['date']})"

        entries.append(entry)

    return "\n".join(entries)
