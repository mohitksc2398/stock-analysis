
from backend.rag.document_loader import load_document
from backend.rag.text_cleaner import clean_text

file_path = (
    r"C:\Users\aDMIN\Desktop\Bank Deposit Franchise, "
    r"Interest Rate Risk, and Default_WorkingPaper.pdf"
)

result = load_document(file_path)

for page in result["pages"][:3]:
    cleaned = clean_text(page["text"])

    print(f"\n========== PAGE {page['page_number']} ==========")
    print(cleaned[:1000])
