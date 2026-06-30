from __future__ import annotations
import re
import marimo as mo
from src.models import DiagramOption
from src.diagrams import mermaid, chart, cartoon, wireframe


def _sanitise_html(html: str) -> str:
    """Strip <script> tags from LLM-generated HTML to prevent XSS."""
    return re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)


def preview(option: DiagramOption, image_data: str = "", ratio: str = "16:9") -> mo.Html | object:
    """
    Dispatch to the correct renderer based on diagram type.
    `ratio` is the slide aspect ratio ("16:9" | "4:3") so previews are framed to
    fit a slide. Returns a Marimo-renderable object.
    """
    t = option.type.lower()

    if t in ("graph", "diagram"):
        if option.spec:
            return mermaid.render(option.spec)
        return mo.Html("<em>No diagram spec available yet.</em>")

    if t == "chart":
        if option.spec:
            return chart.render(option.spec, ratio)
        return mo.Html("<em>No chart spec available yet.</em>")

    if t == "cartoon":
        if image_data:
            return cartoon.render_image(image_data)
        return mo.Html("<em>Generate the image using the button below.</em>")

    if t in ("layout", "combo"):
        if option.spec:
            return mo.Html(wireframe.wrap_html(_sanitise_html(option.spec), ratio))
        return mo.Html("<em>No layout spec available yet.</em>")

    return mo.Html(f"<em>Unknown diagram type: {t}</em>")
