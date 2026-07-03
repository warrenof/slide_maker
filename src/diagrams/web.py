from __future__ import annotations
import json

from src.diagrams import wireframe

# ── Browser-ready render payloads for visual ELEMENTS ───────────────────────
# The pure, marimo-free renderer. Only the visual element kinds need server-side
# theming (one source of truth for the greyscale wireframe look); text elements
# (assertion / paragraph / bullets / metric / quote) render directly in the
# frontend. Returns {"kind", "payload"} the frontend switches on:
#
#   {"kind": "plotly",  "payload": {<themed Plotly figure>}}  -> Plotly.newPlot
#   {"kind": "mermaid", "payload": "<themed mermaid source>"} -> mermaid.js
#   {"kind": "image",   "payload": "data:image/...;base64,…"} -> <img>
#   {"kind": "empty" | "error", "payload": "<message>"}


def render_payload(
    kind: str,
    spec: str = "",
    image_data: str = "",
    ratio: str = "16:9",
) -> dict:
    """Return a browser-ready render payload for one visual element."""
    k = (kind or "").lower()

    if k == "chart":
        if spec:
            try:
                fig = json.loads(spec) if isinstance(spec, str) else spec
                return {"kind": "plotly", "payload": wireframe.themed_plotly(fig, ratio)}
            except (ValueError, TypeError) as exc:
                return {"kind": "error", "payload": f"Chart spec is not valid JSON: {exc}"}
        return {"kind": "empty", "payload": "No chart spec yet."}

    if k in ("diagram", "graph"):
        if spec:
            return {"kind": "mermaid", "payload": wireframe.themed_mermaid(spec)}
        return {"kind": "empty", "payload": "No diagram spec yet."}

    if k == "image":
        if image_data:
            return {"kind": "image", "payload": image_data}
        return {"kind": "empty", "payload": "Generate the image below."}

    return {"kind": "error", "payload": f"Element kind is not a visual: {k}"}
