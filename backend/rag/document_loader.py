
from pathlib import Path
from typing import Any

import pymupdf  # PyMuPDF


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


class DocumentLoaderError(Exception):
    """Base exception for document loading errors."""


class UnsupportedFileTypeError(DocumentLoaderError):
    """Raised when the file type is not supported."""


class DocumentExtractionError(DocumentLoaderError):
    """Raised when document content cannot be extracted."""


def load_document(
    file_path: str | Path,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Load a PDF, TXT or Markdown document.

    Returns document metadata and extracted page content.
    Does not clean, chunk, embed or store the text.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise DocumentLoaderError("The supplied path is not a file.")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"Unsupported file type: {extension}"
        )

    document_metadata = {
        "document_title": path.stem,
        "source_file": path.name,
        "file_type": extension.lstrip("."),
        "company_name": None,
        "nse_symbol": None,
        "document_type": None,
    }

    if metadata:
        allowed_fields = {
            "document_title",
            "company_name",
            "nse_symbol",
            "document_type",
        }

        for key, value in metadata.items():
            if key in allowed_fields:
                document_metadata[key] = value

    try:
        if extension == ".pdf":
            pages = _load_pdf(path)

        else:
            pages = _load_text_file(path)

    except DocumentLoaderError:
        raise

    except Exception as exc:
        raise DocumentExtractionError(
            f"Could not extract document: {exc}"
        ) from exc

    return {
        "metadata": document_metadata,
        "pages": pages,
    }


def _load_pdf(path: Path) -> list[dict[str, Any]]:
    """Extract text while preserving actual PDF page numbers."""

    pages = []

    with pymupdf.open(path) as pdf:
        for page_index, page in enumerate(pdf):
            pages.append({
                "page_number": page_index + 1,
                "text": page.get_text("text"),
            })

    return pages


def _load_text_file(path: Path) -> list[dict[str, Any]]:
    """Read TXT or Markdown using UTF-8 encoding."""

    text = path.read_text(encoding="utf-8-sig")

    return [{
        "page_number": None,
        "text": text,
    }]
