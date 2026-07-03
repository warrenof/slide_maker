from __future__ import annotations

from src.models import SlideBrief, SlideElement


def _element_md(el: SlideElement) -> list[str]:
    k = el.kind
    if k == "assertion":
        return [f"**Assertion:** {el.text}", ""]
    if k == "paragraph":
        return [el.text, ""]
    if k == "bullets":
        return [*[f"- {it}" for it in el.items], ""]
    if k == "metric":
        return [f"**{el.value}** — {el.label}", ""]
    if k == "quote":
        attr = f" — {el.attribution}" if el.attribution else ""
        return [f"> {el.text}{attr}", ""]
    if k == "chart":
        return ["```json", el.spec.strip(), "```", ""]
    if k == "diagram":
        return ["```mermaid", el.spec.strip(), "```", ""]
    if k == "image":
        out = []
        if el.image_data:
            out += ["![Generated image](" + el.image_data + ")", ""]
        if el.image_prompt:
            out += ["**Image prompt:**", "", "```text", el.image_prompt.strip(), "```", ""]
        return out
    return []


def compile_brief(
    briefs: list[SlideBrief],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> str:
    """Final, self-contained build spec for the deck.

    Includes ONLY the chosen composed option per slide — its layout and each
    element (assertion, bullets, chart/diagram spec, image) — so a downstream
    tool or designer has everything needed and no rejected alternatives.
    """
    lines: list[str] = [
        "# Slide Deck Build Spec",
        "",
        "> Final build requirements only — one composed slide per slide, with every element and "
        "asset needed to build it. No alternative or rejected options are included.",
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
        lines += [f"## Slide {s.index + 1}: {s.title}", ""]
        if s.assertion:
            lines += [f"_{s.assertion}_", ""]

        if opt:
            lines += [f"**Layout — {opt.layout}: {opt.label}**", ""]
            if brief.refined_description or opt.rationale:
                lines += [brief.refined_description or opt.rationale, ""]
            for el in opt.elements:
                lines += _element_md(el)
        else:
            lines += ["_No option selected._", ""]

        if s.notes:
            lines += [f"**Speaker notes:** {s.notes}", ""]
        lines += ["---", ""]

    return "\n".join(lines)
