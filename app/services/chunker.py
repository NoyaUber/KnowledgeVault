"""Text chunking service."""

import logging
import re
from dataclasses import dataclass

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TextChunk:
    """A text chunk with metadata."""

    content: str
    index: int
    start_char: int
    end_char: int


class TextChunker:
    """Splits text into overlapping chunks for embedding."""

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        self._validate()

    def _validate(self) -> None:
        """Validate chunk parameters."""
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if self.chunk_overlap < 0:
            raise ValueError("chunk_overlap must be non-negative")
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")

    def chunk_text(self, text: str) -> list[TextChunk]:
        """Split text into chunks, trying to respect sentence boundaries."""
        if not text or not text.strip():
            return []

        text = text.strip()
        chunks: list[TextChunk] = []
        start = 0
        index = 0

        while start < len(text):
            end = min(start + self.chunk_size, len(text))

            # Try to end on a sentence boundary (., !, ?, newline)
            if end < len(text):
                # Look back up to 100 chars for a good boundary
                lookback = text[max(start, end - 100):end]
                # Find the last sentence-ending punctuation
                match = list(re.finditer(r"[.!?]\s+|\n\n", lookback))
                if match:
                    last_match_end = match[-1].end()
                    end = max(start, end - 100) + last_match_end

            content = text[start:end].strip()
            if content:
                chunks.append(
                    TextChunk(
                        content=content,
                        index=index,
                        start_char=start,
                        end_char=end,
                    )
                )
                index += 1

            # Move start forward by chunk_size - overlap
            next_start = end - self.chunk_overlap
            if next_start <= start:
                next_start = start + self.chunk_size
            start = next_start

        logger.debug(f"Split text into {len(chunks)} chunks")
        return chunks


def chunk_text(text: str) -> list[TextChunk]:
    """Convenience function to chunk text."""
    return TextChunker().chunk_text(text)