"""Tests for file utilities."""

import pytest
from pathlib import Path
from ollama_processor.utils.file_utils import (
    calculate_file_stats,
    calculate_batch_stats,
    generate_output_path,
    generate_step_filename,
)


class TestFileUtils:
    """Test suite for file utility functions."""

    def test_calculate_file_stats(self, sample_text_file):
        """Test calculating stats for a single file."""
        stats = calculate_file_stats(sample_text_file)

        assert "size_bytes" in stats
        assert "word_count" in stats
        assert "char_count" in stats
        assert stats["size_bytes"] > 0
        assert stats["word_count"] > 0
        assert stats["char_count"] > 0

    def test_calculate_file_stats_nonexistent(self):
        """Test calculating stats for non-existent file."""
        stats = calculate_file_stats("/nonexistent/file.txt")

        assert stats["size_bytes"] == 0
        assert stats["word_count"] == 0
        assert stats["char_count"] == 0

    def test_calculate_file_stats_empty(self, temp_dir):
        """Test calculating stats for empty file."""
        empty_file = temp_dir / "empty.txt"
        empty_file.write_text("", encoding="utf-8")

        stats = calculate_file_stats(str(empty_file))

        assert stats["size_bytes"] == 0
        assert stats["word_count"] == 0
        assert stats["char_count"] == 0

    def test_calculate_batch_stats(self, temp_dir):
        """Test calculating stats for multiple files."""
        # Create test files
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        file1.write_text("Hello world", encoding="utf-8")
        file2.write_text("Test file", encoding="utf-8")

        stats = calculate_batch_stats([str(file1), str(file2)])

        assert stats["total_size"] > 0
        assert stats["total_words"] == 4  # "Hello world Test file"
        assert stats["total_chars"] > 0

    def test_calculate_batch_stats_empty_list(self):
        """Test calculating stats for empty file list."""
        stats = calculate_batch_stats([])

        assert stats["total_size"] == 0
        assert stats["total_words"] == 0
        assert stats["total_chars"] == 0

    def test_generate_output_path_default(self, temp_dir):
        """Test generating output path with default suffix."""
        input_path = temp_dir / "input.txt"
        input_path.write_text("test", encoding="utf-8")

        output_path = generate_output_path(str(input_path))

        assert output_path.endswith("_processed.txt")
        assert Path(output_path).parent == input_path.parent

    def test_generate_output_path_custom_suffix(self, temp_dir):
        """Test generating output path with custom suffix."""
        input_path = temp_dir / "input.txt"
        input_path.write_text("test", encoding="utf-8")

        output_path = generate_output_path(str(input_path), suffix="_translated")

        assert output_path.endswith("_translated.txt")

    def test_generate_output_path_custom_dir(self, temp_dir):
        """Test generating output path with custom output directory."""
        input_path = temp_dir / "input.txt"
        output_dir = temp_dir / "output"
        input_path.write_text("test", encoding="utf-8")

        output_path = generate_output_path(str(input_path), output_dir=str(output_dir))

        assert Path(output_path).parent == output_dir
        assert output_path.endswith("_processed.txt")

    def test_generate_output_path_creates_dir(self, temp_dir):
        """Test that output directory is created if it doesn't exist."""
        input_path = temp_dir / "input.txt"
        output_dir = temp_dir / "new_output"
        input_path.write_text("test", encoding="utf-8")

        output_path = generate_output_path(str(input_path), output_dir=str(output_dir))

        assert Path(output_path).parent.exists()

    def test_generate_step_filename(self, temp_dir):
        """Test generating step filename."""
        base_path = temp_dir / "output.txt"

        step_file = generate_step_filename(str(base_path), "translate")

        assert "output_step_translate.txt" in step_file
        assert Path(step_file).parent == base_path.parent

    def test_generate_step_filename_preserves_extension(self, temp_dir):
        """Test that step filename preserves original extension."""
        base_path = temp_dir / "output.md"

        step_file = generate_step_filename(str(base_path), "summarize")

        assert step_file.endswith(".md")
        assert "step_summarize" in step_file

    def test_generate_step_filename_different_steps(self, temp_dir):
        """Test generating different step filenames."""
        base_path = temp_dir / "output.txt"

        step1 = generate_step_filename(str(base_path), "step1")
        step2 = generate_step_filename(str(base_path), "step2")

        assert step1 != step2
        assert "step_step1" in step1
        assert "step_step2" in step2
