
import re


def add_citation_markers(text, claims):
    if not text:
        return ""

    for claim in claims:
        source_ids = claim.get("supporting_sources", [])

        if not source_ids:
            continue

        claim_text = claim.get("claim", "").strip()

        if claim_text and claim_text in text:
            marker = " ".join(
                f"[{source_id}]"
                for source_id in source_ids
            )
            text = text.replace(
                claim_text,
                f"{claim_text} {marker}",
                1
            )

    return text


def validate_citations(text, sources):
    source_ids = {
        str(source.get("source_id"))
        for source in sources
        if source.get("source_id") is not None
    }

    citations = re.findall(r"\[([^\]]+)\]", text or "")
    invalid_citations = []

    for citation in citations:
        for source_id in citation.split(","):
            source_id = source_id.strip()

            if source_id not in source_ids:
                invalid_citations.append(source_id)

    return {
        "valid": not invalid_citations,
        "invalid_citations": sorted(set(invalid_citations))
    }


def format_source_citation(source_id, source):
    title = source.get("title", "Source")
    url = source.get("url", "")

    if url:
        return f"[{source_id}] [{title}]({url})"

    return f"[{source_id}] {title}"
