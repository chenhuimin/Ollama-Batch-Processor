"""Text chunking utilities with smart boundary detection."""

import re
from typing import List, Tuple


class TextChunker:
    """Handles intelligent text chunking with boundary detection."""

    @staticmethod
    def chunk_text(
        text: str, max_chars: int = 3000, overlap: int = 300
    ) -> List[Tuple[str, str, bool]]:
        """
        Splits text into chunks with smart boundary detection.

        Args:
            text: Text to chunk
            max_chars: Maximum characters per chunk (-1 for no chunking)
            overlap: Overlap size between chunks

        Returns:
            List of tuples: (chunk_text, overlap_context, is_first_chunk)
        """
        chunks = []
        text_length = len(text)

        # Handle whole file mode (no chunking)
        if max_chars == -1:
            return [(text, "", True)]

        if text_length <= max_chars:
            return [(text, "", True)]

        position = 0
        previous_end = ""

        while position < text_length:
            chunk_end = min(position + max_chars, text_length)

            if chunk_end < text_length:
                search_start = max(position, chunk_end - 200)
                search_text = text[search_start : chunk_end + 100]

                # Try to find sentence endings
                sentence_breaks = []
                for match in re.finditer(r"[.!?]\s+", search_text):
                    actual_pos = search_start + match.end()
                    if position < actual_pos <= chunk_end + 100:
                        sentence_breaks.append(actual_pos)

                # Also check for quotes after punctuation
                for match in re.finditer(r'[.!?]["»"]\s+', search_text):
                    actual_pos = search_start + match.end()
                    if position < actual_pos <= chunk_end + 100:
                        sentence_breaks.append(actual_pos)

                if sentence_breaks:
                    best_break = max(
                        [b for b in sentence_breaks if b <= chunk_end],
                        default=sentence_breaks[0],
                    )
                    chunk_end = best_break
                else:
                    # Try paragraph breaks
                    para_breaks = []
                    for match in re.finditer(r"\n\s*\n", search_text):
                        actual_pos = search_start + match.end()
                        if position < actual_pos <= chunk_end + 100:
                            para_breaks.append(actual_pos)

                    if para_breaks:
                        best_break = max(
                            [b for b in para_breaks if b <= chunk_end],
                            default=para_breaks[0],
                        )
                        chunk_end = best_break
                    else:
                        # Break at space
                        space_pos = text.rfind(" ", chunk_end - 100, chunk_end)
                        if space_pos > position:
                            chunk_end = space_pos + 1

            chunk_text = text[position:chunk_end].strip()
            is_first = position == 0
            chunks.append((chunk_text, previous_end, is_first))

            # Update context for next chunk
            context_size = min(overlap, len(chunk_text))
            if len(chunk_text) > context_size:
                previous_end = chunk_text[-context_size:]
            else:
                previous_end = chunk_text

            position = chunk_end

        return chunks

    @staticmethod
    def deduplicate_paragraphs(text: str) -> str:
        """
        Remove duplicate paragraphs that may occur at chunk boundaries.

        Args:
            text: Text to deduplicate

        Returns:
            Deduplicated text
        """
        paragraphs = text.split("\n\n")
        seen = set()
        deduplicated = []

        for para in paragraphs:
            para_stripped = para.strip()
            if not para_stripped:
                continue

            # Normalize for comparison
            para_normalized = " ".join(para_stripped.lower().split())

            if para_normalized not in seen:
                seen.add(para_normalized)
                deduplicated.append(para_stripped)

        return "\n\n".join(deduplicated)
