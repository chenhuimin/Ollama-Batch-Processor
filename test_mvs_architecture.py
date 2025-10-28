"""
Quick test script to verify the new MVS architecture modules.
Run this to ensure all imports and basic functionality work.
"""

import sys
import asyncio


def test_imports():
    """Test that all new modules can be imported."""
    print("=" * 60)
    print("Testing MVS Architecture Module Imports")
    print("=" * 60)

    try:
        # Core modules
        print("\n✓ Testing core modules...")
        from ollama_processor.core.config import Config
        from ollama_processor.core.logger import Logger
        from ollama_processor.core.eventbus import EventBus
        from ollama_processor.core.app import App

        print("  ✅ All core modules imported successfully")

        # Models
        print("\n✓ Testing model modules...")
        from ollama_processor.models.pipeline import (
            Pipeline,
            OperationSettings,
            ChunkingConfig,
        )
        from ollama_processor.models.file_batch import FileBatch, ProcessingState

        print("  ✅ All model modules imported successfully")

        # Services
        print("\n✓ Testing service modules...")
        from ollama_processor.services.ollama_service import OllamaService
        from ollama_processor.services.processor_service import ProcessorService

        print("  ✅ All service modules imported successfully")

        # Utils
        print("\n✓ Testing utility modules...")
        from ollama_processor.utils.text_chunker import TextChunker
        from ollama_processor.utils.file_utils import calculate_file_stats

        print("  ✅ All utility modules imported successfully")

        return True
    except Exception as e:
        print(f"\n❌ Import failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_core_functionality():
    """Test basic functionality of core modules."""
    print("\n" + "=" * 60)
    print("Testing Core Functionality")
    print("=" * 60)

    try:
        # Test Config
        print("\n✓ Testing Config...")
        from ollama_processor.core.config import Config

        config = Config()
        title = config.get("app.title", "Default Title")
        print(f"  ✅ Config loaded. App title: {title}")

        # Test Logger
        print("\n✓ Testing Logger...")
        from ollama_processor.core.logger import Logger

        logger = Logger(name="test", log_dir=None)  # No file logging for test
        logger.info("Test log message")
        print("  ✅ Logger works correctly")

        # Test EventBus
        print("\n✓ Testing EventBus...")
        from ollama_processor.core.eventbus import EventBus

        eventbus = EventBus.instance()
        eventbus2 = EventBus.instance()
        assert eventbus is eventbus2, "EventBus should be singleton"
        print("  ✅ EventBus singleton pattern works")

        # Test TextChunker
        print("\n✓ Testing TextChunker...")
        from ollama_processor.utils.text_chunker import TextChunker

        chunker = TextChunker()
        text = "This is a test. " * 100
        chunks = chunker.chunk_text(text, max_chars=100, overlap=20)
        print(f"  ✅ TextChunker created {len(chunks)} chunks")

        # Test Models
        print("\n✓ Testing Models...")
        from ollama_processor.models.pipeline import Pipeline, OperationSettings

        pipeline = Pipeline()
        op = OperationSettings(operation_id="test", config={"name": "Test Operation"})
        pipeline.add_operation(op)
        assert len(pipeline) == 1
        print("  ✅ Pipeline model works correctly")

        return True
    except Exception as e:
        print(f"\n❌ Functionality test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("\n🚀 MVS Architecture Verification Script")
    print("This script verifies the new architecture is working correctly.\n")

    # Test imports
    imports_ok = test_imports()

    # Test functionality
    functionality_ok = test_core_functionality()

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"Imports: {'✅ PASS' if imports_ok else '❌ FAIL'}")
    print(f"Functionality: {'✅ PASS' if functionality_ok else '❌ FAIL'}")

    if imports_ok and functionality_ok:
        print("\n🎉 All tests passed! The MVS architecture is ready.")
        print("\nNext steps:")
        print("1. Run 'python main_new.py' to test with the application")
        print("2. Continue UI layer migration from main.py to ollama_processor/ui/")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
