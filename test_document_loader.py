
from pathlib import Path
from backend.rag.document_loader import load_document

file_path = Path(
    r"C:\Users\aDMIN\Desktop\Bank Deposit Franchise, Interest Rate Risk, and Default_WorkingPaper.pdf"
)

result = load_document(
    file_path,
    metadata={
        "document_type": "working_paper",
    },
)

print("\n========== DOCUMENT METADATA ==========")
print(result["metadata"])

print("\n========== EXTRACTION SUMMARY ==========")
print("Total pages:", len(result["pages"]))

empty_pages = [
    page["page_number"]
    for page in result["pages"]
    if not page["text"].strip()
]

print("Empty pages:", empty_pages)

print("\n========== FIRST TWO PAGES ==========")

for page in result["pages"][:2]:
    print(f"\n--- PAGE {page['page_number']} ---")
    print(page["text"][:1500])

print("\n========== EXTRACTION TEST COMPLETE ==========")
