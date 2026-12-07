"""Tests for the text chunker service."""

from app.services.chunker import TextChunker


class TestTextChunker:
    """Test cases for TextChunker."""

    def test_init_with_defaults(self):
        chunker = TextChunker()
        assert chunker.chunk_size > 0
        assert chunker.chunk_overlap >= 0
        assert chunker.chunk_overlap < chunker.chunk_size

    def test_init_with_custom_params(self):
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        assert chunker.chunk_size == 100
        assert chunker.chunk_overlap == 20

    def test_invalid_overlap_raises(self):
        try:
            TextChunker(chunk_size=100, chunk_overlap=150)
            assert False, "Should have raised ValueError"
        except ValueError:
            pass

    def test_chunk_empty_text(self):
        chunker = TextChunker()
        assert chunker.chunk_text("") == []
        assert chunker.chunk_text("   ") == []

    def test_chunk_short_text(self):
        chunker = TextChunker(chunk_size=500)
        chunks = chunker.chunk_text("Short text")
        assert len(chunks) == 1
        assert chunks[0].content == "Short text"
        assert chunks[0].index == 0

    def test_chunk_long_text(self):
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        text = "This is a test sentence. " * 50
        chunks = chunker.chunk_text(text)

        assert len(chunks) > 1
        assert all(len(c.content) <= 150 for c in chunks)
        assert [c.index for c in chunks] == list(range(len(chunks)))

    def test_chunks_have_metadata(self):
        chunker = TextChunker(chunk_size=50, chunk_overlap=10)
        chunks = chunker.chunk_text("Hello world. " * 20)
        for chunk in chunks:
            assert chunk.start_char >= 0
            assert chunk.end_char > chunk.start_char
            assert chunk.content.strip()
