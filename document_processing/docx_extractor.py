
from docx import Document as DocxDocument
from langchain_core.documents import Document


def extract_docx(
    file_path,
    document_id=None,
    research_id=None,
    original_filename=None
):
    document = DocxDocument(file_path)

    paragraphs = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(
                cell.text.strip()
                for cell in row.cells
                if cell.text.strip()
            )

            if row_text:
                paragraphs.append(row_text)

    text = "\n".join(paragraphs)

    if not text.strip():
        return []

    source_name = original_filename or file_path.name

    return [
        Document(
            page_content=text,
            metadata={
                "source": source_name,
                "file_name": source_name,
                "stored_path": str(file_path),
                "document_id": str(document_id or ""),
                "research_id": str(research_id or ""),
                "source_type": "Document",
                "file_type": "docx"
            }
        )
    ]
