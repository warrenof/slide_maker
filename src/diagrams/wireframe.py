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

# ── Slide aspect ratio ──────────────────────────────────────────────────────
# Diagrams must fit a slide, so previews are framed and the model is told to
# design landscape (no tall vertical Mermaid that overflows the screen).
RATIOS = {"16:9": (16, 9), "4:3": (4, 3)}


def ratio_tuple(ratio: str) -> tuple[int, int]:
    return RATIOS.get(ratio, RATIOS["16:9"])


def chart_size(ratio: str, width: int = 640) -> tuple[int, int]:
    """Pixel (width, height) for a chart that fills a slide of the given ratio."""
    w, h = ratio_tuple(ratio)
    return width, round(width * h / w)


def ratio_directive(ratio: str) -> str:
    """Prompt clause telling the model to design for a landscape slide of `ratio`."""
    return (
        f" SLIDE FIT — design for a LANDSCAPE {ratio} slide. Lay content out "
        "horizontally (e.g. Mermaid `graph LR`/`flowchart LR`, side-by-side columns), "
        "keep hierarchies shallow, and never produce tall vertical stacks that would "
        "overflow a slide."
    )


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
    " Render as a flat, low-fidelity GREYSCALE WIREFRAME mockup in LANDSCAPE 16:9 "
    "orientation — no colour, no gradients, no shadows, no decorative illustration or "
    "texture. Use plain boxes, lines, and placeholder text to convey layout and "
    "information architecture. Headings/labels in Arial, body text in Georgia. Looks "
    "like a black-and-white design wireframe, not a finished graphic."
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


def wrap_html(html: str, ratio: str = "16:9") -> str:
    """Wrap an LLM HTML/CSS snippet so it renders as a greyscale wireframe.

    `filter: grayscale(100%)` neutralises any colour the model emitted (keeping
    fills as greys, which preserves layout), while the cascade forces
    Arial/Georgia and removes shadows — so the user compares structure, not style.
    The frame is constrained to the slide `ratio` (overflow scrolls) so the user
    sees whether the layout fits.
    """
    w, h = ratio_tuple(ratio)
    return (
        f'{_HTML_THEME}'
        f'<div class="wf-wrap" style="aspect-ratio:{w}/{h};overflow:auto;">{html}</div>'
    )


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

def vega_config(ratio: str = "16:9") -> dict:
    """Greyscale + basic-font Vega-Lite `config` block enforced on every chart.

    Sets a default view size matching the slide `ratio` so charts render landscape.
    """
    _w, _h = chart_size(ratio)
    return {
        "font": HEADING_FONT,
        "background": PAPER,
        "view": {"stroke": LINE, "continuousWidth": _w, "continuousHeight": _h},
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


def themed_vega(spec: dict, ratio: str = "16:9") -> dict:
    """Merge the greyscale config into a Vega-Lite spec (our keys win).

    For single-view specs without an explicit size, also set width/height to the
    slide ratio so the chart fills a landscape frame.
    """
    merged = dict(spec)
    merged["config"] = {**spec.get("config", {}), **vega_config(ratio)}
    if "width" not in merged and "layer" not in merged and "vconcat" not in merged \
            and "hconcat" not in merged and "concat" not in merged and "facet" not in merged:
        _w, _h = chart_size(ratio)
        merged.setdefault("width", _w)
        merged.setdefault("height", _h)
    return merged


# ── Plotly charts (primary chart element renderer) ──────────────────────────

def _plotly_axis() -> dict:
    return {
        "gridcolor": FILL, "linecolor": LINE, "zerolinecolor": LINE,
        "tickfont": {"family": BODY_FONT, "color": INK},
        "titlefont": {"family": HEADING_FONT, "color": INK},
    }


def themed_plotly(fig: dict, ratio: str = "16:9") -> dict:
    """Force a Plotly figure into the greyscale wireframe look, sized to `ratio`.

    Style keys (backgrounds, fonts, greyscale colourway, axis colours, size) are
    overwritten so any colour the model emitted is neutralised, while the figure's
    data traces and semantic layout (titles, barmode, axis titles) are preserved.
    """
    fig = dict(fig or {})
    layout = dict(fig.get("layout", {}) or {})
    layout.update({
        "paper_bgcolor": PAPER,
        "plot_bgcolor": PAPER,
        "font": {"family": BODY_FONT, "color": INK},
        "colorway": CATEGORY_GREYS,
        "width": chart_size(ratio)[0],
        "height": chart_size(ratio)[1],
        "margin": {"l": 55, "r": 20, "t": 40, "b": 45},
    })
    # Merge axis styling into any existing axis definitions.
    for _ax in ("xaxis", "yaxis"):
        layout[_ax] = {**(layout.get(_ax) or {}), **_plotly_axis()}
    if isinstance(layout.get("title"), str):
        layout["title"] = {"text": layout["title"]}
    layout.setdefault("title", {})
    if isinstance(layout["title"], dict):
        layout["title"]["font"] = {"family": HEADING_FONT, "color": INK}
    layout["legend"] = {**(layout.get("legend") or {}),
                        "font": {"family": BODY_FONT, "color": INK}}
    fig["layout"] = layout
    return fig
