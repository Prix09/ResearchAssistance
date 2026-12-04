import re
from config import MAX_SOURCE_TOKENS
from utils.token_manager import truncate_text

def clean_title(title, url):
    title = str(title or "").strip()
    invalid_titles = {
        "",
        "untitled",
        "untitled source",
        "none",
        "null"
    }
    if title.lower() in invalid_titles:
        title = ""

    if title:
        date_pattern = (
            r"^\d{1,2}\s+"
            r"(?:(?:I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII)\s+)?"
            r"(?:January|February|March|April|May|June|July|August|"
            r"September|October|November|December)\s+"
            r"\d{4}$"
        )
        numeric_pattern = r"[\d\s./|:-]+"

        if re.fullmatch(date_pattern, title, re.IGNORECASE):
            title = ""
        elif len(title.split()) <= 4 and re.fullmatch(
            numeric_pattern,
            title
        ):
            title = ""

    if not title and url:
        title = url.rstrip("/").split("/")[-1]
        title = title.split("?")[0].split("#")[0]
        title = re.sub(r"[-_]+", " ", title)
        title = re.sub(r"\.[a-zA-Z0-9]+$", "", title)
        title = title.strip()
    return title or "Untitled Source"

def extract_content(search_results):
    if isinstance(search_results, dict):
        results = search_results.get("results", [])
    elif isinstance(search_results, list):
        results = search_results
    else:
        return []
    extracted_sources = []

    for result in results:
        if not isinstance(result, dict):
            continue

        content = (
            result.get("raw_content")
            or result.get("content")
            or result.get("snippet")
            or "")

        content = str(content).strip()

        if not content:
            continue

        url = str(result.get("url", "")).strip()
        title = clean_title(result.get("title"), url)

        extracted_sources.append({
            "title": title,
            "url": url,
            "content": truncate_text(
                content,
                MAX_SOURCE_TOKENS
            ),
            "source_type": "Web",
            "published_date": result.get("published_date", "")
        })
    return extracted_sources