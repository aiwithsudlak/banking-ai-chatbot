from dataclasses import dataclass
from pathlib import Path


# Repository root
PROJECT_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True, slots=True)
class RAGSettings:
    """Configuration for Lala Bank's RAG pipeline."""

    # Data
    knowledge_base_dir: Path
    qdrant_path: Path

    # Vector database
    collection_name: str
    embedding_dimension: int

    # Embeddings
    embedding_model: str
    embedding_device: str
    normalize_embeddings: bool

    # Structural chunking
    target_chunk_tokens: int
    max_chunk_tokens: int

    # Processing
    embedding_batch_size: int

    # Pipeline versioning
    chunker_version: int

    def validate(self) -> None:
        if not self.knowledge_base_dir.exists():
            raise FileNotFoundError(
                f"Knowledge base not found: {self.knowledge_base_dir}"
            )

        if self.embedding_dimension != 384:
            raise ValueError("Unexpected embedding dimension.")

        if self.target_chunk_tokens <= 0:
            raise ValueError("Target chunk size must be positive.")

        if self.max_chunk_tokens < self.target_chunk_tokens:
            raise ValueError("Maximum chunk size is too small.")

        if self.max_chunk_tokens > 450:
            raise ValueError(
                "BGE-small has a 512-token sequence limit; "
                "keep chunk content below that limit."
            )

        if self.embedding_batch_size <= 0:
            raise ValueError("Batch size must be positive.")


settings = RAGSettings(
    knowledge_base_dir=PROJECT_ROOT / "data" / "knowledge_base",
    qdrant_path=PROJECT_ROOT / "data" / "qdrant",
    collection_name="lala_bank_bge_small_v1",
    embedding_dimension=384,
    embedding_model="BAAI/bge-small-en-v1.5",
    embedding_device="cpu",
    normalize_embeddings=True,
    target_chunk_tokens=350,
    max_chunk_tokens=450,
    embedding_batch_size=16,
    chunker_version=1,
)

settings.validate()
