from __future__ import annotations
import marimo as mo
from src.diagrams import wireframe


def render(code: str) -> mo.Html:
    """Render a Mermaid code string as a diagram with a collapsible source view.

    Uses Marimo's built-in `mo.mermaid()` (scripts injected via raw HTML do not
    execute, so the previous CDN approach never rendered). A greyscale init
    directive is prepended so the diagram matches the shared wireframe look.
    Falls back to showing the source only if the diagram fails to construct.
    """
    # Show the author's original code in the source view; theme only the render.
    escaped = code.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    source_view = mo.Html(
        "<details style='margin-top:0.5rem;'>"
        "<summary style='cursor:pointer;color:#666;font-size:0.85em;'>View diagram source</summary>"
        f"<pre style='background:#f5f5f5;padding:0.75rem;border-radius:4px;overflow:auto;'><code>{escaped}</code></pre>"
        "</details>"
    )
    try:
        return mo.vstack([mo.mermaid(wireframe.themed_mermaid(code)), source_view])
    except Exception:
        return source_view
