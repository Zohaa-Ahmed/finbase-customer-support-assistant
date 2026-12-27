import os
from pathlib import Path
from typing import List, Dict, Any
import fitz  # PyMuPDF
import pdfplumber

PDF_CATEGORY_MAP = {
    "sample_1.pdf": "fixed_deposits_wealth",
    "sample_2.pdf": "payments_upi",
    "sample_3.pdf": "credit_cards",
    "sample_4.pdf": "savings_banking",
    "sample_5.pdf": "personal_loans",
    "sample_6.pdf": "kyc_security",
}


def format_table(table: List[List[str]]) -> str:
    """Convert an extracted table into clean, LLM-friendly key-value rows."""
    if not table or len(table) < 2:
        return ""

    headers = [str(cell).strip().replace("\n", " ") if cell else "" for cell in table[0]]
    rows_text = []

    for row in table[1:]:
        cleaned_row = [str(cell).strip().replace("\n", " ") if cell else "" for cell in row]
        if not any(cleaned_row):
            continue
        pairs = [
            f"{headers[i]}: {cleaned_row[i]}"
            for i in range(min(len(headers), len(cleaned_row)))
            if headers[i] and cleaned_row[i]
        ]
        if pairs:
            rows_text.append(" | ".join(pairs))

    return "\n".join(rows_text)


def load_single_pdf(pdf_path: Path) -> List[Dict[str, Any]]:
    """Extract text and structured tables from each page of a PDF."""
    filename = pdf_path.name
    category = PDF_CATEGORY_MAP.get(filename, "general")
    records = []

    with fitz.open(pdf_path) as doc, pdfplumber.open(pdf_path) as plumber_pdf:
        for page_idx in range(len(doc)):
            page_num = page_idx + 1
            raw_text = doc[page_idx].get_text("text")

            # Extract tables with pdfplumber for better column alignment
            tables = plumber_pdf.pages[page_idx].extract_tables() or []
            formatted_tables = [format_table(t) for t in tables if t]
            formatted_tables = [t for t in formatted_tables if t]

            combined_text = raw_text
            if formatted_tables:
                combined_text += "\n\n[EXTRACTED TABLES]\n" + "\n---\n".join(formatted_tables)

            records.append(
                {
                    "text": combined_text,
                    "metadata": {
                        "source": filename,
                        "page": page_num,
                        "category": category,
                        "has_tables": len(formatted_tables) > 0,
                    },
                }
            )

    return records


def load_all_pdfs(data_dir: str = "data") -> List[Dict[str, Any]]:
    """Load all 6 FinBase PDFs from the data directory."""
    data_path = Path(data_dir)
    all_records = []

    for filename in sorted(PDF_CATEGORY_MAP.keys()):
        pdf_path = data_path / filename
        if not pdf_path.exists():
            print(f"[WARNING] Missing file: {pdf_path}")
            continue
        records = load_single_pdf(pdf_path)
        all_records.extend(records)
        print(f"Loaded {filename}: {len(records)} pages")

    return all_records