from sentence_transformers import SentenceTransformer

from .config.config import settings

QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


class EmbeddingService:
    def __init__(self):
        self.model = SentenceTransformer(
            settings.embedding_model,
            device=settings.embedding_device,
            local_files_only=True,
        )

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        if not texts:
            return []

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=settings.normalize_embeddings,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        if not query.strip():
            raise ValueError("Query cannot be empty.")

        embedding = self.model.encode(
            QUERY_INSTRUCTION + query,
            normalize_embeddings=settings.normalize_embeddings,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        return embedding.tolist()
