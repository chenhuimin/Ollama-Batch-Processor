"""Ollama LLM processing service - core business logic extracted from Translator.py."""

import asyncio
from ollama import AsyncClient, ResponseError
from PySide6.QtCore import QObject

from ..utils.text_chunker import TextChunker
from ..core.eventbus import EventBus


class OllamaService(QObject):
    """
    Service for interacting with Ollama LLM API.
    Handles low-level LLM communication without direct UI dependencies.
    """

    def __init__(self, ollama_host: str = "http://localhost:11434", parent=None):
        """
        Initialize Ollama service.

        Args:
            ollama_host: Ollama API host URL
            parent: Parent QObject
        """
        super().__init__(parent)
        self.client = AsyncClient(host=ollama_host)
        self.eventbus = EventBus.instance()
        self.is_connected = False

    async def test_connection(self) -> bool:
        """
        Test connection to Ollama service.

        Returns:
            True if connected successfully
        """
        try:
            await self.client.list()
            self.is_connected = True
            self.eventbus.log_message.emit("✅ Ollama connected successfully")
            return True
        except asyncio.TimeoutError:
            self.is_connected = False
            error_msg = "⏱️ Timeout: Cannot connect to Ollama (5 sec timeout). Is Ollama running?"
            self.eventbus.processing_error.emit(error_msg)
            return False
        except Exception as e:
            self.is_connected = False
            error_msg = (
                f"🔌 Cannot connect to Ollama: {e}\n\nMake sure Ollama is running!"
            )
            self.eventbus.processing_error.emit(error_msg)
            return False

    async def list_models(self) -> list:
        """
        Get list of available models from Ollama.

        Returns:
            List of model names
        """
        try:
            result = await self.client.list()
            if hasattr(result, "models"):
                models = [model.model for model in result.models]
            else:
                models = []

            self.eventbus.model_list_updated.emit(models)
            return models
        except Exception as e:
            self.eventbus.log_message.emit(f"⚠️ Could not fetch models: {e}")
            # Fallback models
            return ["mistral:latest", "llama3.2:latest", "qwen2.5:latest"]

    async def process_with_llm(
        self,
        text: str,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.3,
    ) -> str:
        """
        Process text with LLM using specified prompts.

        Args:
            text: Text to process
            system_prompt: System prompt for LLM
            user_prompt: User prompt for LLM
            model: Model name to use
            temperature: Temperature parameter for generation

        Returns:
            Processed text from LLM
        """
        # Ensure model is string
        if not isinstance(model, str):
            model = str(model)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        print(f"[DEBUG] ===== OLLAMA CALL START =====")
        print(f"[DEBUG] Model: '{model}' (type: {type(model)})")
        print(f"[DEBUG] Text length: {len(text)} chars")
        print(f"[DEBUG] Temperature: {temperature}")

        try:
            response = await self.client.chat(
                model=model,
                messages=messages,
                options={
                    "temperature": temperature,
                    "top_p": 0.9,
                    "num_predict": -1,
                },
            )

            print(f"[DEBUG] Response type: {type(response)}")

            # Handle both dict and object responses
            try:
                if isinstance(response, dict):
                    result = response["message"]["content"].strip()
                elif hasattr(response, "message"):
                    if hasattr(response.message, "content"):
                        result = response.message.content.strip()
                    else:
                        result = str(response.message).strip()
                else:
                    result = str(response).strip()
            except (KeyError, AttributeError) as e:
                raise Exception(
                    f"Cannot parse Ollama response: {type(response)}. Error: {e}"
                )

            print(f"[DEBUG] Got response: {len(result)} chars")
            print(f"[DEBUG] ===== OLLAMA CALL SUCCESS =====")

            # Remove unwanted prefixes
            result = self._clean_response(result)

            return result

        except asyncio.TimeoutError:
            error_msg = (
                f"⏱️ Timeout: Ollama took too long. Check if model '{model}' is loaded."
            )
            print(f"[DEBUG] ===== TIMEOUT ERROR =====")
            self.eventbus.processing_error.emit(error_msg)
            return f"[TIMEOUT ERROR: {text[:100]}...]"
        except ConnectionError as e:
            error_msg = f"🔌 Connection Error: {e}"
            print(f"[DEBUG] ===== CONNECTION ERROR =====")
            self.eventbus.processing_error.emit(error_msg)
            return f"[CONNECTION ERROR: {text[:100]}...]"
        except ResponseError as e:
            error_msg = f"❌ Ollama Error: {e.error}"
            print(f"[DEBUG] ===== RESPONSE ERROR =====")
            self.eventbus.processing_error.emit(error_msg)
            return f"[PROCESSING FAILED: {text[:100]}...]"
        except Exception as e:
            error_msg = f"❌ Unexpected Error: {type(e).__name__}: {str(e)}"
            print(f"[DEBUG] ===== UNEXPECTED ERROR =====")
            import traceback

            print(f"[DEBUG] Traceback:\n{traceback.format_exc()}")
            self.eventbus.processing_error.emit(error_msg)
            return f"[ERROR: {text[:100]}...]"

    def _clean_response(self, text: str) -> str:
        """Remove common unwanted prefixes from LLM response."""
        unwanted_prefixes = [
            "here is the translation:",
            "translation:",
            "here's the translation:",
            "translated text:",
            "here is the complete translation:",
            "complete translation:",
            "here is the processed text:",
            "processed text:",
        ]

        text_lower = text.lower()
        for prefix in unwanted_prefixes:
            if text_lower.startswith(prefix):
                text = text[len(prefix) :].strip()
                break

        return text
