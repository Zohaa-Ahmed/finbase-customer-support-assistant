import os
from typing import List, Dict, Any, Optional
import chromadb
from app.services.embeddings import embed_texts, embed_query

COLLECTION_NAME = "finbase_knowledge_base"


class VectorStore:
    def __init__(self, persist_dir: Optional[str] = None):
        self.persist_dir = persist_dir or os.getenv("VECTOR_DB_PATH", "./vector_store")
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return self.collection.count()

    def clear(self) -> None:
        self.client.delete_collection(name=COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def index_chunks(self, chunks: List[Dict[str, Any]], batch_size: int = 100) -> int:
        """Embed and upsert chunks in batches (prevents duplicate indexing)."""
        total = len(chunks)
        for i in range(0, total, batch_size):
            batch = chunks[i : i + batch_size]
            ids = [c["id"] for c in batch]
            texts = [c["text"] for c in batch]
            metadatas = [c["metadata"] for c in batch]
            embeddings = embed_texts(texts)

            self.collection.upsert(
                ids=ids,
                documents=texts,
                metadatas=metadatas,
                embeddings=embeddings,
            )
        return self.collection.count()

    def search(
        self,
        query: str,
        top_k: int = 4,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Query ChromaDB and return ranked chunks with cosine similarity scores."""
        query_embedding = embed_query(query)
        where_filter = {"category": category} if category else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        hits = []
        if not results["documents"] or not results["documents"][0]:
            return hits

        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # Chroma cosine distance = 1 - cosine_similarity
            similarity = round(1.0 - dist, 4)
            hits.append(
                {
                    "text": doc,
                    "metadata": meta,
                    "similarity": similarity,
                }
            )
        return hits