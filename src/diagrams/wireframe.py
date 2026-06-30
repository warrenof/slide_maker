from __future__ import annotations
import json

# ── Shared "unstyled wireframe" design language ─────────────────────────────
# One greyscale, basic-font look applied to every diagram type (HTML layouts,
# Mermaid graphs, Vega-Lite charts, cartoon images) so the user compares layout
# and information architecture — not colour or branding — and can picture their
# own brand applied on top. Low fidelity = low cognitive load.

HEADING_FONT = "Arial, Helvetica, sans-serif"   # headings, labels, axes
BODY_FONT = "Georgia, 'Times New Roman', serif"  # body / prose

# Greyscale ramp, light → dark.
PAPER = "#ffffff"
FILL_SOFT = "#f4f4f4"
FILL = "#e6e6e6"
LINE = "#bbbbbb"
INK_SOFT = "#666666"
INK = "#1a1a1a"

# Distinct greys for categorical series (charts) — ordered for max contrast.
CATEGORY_GREYS = ["#1a1a1a", "#777777", "#bdbdbd", "#4d4d4d", "#9a9a9a", "#dcdcdc"]

# Directive shared by Phase 3 option generation so the model authors unstyled,
# layout-first specs from the start (a safety net still re-themes at render time).
STYLE_DIRECTIVE = (
    "DESIGN LANGUAGE — every option must be an UNSTYLED GREYSCALE WIREFRAME, not "
    "finished art. Use only greyscale (white, greys, black): no colour, gradients, "
    "shadows, or decorative imagery. Fonts: Arial for headings/labels/axes, Georgia "
    "for body text. Concentrate on layout, structure, and information architecture so "
    "the viewer can imagine their own brand applied. Keep it low-fidelity and low "
    "cognitive load."
)

# Appended to the image prompt itself when generating cartoon images.
IMAGE_DIRECTIVE = (
    " Render as a flat, low-fidelity GREYSCALE WIREFRAME mockup — no colour, no "
    "gradients, no shadows, no decorative illustration or texture. Use plain boxes, "
    "lines, and placeholder text to convey layout and information architecture. "
    "Headings/labels in Arial, body text in Georgia. Looks like a black-and-white "
    "design wireframe, not a finished graphic."
)


# ── HTML / CSS layouts ──────────────────────────────────────────────────────

_HTML_THEME = f"""
<style>
.wf-wrap {{
    filter: grayscale(100%);
    font-family: {BODY_FONT};
    color: {INK};
    background: {PAPER};
    border: 1px solid {LINE};
    border-radius: 6px;
    padding: 1rem;
    line-height: 1.45;
}}
.wf-wrap, .wf-wrap * {{
    font-family: {BODY_FONT};
    box-shadow: none !important;
    text-shadow: none !important;
}}
.wf-wrap h1, .wf-wrap h2, .wf-wrap h3, .wf-wrap h4, .wf-wrap h5, .wf-wrap h6,
.wf-wrap th, .wf-wrap caption, .wf-wrap label, .wf-wrap .label,
.wf-wrap button, .wf-wrap nav, .wf-wrap legend {{
    font-family: {HEADING_FONT};
}}
</style>
"""


def wrap_html(html: str) -> str:
    """Wrap an LLM HTML/CSS snippet so it renders as a greyscale wireframe.

    `filter: grayscale(100%)` neutralises any colour the model emitted (keeping
    fills as greys, which preserves layout), while the cascade forces
    Arial/Georgia and removes shadows — so the user compares structure, not style.
    """
    return f'{_HTML_THEME}<div class="wf-wrap">{html}</div>'


# ── Mermaid graphs / diagrams ───────────────────────────────────────────────

_MERMAID_INIT = "%%{init: " + json.dumps({
    "theme": "neutral",
    "themeVariables": {
        "fontFamily": HEADING_FONT,
        "primaryColor": FILL,
        "primaryBorderColor": INK_SOFT,
        "primaryTextColor": INK,
        "secondaryColor": FILL_SOFT,
        "secondaryBorderColor": LINE,
        "secondaryTextColor": INK,
        "tertiaryColor": PAPER,
        "tertiaryBorderColor": LINE,
        "tertiaryTextColor": INK,
        "lineColor": INK_SOFT,
        "textColor": INK,
        "mainBkg": FILL,
        "clusterBkg": FILL_SOFT,
        "clusterBorder": LINE,
        "edgeLabelBackground": PAPER,
    },
}, separators=(",", ":")) + "}%%\n"


def themed_mermaid(code: str) -> str:
    """Prepend the greyscale init directive unless the code already sets one."""
    if "%%{init" in code:
        return code
    return _MERMAID_INIT + code


# ── Vega-Lite charts ────────────────────────────────────────────────────────

def vega_config() -> dict:
    """Greyscale + basic-font Vega-Lite `config` block enforced on every chart."""
    return {
        "font": HEADING_FONT,
        "background": PAPER,
        "view": {"stroke": LINE},
        "range": {
            "category": CATEGORY_GREYS,
            "ordinal": {"scheme": "greys"},
            "ramp": {"scheme": "greys"},
            "heatmap": {"scheme": "greys"},
        },
        "mark": {"color": INK_SOFT},
        "title": {"font": HEADING_FONT, "color": INK, "subtitleFont": BODY_FONT},
        "axis": {
            "labelFont": BODY_FONT, "titleFont": HEADING_FONT,
            "labelColor": INK, "titleColor": INK,
            "gridColor": FILL, "domainColor": LINE, "tickColor": LINE,
        },
        "legend": {
            "labelFont": BODY_FONT, "titleFont": HEADING_FONT,
            "labelColor": INK, "titleColor": INK,
        },
    }


def themed_vega(spec: dict) -> dict:
    """Merge the greyscale config into a Vega-Lite spec (our keys win)."""
    merged = dict(spec)
    merged["config"] = {**spec.get("config", {}), **vega_config()}
    return merged
