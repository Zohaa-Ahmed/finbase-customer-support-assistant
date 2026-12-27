import re
from typing import List, Dict, Any


def clean_text(text: str) -> str:
    """Clean extracted PDF text while preserving headings, numbers, and tables."""
    # Remove Markdown-style Table of Contents links like "- [Section 1: ...](#section-1)"
    text = re.sub(r"^-\s*\[.*?\]\(#.*?\)\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^Table of Contents\s*$", "", text, flags=re.MULTILINE | re.IGNORECASE)

    # Remove standalone page number lines (e.g., "Page 4 of 25" or just "4")
    text = re.sub(r"^\s*Page\s+\d+(\s+of\s+\d+)?\s*$", "", text, flags=re.MULTILINE | re.IGNORECASE)

    # Normalize multiple spaces/tabs on a line without collapsing paragraph breaks
    text = re.sub(r"[ \t]+", " ", text)

    # Collapse 3+ consecutive newlines into 2 newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Fix PDF font extraction where ₹ (Rupee symbol) is read as 'I' before amounts (e.g., I5,000 -> ₹5,000)
    text = re.sub(r"\bI(?=\d[\d,]*(?:\.\d+)?\b)", "₹", text)

    return text.strip()


def extract_section_heading(text: str, fallback: str = "General Policy") -> str:
    """Extract the first recognizable section heading on a page."""
    match = re.search(
        r"^(?:Section\s+\d+[:.\-\s]+.+|FAQ\s*\d*[:.\-\s]+.+|\d+\.\d+\s+.+)$",
        text,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    if match:
        return match.group(0).strip()[:120]
    return fallback


def preprocess_documents(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Clean all loaded PDF page records and attach detected section headings."""
    cleaned_records = []
    last_section_by_source: Dict[str, str] = {}

    for record in records:
        source = record["metadata"]["source"]
        cleaned = clean_text(record["text"])

        if not cleaned or len(cleaned) < 40:
            continue

        prev_section = last_section_by_source.get(source, "General Policy")
        section = extract_section_heading(cleaned, fallback=prev_section)
        last_section_by_source[source] = section

        metadata = dict(record["metadata"])
        metadata["section"] = section

        cleaned_records.append({"text": cleaned, "metadata": metadata})

    return cleaned_records