"""File batch processing models."""

from dataclasses import dataclass, field
from typing import List
from pathlib import Path


@dataclass
class FileBatch:
    """Represents a batch of files to process."""

    files: List[str] = field(default_factory=list)
    """List of file paths"""

    output_directory: str = ""
    """Output directory for processed files"""

    def add_file(self, file_path: str):
        """Add file to batch."""
        if file_path not in self.files:
            self.files.append(file_path)

    def remove_file(self, file_path: str):
        """Remove file from batch."""
        if file_path in self.files:
            self.files.remove(file_path)

    def clear(self):
        """Clear all files."""
        self.files.clear()

    def __len__(self) -> int:
        """Get number of files."""
        return len(self.files)

    def __iter__(self):
        """Iterate over files."""
        return iter(self.files)

    @property
    def is_empty(self) -> bool:
        """Check if batch is empty."""
        return len(self.files) == 0


@dataclass
class ProcessingState:
    """Current state of processing."""

    is_running: bool = False
    """Whether processing is currently running"""

    current_file_index: int = 0
    """Index of currently processing file"""

    total_files: int = 0
    """Total number of files to process"""

    current_chunk: int = 0
    """Current chunk being processed"""

    total_chunks: int = 0
    """Total chunks in current file"""

    start_time: float = 0.0
    """Processing start timestamp"""

    @property
    def progress_percent(self) -> float:
        """Calculate overall progress percentage."""
        if self.total_files == 0:
            return 0.0
        return (self.current_file_index / self.total_files) * 100.0

    def reset(self):
        """Reset state."""
        self.is_running = False
        self.current_file_index = 0
        self.total_files = 0
        self.current_chunk = 0
        self.total_chunks = 0
        self.start_time = 0.0
