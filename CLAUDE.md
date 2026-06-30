# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
make install        # pip install -r requirements.txt
make dev            # marimo edit app.py  (hot-reload developer mode)
make run            # marimo run app.py --host 0.0.0.0 --port 8080
make docker-build   # docker build -t slide-maker .
make docker-run     # docker run -p 8080:8080 --env-file .env slide-maker
```

Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` before running.

## Architecture

The pipeline is a single Marimo reactive app (`app.py`) backed by a pure-Python `src/` library. Marimo cells re-run automatically when their upstream values change. The four-phase wizard uses `mo.stop()` to gate each phase until the user confirms the previous one.

### Phase flow

| Phase | What happens |
|---|---|
| 0 — Setup | Context, audience, content/format modes. Model overrides in collapsed accordion. |
| 1 — Parse | File upload → parser → working slide list in `mo.state` → editable forms with add/delete/reorder controls → user confirms |
| 1.5 — Rewrite | If content mode ≠ keep: `rewrite_messages()` transforms each slide; original-vs-rewritten shown with accept toggles → `effective_slides` feeds Phase 2/3 (keep mode short-circuits, no call) |
| 2 — Review | Full deck sent to smart model (critic + audience role) → per-slide suggestions with `mo.ui.array` accept/dismiss toggles |
| 3 — Enrich | Per slide: 3 diagram options generated in parallel (ThreadPoolExecutor), stored in `mo.state` so a single slide can be **regenerated** (with a steering hint) without re-running the deck → `mo.ui.array` radios/text areas → cartoon images persisted in `mo.state({})` keyed by slide index |
| 4 — Export | `finalize_briefs()` folds widget values into briefs → `compile_brief()` → `mo.ui.download()` |
| Save/Load | `finalize_briefs()` → JSON snapshot via `mo.ui.download()`; upload re-seeds the slide/brief/image state (`*_to_dict`/`*_from_dict` in `src/models.py`) |

### Marimo reactivity rules (important)

- **Never mutate objects across cells.** Downstream cells get the value from the producing cell, not from a cell that mutated it. Phase 3 reads `option_radios.value`, `refined_texts.value`, `cartoon_prompts.value` in Phase 4 instead of mutating `all_briefs`.
- **Use `mo.ui.array` / `mo.ui.dictionary` for collections of widgets**, not plain Python lists/dicts. Plain containers are not reactive.
- **`mo.ui.radio.value` returns the selected key string**, not a dict value. Options are passed as a list of strings.
- **`mo.download()`** — not `mo.ui.download()` (the latter does not exist in marimo 0.23).
- **`mo.accordion()`** — not `mo.ui.accordion()`. Accordion lives at the top-level `mo` namespace.
- **`gap` in `mo.hstack`/`mo.vstack` is a `float` (rem units)**, not a CSS string. Use `gap=1`, not `gap="1rem"`.
- **Never read `.value` of a widget in the cell that created it.** Marimo raises `RuntimeError` if you access `widget.value` in the same cell that constructed the widget. Create widgets in one cell, read `.value` in a downstream cell.
- **Editable collections that survive re-runs live in `mo.state`** (slides, briefs, images). A "handler" cell reads the state getter and the widget `.value`s, applies a change, and calls the setter; `mo.state` defaults to `allow_self_loops=False` so the setter doesn't re-trigger the handler. Widgets initialise their `value=` from state so a state change (regenerate / load) re-seeds the UI. `finalize_briefs()` is the single place that folds widget values back into `SlideBrief`s (used by regenerate, export, and save).
- **CRITICAL — `return` in `@app.cell` is STRIPPED by Marimo 0.23.** The `cell_factory` extracts the function body up to (not including) the trailing `return` statement. The cell's display output is the **last expression statement** in the extracted body. A `return mo.vstack([...])` as the only/last statement results in a blank cell. Correct pattern:
  ```python
  @app.cell
  def _my_cell(mo):
      widget = mo.ui.text(...)   # auto-exported (body assignment)
      mo.vstack([widget])        # last expression → cell display (NO return)
  ```
  Logic-only cells (no display needed) can still have a trailing `return (var,)` — it is stripped harmlessly and variables are exported via body assignments.

### Key source files

