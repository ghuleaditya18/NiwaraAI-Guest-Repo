"""Abstract LLM provider interface and error classes."""

from abc import ABC, abstractmethod


class LLMConfigurationError(RuntimeError):
    """Raised when LLM model settings or API credentials are missing or invalid."""


class LLMValidationError(ValueError):
    """Raised when generation inputs or returned responses fail validation."""


class LLMProviderError(RuntimeError):
    """Raised when an external LLM API request fails."""


class LLMProvider(ABC):
    """Interface enabling interchangeable generative LLM backends."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier for the LLM provider (e.g., 'gemini')."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Configured generation model name."""

    @property
    @abstractmethod
    def temperature(self) -> float:
        """Configured sampling temperature."""

    @property
    @abstractmethod
    def max_output_tokens(self) -> int:
        """Configured maximum output tokens."""

    @abstractmethod
    def generate_answer(
        self,
        *,
        question: str,
        context: str,
        system_instruction: str,
    ) -> str:
        """Generate a grounded natural-language response given question and context."""
