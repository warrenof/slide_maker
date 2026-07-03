from __future__ import annotations
import html as _html

from src.models import SlideBrief
from src.diagrams import wireframe

# Self-contained HTML deck: one <section> per slide with the chosen visual
# rendered client-side and passed in via `images` (slide index → PNG data URI).
# No runtime JS or network — everything is inline, so it opens offline anywhere.


def _esc(s: str) -> str:
    return _html.escape(s or "")


def compile_html(
    briefs: list[SlideBrief],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
    images: dict[int, str] | None = None,
) -> str:
    images = images or {}
    w, h = wireframe.ratio_tuple("16:9")

    sections = []
    for brief in briefs:
        s = brief.slide
        opt = brief.selected_option
        # The image is the whole composed slide, rasterised in the browser.
        img = images.get(s.index, "")
        if img:
            body = f'<img class="slide-img" src="{img}" alt="{_esc(s.title)}" />'
        else:
            desc = _esc((brief.refined_description or (opt.description if opt else "")) or "")
            body = (f'<div class="content">{_esc(s.assertion or s.content).replace(chr(10), "<br>")}</div>'
                    f'{f"<p class=caption>{desc}</p>" if desc else ""}')
        sections.append(f"""
    <section class="slide">
      {body if img else f'<h2>{_esc(s.title)}</h2><div class="body">{body}</div>'}
    </section>""")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{_esc(context) or 'Slide Deck'}</title>
<style>
  body {{ margin: 0; background: #f4f4f4; font-family: {wireframe.BODY_FONT}; color: {wireframe.INK}; }}
  h1, h2, .caption {{ font-family: {wireframe.HEADING_FONT}; }}
  .meta {{ padding: 1rem 2rem; color: {wireframe.INK_SOFT}; }}
  .slide {{
    aspect-ratio: {w}/{h}; max-width: 1100px; margin: 1.25rem auto; background: {wireframe.PAPER};
    border: 1px solid {wireframe.LINE}; border-radius: 8px; padding: 1.5rem 2rem; box-sizing: border-box;
    display: flex; flex-direction: column; overflow: hidden;
  }}
  .slide h2 {{ margin: 0 0 0.75rem; }}
  .slide-img {{ width: 100%; height: 100%; object-fit: contain; }}
  .slide:has(.slide-img) {{ padding: 0; }}
  .body {{ display: flex; gap: 1.5rem; flex: 1; min-height: 0; }}
  .content {{ flex: 1; overflow: auto; line-height: 1.5; }}
  .visual-wrap {{ flex: 1.2; display: flex; flex-direction: column; align-items: center; justify-content: center; min-width: 0; }}
  .visual {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
  .placeholder {{ color: {wireframe.INK_SOFT}; font-style: italic; }}
  .caption {{ font-size: 0.85rem; color: {wireframe.INK_SOFT}; margin: 0.5rem 0 0; text-align: center; }}
</style>
</head>
<body>
  <div class="meta">
    <h1>{_esc(context) or 'Slide Deck'}</h1>
    <div>Audience: {_esc(target)} · Format: {_esc(format_mode)} · {len(briefs)} slides</div>
  </div>
{''.join(sections)}
</body>
</html>"""