- `src/models.py` — `Slide`, `DiagramOption`, `SlideBrief` dataclasses; `format_option_label()`; `*_to_dict`/`*_from_dict` JSON serialization helpers (save/load); no I/O
- `tests/` — pytest suite for the pure functions (parsers, `compile_brief`, `_extract_json`, renderer dispatch, model round-trips). Run with `make test`. CI in `.github/workflows/ci.yml`.
- `src/llm/client.py` — `chat()`, `chat_json()`, `generate_image()` via OpenRouter. Includes `_with_retry()` for transient errors (429, timeout). `chat_json()` first tries JSON mode, then falls back to a plain call + `_extract_json()` (handles models that reject `response_format`); raises `ValueError` only if still unparseable. Requests `usage: {include: true}` and accumulates a thread-safe token/cost tally — `get_usage()` / `reset_usage()`.
- `src/llm/prompts.py` — all prompt templates as pure functions returning `list[dict]`: `split_messages`, `rewrite_messages` (Phase 1.5), `review_messages`, `options_messages` (takes optional `steer` for per-slide regenerate)
- `src/llm/models.py` — default model IDs per phase; `CHAT_MODELS` and `IMAGE_MODELS` for UI dropdowns
- `src/parsers/{pptx,html,markdown,text}.py` — each exports `parse(data: bytes) -> list[Slide]`
- `src/diagrams/renderer.py` — dispatches `DiagramOption` to correct renderer; strips `<script>` tags from LLM-generated HTML, then wraps layout/combo HTML in the wireframe theme before calling `mo.Html()`
- `src/diagrams/mermaid.py` — renders via Marimo's built-in `mo.mermaid()` (raw `<script>` injection does not execute), with a collapsible source view below; prepends the wireframe greyscale init directive
- `src/diagrams/wireframe.py` — **shared "unstyled wireframe" design language** (greyscale ramp, Arial headings / Georgia body) applied to every diagram type so the user compares layout & information architecture, not branding. Pure (no marimo dep): `wrap_html()` (grayscale-filter + font cascade for layout/combo), `themed_mermaid()` (greyscale `%%{init}%%`), `themed_vega()` (greyscale config merge), `STYLE_DIRECTIVE` (Phase 3 prompt), `IMAGE_DIRECTIVE` (cartoon prompt suffix)
- `src/diagrams/cartoon.py` — `generate()` appends `IMAGE_DIRECTIVE` then `_to_wireframe()` forces greyscale + downscales to ≤1024px + recompresses to JPEG (cuts payload ~10-30× for memory/snapshot/export and cell-output limits); `to_display_src()` decodes the data URI to bytes so `mo.image` hosts a virtual file instead of inlining base64
- `src/export/markdown.py` — `compile_brief()` turns `list[SlideBrief]` → MD string; embeds cartoon images as base64

### Diagram type rendering

All four renderers apply the shared **greyscale wireframe theme** (`src/diagrams/wireframe.py`) — Arial headings / Georgia body, no colour — so options read as low-fidelity layouts the user can mentally re-brand.

| Type | Renderer | Output |
|---|---|---|
| graph / diagram | `mo.mermaid()` | rendered diagram (greyscale init) + collapsible source view |
| chart | altair / vega-lite | `mo.ui.altair_chart()` with greyscale config merged in |
| cartoon | OpenRouter image API | greyscale + downscaled JPEG via `mo.image()`; editable prompt |
| layout / combo | sanitised HTML wrapped in wireframe CSS | `mo.Html()` |

### OpenRouter integration

All LLM and image calls go through `src/llm/client.py`. The API key is read from `os.environ["OPENROUTER_API_KEY"]` at call time. Text uses OpenAI-compatible `/v1/chat/completions`. **Image generation also goes through `/v1/chat/completions`** with `modalities: ["image", "text"]` — OpenRouter has no usable `/images/generations` endpoint; the image returns as `choices[0].message.images[0].image_url.url` (a base64 data URI). `IMAGE_MODELS` must therefore be image-capable chat models (e.g. `google/gemini-2.5-flash-image`). All model slugs in `src/llm/models.py` are verified against the live OpenRouter catalogue; users can override any model in the collapsed accordion in Phase 0.
