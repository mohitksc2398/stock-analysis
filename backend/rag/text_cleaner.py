
import re
import unicodedata


def clean_text(text: str) -> str:
    """
    Normalise extracted document text.

    Preserves meaningful paragraphs while removing
    unwanted characters and excessive whitespace.
    """

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    # 1. Normalise Unicode characters.
    text = unicodedata.normalize("NFKC", text)

    # 2. Remove null bytes.
    text = text.replace("\x00", "")

    # 3. Remove unwanted control characters,
    #    while preserving newlines and tabs.
    text = "".join(
        char
        for char in text
        if unicodedata.category(char) != "Cc"
        or char in "\n\t"
    )

    # 4. Remove spaces and tabs around line breaks.
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)

    # 5. Replace multiple spaces or tabs with one space.
    text = re.sub(r"[ \t]+", " ", text)

    # 6. Limit excessive blank lines to two.
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 7. Remove leading and trailing whitespace.
    return text.strip()
