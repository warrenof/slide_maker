from __future__ import annotations
import marimo as mo


def render(code: str) -> mo.Html:
    """Render a Mermaid code string as a diagram with a collapsible source view.

    Uses Marimo's built-in `mo.mermaid()` (scripts injected via raw HTML do not
    execute, so the previous CDN approach never rendered). Falls back to showing
    the source only if the diagram itself fails to construct.
    """
    escaped = code.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    source_view = mo.Html(
        "<details style='margin-top:0.5rem;'>"
        "<summary style='cursor:pointer;color:#666;font-size:0.85em;'>View diagram source</summary>"
        f"<pre style='background:#f5f5f5;padding:0.75rem;border-radius:4px;overflow:auto;'><code>{escaped}</code></pre>"
        "</details>"
    )
    try:
        return mo.vstack([mo.mermaid(code), source_view])
    except Exception:
        return source_view
