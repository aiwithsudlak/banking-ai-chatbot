from pathlib import Path
from uuid import UUID, uuid5

from transformers import PreTrainedTokenizerFast

from banking_ai_chatbot.rag.embeddings import EmbeddingService
from banking_ai_chatbot.rag.vector_store import VectorStore
from banking_ai_chatbot.rag.ingestion.chunker import chunk_document
from banking_ai_chatbot.rag.ingestion.identifiers import generate_document_id
from banking_ai_chatbot.rag.ingestion.hashing import calculate_content_hash
from banking_ai_chatbot.rag.ingestion.parser import parse_markdown
from banking_ai_chatbot.rag.state.chunk_repository import (
    ChunkRecord,
    ChunkRepository,
)
from banking_ai_chatbot.rag.state.document_repository import (
    DocumentRepository,
)


def ingest_document(
    document_path: Path,
    source_path: str,
    tokenizer: PreTrainedTokenizerFast,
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

        raise ValueError(
            "Document already exists with different content. "
            "Document updates will be handled in the next phase."
        )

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

    vector_store.create_collection()

    for chunk, embedding in zip(chunks, embeddings):
        chunk_id = str(
            uuid5(
                UUID(document_id),
                f"{content_hash}:{chunk.chunk_index}",
            )
        )

        heading_path = " > ".join(chunk.heading_path)

        vector_store.upsert_point(
            point_id=chunk_id,
            vector=embedding,
            payload={
                "document_id": document_id,
                "source_path": source_path,
                "content": chunk.content,
                "heading_path": heading_path,
                "chunk_index": chunk.chunk_index,
                "content_hash": content_hash,
            },
        )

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

    return len(chunks)
