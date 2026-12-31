"""IBM ICA completion agent (same pattern as Data-Story-Studio/backend/llm.py).

All logging goes to stderr: MCP over stdio uses stdout for the protocol, so a stray print
there would corrupt the stream.
"""

import asyncio
import sys
from typing import Any

from config import Settings
from ibm_ica_client import IBMICAClient, IBMICAError


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


class ProviderError(RuntimeError):
    pass


class ContentFilterError(ProviderError):
    pass


class IcaCompletionAgent:
    def __init__(self, settings: Settings, name: str):
        self.settings = settings
        self.name = name
        self.model = settings.ibm_ica_model_id
        fallback = settings.ibm_ica_fallback_model_id
        self.fallback_model = fallback if fallback != self.model else ""
        self.last_model = self.model

    @property
    def configured(self) -> bool:
        return self.settings.llm_configured

    async def complete(self, system: str, user: str, max_tokens: int = 8000) -> str:
        if not self.configured:
            raise ProviderError(
                "IBM ICA is not configured. Set IBM_ICA_ENDPOINT and IBM_ICA_API_KEY in "
                f"{self.settings.model_config.get('env_file')}"
            )

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": user})

        try:
            result = await self._chat(self.model, messages, max_tokens)
        except ContentFilterError:
            if not self.fallback_model:
                raise
            _log(
                f"[IBM_ICA] agent={self.name!r} content_filter on {self.model!r}, "
                f"retrying once with fallback {self.fallback_model!r}"
            )
            result = await self._chat(self.fallback_model, messages, max_tokens)
        self.last_model = result["model"]
        return result["text"].strip()

    async def _chat(self, model: str, messages: list[dict[str, str]], max_tokens: int) -> dict[str, Any]:
        client = IBMICAClient(
            endpoint=self.settings.ibm_ica_endpoint,
            api_key=self.settings.ibm_ica_api_key,
            model_id=model,
        )
        try:
            result = await asyncio.to_thread(client.chat, messages, max_tokens)
        except IBMICAError as err:
            _log(f"[IBM_ICA] agent={self.name!r} FAILED: {err!r}")
            raise ProviderError(f"IBM ICA error: {err}") from err
        if result.get("finish_reason") == "content_filter":
            raise ContentFilterError(f"IBM ICA response from {model} was blocked by the content filter.")
        if result.get("finish_reason") == "length":
            _log(f"[IBM_ICA] agent={self.name!r} reply truncated at max_tokens={max_tokens}")
        result["model"] = model
        return result


def build_agent(settings: Settings, name: str) -> IcaCompletionAgent:
    return IcaCompletionAgent(settings, name)
