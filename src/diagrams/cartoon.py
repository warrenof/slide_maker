from __future__ import annotations
import marimo as mo
from src.llm import client as llm_client


def render_image(image_data: str) -> mo.Html:
    """Render a base64 data URI or URL as an <img> tag."""
    return mo.Html(
        f'<img src="{image_data}" style="max-width:100%;border-radius:8px;" />'
    )


def generate(prompt: str, model: str) -> str:
    """Call OpenRouter image generation and return a data URI or URL string."""
    return llm_client.generate_image(prompt, model)
