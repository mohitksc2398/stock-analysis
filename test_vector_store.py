
from backend.rag.document_loader import load_document
from backend.rag.text_cleaner import clean_text
from backend.rag.chunker import create_chunks
from backend.rag.embeddings import embed_chunks
from backend.rag.vector_store import store_document


PDF_PATH = (
    r"C:\Users\aDMIN\Desktop"
    r"\Bank Deposit Franchise, Interest Rate Risk, and Default_WorkingPaper.pdf"
)

# 1. Load document
document = load_document(
    PDF_PATH,
    metadata={"document_type": "working_paper"}
)

# 2. Clean extracted text
for page in document["pages"]:
    page["text"] = clean_text(page["text"])

# 3. Create chunks
chunks = create_chunks(document["pages"])

print("Total chunks:", len(chunks))

# 4. Generate embeddings
embedded_chunks = embed_chunks(chunks[:5])

print("Embedded chunks:", len(embedded_chunks))

# 5. Store document and vectors
result = store_document(document, embedded_chunks)

print("\nStorage result:")
print(result)
