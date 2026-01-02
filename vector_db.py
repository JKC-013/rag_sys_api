from qdrant_client import QdrantClient
import os
from qdrant_client.models import VectorParams, Distance, PointStruct, Filter, FieldCondition, MatchValue
import logging

logger = logging.getLogger("chatbot_api")

class QdrantStorage:
    def __init__(self):
        url = os.getenv("QDRANT_URL", "http://localhost:6333")
        api_key = os.getenv("QDRANT_API_KEY")
        self.client = QdrantClient(url=url, api_key=api_key, timeout=30)
        self.collection = "docs"
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=3072, distance=Distance.COSINE),
            )
        
        # Ensure source index exists for deletion filtering
        # We catch exceptions in case it already exists or if there's a transient error
        try:
            self.client.create_payload_index(
                collection_name=self.collection,
                field_name="source",
                field_schema="keyword",
            )
        except Exception:
            pass

    def delete_by_source(self, source: str):
        """
        Deletes all points belonging to a specific source.
        """
        logger.info(f"Qdrant: Attempting to delete points for source: '{source}'")
        
        result = self.client.delete(
            collection_name=self.collection,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="source",
                        match=MatchValue(value=source)
                    )
                ]
            )
        )
        logger.info(f"Qdrant delete result status: {result}")

    def upsert(self, ids, vectors, payloads):
        # Using string IDs (UUIDs) instead of hashing to avoid collisions and int limits
        points = [PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i]) for i in range(len(ids))]
        self.client.upsert(self.collection, points=points)

    def search(self, query_vector, top_k: int = 5):
        results = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            with_payload=True,
            limit=top_k
        ).points
        contexts = []
        sources = set()

        for r in results:
            payload = getattr(r, "payload", None) or {}
            text = payload.get("text", "")
            source = payload.get("source", "")
            if text:
                contexts.append(text)
                sources.add(source)

        logger.info(f"Qdrant Search: Found {len(contexts)} chunks from sources: {list(sources)}")
        return {"contexts": contexts, "sources": list(sources)}
