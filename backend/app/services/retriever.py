from typing import List, Dict, Any, Optional
from app.services.vector_store import VectorStore

CATEGORY_KEYWORDS = {
    "fixed_deposits_wealth": ["fixed deposit", "fd ", "fd?", "maturity", "premature withdrawal", "senior citizen"],
    "payments_upi": ["upi", "vpa", "payment", "reversal", "refund", "pin reset", "cooling period", "transaction failed"],
    "credit_cards": ["credit card", "cashback", "annual fee", "joining fee", "neo card", "reward points", "billing cycle"],
    "savings_banking": ["savings account", "zero balance", "atm", "neft", "rtgs", "imps", "minimum balance"],
    "personal_loans": ["personal loan", "foreclosure", "prepayment", "emi", "cibil", "processing fee", "loan tenure"],
    "kyc_security": ["kyc", "video kyc", "ovd", "aadhaar", "pan", "fraud", "phishing", "security"],
}


def detect_category(query: str) -> Optional[str]:
    """Detect product category only if the query clearly matches a single category."""
    q = f" {query.lower()} "
    matched = [
        cat
        for cat, keywords in CATEGORY_KEYWORDS.items()
        if any(kw in q for kw in keywords)
    ]
    return matched[0] if len(matched) == 1 else None


class RetrieverService:
    def __init__(self, vector_store: Optional[VectorStore] = None):
        self.vector_store = vector_store or VectorStore()

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        min_similarity: float = 0.35,
        use_category_filter: bool = True,
    ) -> List[Dict[str, Any]]:
        category = detect_category(query) if use_category_filter else None

        hits = self.vector_store.search(query=query, top_k=top_k, category=category)

        # Fallback to unrestricted search if category-filtered hits are weak
        if category and (not hits or hits[0]["similarity"] < min_similarity):
            hits = self.vector_store.search(query=query, top_k=top_k, category=None)

        return [h for h in hits if h["similarity"] >= min_similarity]