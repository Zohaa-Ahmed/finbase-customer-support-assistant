from app.services.document_loader import load_all_pdfs

records = load_all_pdfs("data")
print(f"\nTotal pages loaded: {len(records)}")

# Check for common broken rupee symbols or weird characters
weird_chars = ["\ufffd", "■", "□", "₹"]
for char in weird_chars:
    count = sum(r["text"].count(char) for r in records)
    print(f"Character {repr(char)} count across all PDFs: {count}")

# Print a sample page with a table from sample_1.pdf
for r in records:
    if r["metadata"]["source"] == "sample_1.pdf" and r["metadata"]["has_tables"]:
        print("\n--- SAMPLE PAGE WITH TABLE (sample_1.pdf) ---")
        print(f"Page {r['metadata']['page']}:")
        print(r["text"][:1200])
        break