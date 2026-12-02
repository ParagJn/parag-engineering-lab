"""Parse JSON out of an LLM reply (handles ```json fences and stray prose)."""

import json


def parse_llm_json(text: str, tag: str = "LLM") -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]

    try:
        return json.loads(text, strict=False)
    except json.JSONDecodeError as first_err:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start == -1 or end <= start:
            print(f"[{tag}] no braces found. full raw response:\n{text}", flush=True)
            raise ValueError(f"Failed to parse JSON from {tag} response")
        try:
            return json.loads(text[start:end], strict=False)
        except json.JSONDecodeError as second_err:
            chunk = text[start:end]
            lo, hi = max(0, second_err.pos - 300), min(len(chunk), second_err.pos + 300)
            print(
                f"[{tag}] JSON parse failed twice. len={len(text)} "
                f"first_err={first_err} second_err={second_err}\n"
                f"[{tag}] context around failure:\n{chunk[lo:hi]!r}\n"
                f"[{tag}] full raw response:\n{text}",
                flush=True,
            )
            raise
