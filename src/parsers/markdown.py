from __future__ import annotations
import re
from src.models import Slide


def parse(data: bytes) -> list[Slide]:
    text = data.decode("utf-8", errors="replace")
    # Split on lines that are ## or # headings (slide boundaries)
    pattern = re.compile(r"^(#{1,3})\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(text))

    if not matches:
        return [Slide(index=0, title="Slide 1", content=text.strip(), source_format="md")]

    slides: list[Slide] = []
    for i, match in enumerate(matches):
        title = match.group(2).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        slides.append(Slide(index=i, title=title, content=content, source_format="md"))

    return slides
