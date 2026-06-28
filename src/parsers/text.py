from __future__ import annotations
import re
import json
from src.models import Slide


def parse(data: bytes, llm_split_fn) -> list[Slide]:
    """
    Use an LLM to propose slide splits for unstructured plain text.
    llm_split_fn: callable(text: str) -> list[dict] with keys {title, content}
    """
    text = data.decode("utf-8", errors="replace")
    raw = llm_split_fn(text)
    slides = [
        Slide(index=i, title=item.get("title", f"Slide {i+1}"), content=item.get("content", ""), source_format="txt")
        for i, item in enumerate(raw)
    ]
    return slides or [Slide(index=0, title="Slide 1", content=text.strip(), source_format="txt")]


def parse_local(data: bytes) -> list[Slide]:
    """
    Fallback: split on blank-line-separated paragraphs when no LLM is available yet.
    Each paragraph becomes a slide; first line becomes the title.
    """
    text = data.decode("utf-8", errors="replace")
    blocks = [b.strip() for b in re.split(r"\n{2,}", text) if b.strip()]
    slides = []
    for i, block in enumerate(blocks):
        lines = block.splitlines()
        title = lines[0][:80]
        content = "\n".join(lines[1:]).strip() if len(lines) > 1 else ""
        slides.append(Slide(index=i, title=title, content=content, source_format="txt"))
    return slides or [Slide(index=0, title="Slide 1", content=text.strip(), source_format="txt")]


