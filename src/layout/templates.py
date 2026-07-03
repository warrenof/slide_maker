from __future__ import annotations

# Layout catalogue — the small set of slide templates the model composes into.
# Each template names the ZONES it exposes; elements are assigned to zones by the
# renderer (frontend SlideCanvas holds the matching CSS-grid). Kept pure so the
# Phase-3 prompt and any server-side reasoning share one definition of the layouts.

LAYOUT_TEMPLATES: dict[str, dict] = {
    "assertion-evidence": {
        "zones": ["assertion", "evidence"],
        "description": "Assertion-Evidence: one full-width headline assertion across the top, "
                       "a single large supporting visual (chart/diagram/image) filling the body.",
    },
    "two-column": {
        "zones": ["assertion", "left", "right"],
        "description": "Two-column: assertion on top, then two side-by-side zones — typically text "
                       "on one side and a visual on the other.",
    },
    "comparison": {
        "zones": ["assertion", "left", "right"],
        "description": "Comparison: assertion on top, then two parallel columns contrasting A vs B "
                       "(each may hold bullets, a metric, or a small visual).",
    },
    "single-visual": {
        "zones": ["assertion", "visual"],
        "description": "Single visual: a short assertion and one dominant visual element.",
    },
    "big-number": {
        "zones": ["metric", "support"],
        "description": "Big number: one large metric (value + label) as the focal point, with a short "
                       "supporting assertion or caption.",
    },
    "timeline": {
        "zones": ["assertion", "steps"],
        "description": "Timeline / process: assertion on top, then a left-to-right sequence "
                       "(best expressed as a diagram element or ordered bullets).",
    },
    "grid": {
        "zones": ["assertion", "cells"],
        "description": "Grid: assertion on top, then 3-6 small parallel cells (metrics, short "
                       "bullets, or icons) for feature/benefit rundowns.",
    },
}


def layout_ids() -> list[str]:
    return list(LAYOUT_TEMPLATES.keys())


def describe_layouts() -> str:
    """Prompt text: the available layouts and what each is for."""
    return "\n".join(
        f'  - "{lid}": {t["description"]}' for lid, t in LAYOUT_TEMPLATES.items()
    )
