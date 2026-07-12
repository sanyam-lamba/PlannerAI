"""LLM client wrapper for the PlannerAI sales agent.

Wraps OpenAI's Responses API behind a minimal `LLMClient` interface so
swapping in Ollama later (per the project's locked stack: OpenAI
Responses API, or Ollama if requested) means adding one new class,
not rewriting every module that calls `generate()`.
"""
from __future__ import annotations

import json
import os

from openai import OpenAI

DEFAULT_MODEL = "gpt-4o-mini"


class LLMClient:
    """Minimal interface every LLM backend must implement."""

    def generate(self, messages: list[dict[str, str]]) -> str:
        """Given a list of {role, content} messages, return the reply text."""
        raise NotImplementedError

    def generate_structured(
        self, messages: list[dict[str, str]], json_schema: dict, schema_name: str
    ) -> dict:
        """Given messages and a JSON schema, return a dict matching that schema."""
        raise NotImplementedError


class OpenAIClient(LLMClient):
    """LLM client backed by OpenAI's Responses API."""

    def __init__(self, model: str = DEFAULT_MODEL, api_key: str | None = None) -> None:
        """Create a client.

        Args:
            model: OpenAI model name to use.
            api_key: API key, or None to read from the OPENAI_API_KEY
                environment variable (loaded from .env automatically
                via config.settings).

        Raises:
            RuntimeError: if no API key is available from either source.
        """
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Copy .env.example to .env and add "
                "your key, or export it in your shell before running the agent."
            )
        self._client = OpenAI(api_key=key)
        self._model = model

    def generate(self, messages: list[dict[str, str]]) -> str:
        """Send messages to the Responses API and return the reply text.

        Args:
            messages: Chat-style messages, e.g. [{"role": "system", ...},
                {"role": "user", ...}].

        Returns:
            The model's reply text.
        """
        response = self._client.responses.create(model=self._model, input=messages)
        return response.output_text

    def generate_structured(
        self, messages: list[dict[str, str]], json_schema: dict, schema_name: str
    ) -> dict:
        """Send messages to the Responses API, forcing a JSON-schema-shaped reply.

        Args:
            messages: Chat-style messages.
            json_schema: A JSON Schema object the reply must conform to.
            schema_name: A short identifier for the schema (required by
                the API, shown in logs/errors, otherwise not used).

        Returns:
            The parsed JSON reply as a dict, guaranteed to match
            `json_schema` (OpenAI enforces this server-side).
        """
        response = self._client.responses.create(
            model=self._model,
            input=messages,
            text={
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "schema": json_schema,
                    "strict": True,
                }
            },
        )
        return json.loads(response.output_text)
