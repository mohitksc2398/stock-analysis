
from backend.rag.embeddings import embed_text, embed_chunks

# Test one text
vector = embed_text(
    "Indian banks increased infrastructure lending."
)

print("Single embedding dimensions:", len(vector))
print("First five values:", vector[:5])

# Test chunk integration
sample_chunks = [
    {
        "chunk_id": 1,
        "page_number": 1,
        "text": "Indian banks increased infrastructure lending."
    },
    {
        "chunk_id": 2,
        "page_number": 2,
        "text": "Interest rate risk affects bank profitability."
    }
]

embedded = embed_chunks(sample_chunks)

print("Total embedded chunks:", len(embedded))
print("First chunk vector dimensions:", len(embedded[0]["embedding"]))
print("Second chunk vector dimensions:", len(embedded[1]["embedding"]))
