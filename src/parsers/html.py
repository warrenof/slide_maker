from __future__ import annotations
from bs4 import BeautifulSoup
from src.models import Slide


def parse(data: bytes) -> list[Slide]:
    try:
        soup = BeautifulSoup(data, "lxml")
    except Exception:
        soup = BeautifulSoup(data, "html.parser")
    slides: list[Slide] = []

    # Heuristic: each <section>, <article>, or top-level <div class="slide"> is a slide.
    # Fall back to splitting on <h1>/<h2> headings if no structural elements found.
    containers = (
        soup.find_all("section")
        or soup.find_all("article")
        or soup.find_all("div", class_=lambda c: c and "slide" in c)
    )

    if containers:
        for i, el in enumerate(containers):
            heading = el.find(["h1", "h2", "h3"])
            title = heading.get_text(strip=True) if heading else f"Slide {i + 1}"
            if heading:
                heading.decompose()
            content = el.get_text(separator="\n", strip=True)
            slides.append(Slide(index=i, title=title, content=content, source_format="html"))
    else:
        # Split on heading tags as slide boundaries
        headings = soup.find_all(["h1", "h2"])
        for i, h in enumerate(headings):
            title = h.get_text(strip=True)
            parts: list[str] = []
            for sibling in h.find_next_siblings():
                if sibling.name in ("h1", "h2"):
                    break
                text = sibling.get_text(separator="\n", strip=True)
                if text:
                    parts.append(text)
            slides.append(Slide(index=i, title=title, content="\n\n".join(parts), source_format="html"))

    return slides or [Slide(index=0, title="Slide 1", content=soup.get_text(strip=True), source_format="html")]
