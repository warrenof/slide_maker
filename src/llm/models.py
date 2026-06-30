from __future__ import annotations

# Phase defaults — all overridable in the app UI.
# Slugs verified against the live OpenRouter catalogue.
PHASE1_SPLIT = "openai/gpt-4o-mini"  # cheap/fast; chat_json falls back if JSON mode unsupported
PHASE2_REVIEW = "anthropic/claude-sonnet-4-6"
PHASE3_OPTIONS = "anthropic/claude-sonnet-4-6"
IMAGE_GEN = "google/gemini-2.5-flash-image"

# Curated list offered in UI dropdowns
CHAT_MODELS: list[str] = [
    "anthropic/claude-sonnet-4-6",
    "anthropic/claude-haiku-4.5",
    "openai/gpt-4o",
    "openai/gpt-4o-mini",
    "google/gemini-2.5-flash",
    "meta-llama/llama-3.1-8b-instruct",
    "meta-llama/llama-3.3-70b-instruct",
]

# Image-capable models — OpenRouter generates images via /chat/completions
# with the image output modality (see client.generate_image).
IMAGE_MODELS: list[str] = [
    "google/gemini-2.5-flash-image",
    "google/gemini-3.1-flash-image",
    "openai/gpt-5-image",
]


def split_catalogue(models: list) -> tuple[list[str], list[str]]:
    """Split a raw OpenRouter /models catalogue into (chat_ids, image_ids).

    A model is image-capable when "image" appears in its output modalities;
    everything else (text output) is offered as a chat model. Returns sorted,
    de-duped id lists. Falls back to the curated lists when the catalogue is
    empty (e.g. the network fetch failed).
    """
    if not models:
        return list(CHAT_MODELS), list(IMAGE_MODELS)

    chat_ids: set[str] = set()
    image_ids: set[str] = set()
    for m in models:
        mid = m.get("id")
        if not mid:
            continue
        arch = m.get("architecture") or {}
        out = arch.get("output_modalities") or []
        # Some entries encode modality as "text+image->text"; check both shapes.
        modality = arch.get("modality") or ""
        is_image = "image" in out or "image" in modality.split("->")[-1]
        (image_ids if is_image else chat_ids).add(mid)

    return sorted(chat_ids), sorted(image_ids)
