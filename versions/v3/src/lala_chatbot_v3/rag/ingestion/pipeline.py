import logging
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from transformers import AutoTokenizer

from ..embeddings import EmbeddingService
from ..state.chunk_repository import ChunkRecord, ChunkRepository
from ..state.database import Database
from ..state.document_repository import DocumentRepository
from ..state.ingestion_repository import IngestionRunRepository
from ..vector_store import VectorStore
from .chunker import chunk_document
from .hashing import calculate_content_hash
from .identifiers import generate_document_id
from .parser import parse_markdown
from .scanner import DEFAULT_KNOWLEDGE_BASE_DIR, KnowledgeBaseScanner

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class IngestionReport:
    """Summary of a knowledge-base ingestion run."""

    run_id: str
    added_count: int
    modified_count: int
    deleted_count: int
    unchanged_count: int
    failed_count: int


def _replace_document_chunks(
    *,
    document_id: str,
    source_path: str,
    content_hash: str,
    chunks: Iterable,
    embeddings: list[list[float]],
    vector_store: VectorStore,
    document_repository: DocumentRepository,
    chunk_repository: ChunkRepository,
) -> int:
    chunks = list(chunks)

    if not chunks:
        raise ValueError(f"No chunks generated for document: {source_path}")

    if len(embeddings) != len(chunks):
        raise ValueError("Embedding count does not match chunk count.")

    vector_store.create_collection()

    old_chunks = chunk_repository.list_by_document(document_id)
    old_point_ids = [
        chunk.qdrant_point_id
        for chunk in old_chunks
        if chunk.document_id == document_id
    ]

    new_point_ids: list[str] = []

    try:
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            chunk_id = str(
                uuid5(
                    UUID(document_id),
                    f"{content_hash}:{chunk.chunk_index}",
                )
            )
            new_point_ids.append(chunk_id)

            vector_store.upsert_point(
                point_id=chunk_id,
                vector=embedding,
                payload={
                    "document_id": document_id,
                    "source_path": source_path,
                    "content": chunk.content,
                    "heading_path": " > ".join(chunk.heading_path),
                    "chunk_index": chunk.chunk_index,
                    "content_hash": content_hash,
                },
            )

        if old_point_ids:
            vector_store.delete_points(old_point_ids)

        chunk_repository.delete_by_document(document_id)

        for chunk, embedding in zip(chunks, embeddings, strict=True):
            chunk_id = str(
                uuid5(
                    UUID(document_id),
                    f"{content_hash}:{chunk.chunk_index}",
                )
            )
            heading_path = " > ".join(chunk.heading_path)
            chunk_repository.create(
                ChunkRecord(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    content_hash=content_hash,
                    heading_path=heading_path,
                    chunk_index=chunk.chunk_index,
                    token_count=chunk.token_count,
                    qdrant_point_id=chunk_id,
                )
            )

        document_repository.mark_indexed(
            document_id=document_id,
            content_hash=content_hash,
        )
    except Exception:
        if new_point_ids:
            vector_store.delete_points(new_point_ids)
        raise

    return len(chunks)


def delete_document(
    document_id: str,
    *,
    vector_store: VectorStore,
    document_repository: DocumentRepository,
    chunk_repository: ChunkRepository,
) -> None:
    """Remove one document's chunks and mark it deleted."""

    old_chunks = chunk_repository.list_by_document(document_id)
    point_ids = [chunk.qdrant_point_id for chunk in old_chunks]

    if point_ids:
        vector_store.delete_points(point_ids)

    chunk_repository.delete_by_document(document_id)
    document_repository.mark_deleted(document_id)


def retrieve(
    query: str,
    *,
    embedding_service: EmbeddingService,
    vector_store: VectorStore,
    limit: int = 5,
) -> list:
    """Embed a question and retrieve the most relevant knowledge chunks."""

    query_vector = embedding_service.embed_query(query)
    return vector_store.search(query_vector=query_vector, limit=limit)


def format_retrieved_context(results: Iterable[Any]) -> str:
    """Format retrieval hits as evidence for grounded LLM generation."""

    chunks = []
    for index, result in enumerate(results, start=1):
        payload = getattr(result, "payload", None) or {}
        source_path = payload.get("source_path", "unknown")
        heading_path = payload.get("heading_path", "")
        content = payload.get("content", "")

        if not content:
            continue

        heading = f" | Heading: {heading_path}" if heading_path else ""
        chunks.append(f"[Source {index}: {source_path}{heading}]\n{content}")

    return "\n\n".join(chunks)


class RAGPipeline:
    """Retrieve relevant banking knowledge and prepare it for inference."""

    def __init__(
        self,
        *,
        embedding_service: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
        limit: int = 5,
    ) -> None:
        self.embedding_service = embedding_service or EmbeddingService()
        self.vector_store = vector_store or VectorStore()
        self.limit = limit

    def retrieve(self, query: str) -> list[Any]:
        if not query.strip():
            raise ValueError("Query cannot be empty.")

        return retrieve(
            query,
            embedding_service=self.embedding_service,
            vector_store=self.vector_store,
            limit=self.limit,
        )

    def build_context(self, query: str) -> tuple[list[Any], str]:
        results = self.retrieve(query)
        return results, format_retrieved_context(results)


