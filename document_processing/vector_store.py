
from langchain_chroma import Chroma

from config import CHROMA_PATH, RETRIEVAL_TOP_K
from document_processing.embeddings import get_embeddings


def get_vector_store():
    return Chroma(
        collection_name="researchassistance_documents",
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_PATH)
    )


def add_documents(documents):
    if not documents:
        return None

    vector_store = get_vector_store()

    return vector_store.add_documents(documents)


def search_documents(
    query,
    k=RETRIEVAL_TOP_K,
    research_id=None,
    document_id=None
):
    if not research_id:
        raise ValueError(
            "A research_id is required for scoped document retrieval."
        )

    vector_store = get_vector_store()

    if document_id:
        metadata_filter = {
            "$and": [
                {"research_id": {"$eq": str(research_id)}},
                {"document_id": {"$eq": str(document_id)}}
            ]
        }
    else:
        metadata_filter = {
            "research_id": {"$eq": str(research_id)}
        }

    return vector_store.similarity_search(
        query,
        k=k,
        filter=metadata_filter
    )


def delete_documents(
    source=None,
    document_id=None,
    research_id=None
):
    vector_store = get_vector_store()

    if document_id and research_id:
        filter_condition = {
            "$and": [
                {"research_id": {"$eq": str(research_id)}},
                {"document_id": {"$eq": str(document_id)}}
            ]
        }

    elif document_id:
        filter_condition = {
            "document_id": {"$eq": str(document_id)}
        }

    elif research_id:
        filter_condition = {
            "research_id": {"$eq": str(research_id)}
        }

    elif source:
        filter_condition = {
            "source": {"$eq": str(source)}
        }

    else:
        raise ValueError(
            "Provide a source, document_id or research_id to delete."
        )

    vector_store.delete(
        where=filter_condition
    )
