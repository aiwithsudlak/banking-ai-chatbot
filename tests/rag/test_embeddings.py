import pytest

from banking_ai_chatbot.rag.embeddings import EmbeddingService


@pytest.fixture(scope="module")
def embedding_service():
    return EmbeddingService()


def test_embed_documents_returns_384_dimensions(embedding_service):
    texts = [
        "Lala Bank provides savings accounts.",
        "Customers can withdraw cash using ATMs.",
    ]

    vectors = embedding_service.embed_documents(texts)

    assert len(vectors) == 2
    assert len(vectors[0]) == 384
    assert len(vectors[1]) == 384


def test_embed_query_returns_384_dimensions(embedding_service):
    vector = embedding_service.embed_query("How can I withdraw cash?")

    assert len(vector) == 384


def test_empty_documents_returns_empty_list(embedding_service):
    assert embedding_service.embed_documents([]) == []


def test_empty_query_raises_error(embedding_service):
    with pytest.raises(ValueError, match="Query cannot be empty"):
        embedding_service.embed_query("   ")