def run_ingestion(
    *,
    knowledge_base_dir: Path | None = None,
    db: Database | None = None,
    tokenizer: Any | None = None,
    embedding_service: EmbeddingService | None = None,
    vector_store: VectorStore | None = None,
) -> IngestionReport:
    """Scan and reconcile the Markdown knowledge base."""

    db = db or Database()
    db.initialize()

    document_repository = DocumentRepository(db)
    chunk_repository = ChunkRepository(db)
    ingestion_repository = IngestionRunRepository(db)

    run = ingestion_repository.start()
    owns_vector_store = vector_store is None
    failed = 0
    try:
        scanner = KnowledgeBaseScanner(
            knowledge_base_dir or DEFAULT_KNOWLEDGE_BASE_DIR,
            document_repository,
        )
        report = scanner.scan()
        has_changes = bool(
            report.changes.added
            or report.changes.modified
            or report.changes.deleted
        )

        if has_changes and vector_store is None:
            vector_store = VectorStore()

        if report.changes.added or report.changes.modified:
            tokenizer = tokenizer or AutoTokenizer.from_pretrained(
                "BAAI/bge-small-en-v1.5",
                local_files_only=True,
            )
            embedding_service = embedding_service or EmbeddingService()

        for change in report.changes.added + report.changes.modified:
            try:
                ingest_document(
                    document_path=change.document.absolute_path,
                    source_path=change.document.source_path,
                    tokenizer=tokenizer,
                    embedding_service=embedding_service,
                    vector_store=vector_store,
                    document_repository=document_repository,
                    chunk_repository=chunk_repository,
                )
            except Exception:
                logger.exception(
                    "Unable to ingest knowledge-base document %s",
                    change.document.source_path,
                )
                failed += 1

        for deleted in report.changes.deleted:
            try:
                delete_document(
                    deleted.document_id,
                    vector_store=vector_store,
                    document_repository=document_repository,
                    chunk_repository=chunk_repository,
                )
            except Exception:
                logger.exception(
                    "Unable to remove deleted knowledge-base document %s",
                    deleted.source_path,
                )
                failed += 1

        ingestion_repository.complete(
            run.run_id,
            added=len(report.changes.added),
            modified=len(report.changes.modified),
            deleted=len(report.changes.deleted),
            unchanged=len(report.changes.unchanged),
            failed=failed,
        )

        return IngestionReport(
            run_id=run.run_id,
            added_count=len(report.changes.added),
            modified_count=len(report.changes.modified),
            deleted_count=len(report.changes.deleted),
            unchanged_count=len(report.changes.unchanged),
            failed_count=failed,
        )
    except Exception as exc:
        ingestion_repository.fail(run.run_id, str(exc))
        raise
    finally:
        if owns_vector_store and vector_store is not None:
            vector_store.close()


def ingest_document(
    document_path: Path,
    source_path: str,
    tokenizer: Any,
    embedding_service: EmbeddingService,
    vector_store: VectorStore,
    document_repository: DocumentRepository,
    chunk_repository: ChunkRepository,
) -> int:
    """Ingest one Markdown document into Qdrant and SQLite."""

    markdown_text = document_path.read_text(encoding="utf-8")
    content_hash = calculate_content_hash(markdown_text)

    document_id = generate_document_id(source_path)

    existing_document = document_repository.get_by_path(source_path)

    if existing_document:
        if existing_document.content_hash == content_hash:
            return 0
        document_id = existing_document.document_id
    else:
        document_repository.create(
            source_path=source_path,
            document_id=document_id,
        )

    parsed_document = parse_markdown(markdown_text)

    chunks = chunk_document(
        parsed_document,
        tokenizer,
    )

    if not chunks:
        raise ValueError(f"No chunks generated for document: {source_path}")

    embeddings = embedding_service.embed_documents([chunk.content for chunk in chunks])

    if len(embeddings) != len(chunks):
        raise ValueError("Embedding count does not match chunk count.")

    if existing_document:
        return _replace_document_chunks(
            document_id=document_id,
            source_path=source_path,
            content_hash=content_hash,
            chunks=chunks,
            embeddings=embeddings,
            vector_store=vector_store,
            document_repository=document_repository,
            chunk_repository=chunk_repository,
        )

    vector_store.create_collection()
    return _replace_document_chunks(
        document_id=document_id,
        source_path=source_path,
        content_hash=content_hash,
        chunks=chunks,
        embeddings=embeddings,
        vector_store=vector_store,
        document_repository=document_repository,
        chunk_repository=chunk_repository,
    )
