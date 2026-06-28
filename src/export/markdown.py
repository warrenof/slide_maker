from __future__ import annotations
from src.models import SlideBrief


def compile_brief(
    briefs: list[SlideBrief],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> str:
    lines: list[str] = [
        "# Slide Deck Brief",
        "",
        f"**Context:** {context}",
        f"**Target audience:** {target} | **Format:** {format_mode} | **Content:** {content_mode}",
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
            "**Original content:**",
            s.content or "_No content_",
            "",
        ]

        if opt:
            spec_lang = {
                "graph": "mermaid",
                "diagram": "mermaid",
                "chart": "json",
                "layout": "html",
                "combo": "html",
                "cartoon": "text",
            }.get(opt.type.lower(), "text")

            is_cartoon = opt.type.lower() == "cartoon"
            spec_content = opt.image_prompt if is_cartoon else opt.spec

            lines += [
                f"**Chosen approach:** {opt.type.title()} — {opt.label}",
                "",
                brief.refined_description or opt.description,
                "",
            ]
            if spec_content:
                lines += [
                    f"```{spec_lang}",
                    spec_content.strip(),
                    "```",
                    "",
                ]

            # Embed generated cartoon image if available
            if is_cartoon and brief.image_data:
                lines += [
                    "**Generated image:**",
                    "",
                    f"![Generated cartoon]({brief.image_data})",
                    "",
                ]
        else:
            lines += ["_No approach selected yet._", ""]

        if s.notes:
            lines += [f"**Speaker notes:** {s.notes}", ""]

        lines += ["---", ""]

    return "\n".join(lines)
