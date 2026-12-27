import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.routes.chat import router as chat_router, retriever_service
from app.services.document_loader import load_all_pdfs
from app.services.preprocessing import preprocess_documents
from app.services.chunking import chunk_documents

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure vector store is populated on startup (important for cloud deployment)
    if retriever_service.vector_store.count() == 0:
        print("Vector store is empty. Building index from data/...")
        raw_docs = load_all_pdfs("data")
        cleaned = preprocess_documents(raw_docs)
        chunks = chunk_documents(cleaned, chunk_size=700, chunk_overlap=100)
        retriever_service.vector_store.index_chunks(chunks)
        print(f"Indexed {retriever_service.vector_store.count()} chunks.")
    yield


app = FastAPI(
    title="FinBase Customer Support Assistant API",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = os.getenv("FRONTEND_URL", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in allowed_origins] + ["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "message": "FinBase Customer Support Assistant API is running",
        "indexed_chunks": retriever_service.vector_store.count(),
    }   