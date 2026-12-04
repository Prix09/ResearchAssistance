from docx import Document as DocxDocument
from document_processing.docx_extractor import extract_docx
from document_processing.text_chunker import split_documents
from langchain_core.documents import Document

def test_docx_extraction(tmp_path):
    file_path = tmp_path / "sample.docx"

    document = DocxDocument()
    document.add_paragraph("ResearchAssistance is a research assistant.")
    document.save(file_path)
    result = extract_docx(file_path)

    assert len(result) == 1
    assert "ResearchPilot" in result[0].page_content
    assert result[0].metadata["file_type"] == "docx"

def test_text_chunking():
    document = Document(
        page_content="ResearchAssistance is an AI research assistant. " * 100,
        metadata={"source": "sample.docx"})
    chunks = split_documents([document])

    assert len(chunks) > 1
    assert all(chunk.page_content for chunk in chunks)
    assert all(chunk.metadata["source"] == "sample.docx" for chunk in chunks)

def test_empty_docx(tmp_path):
    file_path = tmp_path / "empty.docx"

    document = DocxDocument()
    document.save(file_path)
    result = extract_docx(file_path)
    assert result == []