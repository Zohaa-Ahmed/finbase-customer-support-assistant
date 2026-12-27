from app.services.document_loader import load_all_pdfs
from app.services.preprocessing import preprocess_documents
from app.services.chunking import chunk_documents
from app.services.vector_store import VectorStore


def main():
    print("1. Loading PDFs...")
    raw_docs = load_all_pdfs("data")

    print("2. Preprocessing text...")
    cleaned_docs = preprocess_documents(raw_docs)
    print(f"   Cleaned pages: {len(cleaned_docs)}")

    print("3. Chunking documents...")
    chunks = chunk_documents(cleaned_docs, chunk_size=700, chunk_overlap=100)
    print(f"   Total chunks created: {len(chunks)}")

    print("4. Indexing into ChromaDB (first run downloads all-MiniLM-L6-v2 ~90MB)...")
    store = VectorStore()
    store.clear()
    total_indexed = store.index_chunks(chunks)
    print(f"   Successfully indexed {total_indexed} chunks in {store.persist_dir}\n")

    # Quick retrieval smoke test across all 6 PDFs
    test_queries = [
        ("What is the minimum FD deposit?", "sample_1.pdf"),
        ("How long does UPI auto-reversal take?", "sample_2.pdf"),
        ("What is the Neo credit card cashback?", "sample_3.pdf"),
        ("Is the FinBase savings account zero balance?", "sample_4.pdf"),
        ("What is the personal loan foreclosure charge?", "sample_5.pdf"),
        ("Which documents are accepted for KYC?", "sample_6.pdf"),
    ]

    print("5. Retrieval Smoke Test:")
    for q, expected in test_queries:
        results = store.search(q, top_k=2)
        top = results[0] if results else None
        if top:
            src = top["metadata"]["source"]
            sec = top["metadata"].get("section", "N/A")
            sim = top["similarity"]
            status = "PASS" if src == expected else "CHECK"
            print(f"   [{status}] Q: {q}")
            print(f"          Top hit: {src} (p.{top['metadata']['page']}, sim={sim}) | {sec}")
        else:
            print(f"   [FAIL] Q: {q} -> No results")


if __name__ == "__main__":
    main()