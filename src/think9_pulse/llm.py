"""LLM adapter with a deterministic offline fallback.

The prototype is designed to run with ZERO API keys so reviewers can execute it
instantly. If an OpenAI-compatible key is present it will use the model for
classification; otherwise it transparently falls back to a fast, explainable
rule-based classifier (see `agents.classifier`).

This mirrors the production design: a single `LLMClient` interface that the rest
of the system depends on, so swapping GPT-4o / Claude / a fine-tuned model is a
one-line change and never touches agent logic.
"""
from __future__ import annotations

import json
import os
from typing import Optional


class LLMClient:
    """Thin interface around a chat/JSON completion call."""

    def __init__(self) -> None:
        self.api_key = os.environ.get("OPENAI_API_KEY")
        self.model = os.environ.get("THINK9_MODEL", "gpt-4o-mini")
        self._client = None
        if self.api_key:
            try:
                from openai import OpenAI  # type: ignore

                self._client = OpenAI(api_key=self.api_key)
            except Exception:
                # SDK missing or misconfigured -> stay in offline mode.
                self._client = None

    @property
    def is_live(self) -> bool:
        return self._client is not None

    def classify(self, prompt: str) -> Optional[dict]:
        """Return a parsed JSON dict from the model, or None to signal fallback."""
        if not self._client:
            return None
        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a customer-feedback triage engine for a "
                            "multi-brand consumer company. Respond ONLY with JSON."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )
            return json.loads(resp.choices[0].message.content)
        except Exception:
            return None
