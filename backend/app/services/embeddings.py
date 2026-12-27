import os
import time
from typing import List
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

EMBEDDING_MODEL_NAME = "gemini-embedding-001"
_client: genai.Client | None = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing in environment variables.")
        _client = genai.Client(api_key=api_key)
    return _client


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Generate embeddings for a batch of document chunks using Gemini API."""
    client = get_client()
    all_vectors: List[List[float]] = []

    # Batch 100 chunks per call (~11 calls total for all 6 PDFs)
    batch_size = 100
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        for attempt in range(3):
            try:
                result = client.models.embed_content(
                    model=EMBEDDING_MODEL_NAME,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type="RETRIEVAL_DOCUMENT",
                        output_dimensionality=768,
                    ),
                )
                all_vectors.extend([e.values for e in result.embeddings])
                break
            except Exception as e:
                if "429" in str(e) and attempt < 2:
                    time.sleep(10)
                else:
                    raise
        time.sleep(0.5)

    return all_vectors


def embed_query(query: str) -> List[float]:
    """Generate an embedding for a single customer query."""
    client = get_client()
    result = client.models.embed_content(
        model=EMBEDDING_MODEL_NAME,
        contents=query,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=768,
        ),
    )
    return result.embeddings[0].values