from research.tavily_search import search_web
from research.content_extractor import extract_content
from document_processing.vector_store import search_documents
from config import (MAX_WEB_SOURCES, RETRIEVAL_TOP_K, MAX_SOURCE_TOKENS)
from utils.token_manager import truncate_text

def collect_web_evidence(subquestions, limit=None):
    sources = []
    seen_urls = set()
    limit = MAX_WEB_SOURCES if limit is None else limit

    for question in subquestions:
        if len(sources) >= limit:
            break

        try:
            results = search_web(question)
            extracted_sources = extract_content(results)

            for source in extracted_sources:
                if len(sources) >= limit:
                    break

                url = str(source.get("url", "")).strip()

                if not url or url in seen_urls:
                    continue

                seen_urls.add(url)

                content = str(
                    source.get("content", "")
                ).strip()

                if not content:
                    continue

                sources.append({
                    "title": source.get(
                        "title",
                        "Untitled Source"
                    ),
                    "url": url,
                    "content": truncate_text(
                        content,
                        MAX_SOURCE_TOKENS
                    ),
                    "source_type": "Web",
                    "published_date": source.get(
                        "published_date",
                        ""
                    )
                })

        except Exception as error:
            print(
                f"Web evidence collection failed for "
                f"'{question}': {error}"
            )
    return sources

def collect_document_evidence(
    subquestions,
    research_id,
    document_ids
):
    document_sources = {}

    for document_id in document_ids:
        document_sources[document_id] = {
            "document_id": document_id,
            "title": "Uploaded Document",
            "source": "",
            "source_type": "Document",
            "url": "",
            "published_date": "",
            "pages": [],
            "chunks": []
        }

    for question in subquestions:
        for document_id in document_ids:
            try:
                documents = search_documents(
                    query=question,
                    k=RETRIEVAL_TOP_K,
                    research_id=research_id,
                    document_id=document_id
                )

                for document in documents:
                    content = str(
                        document.page_content or ""
                    ).strip()

                    if not content:
                        continue

                    metadata = document.metadata or {}

                    current = document_sources[document_id]

                    if not current["source"]:
                        current["source"] = metadata.get(
                            "source",
                            ""
                        )

                    if current["title"] == "Uploaded Document":
                        current["title"] = metadata.get(
                            "file_name",
                            metadata.get(
                                "source",
                                "Uploaded Document"
                            )
                        )

                    page = metadata.get("page")

                    if page is not None and page not in current["pages"]:
                        current["pages"].append(page)

                    if content not in current["chunks"]:
                        current["chunks"].append(content)

            except Exception as error:
                print(
                    f"Document retrieval failed for "
                    f"'{document_id}' and '{question}': {error}"
                )
    sources = []

    for document_id in document_ids:
        source = document_sources[document_id]

        if not source["chunks"]:
            continue

        combined_content = "\n\n".join(
            source["chunks"]
        )

        sources.append({
            "document_id": document_id,
            "title": source["title"],
            "source": source["source"],
            "url": "",
            "content": truncate_text(
                combined_content,
                MAX_SOURCE_TOKENS * max(
                    1,
                    len(source["chunks"])
                )
            ),
            "source_type": "Document",
            "published_date": source["published_date"],
            "pages": sorted(source["pages"])
        })
    return sources

def assign_source_ids(sources, research_mode):
    web_index = 1
    document_index = 1
    general_index = 1

    for source in sources:
        source_type = source.get("source_type", "Web")

        if research_mode == "Web":
            source["source_id"] = f"S{general_index}"
            general_index += 1

        elif source_type == "Document":
            source["source_id"] = f"D{document_index}"
            document_index += 1

        elif source_type == "Web":
            source["source_id"] = f"W{web_index}"
            web_index += 1
    return sources

def collect_evidence(
    subquestions,
    research_mode,
    research_id=None,
    document_ids=None,
    uploaded_files=None
):
    if not subquestions:
        return []

    document_ids = document_ids or []

    if research_mode == "Web":
        sources = collect_web_evidence(
            subquestions,
            limit=MAX_WEB_SOURCES
        )

    elif research_mode == "Documents":
        if not research_id or not document_ids:
            raise ValueError(
                "Research ID and document IDs are required "
                "for Documents mode."
            )

        sources = collect_document_evidence(
            subquestions,
            research_id,
            document_ids
        )

    elif research_mode == "Hybrid":
        if not research_id or not document_ids:
            raise ValueError(
                "Research ID and document IDs are required "
                "for Hybrid mode."
            )

        web_sources = collect_web_evidence(
            subquestions,
            limit=MAX_WEB_SOURCES
        )

        document_sources = collect_document_evidence(
            subquestions,
            research_id,
            document_ids
        )

        sources = web_sources + document_sources

    else:
        raise ValueError("Invalid research mode.")

    return assign_source_ids(
        sources,
        research_mode
    )