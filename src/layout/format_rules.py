from __future__ import annotations

# Slide-format density rules. The chosen "slide format" controls how many
# elements a slide may hold and how dense/small the text can be, so Minimal Text
# decks stay diagram-led and Self Explanatory decks can carry more, smaller text.
# Consumed by the Phase-3 prompt (element budget) AND the canvas (min font size).

_RULES = {
    "Minimal Text": {
        "min_elements": 1, "max_elements": 3,
        "max_chars": 140, "bullets_max": 4, "min_font_px": 18,
        "guidance": "Diagram-led. Very little text: a single assertion plus one visual. "
                    "Prefer a chart, diagram, image, or big-number element over prose.",
    },
    "Quick Read": {
        "min_elements": 2, "max_elements": 4,
        "max_chars": 320, "bullets_max": 5, "min_font_px": 15,
        "guidance": "Balanced. An assertion plus 1-2 supporting elements (a visual and a short "
                    "bullet list or paragraph). Skimmable in a few seconds.",
    },
    "Self Explanatory": {
        "min_elements": 2, "max_elements": 6,
        "max_chars": 640, "bullets_max": 7, "min_font_px": 12,
        "guidance": "Denser. The slide should stand alone when read without a presenter: an "
                    "assertion, supporting visual(s), and fuller bullets or paragraphs. Smaller, "
                    "denser text is acceptable.",
    },
}

_DEFAULT = "Quick Read"


def format_spec(format_mode: str) -> dict:
    """Return the density budget for a slide format (falls back to Quick Read)."""
    return dict(_RULES.get(format_mode, _RULES[_DEFAULT]))


def format_directive(format_mode: str) -> str:
    """Prompt clause describing the element budget for a slide format."""
    r = format_spec(format_mode)
    return (
        f" FORMAT — '{format_mode}': {r['guidance']} "
        f"Use between {r['min_elements']} and {r['max_elements']} elements total "
        f"(counting the assertion). Keep any single text element under about "
        f"{r['max_chars']} characters and bullet lists to at most {r['bullets_max']} items."
    )
