
from backend.database import get_connection
from backend.rag.embeddings import embed_text


EXPECTED_DIMENSIONS = 768


class RetrievalError(Exception):
    """Raised when semantic retrieval fails."""


def retrieve_chunks(
    query: str,
    top_k: int = 5,
    document_id: int | None = None
) -> list[dict]:
    """
    Retrieve the most relevant document chunks using cosine similarity.

    Optionally restrict retrieval to a specific document.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Research query cannot be empty.")

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        raise ValueError("top_k must be a positive integer.")

    if document_id is not None:
        if isinstance(document_id, bool) or not isinstance(document_id, int):
            raise ValueError("document_id must be an integer or None.")
        if document_id <= 0:
            raise ValueError("document_id must be positive.")

    try:
        # 1. Convert the research question into an embedding
        query_embedding = embed_text(query)

        if len(query_embedding) != EXPECTED_DIMENSIONS:
            raise RetrievalError("Unexpected embedding dimensions.")

        vector = "[" + ",".join(
            str(float(value)) for value in query_embedding
        ) + "]"

        # 2. Find the most similar stored chunks
        sql = """
            SELECT
                c.id AS chunk_id,
                c.document_id,
                c.chunk_index,
                c.page_number,
                c.chunk_text,
                d.document_title,
                d.source_file,
                1 - (c.embedding <=> %s::vector) AS similarity

            FROM rag_chunks c

            JOIN rag_documents d
                ON c.document_id = d.id

            WHERE d.status = 'completed'
              AND (%s::BIGINT IS NULL OR d.id = %s::BIGINT)

            ORDER BY c.embedding <=> %s::vector ASC

            LIMIT %s;
        """

        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    sql,
                    (
                        vector,
                        document_id,
                        document_id,
                        vector,
                        top_k
                    )
                )

                rows = cursor.fetchall()

        # 3. Return structured evidence
        results = []

        for row in rows:
            results.append({
                "chunk_id": row[0],
                "document_id": row[1],
                "chunk_index": row[2],
                "page_number": row[3],
                "text": row[4],
                "document_title": row[5],
                "source_file": row[6],
                "similarity": float(row[7])
            })

        return results

    except RetrievalError:
        raise

    except Exception as exc:
        raise RetrievalError(
            f"Semantic retrieval failed: {exc}"
        ) from exc
