
import math

from backend.database import get_connection


EXPECTED_DIMENSIONS = 768


class VectorStoreError(Exception):
    """Raised when a vector storage operation fails."""


def _validate_embedding(embedding: list[float]) -> None:
    """Validate embedding dimensions and numeric values."""

    if not isinstance(embedding, list):
        raise ValueError("Embedding must be a list.")

    if len(embedding) != EXPECTED_DIMENSIONS:
        raise ValueError(
            f"Expected {EXPECTED_DIMENSIONS} dimensions, "
            f"received {len(embedding)}."
        )

    for value in embedding:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Embedding contains a non-numeric value.")

        if not math.isfinite(value):
            raise ValueError("Embedding contains an invalid numeric value.")


def _format_vector(embedding: list[float]) -> str:
    """Convert a numeric list into PostgreSQL vector format."""

    _validate_embedding(embedding)

    return "[" + ",".join(str(float(value)) for value in embedding) + "]"


def store_document(
    document: dict,
    embedded_chunks: list[dict]
) -> dict:
    """
    Store document metadata and its embedded chunks atomically.

    The operation either saves the complete document and all chunks,
    or rolls back the entire transaction.
    """

    metadata = document["metadata"]

    required_fields = [
        "document_title",
        "source_file",
        "file_type"
    ]

    for field in required_fields:
        if not metadata.get(field):
            raise ValueError(f"Missing document metadata: {field}")

    if metadata["file_type"] not in {"pdf", "txt", "md"}:
        raise ValueError("Unsupported document file type.")

    if not embedded_chunks:
        raise ValueError("No embedded chunks supplied.")

    prepared_chunks = []
    seen_chunk_ids = set()

    for chunk in embedded_chunks:
        chunk_id = chunk["chunk_id"]
        chunk_text = chunk["text"]
        embedding = chunk["embedding"]
        page_number = chunk.get("page_number")

        if isinstance(chunk_id, bool) or not isinstance(chunk_id, int):
            raise ValueError("Chunk ID must be an integer.")

        if chunk_id <= 0 or chunk_id in seen_chunk_ids:
            raise ValueError("Chunk IDs must be unique positive integers.")

        if not isinstance(chunk_text, str) or not chunk_text.strip():
            raise ValueError(f"Chunk {chunk_id} has empty text.")

        if page_number is not None:
            if isinstance(page_number, bool) or not isinstance(page_number, int):
                raise ValueError("Page number must be an integer or None.")
            if page_number <= 0:
                raise ValueError("Page number must be positive.")

        vector = _format_vector(embedding)

        prepared_chunks.append(
            (chunk_id, page_number, chunk_text, vector)
        )
        seen_chunk_ids.add(chunk_id)

    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:

                # 1. Insert document metadata
                cursor.execute(
                    """
                    INSERT INTO rag_documents (
                        document_title,
                        source_file,
                        file_type,
                        company_name,
                        nse_symbol,
                        document_type,
                        status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, 'processing')
                    RETURNING id;
                    """,
                    (
                        metadata["document_title"],
                        metadata["source_file"],
                        metadata["file_type"],
                        metadata.get("company_name"),
                        metadata.get("nse_symbol"),
                        metadata.get("document_type"),
                    )
                )

                document_id = cursor.fetchone()[0]

                # 2. Insert all document chunks and embeddings
                insert_query = """
                    INSERT INTO rag_chunks (
                        document_id,
                        chunk_index,
                        page_number,
                        chunk_text,
                        embedding
                    )
                    VALUES (%s, %s, %s, %s, %s::vector);
                """

                for chunk_id, page_number, chunk_text, vector in prepared_chunks:
                    cursor.execute(
                        insert_query,
                        (
                            document_id,
                            chunk_id,
                            page_number,
                            chunk_text,
                            vector,
                        )
                    )

                # 3. Mark document as completed
                cursor.execute(
                    """
                    UPDATE rag_documents
                    SET status = 'completed',
                        updated_at = NOW()
                    WHERE id = %s;
                    """,
                    (document_id,)
                )

        return {
            "document_id": document_id,
            "chunks_stored": len(prepared_chunks),
            "status": "completed",
        }

    except Exception as exc:
        raise VectorStoreError(
            f"Failed to store document and chunks: {exc}"
        ) from exc
