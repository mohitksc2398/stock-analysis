
from backend.rag.retriever import retrieve_chunks
from backend.rag.generator import generate_answer


question = (
    "How does interest rate risk affect "
    "bank profitability and financial performance?"
)

# Step 1: Retrieve evidence
chunks = retrieve_chunks(
    query=question,
    top_k=5,
    document_id=1
)

print("Retrieved chunks:", len(chunks))

print("\nRETRIEVED EVIDENCE")

for i, chunk in enumerate(chunks, start=1):
    print(f"\n--- Evidence {i} ---")
    print("Page:", chunk["page_number"])
    print("Similarity:", round(chunk["similarity"], 4))
    print("Text:", chunk["text"][:700])
    
if not chunks:
    raise RuntimeError("No evidence retrieved. Cannot generate answer.")

# Step 2: Generate research answer
result = generate_answer(
    question=question,
    retrieved_chunks=chunks
)

# Step 3: Display answer
print("\n" + "=" * 60)
print("RESEARCH ANSWER")
print("=" * 60)

print(result["answer"])

print("\n" + "=" * 60)
print("SOURCE REFERENCES")
print("=" * 60)

for source in result["sources"]:
    print(
        f'{source["source_id"]}: '
        f'{source["document_title"]}, '
        f'Page {source["page_number"]}'
    )

print("\nModel:", result["model"])
print("Provider:", result["provider"])
