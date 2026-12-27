from typing import List
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
_model: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    """Load the SentenceTransformer model once and reuse it."""
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Generate normalized embeddings for a list of document chunks."""
    model = get_embedding_model()
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return vectors.tolist()


def embed_query(query: str) -> List[float]:
    """Generate a normalized embedding for a single user query."""
    model = get_embedding_model()
    vector = model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
    return vector.tolist()