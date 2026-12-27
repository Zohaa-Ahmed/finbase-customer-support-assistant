from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_documents(
    records: List[Dict[str, Any]],
    chunk_size: int = 700,
    chunk_overlap: int = 100,
) -> List[Dict[str, Any]]:
    """Split cleaned page records into overlapping chunks with full source metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = []
    chunk_counter = 0

    for record in records:
        splits = splitter.split_text(record["text"])
        for idx, chunk_text in enumerate(splits):
            if len(chunk_text.strip()) < 30:
                continue

            chunk_counter += 1
            metadata = dict(record["metadata"])
            metadata["chunk_index"] = idx

            chunks.append(
                {
                    "id": f"{metadata['source']}_p{metadata['page']}_c{chunk_counter}",
                    "text": chunk_text.strip(),
                    "metadata": metadata,
                }
            )

    return chunks