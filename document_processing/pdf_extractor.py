
import fitz
from langchain_core.documents import Document


def extract_pdf(
    file_path,
    document_id=None,
    research_id=None,
    original_filename=None
):
    documents = []
    source_name = original_filename or file_path.name

    with fitz.open(file_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()

            if not text:
                continue

            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": source_name,
                        "file_name": source_name,
                        "stored_path": str(file_path),
                        "document_id": str(document_id or ""),
                        "research_id": str(research_id or ""),
                        "source_type": "Document",
                        "file_type": "pdf",
                        "page": page_number
                    }
                )
            )

    return documents
