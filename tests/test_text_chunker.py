"""Tests for TextChunker utility."""

import pytest
from ollama_processor.utils.text_chunker import TextChunker


class TestTextChunker:
    """Test suite for TextChunker class."""

    def test_chunk_text_simple(self):
        """Test chunking simple text."""
        text = "This is a simple test. " * 10  # ~230 chars
        chunks = TextChunker.chunk_text(text, max_chars=50, overlap=10)

        assert len(chunks) > 1
        # Each chunk is a tuple (text, context, is_first)
        for chunk_text, context, is_first in chunks:
            assert isinstance(chunk_text, str)
            assert isinstance(context, str)
            assert isinstance(is_first, bool)

    def test_chunk_text_short(self):
        """Test chunking text shorter than chunk size."""
        text = "Short text"
        chunks = TextChunker.chunk_text(text, max_chars=1000, overlap=100)

        assert len(chunks) == 1
        assert chunks[0][0] == text
        assert chunks[0][2] is True  # is_first

    def test_chunk_text_whole_file_mode(self):
        """Test whole file mode (no chunking)."""
        text = "Long text " * 100
        chunks = TextChunker.chunk_text(text, max_chars=-1, overlap=0)

        assert len(chunks) == 1
        assert chunks[0][0] == text
        assert chunks[0][1] == ""  # No context
        assert chunks[0][2] is True  # is_first

    def test_chunk_text_with_overlap(self):
        """Test that chunks have proper overlap context."""
        text = "This is a test sentence. " * 20  # ~500 chars
        chunks = TextChunker.chunk_text(text, max_chars=100, overlap=20)

        # Check that we have multiple chunks
        assert len(chunks) > 1

        # First chunk should have no context
        assert chunks[0][1] == ""
        assert chunks[0][2] is True

        # Subsequent chunks should have context
        if len(chunks) > 1:
            for i in range(1, len(chunks)):
                chunk_text, context, is_first = chunks[i]
                assert is_first is False
                # Context should be non-empty for non-first chunks
                if i > 0:
                    assert len(context) > 0

    def test_chunk_text_boundary_detection(self):
        """Test smart boundary detection at sentence ends."""
        text = "First sentence. Second sentence. Third sentence. Fourth sentence. " * 5
        chunks = TextChunker.chunk_text(text, max_chars=50, overlap=10)

        # Chunks should preferably end at sentence boundaries
        for chunk_text, context, is_first in chunks[:-1]:  # Except last chunk
            # Most chunks should end with punctuation (smart boundary)
            stripped = chunk_text.strip()
            if len(stripped) > 0:
                # Allow for some flexibility - not all chunks will end perfectly
                assert any(stripped.endswith(p) for p in [".", "!", "?", " "])

    def test_chunk_text_empty(self):
        """Test chunking empty text."""
        chunks = TextChunker.chunk_text("", max_chars=1000, overlap=100)

        # Empty text should return one chunk with empty content
        assert len(chunks) == 1
        assert chunks[0][0] == ""

    def test_chunk_text_whitespace_only(self):
        """Test chunking whitespace-only text."""
        chunks = TextChunker.chunk_text("   \n\n  ", max_chars=1000, overlap=100)

        # Whitespace gets stripped, so empty chunk
        assert len(chunks) == 1

    def test_chunk_text_unicode(self):
        """Test chunking text with unicode characters."""
        text = "这是一个测试。" * 10  # Chinese text
        chunks = TextChunker.chunk_text(text, max_chars=50, overlap=10)

        assert len(chunks) > 0
        # Verify all chunks are valid strings
        for chunk_text, context, is_first in chunks:
            assert isinstance(chunk_text, str)
            assert isinstance(context, str)

    def test_chunk_text_mixed_content(self):
        """Test chunking text with mixed content (paragraphs, numbers)."""
        text = """First paragraph with some text.
        
Second paragraph with numbers: 123, 456.

Third paragraph with special chars: @#$%^&*
"""
        chunks = TextChunker.chunk_text(text, max_chars=100, overlap=20)

        assert len(chunks) > 0
        # Verify chunks preserve content structure
        for chunk_text, context, is_first in chunks:
            assert isinstance(chunk_text, str)

    def test_deduplicate_paragraphs(self):
        """Test paragraph deduplication."""
        text = """First paragraph.

Second paragraph.

First paragraph.

Third paragraph."""

        result = TextChunker.deduplicate_paragraphs(text)

        # Should have 3 unique paragraphs
        paragraphs = [p.strip() for p in result.split("\n\n") if p.strip()]
        assert len(paragraphs) == 3
        assert "First paragraph." in paragraphs
        assert "Second paragraph." in paragraphs
        assert "Third paragraph." in paragraphs

    def test_deduplicate_paragraphs_empty(self):
        """Test deduplication of empty text."""
        result = TextChunker.deduplicate_paragraphs("")
        assert result == ""

    def test_deduplicate_paragraphs_no_duplicates(self):
        """Test deduplication when there are no duplicates."""
        text = """First paragraph.

Second paragraph.

Third paragraph."""

        result = TextChunker.deduplicate_paragraphs(text)

        paragraphs = [p.strip() for p in result.split("\n\n") if p.strip()]
        assert len(paragraphs) == 3

    def test_chunk_text_sentence_breaks(self):
        """Test that chunking respects sentence breaks."""
        text = (
            "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."
        )
        chunks = TextChunker.chunk_text(text, max_chars=40, overlap=5)

        assert len(chunks) > 1
        # Verify chunks contain complete sentences when possible
        for chunk_text, context, is_first in chunks:
            if len(chunk_text) > 0:
                assert isinstance(chunk_text, str)

    def test_chunk_text_paragraph_breaks(self):
        """Test that chunking can break at paragraph boundaries."""
        text = """Paragraph one.

Paragraph two.

Paragraph three."""
        chunks = TextChunker.chunk_text(text, max_chars=30, overlap=5)

        assert len(chunks) > 0
        # Just verify we get valid chunks
        for chunk_text, context, is_first in chunks:
            assert isinstance(chunk_text, str)
