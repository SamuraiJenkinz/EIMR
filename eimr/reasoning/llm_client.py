"""
LLM client abstraction using LiteLLM.

Provides provider-agnostic LLM interface with structured outputs.
"""

import os
from typing import Optional, Type, TypeVar, Any
from pydantic import BaseModel
import litellm
import logging
import json

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)


class LLMClient:
    """Abstract LLM client using LiteLLM."""

    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.0
    ):
        """
        Initialize LLM client.

        Args:
            model: Model name (e.g., "claude-sonnet-4.5", "gpt-4o")
            api_key: API key (if not in environment)
            temperature: Sampling temperature
        """
        self.model = model or self._get_default_model()
        self.temperature = temperature

        # Set API key in environment if provided
        if api_key:
            if self.model.startswith('claude'):
                os.environ['ANTHROPIC_API_KEY'] = api_key
            elif self.model.startswith('gpt'):
                os.environ['OPENAI_API_KEY'] = api_key

        logger.info(f"Initialized LLM client with model: {self.model}")

    def _get_default_model(self) -> str:
        """Get default model based on available API keys."""
        if os.getenv('ANTHROPIC_API_KEY'):
            return 'claude-sonnet-4.5'
        elif os.getenv('OPENAI_API_KEY'):
            return 'gpt-4o'
        else:
            raise ValueError(
                "No API keys found. Set ANTHROPIC_API_KEY or OPENAI_API_KEY"
            )

    def completion(
        self,
        messages: list[dict],
        response_format: Optional[Type[T]] = None,
        max_tokens: int = 4096
    ) -> T | str:
        """
        Get completion with optional structured output.

        Args:
            messages: List of message dicts
            response_format: Pydantic model for structured output
            max_tokens: Maximum tokens in response

        Returns:
            Parsed Pydantic model or raw string response
        """
        try:
            # Prepare kwargs
            kwargs = {
                'model': self.model,
                'messages': messages,
                'temperature': self.temperature,
                'max_tokens': max_tokens
            }

            # Add response format if provided
            if response_format:
                # LiteLLM supports response_format for structured outputs
                kwargs['response_format'] = response_format

            # Make API call
            response = litellm.completion(**kwargs)

            # Extract content
            content = response.choices[0].message.content

            # Parse if response_format was provided
            if response_format:
                try:
                    # Try to parse as JSON
                    parsed = response_format.model_validate_json(content)
                    return parsed
                except Exception as e:
                    logger.warning(f"Failed to parse structured output: {e}")
                    # Fallback: try to extract JSON from content
                    json_content = self._extract_json(content)
                    if json_content:
                        parsed = response_format.model_validate_json(json_content)
                        return parsed
                    raise

            return content

        except Exception as e:
            logger.error(f"LLM completion failed: {e}")
            raise

    def _extract_json(self, content: str) -> Optional[str]:
        """Extract JSON from markdown code blocks or raw text."""
        # Try to find JSON in code blocks
        if '```json' in content:
            start = content.find('```json') + 7
            end = content.find('```', start)
            if end > start:
                return content[start:end].strip()

        # Try to find JSON object
        if '{' in content and '}' in content:
            start = content.find('{')
            end = content.rfind('}') + 1
            return content[start:end]

        return None

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: Optional[Type[T]] = None
    ) -> T | str:
        """
        Simple chat completion.

        Args:
            system_prompt: System message
            user_prompt: User message
            response_format: Optional Pydantic model for structured output

        Returns:
            Parsed model or raw response
        """
        messages = [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt}
        ]

        return self.completion(messages, response_format)
