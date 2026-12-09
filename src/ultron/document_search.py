import os
import re
from pathlib import Path

SUPPORTED_SUFFIXES = {".md", ".txt"}
MAX_FILE_BYTES = 256_000
MAX_RESULTS = 8


def _words(text: str) -> set[str]:
    return {word.lower() for word in re.findall(r"[\w-]+", text) if len(word) > 2}


def search_documents(query: str) -> list[str]:
    """Search text documents under DOCS_ROOT and return a few matching lines."""
    root = Path(os.getenv("DOCS_ROOT", "./documents")).expanduser().resolve()
    if not root.is_dir():
        return []

    query_words = _words(query)
    if not query_words:
        return []

    matches: list[tuple[int, str]] = []
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in SUPPORTED_SUFFIXES or not path.is_file():
            continue
        try:
            resolved = path.resolve()
            if not resolved.is_relative_to(root) or resolved.stat().st_size > MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        try:
            lines = resolved.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            continue

        for line_number, line in enumerate(lines, start=1):
            overlap = query_words & _words(line)
            if overlap:
                excerpt = f"{resolved.relative_to(root)}:{line_number}: {line.strip()}"
                matches.append((len(overlap), excerpt))

    matches.sort(key=lambda item: item[0], reverse=True)
    return [excerpt for _, excerpt in matches[:MAX_RESULTS]]
