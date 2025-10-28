"""File handling utilities."""

import os
from pathlib import Path
from typing import List, Dict, Optional


def calculate_file_stats(file_path: str) -> Dict[str, int]:
    """
    Calculate statistics for a text file.

    Args:
        file_path: Path to the file

    Returns:
        Dictionary with keys: size_bytes, word_count, char_count
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            size = os.path.getsize(file_path)
            words = len(content.split())
            chars = len(content)
            return {"size_bytes": size, "word_count": words, "char_count": chars}
    except Exception:
        return {"size_bytes": 0, "word_count": 0, "char_count": 0}


def calculate_batch_stats(file_paths: List[str]) -> Dict[str, int]:
    """
    Calculate combined statistics for multiple files.

    Args:
        file_paths: List of file paths

    Returns:
        Dictionary with keys: total_size, total_words, total_chars
    """
    total_size = 0
    total_words = 0
    total_chars = 0

    for file_path in file_paths:
        stats = calculate_file_stats(file_path)
        total_size += stats["size_bytes"]
        total_words += stats["word_count"]
        total_chars += stats["char_count"]

    return {
        "total_size": total_size,
        "total_words": total_words,
        "total_chars": total_chars,
    }


def generate_output_path(
    input_path: str, output_dir: Optional[str] = None, suffix: str = "_processed"
) -> str:
    """
    Generate output file path based on input path.

    Args:
        input_path: Input file path
        output_dir: Output directory (None to use input file's directory)
        suffix: Suffix to add to filename

    Returns:
        Output file path
    """
    input_file = Path(input_path)

    if output_dir:
        output_directory = Path(output_dir)
    else:
        output_directory = input_file.parent

    # Create output directory if it doesn't exist
    output_directory.mkdir(parents=True, exist_ok=True)

    # Generate output filename
    output_filename = f"{input_file.stem}{suffix}{input_file.suffix}"
    output_path = output_directory / output_filename

    return str(output_path)


def generate_step_filename(base_path: str, step_name: str) -> str:
    """
    Generate filename for a processing step.

    Args:
        base_path: Base output file path
        step_name: Step identifier

    Returns:
        Step file path
    """
    base = Path(base_path)
    step_file = base.parent / f"{base.stem}_step_{step_name}{base.suffix}"
    return str(step_file)
