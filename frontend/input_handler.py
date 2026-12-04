
from uuid import uuid4

from config import MAX_SUBQUESTIONS
from document_processing.file_handler import process_uploaded_files


def validate_research_input(
    query,
    research_mode,
    keywords,
    uploaded_files
):
    if not query or not query.strip():
        raise ValueError(
            "Please enter a research question."
        )

    if research_mode not in ["Web", "Documents", "Hybrid"]:
        raise ValueError("Invalid research mode.")

    if research_mode in ["Documents", "Hybrid"] and not uploaded_files:
        raise ValueError(
            "Please upload at least one PDF or DOCX file."
        )

    if research_mode == "Web" and uploaded_files:
        raise ValueError(
            "Uploaded files are not required in Web mode."
        )

    return {
        "query": query.strip(),
        "research_mode": research_mode,
        "keywords": [
            keyword.strip()
            for keyword in keywords.split(",")
            if keyword.strip()
        ],
        "uploaded_files": uploaded_files,
        "max_subquestions": MAX_SUBQUESTIONS
    }


def prepare_research_input(
    query,
    research_mode,
    keywords,
    uploaded_files
):
    research_input = validate_research_input(
        query,
        research_mode,
        keywords,
        uploaded_files
    )

    research_id = str(uuid4())

    research_input["research_id"] = research_id
    research_input["document_results"] = []
    research_input["document_ids"] = []

    if uploaded_files:
        results = process_uploaded_files(
            uploaded_files,
            research_id
        )

        research_input["document_results"] = results

        successful_files = [
            result
            for result in results
            if result["status"] == "success"
        ]

        if not successful_files:
            raise ValueError(
                "None of the uploaded documents could be processed."
            )

        research_input["document_ids"] = [
            result["document_id"]
            for result in successful_files
        ]

    return research_input
