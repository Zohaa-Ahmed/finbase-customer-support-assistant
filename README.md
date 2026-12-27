# FinBase AI Customer Support Assistant (RAG)

An AI-powered FinTech Customer Support Assistant built with Retrieval-Augmented Generation (RAG) that answers customer queries strictly from six official FinBase financial policy documents, complete with verified source citations, conversation memory, and hallucination safeguards.

## Live Demo & Deliverables
- **Live Application URL:** *(Add your Vercel URL after deployment)*
- **Backend API Docs:** *(Add your Render URL + `/docs`)*
- **Explanation Video:** *(Add your ≤5-minute video link)*

## System Architecture

```mermaid
flowchart LR
    A[6 FinBase Policy PDFs] --> B[PyMuPDF + pdfplumber]
    B --> C[Preprocessing & ₹ Symbol Fix]
    C --> D[Recursive Chunking 700/100]
    D --> E[all-MiniLM-L6-v2 Embeddings]
    E --> F[(ChromaDB Persistent Store)]

    U[Customer Query] --> R[Follow-up Query Rewriter]
    R --> K[Category Router + Cosine Search]
    F --> K
    K -->|Similarity >= 0.35| L[Gemini 3.5 Flash Lite Grounded Prompt]
    K -->|Below Threshold| X[Safe Abstention]
    L --> M[Answer + Verified Metadata Citations]
    M --> UI[React Vite Support UI]