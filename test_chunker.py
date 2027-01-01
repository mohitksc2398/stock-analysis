
from backend.rag.document_loader import load_document
from backend.rag.text_cleaner import clean_text
from backend.rag.chunker import create_chunks

file_path = (
    r"C:\Users\aDMIN\Desktop\Bank Deposit Franchise, "
    r"Interest Rate Risk, and Default_WorkingPaper.pdf"
)

document = load_document(file_path)

cleaned_pages = [
    {
        "page_number": page["page_number"],
        "text": clean_text(page["text"]),
    }
    for page in document["pages"]
]

chunks = create_chunks(
    cleaned_pages,
    chunk_size=1000,
    overlap=150,
)

print("Total document pages:", len(cleaned_pages))
print("Total chunks:", len(chunks))

for chunk in chunks[:5]:
    print("\n---------------------------")
    print("Chunk ID:", chunk["chunk_id"])
    print("Source page:", chunk["page_number"])
    print("Characters:", len(chunk["text"]))
    print("Text:", chunk["text"][:300])
