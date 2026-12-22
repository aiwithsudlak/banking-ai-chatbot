import pytest
from qdrant_client import models
from uuid import uuid4

from banking_ai_chatbot.rag.vector_store import (
    COLLECTION_NAME,
    VECTOR_SIZE,
    VectorStore,
)


@pytest.fixture
def vector_store(tmp_path):
    store = VectorStore(storage_path=str(tmp_path / "qdrant"))
    yield store
    store.close()


def test_create_collection(vector_store):
    vector_store.create_collection()

    assert vector_store.client.collection_exists(COLLECTION_NAME)


def test_collection_has_correct_vector_size(vector_store):
    vector_store.create_collection()

    info = vector_store.client.get_collection(COLLECTION_NAME)

    assert info.config.params.vectors.size == VECTOR_SIZE
    assert VECTOR_SIZE == 384


def test_collection_uses_cosine_distance(vector_store):
    vector_store.create_collection()

    info = vector_store.client.get_collection(COLLECTION_NAME)

    assert info.config.params.vectors.distance == models.Distance.COSINE


def test_create_collection_is_idempotent(vector_store):
    vector_store.create_collection()
    vector_store.create_collection()

    collections = vector_store.client.get_collections().collections
    collection_names = [collection.name for collection in collections]

    assert collection_names.count(COLLECTION_NAME) == 1


def test_upsert_and_retrieve_point(vector_store):
    vector_store.create_collection()

    point_id = str(uuid4())
    vector = [0.1] * VECTOR_SIZE
    payload = {
        "document_id": "doc-001",
        "chunk_id": "chunk-001",
        "content": "ATM cash withdrawal rules.",
        "heading_path": ["Accounts", "ATM"],
    }

    vector_store.upsert_point(point_id, vector, payload)

    results = vector_store.search(vector, limit=1)

    assert len(results) == 1
    assert results[0].id == point_id
    assert results[0].payload == payload


def test_upsert_rejects_invalid_vector_dimensions(vector_store):
    vector_store.create_collection()

    with pytest.raises(ValueError, match="Expected 384 dimensions"):
        vector_store.upsert_point(
            str(uuid4()),
            [0.1] * 100,
            {},
        )


def test_search_rejects_invalid_vector_dimensions(vector_store):
    vector_store.create_collection()

    with pytest.raises(ValueError, match="Expected 384 dimensions"):
        vector_store.search([0.1] * 100)


def test_search_rejects_invalid_limit(vector_store):
    vector_store.create_collection()

    with pytest.raises(ValueError, match="Limit must be greater than zero"):
        vector_store.search([0.1] * VECTOR_SIZE, limit=0)


def test_upsert_updates_existing_point(vector_store):
    vector_store.create_collection()

    point_id = str(uuid4())

    vector_store.upsert_point(
        point_id,
        [0.1] * VECTOR_SIZE,
        {"content": "Old content"},
    )

    vector_store.upsert_point(
        point_id,
        [0.2] * VECTOR_SIZE,
        {"content": "Updated content"},
    )

    results = vector_store.search([0.2] * VECTOR_SIZE, limit=1)

    assert len(results) == 1
    assert results[0].payload["content"] == "Updated content"
