"""Thin OpenAI wrapper: JSON answers with token cost and latency for every call."""
import json
import os
import time

# USD per 1M tokens (input, output), OpenAI standard list prices, checked 9 Dec 2026
PRICES = {"gpt-5.6-luna": (0.20, 1.20), "gpt-5.6-terra": (2.00, 12.00),
          "gpt-4.1-mini": (0.40, 1.60), "gpt-4o-mini": (0.15, 0.60)}
DEFAULT_MODEL = "gpt-5.6-luna"


def has_key() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def chat_json(model: str, system: str, user: str) -> tuple[dict, dict]:
    from openai import OpenAI

    t0 = time.time()
    # GPT-5.x models accept only the default temperature
    extra = {} if model.startswith("gpt-5") else {"temperature": 0}
    resp = OpenAI().chat.completions.create(
        model=model, response_format={"type": "json_object"}, **extra,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    latency = time.time() - t0
    u = resp.usage
    pin, pout = PRICES[model]
    usage = {"modell": model, "tokens_ein": u.prompt_tokens, "tokens_aus": u.completion_tokens,
             "kosten_usd": round((u.prompt_tokens * pin + u.completion_tokens * pout) / 1e6, 6),
             "latenz_s": round(latency, 2)}
    return json.loads(resp.choices[0].message.content), usage
