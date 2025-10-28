"""Pipeline configuration models."""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


@dataclass
class OperationSettings:
    """Settings for a single processing operation."""

    operation_id: str
    """Unique identifier for the operation"""

    config: Dict[str, Any]
    """Operation configuration from config.json"""

    model: Optional[str] = None
    """LLM model to use (None means use first operation's model)"""

    enabled: bool = True
    """Whether this operation is enabled"""

    options: Dict[str, Any] = field(default_factory=dict)
    """Dynamic options based on operation type"""

    chunk_size: int = 2500
    """Chunk size for processing"""

    overlap: int = 200
    """Overlap between chunks"""

    def get(self, key: str, default: Any = None) -> Any:
        """Get option value with fallback."""
        return self.options.get(key, default)

    def set(self, key: str, value: Any):
        """Set option value."""
        self.options[key] = value


@dataclass
class ChunkingConfig:
    """Configuration for text chunking."""

    chunk_size: int = 2500
    """Maximum characters per chunk"""

    overlap: int = 200
    """Overlap between chunks"""

    process_entire_file: bool = False
    """Whether to process entire file without chunking"""

    @property
    def effective_chunk_size(self) -> int:
        """Get effective chunk size (-1 if processing entire file)."""
        return -1 if self.process_entire_file else self.chunk_size


@dataclass
class Pipeline:
    """Processing pipeline configuration."""

    operations: List[OperationSettings] = field(default_factory=list)
    """List of operations to execute in order"""

    chunking: Optional[ChunkingConfig] = None
    """Global chunking configuration"""

    def add_operation(self, operation: OperationSettings):
        """Add operation to pipeline."""
        self.operations.append(operation)

    def clear(self):
        """Clear all operations."""
        self.operations.clear()

    def __len__(self) -> int:
        """Get number of operations."""
        return len(self.operations)

    def __iter__(self):
        """Iterate over operations."""
        return iter(self.operations)
