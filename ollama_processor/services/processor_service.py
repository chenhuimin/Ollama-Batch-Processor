"""Processing orchestration service - extracted from Translator.py."""

import asyncio
import os
from typing import List, Dict, Any
from PySide6.QtCore import QObject

from ..utils.text_chunker import TextChunker
from ..core.eventbus import EventBus
from ..models.pipeline import Pipeline, OperationSettings
from .ollama_service import OllamaService


class ProcessorService(QObject):
    """
    High-level processing service that orchestrates the entire pipeline.
    Coordinates between Ollama service, file I/O, and UI updates via EventBus.
    """

    def __init__(
        self,
        config: Dict[str, Any],
        ollama_host: str = "http://localhost:11434",
        parent=None,
    ):
        """
        Initialize processor service.

        Args:
            config: Application configuration
            ollama_host: Ollama API host
            parent: Parent QObject
        """
        super().__init__(parent)
        self.config = config
        self.ollama = OllamaService(ollama_host, parent=self)
        self.chunker = TextChunker()
        self.eventbus = EventBus.instance()

        self.is_running = False
        self.output_base_path = None

    async def process_pipeline(
        self, input_path: str, output_path: str, pipeline: Pipeline
    ):
        """
        Process entire pipeline for a single file.

        Args:
            input_path: Input file path
            output_path: Output file path
            pipeline: Processing pipeline configuration
        """
        if self.is_running:
            self.eventbus.processing_error.emit("A process is already running.")
            return

        self.is_running = True
        self.output_base_path = output_path

        # Test connection
        if not await self.ollama.test_connection():
            self.is_running = False
            return

        # Read input file
        try:
            self.eventbus.log_message.emit("📖 Reading input file...")
            with open(input_path, "r", encoding="utf-8") as f:
                text = f.read()
            self.eventbus.log_message.emit(f"✅ Loaded {len(text)} characters")
        except Exception as e:
            self.eventbus.processing_error.emit(f"File reading error: {e}")
            self.is_running = False
            return

        step_counter = 1

        # Process each operation in pipeline
        for op_settings in pipeline:
            if not self.is_running:
                break

            op_id = op_settings.operation_id
            op_config = op_settings.config

            self.eventbus.log_message.emit(
                f"🔄 Starting: {op_config.get('tab_name', op_id)}"
            )

            if op_id == "translation":
                text = await self._execute_translation(text, op_settings)
                step_name = op_config.get("step_name", "translated")
                self._save_step(text, f"{step_counter:02d}_{step_name}")
                step_counter += 1
            else:
                # Collect enabled sub-operations
                enabled_sub_ops = []
                sub_ops = op_config.get("sub_operations", {})

                for sub_op_id in sub_ops.keys():
                    if op_settings.get(sub_op_id, False):
                        enabled_sub_ops.append(sub_op_id)

                if enabled_sub_ops:
                    text = await self._execute_combined_operation(
                        text, op_settings, enabled_sub_ops
                    )
                    step_names = [
                        sub_ops[sub_op_id].get("step_name", sub_op_id)
                        for sub_op_id in enabled_sub_ops
                    ]
                    combined_step_name = "_".join(step_names)
                    self._save_step(text, f"{step_counter:02d}_{combined_step_name}")
                    step_counter += 1

        # Save final output
        if self.is_running:
            try:
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(text)
                self.eventbus.processing_finished.emit(output_path)
            except Exception as e:
                self.eventbus.processing_error.emit(f"File writing error: {e}")

        self.is_running = False

    async def _execute_translation(
        self, text: str, op_settings: OperationSettings
    ) -> str:
        """Execute translation operation."""
        op_config = op_settings.config
        model = op_settings.model or op_settings.get("model", "mistral:latest")

        src_lang = op_settings.get("source_language", "English")
        target_lang = op_settings.get("target_language", "Czech")
        chunk_size = op_settings.chunk_size
        overlap = op_settings.overlap
        deduplicate = op_settings.get("deduplicate", True)

        prompts = op_config.get("prompts", {})
        chunks = self.chunker.chunk_text(text, chunk_size, overlap)
        total_chunks = len(chunks)

        self.eventbus.log_message.emit(
            f"📝 Translation: {src_lang} → {target_lang} | {total_chunks} chunks | Model: {model}"
        )

        translated_parts = []

        for i, (chunk, context, is_first) in enumerate(chunks):
            if not self.is_running:
                break

            # Build prompts
            if not is_first and context:
                context_snippet = context[-150:] if len(context) > 150 else context
                system_prompt = prompts.get("system_continuation", "").format(
                    src_lang=src_lang, target_lang=target_lang
                )
                user_prompt = prompts.get("user_continuation", "").format(
                    src_lang=src_lang,
                    target_lang=target_lang,
                    context_snippet=context_snippet,
                    chunk=chunk,
                )
            else:
                system_prompt = prompts.get("system_first", "").format(
                    src_lang=src_lang, target_lang=target_lang
                )
                user_prompt = prompts.get("user_first", "").format(
                    src_lang=src_lang, target_lang=target_lang, chunk=chunk
                )

            # Process chunk
            translated_chunk = await self.ollama.process_with_llm(
                chunk, system_prompt, user_prompt, model, temperature=0.3
            )

            translated_parts.append(translated_chunk)

            # Update progress
            phase = f"Translating ({src_lang} → {target_lang})"
            self.eventbus.processing_progress.emit(i + 1, total_chunks, phase)

            await asyncio.sleep(0.1)

        result = "\n\n".join(translated_parts)

        if deduplicate:
            result = self.chunker.deduplicate_paragraphs(result)

        return result

    async def _execute_combined_operation(
        self, text: str, op_settings: OperationSettings, enabled_sub_ops: List[str]
    ) -> str:
        """Execute multiple sub-operations in single pass."""
        if not enabled_sub_ops:
            return text

        op_config = op_settings.config
        model = op_settings.model or op_settings.get("model", "mistral:latest")
        temperature = op_settings.get("temperature", 0.5)

        chunk_size = op_settings.chunk_size
        overlap = op_settings.overlap

        system_prompt, user_prompt_template = self._build_combined_prompt(
            op_settings, enabled_sub_ops
        )
        chunks = self.chunker.chunk_text(text, chunk_size, overlap)

        processed_chunks = []
        total = len(chunks)

        op_name = op_config.get("tab_name", "Processing")
        task_count = len(enabled_sub_ops)

        self.eventbus.log_message.emit(
            f"🔧 {op_name}: {task_count} tasks combined | {total} chunks | Model: {model}"
        )

        for idx, (chunk, context, is_first) in enumerate(chunks):
            if not self.is_running:
                break

            formatted_user = user_prompt_template.format(text=chunk)

            processed = await self.ollama.process_with_llm(
                chunk, system_prompt, formatted_user, model, temperature
            )
            processed_chunks.append(processed)

            phase = f"{op_name} ({task_count} tasks combined)"
            self.eventbus.processing_progress.emit(idx + 1, total, phase)

            await asyncio.sleep(0.05)

        result = "\n\n".join(processed_chunks)
        result = self.chunker.deduplicate_paragraphs(result)

        return result

    def _build_combined_prompt(
        self, op_settings: OperationSettings, enabled_sub_ops: List[str]
    ) -> tuple:
        """Build combined system and user prompts for multiple sub-operations."""
        op_config = op_settings.config
        sub_ops = op_config.get("sub_operations", {})

        system_parts = [
            "You are a professional content rewriter and editor. You will perform MULTIPLE tasks on the provided text in a SINGLE pass.",
            "\nYour tasks are:",
        ]

        task_descriptions = []

        task_name_map = {
            "improve_flow": "improve flow and readability",
            "simplify_language": "simplify complex language",
            "remove_idioms": "replace idioms with literal language",
            "adjust_tone_formal": "adjust tone to be more formal",
            "adjust_tone_casual": "adjust tone to be more casual",
            "adjust_tone_professional": "adjust tone to be more professional",
            "adjust_tone_conversational": "adjust tone to be more conversational",
        }

        for idx, sub_op_id in enumerate(enabled_sub_ops, 1):
            if sub_op_id not in sub_ops:
                continue

            task_name = task_name_map.get(sub_op_id, sub_op_id.replace("_", " "))
            task_descriptions.append(task_name)
            system_parts.append(f"\n{idx}. {task_name}")

        system_parts.extend(
            [
                "\n\nCRITICAL REQUIREMENTS:",
                "• Perform ALL tasks listed above in a single pass",
                "• DO NOT translate or change the language",
                "• Do NOT omit any content or alter meaning",
                "• Preserve all key points and details",
                "\nOUTPUT FORMAT:",
                "Output ONLY the fully processed text. No explanations.",
            ]
        )

        system_prompt = "".join(system_parts)

        tasks_list = ", ".join(task_descriptions[:-1]) + (
            f", and {task_descriptions[-1]}"
            if len(task_descriptions) > 1
            else task_descriptions[0]
        )
        user_prompt = f"Process this text by applying these tasks: {tasks_list}.\n\nText to process:\n\n{{text}}"

        return system_prompt, user_prompt

    def _save_step(self, content: str, step_name: str):
        """Save processing step to file."""
        try:
            if self.output_base_path:
                base, ext = os.path.splitext(self.output_base_path)
                step_file = f"{base}_step_{step_name}{ext}"

                with open(step_file, "w", encoding="utf-8") as f:
                    f.write(content)

                self.eventbus.log_message.emit(
                    f"💾 Step saved: {os.path.basename(step_file)}"
                )
        except Exception as e:
            self.eventbus.processing_error.emit(f"Error saving step {step_name}: {e}")

    def stop_processing(self):
        """Stop current processing."""
        self.is_running = False
        self.eventbus.processing_stopped.emit()
