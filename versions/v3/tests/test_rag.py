from pathlib import Path
from types import SimpleNamespace

from lala_chatbot_v3.rag.ingestion.discovery import discover_documents
from lala_chatbot_v3.rag.ingestion.parser import parse_markdown
from lala_chatbot_v3.rag.ingestion.pipeline import RAGPipeline, run_ingestion
from lala_chatbot_v3.rag.state.chunk_repository import ChunkRepository
from lala_chatbot_v3.rag.state.database import Database
from lala_chatbot_v3.rag.vector_store import VectorStore


class FakeTokenizer:
    is_fast = True

    def __call__(self, text: str, **_kwargs):
        return {
            "input_ids": list(range(len(text))),
            "offset_mapping": [(index, index + 1) for index in range(len(text))],
        }


class FakeEmbeddingService:
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * 384 for _ in texts]

    def embed_query(self, _query: str) -> list[float]:
        return [0.1] * 384


class FakeVectorStore:
    def __init__(self):
        self.points = {}

    def create_collection(self):
        return None

    def upsert_point(self, point_id: str, vector: list[float], payload: dict):
        self.points[point_id] = SimpleNamespace(payload=payload, score=0.83)

    def delete_points(self, point_ids: list[str]):
        for point_id in point_ids:
            self.points.pop(point_id, None)

    def search(self, query_vector: list[float], limit: int = 5):
        assert len(query_vector) == 384
        return list(self.points.values())[:limit]

    def close(self):
        return None


def test_parser_removes_yaml_front_matter():
    parsed = parse_markdown(
        "---\ntitle: Savings\npolicy_status: demo_only\n---\n"
        "# Savings\n\nAsk a banker to open the account.\n"
    )

    assert len(parsed.sections) == 1
    assert parsed.sections[0].heading == "Savings"
    assert "policy_status" not in parsed.sections[0].content
    assert "Ask a banker" in parsed.sections[0].content


def test_discovery_skips_project_readmes_and_v2_instructions(tmp_path: Path):
    (tmp_path / "01_policy.md").write_text("# Policy\nText.", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Internal notes", encoding="utf-8")
    (tmp_path / "V2_GROQ_RAG_INTEGRATION.md").write_text(
        "# Developer notes", encoding="utf-8"
    )

    documents = discover_documents(tmp_path)

    assert [document.source_path for document in documents] == ["01_policy.md"]


def test_ingestion_indexes_policy_docs_and_skips_unchanged_files(tmp_path: Path):
    knowledge_base = tmp_path / "knowledge"
    knowledge_base.mkdir()
    (knowledge_base / "02_savings_accounts.md").write_text(
        "---\ntitle: Savings\n---\n# Savings\n\nAsk a banker to open the account.",
        encoding="utf-8",
    )
    (knowledge_base / "README.md").write_text(
        "# Internal notes", encoding="utf-8"
    )
    database = Database(tmp_path / "state.sqlite")
    vector_store = FakeVectorStore()

    first = run_ingestion(
        knowledge_base_dir=knowledge_base,
        db=database,
        tokenizer=FakeTokenizer(),
        embedding_service=FakeEmbeddingService(),
        vector_store=vector_store,
    )
    second = run_ingestion(
        knowledge_base_dir=knowledge_base,
        db=database,
        tokenizer=FakeTokenizer(),
        embedding_service=FakeEmbeddingService(),
        vector_store=vector_store,
    )

    assert first.added_count == 1
    assert first.failed_count == 0
    assert len(vector_store.points) == 1
    payload = next(iter(vector_store.points.values())).payload
    assert payload["source_path"] == "02_savings_accounts.md"
    assert "title: Savings" not in payload["content"]
    assert second.unchanged_count == 1
    assert second.added_count == 0
    assert ChunkRepository(database).count() == 1


def test_rag_pipeline_formats_cited_retrieval_context():
    store = FakeVectorStore()
    store.upsert_point(
        "policy-chunk",
        [0.1] * 384,
        {
            "source_path": "02_savings_accounts.md",
            "heading_path": "Opening an account",
            "content": "Ask a banker to open the account.",
        },
    )
    pipeline = RAGPipeline(
        embedding_service=FakeEmbeddingService(),
        vector_store=store,
    )

    results, context = pipeline.build_context("How do I open a savings account?")

    assert len(results) == 1
    assert "[Source 1: 02_savings_accounts.md" in context
    assert "Ask a banker" in context


def test_vector_search_rejects_low_similarity_hits():
    class FakeQdrantClient:
        def collection_exists(self, _collection_name: str) -> bool:
            return True

        def query_points(self, **parameters):
            self.parameters = parameters
            return SimpleNamespace(points=[])

    store = VectorStore.__new__(VectorStore)
    store.client = FakeQdrantClient()

    store.search([0.1] * 384)

    assert store.client.parameters["score_threshold"] == 0.6
