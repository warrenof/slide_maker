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
