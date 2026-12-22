from uuid import uuid4

import pytest

from banking_ai_chatbot.rag.embeddings import EmbeddingService
from banking_ai_chatbot.rag.vector_store import VectorStore


@pytest.fixture(scope="module")
def embedding_service():
    return EmbeddingService()


@pytest.fixture
def vector_store(tmp_path):
    store = VectorStore(storage_path=str(tmp_path / "qdrant"))
    store.create_collection()

    yield store

    store.close()


def test_semantic_search_retrieves_relevant_banking_content(
    embedding_service,
    vector_store,
):
    documents = [
        {
            "content": (
                "Customers can withdraw cash using "
                "their debit card at any supported ATM."
            ),
            "heading_path": ["Banking", "ATM Services"],
        },
        {
            "content": (
                "Customers must complete KYC verification to open a savings account."
            ),
            "heading_path": ["Banking", "KYC"],
        },
        {
            "content": (
                "Lala Bank offers savings accounts with "
                "applicable minimum balance requirements."
            ),
            "heading_path": ["Banking", "Savings Accounts"],
        },
    ]

    vectors = embedding_service.embed_documents(
        [document["content"] for document in documents]
    )

    for document, vector in zip(documents, vectors, strict=True):
        vector_store.upsert_point(
            point_id=str(uuid4()),
            vector=vector,
            payload=document,
        )

    query = "How can I get cash from an ATM?"

    query_vector = embedding_service.embed_query(query)

    results = vector_store.search(
        query_vector=query_vector,
        limit=3,
    )

    assert len(results) == 3

    assert "ATM" in results[0].payload["content"]

    assert results[0].score > results[1].score


pipeline.py
