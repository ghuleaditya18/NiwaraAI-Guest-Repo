"""Google Gemini generative LLM provider using the google-genai Interactions API."""

from typing import Any
from google import genai
from google.genai import _interactions as ix
from google.genai import errors as genai_errors
from google.genai import types
import httpx
import requests

from app.core.config import Settings, get_settings
from app.llm.base import (
    LLMConfigurationError,
    LLMProvider,
    LLMProviderError,
    LLMValidationError,
)
from app.llm.prompt_templates import build_generation_prompt


def _extract_interaction_text(response: Any) -> str:
    """Extract generated text from a google-genai Interaction response."""
    output_text = getattr(response, "output_text", None)
    if isinstance(output_text, str) and output_text.strip():
        return output_text.strip()

    steps = getattr(response, "steps", None) or []
    parts: list[str] = []
    for step in steps:
        content = getattr(step, "content", None)
        if isinstance(content, str) and content.strip():
            parts.append(content.strip())
        elif isinstance(content, list):
            for block in content:
                text = getattr(block, "text", None)
                if isinstance(text, str) and text.strip():
                    parts.append(text.strip())
    return "\n".join(parts).strip()


class GeminiGenerationProvider(LLMProvider):
    """Generates grounded answers via Gemini using the google-genai Interactions API."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-3.8-flash",
        temperature: float = 0.2,
        max_output_tokens: int = 512,
        timeout_seconds: float = 30.0,
        client: Any | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise LLMConfigurationError(
                "GEMINI_API_KEY is not configured. Set it in backend/.env before generating responses."
            )
        cleaned_model = (model or "").strip()
        if not cleaned_model:
            raise LLMConfigurationError("GEMINI_GENERATION_MODEL must not be empty.")
        if "embedding" in cleaned_model.lower():
            raise LLMConfigurationError(
                "GEMINI_GENERATION_MODEL cannot be an embedding model."
            )
        if temperature < 0.0 or temperature > 2.0:
            raise LLMConfigurationError("GEMINI_GENERATION_TEMPERATURE must be between 0.0 and 2.0.")
        if max_output_tokens <= 0:
            raise LLMConfigurationError("GEMINI_GENERATION_MAX_OUTPUT_TOKENS must be positive.")

        self._model_name = cleaned_model
        self._temperature = float(temperature)
        self._max_output_tokens = int(max_output_tokens)
        self._timeout_seconds = float(timeout_seconds)
        self._client = (
            client
            if client is not None
            else genai.Client(
                api_key=api_key.strip(),
                http_options=types.HttpOptions(
                    timeout=max(1000, int(timeout_seconds * 1000))
                ),
            )
        )

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def temperature(self) -> float:
        return self._temperature

    @property
    def max_output_tokens(self) -> int:
        return self._max_output_tokens

    def _map_api_error(self, exc: Exception) -> LLMProviderError:
        status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
        message = str(getattr(exc, "message", None) or exc).lower()

        if isinstance(exc, ix.APITimeoutError) or status_code in (408, 504) or "timeout" in message:
            return LLMProviderError("Gemini generation request timed out. Please retry.")
        if isinstance(exc, (ix.AuthenticationError, ix.PermissionDeniedError)) or status_code in (401, 403) or "api key" in message:
            return LLMProviderError(
                "Gemini API authentication failed. Verify GEMINI_API_KEY in backend/.env."
            )
        if isinstance(exc, ix.NotFoundError) or status_code == 404 or "not found" in message:
            return LLMProviderError(
                f"Gemini generation model '{self._model_name}' is unavailable or not found."
            )
        if isinstance(exc, ix.RateLimitError) or status_code == 429:
            if "quota" in message or "billing" in message or "limit: 0" in message:
                return LLMProviderError(
                    "Gemini API quota exhausted. Check your Gemini API quota or billing limits."
                )
            return LLMProviderError(
                "Gemini generation rate limit exceeded. Please wait and retry."
            )
        if isinstance(exc, ix.APIConnectionError):
            return LLMProviderError("Unable to connect to the Gemini API.")
        return LLMProviderError(
            f"Gemini generation API error (status {status_code or 'unknown'})."
        )

    def generate_answer(
        self,
        *,
        question: str,
        context: str,
        system_instruction: str,
    ) -> str:
        if not question or not question.strip():
            raise LLMValidationError("Guest question must not be empty.")
        if not context or not context.strip():
            raise LLMValidationError("Retrieved context must not be empty.")

        prompt = build_generation_prompt(question=question, context=context)

        try:
            response = self._client.interactions.create(
                model=self._model_name,
                input=prompt,
                system_instruction=system_instruction,
                generation_config={
                    "temperature": self._temperature,
                    "max_output_tokens": self._max_output_tokens,
                },
                automatic_continuation=False,
                timeout=self._timeout_seconds,
            )
        except (ix.APIError, genai_errors.APIError) as exc:
            raise self._map_api_error(exc) from exc
        except (TimeoutError, httpx.TimeoutException, requests.Timeout) as exc:
            raise LLMProviderError(
                "Gemini generation request timed out. Please retry."
            ) from exc
        except Exception as exc:  # noqa: BLE001
            raise LLMProviderError(
                "Unexpected error while calling Gemini generation API."
            ) from exc

        if response is None:
            raise LLMValidationError("Gemini generation returned no response object.")

        errors = getattr(response, "errors", None)
        if errors:
            raise LLMProviderError("Gemini generation returned an error payload.")

        status = str(getattr(response, "status", "") or "").lower()
        if status in {"failed", "cancelled"}:
            raise LLMProviderError(
                f"Gemini generation interaction ended with status '{status}'."
            )

        text = _extract_interaction_text(response)
        if not text:
            raise LLMValidationError(
                "Gemini generation returned an empty response."
            )

        return text


def create_llm_provider(settings: Settings | None = None) -> LLMProvider:
    """Instantiate the configured Gemini generative LLM provider."""
    resolved = settings if settings is not None else get_settings()
    return GeminiGenerationProvider(
        api_key=resolved.gemini_api_key,
        model=resolved.gemini_generation_model,
        temperature=resolved.gemini_generation_temperature,
        max_output_tokens=resolved.gemini_generation_max_output_tokens,
        timeout_seconds=resolved.llm_timeout_seconds,
    )
