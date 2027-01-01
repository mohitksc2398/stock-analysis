
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


DEFAULT_MODEL = "nomic-embed-text"
EXPECTED_DIMENSIONS = 768
DEFAULT_TIMEOUT = 60


class EmbeddingError(Exception):
    """Raised when embedding generation fails."""


def _embed_with_ollama(text: str) -> list[float]:
    """Generate one embedding using the Ollama API."""

    base_url = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    ).rstrip("/")

    model = os.getenv(
        "OLLAMA_EMBEDDING_MODEL",
        DEFAULT_MODEL
    )

    payload = {
        "model": model,
        "prompt": text
    }

    request = Request(
        url=f"{base_url}/api/embeddings",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=DEFAULT_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))

    except HTTPError as exc:
        raise EmbeddingError(
            f"Ollama returned HTTP {exc.code}: {exc.reason}"
        ) from exc

    except URLError as exc:
        raise EmbeddingError(
            "Cannot connect to Ollama. Check whether Ollama is running."
        ) from exc

    except TimeoutError as exc:
        raise EmbeddingError(
            "Ollama embedding request timed out."
        ) from exc

    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise EmbeddingError(
            "Ollama returned an invalid response."
        ) from exc

    embedding = result.get("embedding")

    if not isinstance(embedding, list) or not embedding:
        raise EmbeddingError(
            "Ollama response does not contain a valid embedding."
        )

    if len(embedding) != EXPECTED_DIMENSIONS:
        raise EmbeddingError(
            f"Expected {EXPECTED_DIMENSIONS} dimensions, "
            f"received {len(embedding)}."
        )

    return embedding


def embed_text(text: str) -> list[float]:
    """Generate an embedding through the configured provider."""

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    if not text.strip():
        raise ValueError("Cannot generate an embedding for empty text.")

    provider = os.getenv("EMBEDDING_PROVIDER", "ollama").lower()

    if provider == "ollama":
        return _embed_with_ollama(text)

    raise EmbeddingError(
        f"Unsupported embedding provider: {provider}"
    )


def embed_chunks(chunks: list[dict]) -> list[dict]:
    """Generate and attach embeddings to document chunks."""

    embedded_chunks = []

    for chunk in chunks:
        embedding = embed_text(chunk["text"])

        embedded_chunks.append({
            **chunk,
            "embedding": embedding
        })

    return embedded_chunks
