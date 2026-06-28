from __future__ import annotations
import os
import json
import time
import threading
import httpx

BASE_URL = "https://openrouter.ai/api/v1"
TIMEOUT = 120.0


# ── Usage / cost accounting ────────────────────────────────────────────────
# Phase 3 issues calls from a ThreadPoolExecutor, so the tally is lock-guarded.
_usage_lock = threading.Lock()
_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost": 0.0, "calls": 0}


def _record_usage(response_json: dict) -> None:
    u = response_json.get("usage") or {}
    with _usage_lock:
        _usage["prompt_tokens"] += int(u.get("prompt_tokens", 0) or 0)
        _usage["completion_tokens"] += int(u.get("completion_tokens", 0) or 0)
        _usage["total_tokens"] += int(u.get("total_tokens", 0) or 0)
        _usage["cost"] += float(u.get("cost", 0.0) or 0.0)
        _usage["calls"] += 1


def get_usage() -> dict:
    """Return a snapshot of cumulative token/cost usage across all calls this session."""
    with _usage_lock:
        return dict(_usage)


def reset_usage() -> None:
    with _usage_lock:
        for k in _usage:
            _usage[k] = 0 if k != "cost" else 0.0


def _api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        raise EnvironmentError("OPENROUTER_API_KEY is not set in .env")
    return key


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/slide-maker",
        "X-Title": "Slide Maker",
    }


def _with_retry(fn, retries: int = 2):
    for attempt in range(retries + 1):
        try:
            return fn()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 429 and attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise
        except httpx.TimeoutException:
            if attempt < retries:
                continue
            raise


def chat(
    messages: list[dict],
    model: str,
    temperature: float = 0.7,
    response_format: dict | None = None,
) -> str:
    payload: dict = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "usage": {"include": True},  # ask OpenRouter to return token + cost accounting
    }
    if response_format:
        payload["response_format"] = response_format

    def _call():
        resp = httpx.post(
            f"{BASE_URL}/chat/completions",
            headers=_headers(),
            json=payload,
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        body = resp.json()
        _record_usage(body)
        return body["choices"][0]["message"]["content"]

    return _with_retry(_call)


def _extract_json(raw: str) -> dict:
    """Parse a model response into a dict, tolerating ```fences``` and surrounding prose."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Last resort: grab the outermost {...} span and try again
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end > start:
            return json.loads(raw[start:end + 1])
        raise


def chat_json(messages: list[dict], model: str, temperature: float = 0.3) -> dict:
    """Chat and parse the response as JSON.

    Tries OpenAI-style JSON mode first; if the model rejects `response_format`
    (many open models do) or returns non-JSON, retries once without it and
    extracts JSON from the raw text. Raises ValueError if still unparseable.
    """
    try:
        raw = chat(messages, model, temperature, response_format={"type": "json_object"})
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (400, 404, 422):
            # Model likely doesn't support response_format — retry without it.
            raw = chat(messages, model, temperature)
        else:
            raise

    try:
        return _extract_json(raw)
    except json.JSONDecodeError:
        # JSON mode wasn't honoured — one more plain attempt before giving up.
        raw = chat(messages, model, temperature)

    try:
        return _extract_json(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"LLM returned invalid JSON ({exc}). Raw response (first 500 chars):\n{raw[:500]}"
        ) from exc


def generate_image(prompt: str, model: str) -> str:
    """Generate an image and return a data URI (or URL).

    OpenRouter exposes image generation through `/chat/completions` with the
    image output modality — NOT a separate `/images/generations` endpoint.
    The image comes back as `choices[0].message.images[0].image_url.url`,
    typically a `data:image/png;base64,...` URI. `model` must be an
    image-capable model (see IMAGE_MODELS).
    """
    def _call():
        resp = httpx.post(
            f"{BASE_URL}/chat/completions",
            headers=_headers(),
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "modalities": ["image", "text"],
                "usage": {"include": True},
            },
            timeout=180.0,
        )
        resp.raise_for_status()
        body = resp.json()
        _record_usage(body)
        message = body["choices"][0]["message"]
        images = message.get("images") or []
        if images:
            url = images[0].get("image_url", {}).get("url", "")
            if url:
                return url
        raise ValueError(
            "Model returned no image. Pick an image-capable model (IMAGE_MODELS)."
        )

    return _with_retry(_call)
