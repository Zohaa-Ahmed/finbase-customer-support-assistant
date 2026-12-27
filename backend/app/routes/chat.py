from typing import Dict, List
from fastapi import APIRouter, HTTPException
from app.schemas.chat_schema import ChatRequest, ChatResponse, SourceReference
from app.services.retriever import RetrieverService
from app.services.llm_service import LLMService, INSUFFICIENT_CONTEXT_MSG

router = APIRouter(prefix="/api", tags=["Chat"])

retriever_service = RetrieverService()
llm_service: LLMService | None = None
conversation_store: Dict[str, List[Dict[str, str]]] = {}


def get_llm_service() -> LLMService:
    global llm_service
    if llm_service is None:
        llm_service = LLMService()
    return llm_service


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    conv_id = request.conversation_id or "default"
    history = conversation_store.get(conv_id, [])

    try:
        llm = get_llm_service()
        search_query = llm.rewrite_followup_query(question, history) if history else question
        chunks = retriever_service.retrieve(query=search_query, top_k=4, min_similarity=0.35)

        if not chunks:
            answer = INSUFFICIENT_CONTEXT_MSG
            grounded = False
            sources = []
        else:
            answer = llm.generate_grounded_answer(question=search_query, retrieved_chunks=chunks)
            abstained = "couldn't find information" in answer.lower()
            grounded = not abstained

            # Deduplicate sources by (document, page, section)
            seen = set()
            sources = []
            if grounded:
                for c in chunks:
                    m = c["metadata"]
                    key = (m["source"], m["page"], m.get("section", "General Policy"))
                    if key not in seen:
                        seen.add(key)
                        sources.append(
                            SourceReference(
                                document=m["source"],
                                page=m["page"],
                                section=m.get("section", "General Policy"),
                                category=m.get("category", "general"),
                                similarity=c["similarity"],
                            )
                        )

        # Save to in-memory conversation history
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": answer})
        conversation_store[conv_id] = history[-10:]

        return ChatResponse(
            answer=answer,
            sources=sources,
            grounded=grounded,
            conversation_id=conv_id,
            rewritten_query=search_query if search_query != question else None,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@router.post("/chat/reset")
def reset_chat(conversation_id: str = "default"):
    conversation_store.pop(conversation_id, None)
    return {"status": "reset", "conversation_id": conversation_id}