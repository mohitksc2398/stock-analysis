
from backend.rag.retriever import retrieve_chunks

question = (
    "How does interest rate risk affect "
    "bank profitability and financial performance?"
)

results = retrieve_chunks(
    query=question,
    top_k=5,
    document_id=2
)

print("\nResearch question:", question)
print("\nRetrieved chunks:", len(results))

for index, result in enumerate(results, start=1):
    print("\n" + "=" * 60)
    print(f"RESULT {index}")
    print("Document:", result["document_title"])
    print("Page:", result["page_number"])
    print("Similarity:", round(result["similarity"], 4))
    print("Text:", result["text"][:500])
