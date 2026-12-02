from __future__ import annotations

import asyncio
from typing import Any

from .config import Settings
from .ibm_ica_client import IBMICAClient, IBMICAError, IBMICAResponseError


class LLMError(RuntimeError):
    pass


class ContentFilterError(LLMError):
    pass


class IcaLLM:
    """IBM ICA chat completions with one content-filter fallback retry."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.model = settings.ibm_ica_model_id
        fallback = settings.ibm_ica_fallback_model_id
        self.fallback_model = fallback if fallback and fallback != self.model else ""

    @property
    def configured(self) -> bool:
        return bool(self.settings.ibm_ica_endpoint and self.settings.ibm_ica_api_key)

    async def _chat(self, model: str, messages: list[dict[str, Any]], max_tokens: int) -> dict[str, Any]:
        client = IBMICAClient(
            endpoint=self.settings.ibm_ica_endpoint,
            api_key=self.settings.ibm_ica_api_key,
            model_id=model,
            timeout=self.settings.llm_timeout_seconds,
        )
        budget = self.settings.scene_thinking_budget_tokens
        try:
            try:
                result = await asyncio.to_thread(client.chat, messages, max_tokens, None, budget)
            except IBMICAResponseError as err:
                # A model that does not accept the thinking parameter: retry plainly.
                if not budget or err.http_code != 400:
                    raise
                print(f"[scene] {model} rejected the thinking budget ({err}); retrying without it", flush=True)
                result = await asyncio.to_thread(client.chat, messages, max_tokens)
        except IBMICAError as err:
            raise LLMError(f"IBM ICA error: {err}") from err
        if result.get("finish_reason") == "content_filter":
            raise ContentFilterError(f"IBM ICA response from {model} was blocked by the content filter.")
        result["model"] = model
        print(
            f"[scene] {model} finish={result.get('finish_reason')} usage={result.get('usage')} "
            f"chars={len(result['text'])} head={result['text'][:120]!r}",
            flush=True,
        )
        return result

    async def complete(self, messages: list[dict[str, Any]]) -> tuple[str, str]:
        """Return (text, model used)."""
        if not self.configured:
            raise LLMError("IBM ICA is not configured. Set IBM_ICA_ENDPOINT and IBM_ICA_API_KEY in backend/.env.")
        max_tokens = self.settings.scene_max_output_tokens
        try:
            result = await self._chat(self.model, messages, max_tokens)
        except ContentFilterError:
            if not self.fallback_model:
                raise
            result = await self._chat(self.fallback_model, messages, max_tokens)
        if result.get("finish_reason") == "length":
            raise LLMError("The model ran out of output space before finishing the scene. Try again or simplify the concept.")
        if not result["text"].strip():
            raise LLMError("The model returned an empty response. Try again.")
        return result["text"].strip(), result["model"]
