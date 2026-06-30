from __future__ import annotations
import json

from src.models import SlideBrief

_SPEC_LANG = {
    "graph": "mermaid",
    "diagram": "mermaid",
    "chart": "json",
    "layout": "html",
    "combo": "html",
}


def _chart_data_table(spec: str) -> str:
    """Render a Vega-Lite spec's inline `data.values` as a Markdown table (or "").

    Surfaces the underlying data so the downstream slide builder has the numbers,
    not just the chart spec.
    """
    try:
        d = json.loads(spec)
    except (ValueError, TypeError):
        return ""
    values = (d.get("data") or {}).get("values") if isinstance(d, dict) else None
    if not isinstance(values, list) or not values or not isinstance(values[0], dict):
        return ""
    cols: list[str] = []
    for row in values:
        for k in row:
            if k not in cols:
                cols.append(k)
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    body = ["| " + " | ".join(str(row.get(c, "")) for c in cols) + " |" for row in values]
    return "\n".join([header, sep, *body])


def compile_brief(
    briefs: list[SlideBrief],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> str:
    """Final, self-contained build spec for the deck.

    Includes ONLY the final requirements — one chosen visual per slide with every
    asset/datum needed to build it (Mermaid code, chart spec + data table, layout
    HTML, embedded image). Rejected options and superseded content are omitted so
    a downstream slide-making model isn't confused by alternatives.
    """
    lines: list[str] = [
        "# Slide Deck Build Spec",
        "",
        "> Final build requirements only — one visual per slide with all assets and "
        "data needed to produce it. No alternative or rejected options are included.",
        "",
        f"**Context:** {context}",
        f"**Target audience:** {target} | **Format:** {format_mode} | **Content:** {content_mode}",
        f"**Slides:** {len(briefs)}",
        "",
        "---",
        "",
    ]

    for brief in briefs:
        s = brief.slide
        opt = brief.selected_option

        lines += [
            f"## Slide {s.index + 1}: {s.title}",
            "",
            "**Content:**",
            "",
            s.content or "_No content_",
            "",
        ]

        if opt:
            is_cartoon = opt.type.lower() == "cartoon"
            lines += [
                f"**Visual — {opt.type.title()}: {opt.label}**",
                "",
                brief.refined_description or opt.description,
                "",
            ]

            if is_cartoon:
                if brief.image_data:
                    lines += ["![Generated image](" + brief.image_data + ")", ""]
                if opt.image_prompt:
                    lines += ["**Image prompt:**", "", "```text", opt.image_prompt.strip(), "```", ""]
            elif opt.spec:
                lang = _SPEC_LANG.get(opt.type.lower(), "text")
                lines += [f"```{lang}", opt.spec.strip(), "```", ""]
                if opt.type.lower() == "chart":
                    _table = _chart_data_table(opt.spec)
                    if _table:
                        lines += ["**Data:**", "", _table, ""]
        else:
            lines += ["_No visual selected._", ""]

        if s.notes:
            lines += [f"**Speaker notes:** {s.notes}", ""]

        lines += ["---", ""]

    return "\n".join(lines)
