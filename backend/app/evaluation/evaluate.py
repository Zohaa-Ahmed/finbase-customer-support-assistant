import json
import time
from pathlib import Path
from app.services.retriever import RetrieverService
from app.services.llm_service import LLMService

DATASET_PATH = Path(__file__).parent / "test_questions.json"
RESULTS_PATH = Path(__file__).parent / "evaluation_results.json"


def evaluate_retrieval(retriever: RetrieverService, dataset: list, top_k: int = 4, use_category_filter: bool = True):
    answerable = [q for q in dataset if q["answerable"]]
    precisions, recalls, rrs = [], [], []

    for item in answerable:
        hits = retriever.retrieve(
            query=item["question"],
            top_k=top_k,
            min_similarity=0.35,
            use_category_filter=use_category_filter,
        )
        expected_src = item["expected_source"]
        relevant_flags = [1 if h["metadata"]["source"] == expected_src else 0 for h in hits]

        # Precision@K: fraction of retrieved chunks from the expected document
        p_at_k = sum(relevant_flags) / len(hits) if hits else 0.0
        # Recall@K (document-level hit rate): 1 if expected document is retrieved in top-K
        r_at_k = 1.0 if any(relevant_flags) else 0.0
        # Reciprocal Rank
        rr = 0.0
        for rank, flag in enumerate(relevant_flags, start=1):
            if flag == 1:
                rr = 1.0 / rank
                break

        precisions.append(p_at_k)
        recalls.append(r_at_k)
        rrs.append(rr)

    return {
        "top_k": top_k,
        "use_category_filter": use_category_filter,
        "precision_at_k": round(sum(precisions) / len(precisions), 4),
        "recall_at_k": round(sum(recalls) / len(recalls), 4),
        "mrr": round(sum(rrs) / len(rrs), 4),
    }


def evaluate_end_to_end(retriever: RetrieverService, llm: LLMService, dataset: list):
    detailed = []
    answerable_correct = 0
    answerable_total = 0
    citation_correct = 0
    abstention_correct = 0
    unanswerable_total = 0

    for item in dataset:
        chunks = retriever.retrieve(query=item["question"], top_k=4, min_similarity=0.35)
        if not chunks:
            answer = "I couldn't find information about this in the provided FinBase knowledge base."
            abstained = True
            sources = []
        else:
         for attempt in range(3):
             try:
                 answer = llm.generate_grounded_answer(item["question"], chunks)
                 break
             except Exception as e:
                 if "429" in str(e) and attempt < 2:
                     print("    Rate limit hit, waiting 15s...")
                     time.sleep(15)
                 else:
                     raise
         abstained = "couldn't find information" in answer.lower()
         sources = list({c["metadata"]["source"] for c in chunks})

        if item["answerable"]:
            answerable_total += 1
            kw_hits = [kw for kw in item["expected_keywords"] if kw.lower() in answer.lower()]
            passed = (not abstained) and (len(kw_hits) >= 1)
            cit_ok = item["expected_source"] in sources and not abstained
            if passed:
                answerable_correct += 1
            if cit_ok:
                citation_correct += 1
        else:
            unanswerable_total += 1
            passed = abstained
            cit_ok = True
            if passed:
                abstention_correct += 1

        detailed.append({
            "id": item["id"],
            "type": item["type"],
            "question": item["question"],
            "answerable": item["answerable"],
            "abstained": abstained,
            "sources": sources,
            "passed": passed,
            "answer_preview": answer[:180],
        })
        print(f"  Q{item['id']:02d} [{item['type']}] -> {'PASS' if passed else 'FAIL'}")
        time.sleep(5)  # Stay within free-tier RPM

    summary = {
        "total_questions": len(dataset),
        "answer_accuracy": round(answerable_correct / answerable_total, 4),
        "citation_accuracy": round(citation_correct / answerable_total, 4),
        "abstention_accuracy": round(abstention_correct / unanswerable_total, 4),
        "hallucination_rate_on_unanswerable": round(1 - (abstention_correct / unanswerable_total), 4),
    }
    return summary, detailed


def main():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    retriever = RetrieverService()

    print("=== 1. Retrieval Configuration Comparison ===")
    configs = [
        evaluate_retrieval(retriever, dataset, top_k=3, use_category_filter=False),
        evaluate_retrieval(retriever, dataset, top_k=4, use_category_filter=False),
        evaluate_retrieval(retriever, dataset, top_k=4, use_category_filter=True),
    ]
    for cfg in configs:
        print(cfg)

    print("\n=== 2. End-to-End RAG Evaluation (20 Questions) ===")
    llm = LLMService()
    e2e_summary, detailed = evaluate_end_to_end(retriever, llm, dataset)
    print("\nSummary:", json.dumps(e2e_summary, indent=2))

    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {"retrieval_comparison": configs, "e2e_summary": e2e_summary, "detailed": detailed},
            f,
            indent=2,
        )
    print(f"\nSaved full report to {RESULTS_PATH}")


if __name__ == "__main__":
    main()