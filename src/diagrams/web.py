from __future__ import annotations
import json
import re

from src.diagrams import wireframe

# ── Browser-ready render payloads ───────────────────────────────────────────
# The pure, marimo-free counterpart to src/diagrams/renderer.preview(). Instead
# of boxing a spec into a Marimo display object, it returns the already-themed
# artifact the frontend renders natively:
#
#   {"kind": "mermaid", "payload": "<themed mermaid source>"}   -> mermaid.js
#   {"kind": "vega",    "payload": {<vega-lite spec dict>}}      -> vega-embed
#   {"kind": "html",    "payload": "<wireframe-wrapped html>"}   -> v-html
#   {"kind": "image",   "payload": "data:image/...;base64,..."}  -> <img>
#   {"kind": "empty",   "payload": "<message>"}                  -> placeholder
#
# All greyscale theming is delegated to wireframe.py so it stays the single
# source of truth shared with the Marimo renderer.


def _sanitise_html(html: str) -> str:
    """Strip <script> tags from LLM-generated HTML to prevent XSS.

    Mirrors renderer._sanitise_html but lives here so this module has no marimo
    dependency (renderer.py imports marimo at module load).
    """
    return re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)


def render_payload(
    type: str,
    spec: str = "",
    image_prompt: str = "",
    image_data: str = "",
    ratio: str = "16:9",
) -> dict:
    """Return a browser-ready render payload for one diagram option.

    `spec` is the raw LLM spec (Mermaid source, Vega-Lite JSON string, or HTML).
    `image_data` is the generated cartoon data URI (or URL). Returns a dict with
    a `kind` the frontend switches on and a `payload` it renders directly.
    """
    t = (type or "").lower()

    if t in ("graph", "diagram"):
        if spec:
            return {"kind": "mermaid", "payload": wireframe.themed_mermaid(spec)}
        return {"kind": "empty", "payload": "No diagram spec available yet."}

    if t == "chart":
        if spec:
            try:
                spec_dict = json.loads(spec) if isinstance(spec, str) else spec
                return {"kind": "vega", "payload": wireframe.themed_vega(spec_dict, ratio)}
            except (ValueError, TypeError) as exc:
                return {"kind": "error", "payload": f"Chart spec is not valid JSON: {exc}"}
        return {"kind": "empty", "payload": "No chart spec available yet."}

    if t == "cartoon":
        if image_data:
            return {"kind": "image", "payload": image_data}
        return {"kind": "empty", "payload": "Generate the image using the button below."}

    if t in ("layout", "combo"):
        if spec:
            return {"kind": "html", "payload": wireframe.wrap_html(_sanitise_html(spec), ratio)}
        return {"kind": "empty", "payload": "No layout spec available yet."}

    return {"kind": "error", "payload": f"Unknown diagram type: {t}"}
