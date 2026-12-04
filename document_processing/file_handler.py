
from pathlib import Path
from uuid import uuid4

from config import UPLOAD_DIR

from document_processing.pdf_extractor import extract_pdf
from document_processing.docx_extractor import extract_docx
from document_processing.text_chunker import split_documents
from document_processing.vector_store import add_documents


def save_uploaded_file(uploaded_file):
    original_filename = Path(uploaded_file.name).name
    extension = Path(original_filename).suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise ValueError(
            "Only PDF and DOCX files are supported."
        )

    stored_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    with open(file_path, "wb") as file:
        file.write(uploaded_file.getvalue())

    return file_path


def process_file(
    file_path,
    original_filename,
    research_id,
    document_id
):
    file_path = Path(file_path)

    extension = file_path.suffix.lower()

    if extension == ".pdf":
        documents = extract_pdf(
            file_path,
            document_id=document_id,
            research_id=research_id,
            original_filename=original_filename
        )

    elif extension == ".docx":
        documents = extract_docx(
            file_path,
            document_id=document_id,
            research_id=research_id,
            original_filename=original_filename
        )

    else:
        raise ValueError("Unsupported file format.")

    if not documents:
        raise ValueError(
            "No readable text found in the document."
        )

    chunks = split_documents(documents)

    if not chunks:
        raise ValueError(
            "No usable text chunks were created."
        )

    add_documents(chunks)

    return {
        "file_name": original_filename,
        "stored_file_name": file_path.name,
        "document_id": document_id,
        "research_id": research_id,
        "total_pages_or_sections": len(documents),
        "total_chunks": len(chunks),
        "status": "success"
    }


def process_uploaded_file(uploaded_file, research_id):
    original_filename = Path(uploaded_file.name).name

    document_id = str(uuid4())

    file_path = save_uploaded_file(uploaded_file)

    return process_file(
        file_path=file_path,
        original_filename=original_filename,
        research_id=research_id,
        document_id=document_id
    )


def process_uploaded_files(uploaded_files, research_id):
    results = []

    for uploaded_file in uploaded_files:
        try:
            result = process_uploaded_file(
                uploaded_file,
                research_id
            )

            results.append(result)

        except Exception as error:
            results.append({
                "file_name": uploaded_file.name,
                "status": "failed",
                "error": str(error)
            })

    return results
