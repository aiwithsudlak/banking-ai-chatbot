from uuid import UUID

from qdrant_client import QdrantClient, models

from .config.config import settings

COLLECTION_NAME = settings.collection_name
VECTOR_SIZE = settings.embedding_dimension


class VectorStore:
    def __init__(self, storage_path: str | None = None):
        self.client = QdrantClient(
            path=str(storage_path or settings.qdrant_path)
        )

    def create_collection(self):
        if self.client.collection_exists(COLLECTION_NAME):
            return

        self.client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )

    def upsert_point(
        self,
        point_id: str,
        vector: list[float],
        payload: dict,
    ) -> None:
        UUID(point_id)

        if len(vector) != VECTOR_SIZE:
            raise ValueError(f"Expected {VECTOR_SIZE} dimensions, got {len(vector)}")

        self.client.upsert(
            collection_name=COLLECTION_NAME,
            points=[
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            ],
            wait=True,
        )

    def search(
        self,
        query_vector: list[float],
        limit: int = 5,
        score_threshold: float | None = settings.minimum_similarity_score,
    ) -> list:
        if len(query_vector) != VECTOR_SIZE:
            raise ValueError(
                f"Expected {VECTOR_SIZE} dimensions, got {len(query_vector)}"
            )

        if limit <= 0:
            raise ValueError("Limit must be greater than zero.")

        if not self.client.collection_exists(COLLECTION_NAME):
            return []

        return self.client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=limit,
            with_payload=True,
            score_threshold=score_threshold,
        ).points

    def count(self) -> int:
        if not self.client.collection_exists(COLLECTION_NAME):
            return 0
        info = self.client.get_collection(COLLECTION_NAME)
        return info.points_count or 0

    def delete_points(self, point_ids: list[str]) -> None:
        """Delete multiple points from the Qdrant collection."""

        if not point_ids:
            return

        for point_id in point_ids:
            UUID(point_id)

        if not self.client.collection_exists(COLLECTION_NAME):
            return

        self.client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=models.PointIdsList(
                points=list(point_ids),
            ),
            wait=True,
        )

    def close(self):
        self.client.close()
